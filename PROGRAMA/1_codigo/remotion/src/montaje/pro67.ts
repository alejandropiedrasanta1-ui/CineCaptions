// CineCaptions · By Cinema Productions
// montaje/pro67.ts — lo que comparten los planos propios de los Estilos 6 y 7 en el montaje automático: qué necesita cada uno y qué hace si no lo hay, el cuadro
// que se congela, varios planos dentro de uno (cortes secos en su palabra) y los captions con su segundo de verdad.
import * as THREE from 'three';
import { cargarFuentes, Contexto, Trozo } from './Montaje';
import { Estudio, Plano, VH, VW } from './motor';
import { Estilo, TALLA, VISTA } from './planos/comunes';
import { cifra, estampa, limpio, objeto } from './planos/genericos';
import { TIPOS } from './planos/piloto1';
import { RecorteGPU } from './recorte_gpu';
import { alza, dichas, Dicha, enGrupos, pesa, sinElla } from './pro23';

/* eslint-disable @typescript-eslint/no-explicit-any */
export type D = any;
export type Hacer = (c: Contexto, e: Estilo, d: D) => Trozo | Promise<Trozo>;
export type Necesita = { persona?: boolean; objeto?: boolean; sin: string };                     // `sin` = qué hace cuando falta (para quien lea o mantenga esto)
export type Declarado = Hacer & { necesita: Necesita };
const GENERICOS: Record<string, Hacer> = { ...(TIPOS as Record<string, Hacer>), limpio, objeto, cifra, estampa };
/** Declara qué necesita un plano. En cuadrado y horizontal se queda el genérico del mismo tipo (estos están medidos en vertical); si algo falta, `otro`. */
export const con67 = (fuentes: [string, string][], necesita: Necesita, hacer: Hacer, otro?: Hacer): Declarado => Object.assign(async (c: Contexto, e: Estilo, d: D) => {
  if (VH <= VW * 1.3 && GENERICOS[d.tipo]) return GENERICOS[d.tipo](c, e, d); if (typeof FontFace !== 'undefined') await cargarFuentes(fuentes);
  const falta = (necesita.persona && sinElla(c, d)) || (necesita.objeto && !d.objeto?.carpeta); return (falta && otro ? otro : hacer)(c, e, d); }, { necesita });
export { sinElla };

export const hay = (x: any): x is { texto: string; t: number } => !!(x && typeof x.texto === 'string' && x.texto.trim());
export const uno = (x: any): { texto: string; t: number }[] => (Array.isArray(x) ? x : [x]).filter(hay);
/** Los textos de un plano → grupos de palabras que caben en una línea, cada una con su segundo; ninguno acaba en palabra floja si puede evitarlo. */
export const lineasDe = (c: Contexto, bs: { filas: { texto: string; t: number }[]; fin: number }[] | undefined, max: number): { q: Dicha[]; fin: number }[] => (bs || []).flatMap(b => {
  const fs = b.filas.filter(hay), q = fs.flatMap((f, i) => dichas(c, f.texto, f.t, fs[i + 1]?.t ?? b.fin)), r: Dicha[][] = []; let g: Dicha[] = []; const L = (v: Dicha[]) => v.map(w => w.x).join(' ').length;
  for (const w of q) { if (g.length && L([...g, w]) > max) { const cola: Dicha[] = []; while (g.length > 2 && !pesa(g[g.length - 1].x)) cola.unshift(g.pop()!); r.push(g); g = L([...cola, w]) > max ? [w] : [...cola, w]; if (g.length === 1 && cola.length) r[r.length - 1].push(...cola); } else g.push(w); }
  if (g.length) r.push(g); return r.map((v, i) => ({ q: v, fin: r[i + 1] ? r[i + 1][0].t : b.fin })); });
export { enGrupos };

