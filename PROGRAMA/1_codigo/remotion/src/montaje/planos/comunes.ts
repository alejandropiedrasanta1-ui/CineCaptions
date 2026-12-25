// CineCaptions · By Cinema Productions
// montaje/planos/comunes.ts — lo que comparten los planos: la identidad del estilo (letra, rellenos, colores), el plano real en capas y la cámara.
import * as THREE from 'three';
import { Cam, Plano, VH, VW } from '../motor';
import { Fondo, Grado, Luz2D, Persona } from '../persona';
import { FondoProf } from '../profundidad';
import { Contexto } from '../Montaje';
import { aparece, OpLetra, Palabra, ponerEn, Relleno } from '../letras';
import { ruido } from '../curvas';

export type Estilo = {
  n?: number; mundo?: { base: string; acento: string; segundo: string; blanco: string }; c?: (color: string) => string;      // c = un color del Estilo 1 llevado a este
  fuentes: { fuerte: string; sans: string; fina: string; mano: string; pesoSans?: string };
  colores: { acento: string; segundo: string; tercero: string; tinta: string; claro: string; noche: string; hondo: string };
  rellenos: Record<string, Relleno>;
};
export type Real = Plano & { persona: Persona; fondo: Fondo };
export type OpReal = { z?: number; borroso?: number; exposicion?: number; exposicionFondo?: number; gradoP?: Partial<Record<keyof Grado, unknown>>; gradoF?: Partial<Record<keyof Grado, unknown>>; luces?: Luz2D[]; bano?: number };
const col = (r: number, g: number, b: number) => new THREE.Color(r, g, b);

// la escena real en capas: fondo limpio (más oscuro, algo desenfocado y llevado al color del estilo) + la persona; entre medias, lo que haga falta
// un color fijo de un sombreador (lineal, 0-1), llevado al mundo del estilo; en el Estilo 1, el mismo número
export const lineal = (C: (c: string) => string) => (r: number, g: number, b: number) => { const n = (x: number) => x.toFixed(5), k = Math.max(r, g, b, 1e-4), h = '#' + new THREE.Color(r / k, g / k, b / k).getHexString(), z = C(h);
  if (z === h) return `vec3(${n(r)},${n(g)},${n(b)})`; const q = new THREE.Color(z); return `vec3(${n(q.r * k)},${n(q.g * k)},${n(q.b * k)})`; };