/** El cuadro de ella en el segundo `t`, quieto para siempre (vale con el recorte ya hecho y con el que hace la tarjeta). */
export const congela = async (c: Contexto, t: number): Promise<{ persona: { value: THREE.Texture | null }; fondo: { value: THREE.Texture | null } }> => { const m = c.medios, n = String(c.cuadro ? c.cuadro(t) : Math.round(c.src(t) * m.fps)).padStart(4, '0');
  try { const [p, f] = await Promise.all([c.textura(`${m.persona}/${n}.${m.crudo ? 'png' : 'webp'}`), c.textura(`${m.fondo}/${n}.jpg`)]); if (!m.crudo) return { persona: { value: p }, fondo: { value: f } }; const z = new RecorteGPU(c.r).hacer(f, p, 1); return { persona: { value: z.persona }, fondo: { value: z.fondo } }; } catch { return { persona: c.tex.persona, fondo: c.tex.fondo }; } };

/** Varios planos en uno, con cortes secos en `desde` (segundos): una sola escena que enseña el suyo en cada cuadro. */
export const enSerie = (ini: number, fin: number, v: { desde: number; plano: Plano }[], fps: number): Trozo => { const q = [...v].sort((a, b) => a.desde - b.desde); if (q.length === 1) return { ini, fin, plano: q[0].plano };
  const escena = new THREE.Scene(), gs = q.map(({ plano }) => { const g = new THREE.Group(); g.userData.capa = plano.escena.userData.entero ? 'motions' : undefined; g.add(...plano.escena.children.slice()); escena.add(g); return g; }); let i = 0; const cual = (t: number) => { const f = (Math.round(t * fps) + 0.001) / fps; let k = 0; q.forEach((x, j) => { if (f >= x.desde - 0.5 / fps) k = j; }); return k; }, de = (t: number) => { i = cual(t); gs.forEach((g, j) => { g.visible = j === i; }); escena.background = q[i].plano.escena.background; return q[i].plano; };
  const num = (x: number | ((t: number) => number) | undefined, t: number) => (typeof x === 'function' ? x(t) : x ?? 0), luces = { toma: (a: number, b: number, n: number) => q[i].plano.luces?.toma(a, b, n) } as unknown as Estudio; de(ini);
  return { ini, fin, plano: { escena, luces, obturador: 0.5, cam: t => q[cual(t)].plano.cam(t), apertura: t => num(q[cual(t)].plano.apertura, t), foco: t => num(q[cual(t)].plano.foco, t), previo: async (t: number) => { await (de(t) as any).previo?.(t); }, cuadro: t => { de(t).cuadro?.(t); }, act: t => { de(t).act?.(t); }, post: t => q[cual(t)].plano.post?.(t) || {} } as Plano }; };
/** Dónde quedan su coronilla y su barbilla (fracción del alto) si se pide la coronilla en `y` a escala `s`: con la cara muy cerca sube lo que haga falta. */
export const rostro = (y: number, s: number) => { const pide = alza(y, s), cor = pide - VISTA.sube; return { pide, cor, bar: cor + TALLA.cab * Math.max(1, s * (TALLA.base / TALLA.cab)) * VISTA.zoom }; };
/** La línea base de un rótulo de delante de `alto`: nunca le tapa la cara ni se sale de la zona segura. */
export const delante = (r: { bar: number }, y: number, alto: number) => Math.min(0.845, Math.max(y, r.bar + alto + 0.014));
/** El color de cada plano de todo el montaje, para que dos seguidos no salgan iguales: los de color fijo mandan y los demás toman el que no tienen al lado. */
const colores = new WeakMap<object, Map<number, string>>();
export const colorDe = (c: Contexto, d: D, fijo: (p: D) => string | undefined, libres: string[]): string => { let m = colores.get(c.plan); if (!m) { m = new Map(); const ps = (c.plan.planos as D[]) || []; let ant = ''; ps.forEach((p, i) => { const f = fijo(p), sig = ps[i + 1] && fijo(ps[i + 1]); const x = f || libres.find(l => l !== ant && l !== sig) || libres.find(l => l !== ant) || libres[0]; m!.set(p.ini, x); ant = x; }); colores.set(c.plan, m); } return m.get(d.ini) || libres[0]; };
/** Un plano de una sola pieza que en la línea de tiempo va en «Fondos» (los tipos sin pista de motions: montaje_obra.CAPAS_DE). */
const deUna = (p: Plano, capa: 'fondo' | 'motions') => { p.escena.traverse(o => { if (o.userData.capa && o.userData.capa !== 'textos') o.userData.capa = undefined; }); p.escena.userData.capa = capa; p.escena.userData.entero = capa === 'motions'; return p; };
export const aFondo = (p: Plano): Plano => deUna(p, 'fondo');
/** …y uno que va entero en «Motions», ella incluida (los textos de delante, aparte). */
export const aMotions = (p: Plano): Plano => deUna(p, 'motions');
/** La luz que pide la vista del plan («noche», «dia», «cerca» o nada). */
export const vista = () => VISTA.luz;

// ——— el dibujo animado de lo que se nombra (una carpeta de cuadros con alfa)
const VD = 'varying vec2 u; void main(){ u=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }';
type Tex = { value: THREE.Texture | null };
/** Un plano de 1 × 1 que pinta algo a partir del dibujo; `k` es cuánto se ve. */
export const capaDibujo = (map: Tex, orden: number, fs: string, otros: Record<string, THREE.IUniform> = {}) => { const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, uniforms: { map, k: { value: 1 }, ...otros }, vertexShader: VD, fragmentShader: `varying vec2 u; uniform sampler2D map; uniform float k; ${fs}` }), malla = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), mat); malla.renderOrder = orden; malla.frustumCulled = false; return { malla, k: mat.uniforms.k }; };
export const SOMBRA_BLANDA = 'void main(){ float a=0.; for(int i=0;i<12;i++){ float g=float(i)*2.399963, r=sqrt((float(i)+.5)/12.)*.05; a+=texture2D(map,u+vec2(cos(g),sin(g))*r).a; } a*=.34*k/12.; if(a<.003) discard; gl_FragColor=vec4(.07,.09,.07,a); }';
/** El filo de un recorte: la silueta engordada `g` (en partes de su ancho) de un color liso. */
export const FILO = 'uniform vec3 col; uniform float g; void main(){ float a=0.; for(int i=0;i<16;i++){ float q=float(i)*.392699; a=max(a,texture2D(map,u+vec2(cos(q),sin(q))*g).a); a=max(a,texture2D(map,u+vec2(cos(q),sin(q))*g*.5).a); } a*=k; if(a<.004) discard; gl_FragColor=vec4(col,a); }';
/** El dibujo: su textura, su malla y quien carga el cuadro de `t`. `adelanta`: s de su animación que ya han pasado al empezar (los primeros están casi vacíos). */
export const dibujo67 = (c: Contexto, o: { carpeta: string; total: number; fps: number; desde: number; prop?: number }, orden: number, adelanta = 0) => { const map: Tex = { value: null }, pinta = capaDibujo(map, orden, 'void main(){ vec4 c=texture2D(map,u); if(c.a*k<.004) discard; gl_FragColor=vec4(mix(c.rgb/12.92,pow((c.rgb+.055)/1.055,vec3(2.4)),step(.04045,c.rgb)),c.a*k); }'); let puesto = -1;
  return { map, malla: pinta.malla, k: pinta.k, pr: o.prop || 1, previo: async (t: number) => { const n = Math.max(0, Math.min(o.total - 1, Math.round((t - o.desde + adelanta) * o.fps))); if (n !== puesto) { const v = await c.textura(`${o.carpeta}/${String(n).padStart(4, '0')}.webp`); map.value?.dispose(); map.value = v; puesto = n; } } }; };
/** ¿Trae dibujo? (el cierre puede venir sin él) */
export const conDibujo = (d: D) => !!d.objeto?.carpeta && d.objeto.total > 0;