// el uso de la profundidad en el plano que se está armando (lo pone MontajePro con el campo `prof` del plan; sin él, el Fondo de siempre)
export const PROF: { uso: string; fondo: FondoProf | null; acento: string } = { uso: '', fondo: null, acento: '' };
export const escenaReal = (c: Contexto, o: OpReal = {}) => {
  const escena = new THREE.Scene(); escena.background = new THREE.Color('#05030a');
  const noche = VISTA.luz === 'noche', dia = VISTA.luz === 'dia', borde = PROF.acento || '#ffffff';
  const op = { z: o.z ?? -2.4, borroso: (o.borroso ?? 5) + (noche ? 9 : 0), grado: { exposicion: (o.exposicionFondo ?? 0.62) * (noche ? 0.30 : dia ? 1.7 : 1), contraste: 0.45, saturacion: REAL.saturacion, canal: REAL.canal.clone(), tinteS: REAL.tinteS.clone(), ...o.gradoF } }, conProf = !!(PROF.uso && c.tex.prof && c.medios.prof);
  const fondo = conProf ? new FondoProf(c.tex.fondo, c.tex.prof!, op) : new Fondo(c.tex.fondo, op);
  const persona = new Persona(c.tex.persona, { bano: noche ? 0.7 : o.bano ?? 0.4, luces: noche ? [{ dir: [-1, 0.55], color: borde, fuerza: 1.0 }, { dir: [1, 0.35], color: borde, fuerza: 0.55 }] : o.luces, grado: { exposicion: (o.exposicion ?? 1) * (noche ? 0.84 : 1), ...REAL.persona, tinteS: col(0.015, 0, 0.05), tinteL: col(0.03, 0.012, -0.01), ...o.gradoP } });
  escena.add(fondo.malla, persona.malla); PROF.fondo = conProf ? (fondo as FondoProf) : null;
  return { escena, fondo, persona };
};
// cámara que deja la coronilla en (X, Y) de la pantalla a escala s, con un respiro de cámara en mano
// Las escalas de los planos están pensadas para una cabeza de 0,11 del alto (de cuerpo entero): TALLA.cab es lo que mide la de este vídeo y la cámara se acerca lo que
// falte (nunca se aleja del cuadro: por fuera no hay vídeo). `luz` y `canal`: el color del mundo real en cada estilo (los pone MontajePro).
export const TALLA = { cab: 0.1104, base: 0.1104 }, REAL = { canal: new THREE.Vector3(1.02, 0.84, 1.02), tinteS: new THREE.Color(0.05, 0, 0.12), saturacion: 0.86, persona: { saturacion: 0.98, contraste: 0.42 } };
// cómo se ve ESTE plano para no parecerse al de al lado (campo `vista` del plan; lo pone MontajePro al armarlo y en cada cuadro): zoom y subida de «cerca», luz del fondo
export const VISTA = { zoom: 1, sube: 0, luz: '' };
export const ponerVista = (v?: string) => { VISTA.zoom = v === 'cerca' ? 1.36 : 1; VISTA.sube = v === 'cerca' ? 0.075 : 0; VISTA.luz = v === 'noche' || v === 'dia' ? v : ''; };
type CamCabeza = Cam & { barbilla?: number };
export const aCabeza = (cab: { x: number; y: number }, X: number, Y: number, s0: number, t = 0, vida = 1, extra: Partial<Cam> = {}): CamCabeza => { const s = Math.max(1, s0 * (TALLA.base / TALLA.cab)) * VISTA.zoom; Y -= VISTA.sube * VH; return {
  cx: cab.x + (VW / 2 - X) / s + ruido(t * 0.55, 1) * 5 * vida, cy: Math.min(cab.y + (VH / 2 - Y) / s + ruido(t * 0.5, 2) * 5 * vida, VH - VH / 2 / s), s, giro: ruido(t * 0.4, 3) * 0.25 * vida, barbilla: Y + TALLA.cab * VH * s, ...extra }; };
// la altura (px) de un texto del pecho: nunca encima de su cara, y dentro de la zona segura
export const bajo = (base: Cam, y: number) => Math.min(VH * 0.845, Math.max(y, ((base as CamCabeza).barbilla || 0) + VH * 0.055));

export const letra = (e: Estilo, texto: string, tipo: keyof Estilo['fuentes'], tam: number, o: Partial<OpLetra> = {}) =>
  new Palabra(texto, { fuente: String(e.fuentes[tipo]), tam, peso: tipo === 'sans' ? e.fuentes.pesoSans || '800' : undefined, ...o, relleno: typeof o.relleno === 'string' && e.rellenos[o.relleno] ? e.rellenos[o.relleno] : o.relleno ?? '#ffffff' });

export const luzPunto = (color: THREE.ColorRepresentation, lado: number, orden: number, dura = 2.2) => {      // un halo de luz aditivo (px)
  const m = new THREE.Mesh(new THREE.PlaneGeometry(lado / 1000, lado / 1000), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, toneMapped: false,
    uniforms: { c: { value: new THREE.Color(color) }, k: { value: 1 }, d: { value: dura } }, vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: 'varying vec2 vUv; uniform vec3 c; uniform float k,d; void main(){ float r=length(vUv-.5)*2.; float a=pow(max(0.,1.-r),d); gl_FragColor=vec4(c*a*k,1.); }' }));
  m.renderOrder = orden; return m;
};

// la pegatina: papel liso con su letra, sombra blanda y, si hace falta, dentro del espacio 3D (cuelga de un objeto)
export type Pegatina = { grupo: THREE.Group; set: (opac: number, sombra?: number) => void; ancho: number; alto: number };
export const pegatina = (e: Estilo, texto: string, o: { tam: number; papel?: string; tinta?: string; tipo?: keyof Estilo['fuentes']; orden?: number; aire?: [number, number]; redondo?: number }): Pegatina => {
  const g = new THREE.Group(), ord = o.orden ?? 170, tx = letra(e, texto, o.tipo || 'fuerte', o.tam, { relleno: o.tinta || e.colores.tinta, orden: ord + 2, profundo: false }), [ax, ay] = o.aire || [o.tam * 0.36, o.tam * 0.24], w = tx.ancho + ax * 2, h = tx.alto + ay * 2, B = o.tam * 0.9, W = w + B * 2, H = h + B * 2;
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, toneMapped: false, uniforms: { s: { value: new THREE.Vector2(w, h) }, t: { value: new THREE.Vector2(W, H) }, r: { value: o.redondo ?? o.tam * 0.07 }, c: { value: new THREE.Color(o.papel || '#F8F5FF') }, k: { value: 1 }, so: { value: 1 }, b: { value: B } },
    vertexShader: 'varying vec2 q; uniform vec2 t; void main(){ q=(uv-.5)*t; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: 'varying vec2 q; uniform vec2 s; uniform vec3 c; uniform float r,k,so,b; float d(vec2 p,vec2 h,float r){ vec2 a=abs(p)-h+r; return length(max(a,0.))+min(max(a.x,a.y),0.)-r; } void main(){ float a=smoothstep(.8,-.8,d(q,s*.5,r)); float e=d(q+vec2(0.,b*.22),s*.5,r+b*.2); float z=exp(-pow(max(0.,e+b*.25)/(b*.42),2.))*.5*so; float al=a+(1.-a)*z; vec3 v=mix(vec3(.02,.008,.05),c*(.93+.07*smoothstep(-.5,.5,q.y/s.y)),a/max(al,1e-3)); gl_FragColor=vec4(v,al*k); }' });
  const p = new THREE.Mesh(new THREE.PlaneGeometry(W / 1000, H / 1000), m); p.renderOrder = ord; g.userData.capa = ord >= 100 ? 'textos' : 'detras'; tx.grupo.position.y = -tx.alto / 2000; g.add(p, tx.grupo);
  return { grupo: g, ancho: w, alto: h, set: (k, so = 1) => { m.uniforms.k.value = k; m.uniforms.so.value = so; tx.set({ opac: k }); g.visible = k > 0.002; } };
};

// el caption del estilo en un bloque: dos renglones muy juntos y algo montados (negrita apretada + cursiva), con sus tiempos y su sitio en pantalla
export type Renglon = { texto: string; t: number; tipo?: keyof Estilo['fuentes']; tam?: number; color?: string; dx?: number };
export const bloqueCaption = (e: Estilo, base: Cam, escena: THREE.Scene, rs: Renglon[], x: number, y: number, o: { orden?: number; sombra?: number; z?: number; claro?: boolean; ancho?: number } = {}) => {
  let yy = bajo(base, y); const ps = rs.map((r, i) => { const tipo = r.tipo || (i % 2 ? 'fina' : 'sans'), tam = r.tam || (tipo === 'sans' ? 104 : tipo === 'mano' ? 230 : 172);
    const p = letra(e, r.texto, tipo, tam, { relleno: r.color || (o.claro ? e.colores.tinta : '#ffffff'), orden: (o.orden ?? 160) + i, sombra: o.claro ? 0 : o.sombra ?? 0.72, aprieta: tipo === 'sans' ? -tam * 0.045 : -tam * 0.012, gana: 1.04 });
    if (i) yy += tam * (tipo === 'sans' ? 0.86 : 0.70); ponerEn(p.grupo, base, x + (r.dx ?? (i % 2 ? 46 : -30)), yy, o.z ?? 0.05, Math.min(1, (o.ancho ?? 900) / p.ancho)); escena.add(p.grupo); return p; });
  return { ps, act: (t: number, sale: number) => ps.forEach((p, i) => aparece(p, t, rs[i].t, sale, { blur: 16 })) };
};
