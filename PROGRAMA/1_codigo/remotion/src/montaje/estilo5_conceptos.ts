// CineCaptions · By Cinema Productions
// montaje/estilo5_conceptos.ts — Estilo 5: las tomas de concepto y las de ella con las hojas: casco con brote, hojas al vuelo, puente de hojas, la palabra
// que hace de balanza, el saber que se expande, el globo de hojas y el cierre. Mismos contratos que estilo5_tomas.ts.
import * as THREE from 'three';
import { Estudio, G, Plano } from './motor';
import { Contexto, Trozo } from './Montaje';
import { azar, eseExpo, golpe, lim, mez, muelle, ruido, sale, saleExpo, suave, suave5 } from './curvas';
import { entorno } from './modelos';
import { enArco, Palabra } from './letras';
import { leerTtf, palabra3D } from './estilo45_fuente';
import { aCabeza, capas, en, enPantalla, halo, medir, poner, Rotulo, v3 } from './estilo45_comun';
import { arbolPapel, cascoConBrote, ciclorama, corro, hojas, P5, pilas, polvo } from './estilo5_papel';
import { B5, bloque, CUR, MAY, noche, T5 } from './estilo5_tomas';
import { staticFile } from 'remotion';

type Base = { ini: number; fin: number };
const CLARO = '#CFC7BA';
// sombra de contacto: una mancha suave pegada al suelo (remata la de las luces)
const sombraSuelo = (w: number, h: number, k: number) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: `varying vec2 vUv; void main(){ float r=length(vUv-.5)*2.; gl_FragColor=vec4(.16,.10,.06,${k.toFixed(2)}*pow(max(0.,1.-r),1.35)); }` })); m.rotation.x = -Math.PI / 2; m.renderOrder = 3; return m; };
const estudioClaro = (c: Contexto) => entorno(c.r, { fondo: '#e9e2d6', suelo: '#b9ae9d', cajas: [{ dir: [-0.8, 0.8, 0.5], tam: [7, 7], color: '#ffffff', k: 4 }, { dir: [1, 0.3, 0.2], tam: [2, 9], color: '#ffffff', k: 2.4 }] });
const estudioNoche = (c: Contexto) => entorno(c.r, { fondo: '#16303d', suelo: '#05090c', cajas: [{ dir: [-0.8, 0.7, 0.6], tam: [6, 8], color: '#ffe2c4', k: 3.2 }, { dir: [1, 0.2, 0.3], tam: [2, 9], color: '#9fd4ea', k: 3 }] });
const abre = (t: number, d: Base, k = 1) => k * Math.exp(-(t - d.ini) / 0.045);

// ————— 3 · «ingeniería AMBIENTAL»: un casco del que brota una planta, sobre papel claro —————
export type D3 = Base & { antes: T5[]; entrada?: T5; fina: T5; grande: T5; brota: number };
export const casco = (c: Contexto, d: D3): Trozo => {
  const escena = new THREE.Scene(); escena.background = new THREE.Color(CLARO); escena.environment = estudioClaro(c); const SU = -0.46; escena.add(ciclorama(CLARO, SU, -1.5, 1.0));
  const luces = new Estudio({ dir: [-1.0, 0.95, 0.5], tam: 0.2, llave: 0.52, color: '#fff3e2', cielo: 0.21, arriba: '#eef4ff', abajo: '#e8d9c4', centro: [0, -0.15, 0], radio: 1.1, mapa: 2048 }); escena.add(luces.grupo);
  const ao = sombraSuelo(0.86, 0.72, 0.75); ao.position.set(0.02, SU + 0.004, 0.05); escena.add(ao); const o = cascoConBrote(); o.grupo.scale.setScalar(1.42); o.grupo.position.set(0, SU + 0.012, 0.02); escena.add(o.grupo);
  const base = { cx: 540, cy: 960, s: 1 }, tinta = '#16262F', B = bloque({ antes: [...d.antes, d.fina], grande: d.grande, despues: [] }, { ancho: 850, cur: 134, sube: 0.07, orden: 20, color: tinta, sombra: 0, brillo: 0 }); poner(B.grupo, base, 532, 690, -0.15); const E0 = d.entrada ? new Rotulo(d.entrada.texto, { fuente: CUR, tam: 76, orden: 20, color: tinta }) : null; if (E0) { poner(E0.grupo, base, 118 + E0.ancho / 2, 452, -0.15); escena.add(E0.grupo); } escena.add(B.grupo);
  B.grupo.traverse(x => { const m = (x as THREE.Mesh).material as THREE.Material | undefined; if (m) m.depthTest = true; });
  const cam = (t: number) => { const k = (t - d.ini) / (d.fin - d.ini); return { cx: 540, cy: mez(985, 960, k), s: mez(1.0, 1.07, k), yaw: mez(-13, 9, k), pitch: mez(5, 7.5, k), fov: 30 }; };
  en('V5', escena);
  const plano: Plano = { escena, cam, luces, apertura: 0.02, foco: 0.1,
    act: t => { B.act(t); if (E0) E0.vive(t, d.entrada!.t); o.crecer(0.62 * sale((t - d.brota) / 0.8, 3) + 0.38 * sale((t - d.grande.t + 0.05) / 0.5, 3)); o.brisa(t); o.grupo.rotation.y = -0.55 + (t - d.ini) * 0.16; { const c = t - d.ini, y = 0.30 * Math.pow(1 - lim(c / 0.20), 2) + 0.022 * Math.max(0, Math.sin(lim((c - 0.20) / 0.16) * Math.PI)); o.grupo.position.y = SU + 0.012 + y; ao.scale.setScalar(1 + y); } const g = golpe(t - d.brota, 0.06, 0.12) + 0.6 * golpe(t - d.grande.t, 0.05, 0.12); o.grupo.scale.set(1.42 * (1 + 0.02 * g), 1.42 * (1 - 0.03 * g), 1.42 * (1 + 0.02 * g)); },
    post: t => ({ resplandor: 0.22, umbral: 1.1, vineta: 0.26, grano: 0.014, destello: abre(t, d, 0.5) }) };
  return { ini: d.ini, fin: d.fin, plano };
};

// ————— 4 · ella, cerca, sin adornos: solo su voz y el caption del estilo —————
export type D4 = Base & B5 & { k?: number; s?: number; y?: number };
export const habla = (c: Contexto, d: D4): Trozo => {
  const n = noche(d.k ?? 0.3), { escena } = capas(c, { z: -2.0, borroso: 13, exF: 0.42, exP: 0.95, bano: 0.18, ...n, luces: [{ dir: [-1, 0.5], color: '#ffe2c2', fuerza: 0.9 }, { dir: [1, 0.3], color: '#7fc4de', fuerza: 0.7 }] });
  const cab = c.cabeza(d.ini + 0.8, 1), S = d.s ?? 1.72, base = aCabeza(cab, 540, 420, S, 0, 0), B = bloque(d, { ancho: 900 }); poner(B.grupo, base, 540, d.y ?? 1330, 0.02); escena.add(B.grupo); en('V6', B.grupo);
  const cam = (t: number) => { const k = (t - d.ini) / (d.fin - d.ini); return aCabeza(cab, 540, 420, S * mez(1, 1.045, suave(k)), t, 1.2, { yaw: mez(0.8, -0.8, k) }); };
  return { ini: d.ini, fin: d.fin, plano: { escena, cam, apertura: 0.02, foco: 0, act: t => { B.act(t); }, post: t => ({ resplandor: 0.5, umbral: 0.95, vineta: 0.6, grano: 0.022, croma: 0.01, tinte: '#fff8f0', destello: abre(t, d, 0.25) }) } };
};

// ————— 5 · «todos los conocimientos»: al subir las manos suben las hojas, delante y detrás de ella; la frase le rodea la cabeza —————
export type D5 = Base & { arco: T5; sube: number; pie: B5 };
export const vuelo = (c: Contexto, d: D5): Trozo => {
  const n = noche(0.36), { escena, persona } = capas(c, { z: -2.4, borroso: 15, exF: 0.40, exP: 0.95, bano: 0.2, ...n, luces: [{ dir: [0, 1], color: '#ffe6c8', fuerza: 1.0 }, { dir: [1, 0.3], color: '#7fc4de', fuerza: 0.5 }] });
  escena.environment = estudioNoche(c); const luces = new Estudio({ dir: [-0.5, 0.9, 0.8], tam: 0.5, llave: 0.78, color: '#ffe8cc', cielo: 0.42, arriba: '#a9cfe0', abajo: '#ffb684', centro: [0, 0.1, 0], radio: 1.4, mapa: 1024 }); escena.add(luces.grupo);
  const cab = c.cabeza(d.ini + 1.2, 1.4), S = 1.42, base = aCabeza(cab, 540, 610, S, 0, 0), N = 40, H = hojas(N, { w: 0.115, h: 0.162, rizo: 0.95, pasa: 0.12 }); escena.add(H.grupo);
  const cx = (cab.x - 540) / 1000, cy = (960 - cab.y) / 1000;
  const A = new Palabra(d.arco.texto, { fuente: CUR, tam: 122, orden: 60, aprieta: -3, relleno: '#ffffff', gana: 1.35, sombra: 0.8, sombraCol: '#03101a' }), ga = new THREE.Group(); ga.add(A.grupo); poner(ga, base, 540, 800, -0.25); escena.add(ga);
  const B = bloque(d.pie, { ancho: 720, cap: 160 }); poner(B.grupo, base, 540, 1466, 0.02); escena.add(B.grupo);
  const cam = (t: number) => { const k = (t - d.ini) / (d.fin - d.ini); return aCabeza(cab, 540, 610, S * mez(1.05, 0.97, suave(k)), t, 1.2, { yaw: mez(-2.6, 2.6, suave(k)), pitch: 1 }); };
  en('HO', H.grupo); en('V3', ga); en('V6', B.grupo);
  const plano: Plano = { escena, cam, luces, apertura: 0.036, foco: 0, obturador: 0.6,
    act: t => { const x = t - d.sube, e = sale(x / 1.5, 3), sa = suave5(lim((t - d.fin + 0.3) / 0.3));
      H.pon((i, v) => { const a0 = azar(i * 1.31) * 6.283, r = 0.24 + 0.40 * azar(i * 2.7), del = 0.25 * azar(i * 3.9), q = lim(e * 1.25 - del), an = a0 + (t - d.ini) * (0.55 + 0.5 * azar(i)) + 1.6 * q; let X = Math.cos(an) * r; const Z = Math.sin(an) * r * 1.35; const Y = mez(-1.0 - 0.3 * azar(i * 7), -0.55 + 1.05 * azar(i * 5.3), q) + 0.03 * Math.sin(t * 1.7 + i) + 0.10 * (t - d.sube) * q;
        if (Z > -0.12) { const m = 0.27 + 0.07 * azar(i * 9); if (Math.abs(X) < m) X = (X < 0 ? -1 : 1) * mez(m, m + 0.1, Math.abs(X) / m); }                                           // nunca por delante de la cara
        const enArcoP = Y > -0.05 && Y < 0.62 && Math.abs(X) < 0.46; v.p.set(cx + X * (1 + sa * 0.3), cy - 0.1 + Y, (enArcoP ? Math.min(Z, -0.45) : Z) + sa * 1.2); v.r.set(0.4 * Math.sin(t * 1.3 + i * 2) + 0.2, an * 0.6 + 0.8 * Math.sin(t * 0.9 + i), 0.5 * Math.sin(t * 1.1 + i * 3)); v.s = 0.8 + 0.5 * azar(i * 11); });
      const nA = A.letras.length, sal = (t - (d.pie.antes[0]?.t ?? 1e9) + 0.15); A.cada((l, i) => { const u = (t - d.arco.t - i * 0.028) / 0.18, s = lim((sal - i * 0.008) / 0.14); l.u.opac.value = suave(lim(u)) * (1 - s); l.u.blur.value = (1 - suave(lim(u))) * 14 + s * 10; void nA; }); enArco(A, 352, mez(-0.10, 0.10, (t - d.ini) / (d.fin - d.ini)) + 0.5 * Math.pow(lim(sal / 0.3), 2));
      B.act(t, d.fin - 0.12); persona.u.exposicion.value = mez(0.86, 1.0, e); },
    post: t => ({ resplandor: 0.6, umbral: 0.95, vineta: 0.6, grano: 0.022, croma: 0.012, tinte: '#fff8f0', destello: abre(t, d, 0.25) }) };
  return { ini: d.ini, fin: d.fin, plano };
};

// ————— 6 · la estrella: el puente. Torres de libros, tablero de hojas, cables con datos corriendo hacia el amanecer —————
export type D6 = Base & { bloque: B5; arma: number; corre: number; vuela: number; ttf?: string };
export const puente = async (c: Contexto, d: D6): Promise<Trozo> => {
  const escena = new THREE.Scene(); escena.background = new THREE.Color('#03090d'); escena.fog = new THREE.Fog('#123646', 2.8, 11.5); escena.environment = estudioNoche(c);
  const luces = new Estudio({ dir: [-0.55, 0.75, 0.9], tam: 0.5, llave: 0.55, color: '#ffe3c6', cielo: 0.42, arriba: '#8fc0d6', abajo: '#ff9a6a', centro: [0, 0.1, -1.0], radio: 2.6, mapa: 2048 }); escena.add(luces.grupo);
  const raiz = new THREE.Group(); escena.add(raiz); const YD = -0.40, YA = -0.66, TZ = [-0.75, -3.6, -6.6], TOP = 0.98, X = 0.415, mundo = new THREE.Group();
  mundo.add(pilas(TZ.flatMap(z => [-1, 1].map(l => ({ x: l * X, z, y0: YA - 0.1, y1: TOP, w: 0.15, d: 0.2 })))));
  const vigas = new THREE.MeshStandardMaterial({ color: '#d9cdb8', roughness: 0.8, envMapIntensity: 0.4 }); TZ.forEach(z => [0.93, 0.02].forEach((y, i) => { const m = new THREE.Mesh(new THREE.BoxGeometry(X * 2, i ? 0.03 : 0.045, 0.09), vigas); m.position.set(0, i ? YD - 0.03 : y, z); m.castShadow = m.receiveShadow = true; mundo.add(m); }));
  // cables: de la torre a la torre, colgando
  const altura = (z: number) => { const P = [2.6, ...TZ, -9.6]; for (let i = 0; i < P.length - 1; i++) if (z <= P[i] && z >= P[i + 1]) { const u = (P[i] - z) / (P[i] - P[i + 1]); if (i === 0) return mez(-0.36, TOP, Math.pow(u, 1.5)); return TOP - 4 * (TOP - (-0.16)) * u * (1 - u); } return TOP; };
  const cab = new THREE.MeshStandardMaterial({ color: '#f0e4cf', roughness: 0.5, envMapIntensity: 0.6, emissive: '#ffb070', emissiveIntensity: 0.12 });
  for (const l of [-1, 1]) { const pts: THREE.Vector3[] = []; for (let z = 2.6; z >= -9.6; z -= 0.12) pts.push(v3(l * X, altura(z), z)); const m = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 260, 0.0075, 8), cab); m.castShadow = true; mundo.add(m); }
  const pen: { x: number; z: number; h: number }[] = []; for (let z = 2.2; z > -9.4; z -= 0.2) for (const l of [-1, 1]) { const h = altura(z) - YD; if (h > 0.03) pen.push({ x: l * X, z, h }); }
  const pe = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.0022, 0.0022, 1, 6), cab, pen.length), ob = new THREE.Object3D(); pen.forEach((p, i) => { ob.position.set(p.x, YD + p.h / 2, p.z); ob.scale.set(1, p.h, 1); ob.updateMatrix(); pe.setMatrixAt(i, ob.matrix); }); pe.frustumCulled = false; mundo.add(pe);
  // el tablero: hojas que llegan volando y se posan una tras otra
  const N = 52, H = hojas(N, { w: 0.2, h: 0.70, rizo: 0.22, pasa: 0.03, variantes: 6 }); mundo.add(H.grupo);
  const esp = mundo.clone(true); esp.scale.y = -1; esp.position.y = 2 * YA; esp.traverse(o => { o.castShadow = o.receiveShadow = false; const m = o as THREE.InstancedMesh; if (m.isInstancedMesh) { /* el clon comparte matrices al vuelo */ } });
  const gemelas: [THREE.InstancedMesh, THREE.InstancedMesh][] = []; { const a: THREE.InstancedMesh[] = [], b: THREE.InstancedMesh[] = []; mundo.traverse(o => { if ((o as THREE.InstancedMesh).isInstancedMesh) a.push(o as THREE.InstancedMesh); }); esp.traverse(o => { if ((o as THREE.InstancedMesh).isInstancedMesh) b.push(o as THREE.InstancedMesh); }); a.forEach((x, i) => gemelas.push([x, b[i]])); }
  const ge = new THREE.Group(); ge.add(esp); raiz.add(mundo, ge);
  const agua = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.MeshBasicMaterial({ color: '#030b10', transparent: true, opacity: 0.72 })); agua.rotation.x = -Math.PI / 2; agua.position.y = YA; agua.renderOrder = 1; escena.add(agua);
  // el amanecer al fondo
  const ucie = { k: { value: 0 } }, cielo = new THREE.Mesh(new THREE.PlaneGeometry(40, 24), new THREE.ShaderMaterial({ uniforms: ucie, depthWrite: false, toneMapped: false, vertexShader: 'varying vec3 p; void main(){ p=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: `varying vec3 p; uniform float k; void main(){ float y = (p.y+.35)/7.; vec3 c = mix(vec3(.95,.34,.15), vec3(.36,.20,.17), smoothstep(0.,.13,y)); c = mix(c, vec3(.035,.13,.18), smoothstep(.07,.34,y)); c = mix(c, vec3(.006,.028,.045), smoothstep(.28,.95,y)); if (y<0.) c = mix(vec3(.55,.2,.1), vec3(.01,.04,.055), smoothstep(0.,-.12,y)); gl_FragColor = vec4(c*mix(.55,1.15,k)*exp(-p.x*p.x*.012),1.); }` })); cielo.position.z = -14; cielo.renderOrder = -5; escena.add(cielo);
  const sol = halo('#ff7a45', 6500, 2, 2.4, 1.3), sol2 = halo('#ffdcae', 2300, 3, 2.4, 1.3); sol.malla.position.set(0, -0.1, -13); sol2.malla.position.set(0, -0.15, -12.9); for (const s of [sol, sol2]) { ((s.malla as THREE.Mesh).material as THREE.Material).depthTest = true; escena.add(s.malla); }
  // los datos: luces que corren por los cables y por el canto del tablero
  const ND = 90, da = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 8, 6), new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffd9a0').multiplyScalar(5), toneMapped: false, fog: false }), ND); da.frustumCulled = false; raiz.add(da);
  // PUENTES: letras con cuerpo, colgadas entre las torres
  const f = staticFile as unknown ? await leerTtf(staticFile(d.ttf || 'fuentes/Montserrat-Black.ttf')) : null /* (en la prueba en seco no hay archivos) */, te = d.bloque.grande.texto, tam = Math.min(0.30, 0.98 / medir(te, MAY, 1, -0.02).ancho), entera = !!f && [...te].every(x => x === ' ' || f.mapa.has(x.codePointAt(0)!)), cara = new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.6, emissive: '#fff3e2', emissiveIntensity: 0, envMapIntensity: 0.4 }), canto = new THREE.MeshStandardMaterial({ color: '#c9b79c', roughness: 0.7, envMapIntensity: 0.5 });
  const L = palabra3D(f!, entera ? te : '', { tam, hondo: 0.05, aprieta: -0.02 * tam, bisel: tam * 0.012, material: [cara, canto] }); const ZL = -0.42, YL = 0.36; L.grupo.position.set(0, YL, ZL); raiz.add(L.grupo); const ti = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.0022, 0.0022, 1, 6), cab, L.letras.length * 2); ti.frustumCulled = false; raiz.add(ti);
  const so = new Rotulo(te, { fuente: MAY, tam: tam * 1000, orden: 40, sombra: 0.95, sombraCol: '#04141c' }); so.grupo.position.set(0, YL, ZL - 0.07); so.malla.visible = false; raiz.add(so.grupo);
  const cu = 132 * Math.min(1, 900 / Math.max(1, ...[d.bloque.antes, d.bloque.despues].map(l => l.reduce((a, p) => a + medir(p.texto, CUR, 132).ancho + 30, 0)))), base = { cx: 540, cy: 960, s: 1, fov: 40 }; const cur: { r: Rotulo; t: number }[] = [];
  const pon = (l: T5[], x0: number, y: number, dcha: boolean) => { const ms = l.map(p => medir(p.texto, CUR, cu).ancho), tot = ms.reduce((a, b) => a + b + 30, -30); let x = dcha ? x0 - tot : x0; l.forEach((p, i) => { const r = new Rotulo(p.texto, { fuente: CUR, tam: cu, orden: 170, sombra: 0.6, profundo: false }); r.grupo.position.set((x + ms[i] / 2 - 540) / 1000, y, ZL + 0.09); raiz.add(r.grupo); cur.push({ r, t: p.t }); x += ms[i] + 30; }); };
  if (!entera) { const r = new Rotulo(te, { fuente: MAY, tam: tam * 1000, orden: 168, sombra: 0.6, profundo: false }); r.grupo.position.set(0, YL, ZL); raiz.add(r.grupo); cur.push({ r, t: d.bloque.grande.t }); }      // (alfabetos que la letra maciza no tiene)
  pon(d.bloque.antes, 62, YL + tam * 0.7 + 0.012, false); pon(d.bloque.despues, 1030, YL - 0.112, true);
  const po = polvo(60, [2.2, 1.6, 4], '#ffcf9a', 0.0035, 9); po.malla.position.z = -1; escena.add(po.malla);
  const avance = (t: number) => { const u = lim((t - d.vuela) / (d.fin - d.vuela)); return 4.9 * Math.pow(u, 2.1); };
  const cam = (t: number) => { const k = lim((t - d.ini) / (d.vuela - d.ini)), e = suave(k), v = suave(lim((t - d.vuela) / (d.fin - d.vuela))); return { cx: 540 + mez(mez(-34, 22, e), 0, v), cy: mez(mez(905, 800, sale(k, 2)), 960, v), s: mez(0.98, 1.10, e) * mez(1, 1.06, v), yaw: mez(mez(-5.5, 3.2, e), 0, v), pitch: mez(mez(2.2, 4.6, e), 1.0, v), giro: mez(mez(-1.2, 0.6, e), 2.2, v), fov: 40 }; }; void base;
  en('V5', escena);
  const plano: Plano = { escena, cam, luces, tomas: 40, apertura: t => mez(0.022, 0.012, lim((t - d.vuela) / 0.5)), foco: t => mez(-0.42, -2.6, suave(lim((t - d.vuela) / 0.7))), obturador: 0.6,
    act: t => {
      const av = avance(t), sinTexto = lim((t - d.vuela - 0.12) / 0.22); raiz.position.z = av;
      H.pon((i, v) => { const z = 2.0 - i * 0.205, u = (t - d.arma - i * 0.0165) / 0.55, e = sale(u, 3.2), a = azar(i * 2.3), b = azar(i * 5.1); v.s = u <= -0.15 ? 0 : lim((u + 0.15) * 5);
        const p0 = v3((a - 0.5) * 2.6, 0.5 + b * 0.9, z + 0.8 + a * 0.6), an = (1 - e); v.p.set(p0.x * an, YD + 0.012 * Math.sin(i * 1.9) * 0.5 + (p0.y + 0.4) * an * an - 0.012 * golpe(u * 0.55 - 0.5, 0.03, 0.1), mez(p0.z, z, e)); v.r.set(-Math.PI / 2 + an * (2.2 + a * 2), an * (1.5 * (b - 0.5)) , Math.PI / 2 + an * 3 * (a - 0.5) + 0.02 * (azar(i) - 0.5), 'XYZ'); });
      gemelas.forEach(([a, b]) => { b.instanceMatrix = a.instanceMatrix; });
      ge.position.x = G.toma.value.x * 0.012 + 0.003 * Math.sin(t * 3); ge.position.y = G.toma.value.y * 0.035;                                         // el agua emborrona el reflejo hacia abajo
      const am = suave(lim((t - d.ini) / 1.6)), lle = lim((t - d.vuela) / (d.fin - d.vuela)); sol2.malla.scale.setScalar(1 + 0.9 * lle * lle); ucie.k.value = am; sol.u.k.value = mez(0.05, 0.22, am); sol2.u.k.value = mez(0.2, 1.1, am);
      const cr = lim((t - d.corre) / 0.35); for (let i = 0; i < ND; i++) { const v = 1.6 + 1.6 * azar(i * 3.1), z = 2.4 - ((azar(i) * 12 + Math.max(0, t - d.corre + 0.2) * v * 1.7) % 12), l = i % 2 ? 1 : -1, ar = i % 3 !== 0; ob.position.set(l * (ar ? X : X - 0.055), ar ? altura(z) : YD + 0.012, z); { const coc = (0.022 * Math.abs(z + av - (t < d.vuela ? -0.42 : -1.6))) / 2.7; ob.scale.setScalar(cr * Math.max((0.0042 + 0.0045 * azar(i * 7)) * (1 + Math.max(0, -z) * 0.16), coc * 0.5)); } /* desenfocadas, más anchas: discos llenos, no puntitos */ ob.updateMatrix(); da.setMatrixAt(i, ob.matrix); } da.instanceMatrix.needsUpdate = true;
      let gmax = 0; L.letras.forEach((m, i) => { const u = t - d.bloque.grande.t - i * 0.035, e = muelle(u + 0.05, 0.72, 15); m.position.y = (1 - Math.min(1.02, e)) * 0.75; m.rotation.x = (1 - e) * -0.5; m.visible = u > -0.05; gmax = Math.max(gmax, lim(u / 0.1)); for (let k = 0; k < 2; k++) { const w = m.userData.ancho as number, xx = m.position.x + (k ? 0.24 : -0.24) * w, y0 = YL + m.position.y + tam * 0.69, y1 = 0.92; ob.position.set(xx, (y0 + y1) / 2, ZL - 0.025); ob.scale.set(1, m.visible ? y1 - y0 : 1e-4, 1); ob.updateMatrix(); ti.setMatrixAt(i * 2 + k, ob.matrix); } }); ti.instanceMatrix.needsUpdate = true;
      so.set({ opac: gmax }); cara.emissiveIntensity = gmax * (0.62 + 0.9 * golpe(t - d.bloque.grande.t - 0.2, 0.05, 0.22)); cur.forEach(x => x.r.vive(t, x.t, d.vuela + 0.1)); so.set({ opac: gmax * (1 - sinTexto) }); po.act(t, 0.03); },
    post: t => ({ resplandor: 0.85, umbral: 0.95, vineta: 0.55, grano: 0.022, croma: 0.012, tinte: '#fff7ee', destello: abre(t, d, 0.5) + 0.12 * golpe(t - d.bloque.grande.t - 0.12, 0.04, 0.12) + 1.1 * Math.pow(lim((t - d.fin + 0.28) / 0.28), 2.6) }) };
  return { ini: d.ini, fin: d.fin, plano };
};

// ————— 7 · la palabra JUSTICIA es la barra de la balanza: de ella cuelgan la gente y el árbol, y se nivela —————
export type D7 = Base & { antes: T5[]; grande: T5; izq: T5; der: T5; nivela: number };
export const balanza = (c: Contexto, d: D7): Trozo => {
  const n = noche(0.62), { escena, persona } = capas(c, { z: -2.2, borroso: 15, exF: 0.50, exP: 1.0, bano: 0.2, ...n, luces: [{ dir: [0, 1], color: '#ffe8cc', fuerza: 1.2 }, { dir: [1, 0.2], color: '#8fcbe0', fuerza: 0.45 }] }); void persona;
  escena.environment = estudioNoche(c); const luces = new Estudio({ dir: [-0.5, 1.0, 0.8], tam: 0.45, llave: 0.85, color: '#fff0dc', cielo: 0.5, arriba: '#c3dcea', abajo: '#ffc79c', centro: [0, 0.1, 0.1], radio: 0.9, mapa: 2048 }); escena.add(luces.grupo);
  const cab = c.cabeza(d.ini + 1.2, 1.2), S = 1.14, base = aCabeza(cab, 540, 715, S, 0, 0), eje = new THREE.Group(); poner(eje, base, 540, 640, -0.16); escena.add(eje);
  const J = new Rotulo(d.grande.texto, { fuente: MAY, tam: 100, aprieta: -2, orden: 45 }), kj = 930 / J.ancho; J.grupo.scale.setScalar(kj); J.grupo.position.y = -0.02; eje.add(J.grupo);
  const antes = d.antes.map((p, i) => { const w = d.antes.map(x => medir(x.texto, CUR, 108).ancho), r = new Rotulo(p.texto, { fuente: CUR, tam: 108, orden: 47, sombra: 0.5 }); r.grupo.position.set((-452 + w.slice(0, i).reduce((a, b) => a + b + 26, 0) + w[i] / 2) / 1000, (100 * kj * 0.7 + 2) / 1000, 0.004); eje.add(r.grupo); return { r, t: p.t }; });
  const hilo = new THREE.MeshStandardMaterial({ color: '#fff1dc', roughness: 0.5, emissive: '#ffe0b8', emissiveIntensity: 0.35 }), g1 = new THREE.Group(), g2 = new THREE.Group(); escena.add(g1, g2);
  const co = corro(9, 0.105, 0.128, ['#F6EFE3', '#F6EFE3', P5.acento, '#F6EFE3', '#F6EFE3', '#E9C9A4', '#F6EFE3', '#2F6B7C', '#F6EFE3']), ar = arbolPapel(0.27); ar.position.y = 0.0;
  const plato = () => { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.135, 0.128, 0.009, 64), new THREE.MeshPhysicalMaterial({ color: '#F1E7D6', roughness: 0.6, envMapIntensity: 0.5 })); m.castShadow = m.receiveShadow = true; m.position.y = -0.005; return m; };
  g1.add(plato(), co); g2.add(plato(), ar); const hs = [g1, g2].flatMap(() => [0, 1, 2].map(() => { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.0017, 0.0017, 1, 6), hilo); escena.add(m); return m; }));
  const t1 = new Rotulo(d.izq.texto, { fuente: CUR, tam: 76, orden: 165, sombra: 0.8, profundo: false }), t2 = new Rotulo(d.der.texto, { fuente: CUR, tam: 96, orden: 165, sombra: 0.8, profundo: false }); escena.add(t1.grupo, t2.grupo);
  const cam = (t: number) => { const k = (t - d.ini) / (d.fin - d.ini); const r = suave5(lim((t - d.antes[0].t + 0.62) / 0.66)); return aCabeza(cab, 540, mez(640, 715, r), S * mez(1.40, 1, r) * mez(1.0, 1.03, k), t, 1, { yaw: mez(-2, 1.6, suave(k)), pitch: 0.6 }); };
  const ang = (t: number) => { const a = suave5(lim((t - d.izq.t + 0.1) / 0.35)), b = t - d.der.t + 0.05; return 0.105 * a * (b <= 0 ? 1 : Math.exp(-b * 4.2) * Math.cos(b * 9.5)); };
  en('V3', eje); en('V5', g1, g2, ...hs); en('V6', t1.grupo, t2.grupo);
  const plano: Plano = { escena, cam, luces, apertura: 0.02, foco: 0.02,
    act: t => { const A = ang(t), e1 = sale((t - d.izq.t + 0.12) / 0.5, 3), e2 = sale((t - d.der.t + 0.12) / 0.5, 3); eje.rotation.z = A; J.vive(t, d.grande.t, 1e9, { blur: 26, ent: 0.2 }); J.u.gana.value = 1.32 + 1.1 * golpe(t - d.grande.t, 0.05, 0.2); antes.forEach(x => x.r.vive(t, x.t));
      [[g1, -1, e1, 1120], [g2, 1, e2, 1120]].forEach(([g, l, e, y], j) => { const G0 = g as THREE.Group, L = l as number, E = e as number, p = enPantalla(base, 540 + L * 352, y as number, 0.10), dy = -L * -1 * Math.sin(A) * 0.44 * -1; G0.position.set(p.x, p.y + (j ? 1 : -1) * Math.sin(A) * 0.33 * 1 + (1 - E) * 0.55, 0.10); void dy; G0.scale.setScalar(p.k * 0.92 * mez(0.6, 1, E)); G0.visible = E > 0.01; G0.rotation.y = t * (j ? 0.35 : 0.6) + j;
        const an = v3(eje.position.x + Math.cos(A) * L * 0.385 * eje.scale.x, eje.position.y + Math.sin(A) * L * 0.385 * eje.scale.x, -0.13); for (let k = 0; k < 3; k++) { const h = hs[j * 3 + k], q = (k / 3) * 6.283 + G0.rotation.y, b = v3(G0.position.x + Math.cos(q) * 0.128 * G0.scale.x, G0.position.y, G0.position.z + Math.sin(q) * 0.128 * G0.scale.x), dd = b.clone().sub(an); h.position.copy(an).addScaledVector(dd, 0.5); h.scale.set(1, dd.length(), 1); h.quaternion.setFromUnitVectors(v3(0, 1, 0), dd.normalize()); h.visible = G0.visible; } });
      [t1, t2].forEach((r, j) => { const G0 = j ? g2 : g1, a = enPantalla({ ...base, s: S * 1.03 }, j ? 1004 - r.ancho / 2 : 76 + r.ancho / 2, 0, 0.16); r.grupo.scale.setScalar(a.k); r.grupo.position.set(a.x, G0.position.y - 0.082, 0.16); r.vive(t, (j ? d.der : d.izq).t); }); },
    post: t => ({ resplandor: 0.55, umbral: 1.0, vineta: 0.5, grano: 0.02, croma: 0.01, tinte: '#fff8f0', destello: abre(t, d, 0.35) }) };
  return { ini: d.ini, fin: d.fin, plano };
};

// ————— 8 · «expandir»: abre los brazos y la palabra se abre con ella; amanece y las hojas salen en todas direcciones —————
export type D8 = Base & { antes: T5; grande: T5; despues: T5[]; abre: number };
export const expande = (c: Contexto, d: D8): Trozo => {
  const n = noche(0.95), { escena, persona, fondo } = capas(c, { z: -2.2, borroso: 12, exF: 0.85, exP: 1.06, bano: 0.3, ...n, luces: [{ dir: [0, 1], color: '#ffdcae', fuerza: 1.6 }, { dir: [-1, 0.3], color: '#ffc58e', fuerza: 0.9 }] });
  escena.environment = estudioNoche(c); const luces = new Estudio({ dir: [0.2, 0.8, 0.9], tam: 0.5, llave: 0.8, color: '#ffe7c6', cielo: 0.65, arriba: '#e6eef2', abajo: '#ffcf9f', centro: [0, 0, 0], radio: 1.6, mapa: 1024 }); escena.add(luces.grupo);
  const cab = c.cabeza(d.ini + 1.2, 1.2), S = 1.2, base = aCabeza(cab, 540, 720, S, 0, 0), sol = halo('#ffc27a', 2300, 25, 2.2), sol2 = halo('#fff0d0', 900, 26, 2.0); poner(sol.malla, base, 540, 800, -0.9); poner(sol2.malla, base, 540, 800, -0.85); escena.add(sol.malla, sol2.malla);
  const letras = [...d.grande.texto], tam = 930 / (medir(d.grande.texto, MAY, 1).ancho * 1.06), R = letras.map(l => { const r = new Rotulo(l, { fuente: MAY, tam, orden: 45, sombra: 0.45, sombraCol: '#33211a' }); escena.add(r.grupo); return r; }), W = letras.map(l => medir(l, MAY, tam).ancho), tot = W.reduce((a, b) => a + b, 0);
  const an = new Rotulo(d.antes.texto, { fuente: CUR, tam: 112, orden: 46, sombra: 0.4 }); escena.add(an.grupo);
  const N = 60, H = hojas(N, { w: 0.13, h: 0.18, rizo: 0.8, pasa: 0.14 }); escena.add(H.grupo); const cx = (cab.x - 540) / 1000, cy = (960 - cab.y) / 1000 - 0.18;
  const pi = bloque({ antes: d.despues.slice(0, -1), grande: d.despues[d.despues.length - 1], despues: [] }, { ancho: 860 }); poner(pi.grupo, base, 540, 1470, 0.02); escena.add(pi.grupo);
  const cam = (t: number) => { const k = (t - d.ini) / (d.fin - d.ini), e = eseExpo(lim((t - d.abre + 0.1) / 0.7), 3); return aCabeza(cab, 540, 720, S * mez(1.16, 0.98, e) * (1 - 0.02 * k), t, 1.2, { yaw: mez(-1, 1, k), pitch: 0.5 }); };
  en('V2', sol.malla, sol2.malla); en('V3', an.grupo, ...R.map(r => r.grupo)); en('HO', H.grupo); en('V6', pi.grupo);
  const plano: Plano = { escena, cam, luces, tomas: 40, apertura: 0.03, foco: 0, obturador: 0.7,
    act: t => { const e = saleExpo((t - d.abre) / 0.85), am = suave(lim((t - d.ini) / 0.9)); sol.u.k.value = mez(0.12, 0.5, am) + 0.25 * e; sol2.u.k.value = 0.6 * e; persona.u.exposicion.value = mez(0.85, 1.06, am); fondo.u.exposicion.value = mez(0.55, 0.9, am);
      let x = -tot / 2; R.forEach((r, i) => { const xc = x + W[i] / 2; x += W[i]; poner(r.grupo, base, 540 + xc * mez(0.05, 1.03, e), 618, -0.34 + 0.0006 * i, mez(0.55, 1, e)); r.set({ opac: lim((t - d.abre + 0.03) / 0.08), gana: 1.35 + 0.9 * (1 - e), blur: 10 * (1 - e) }); });
      poner(an.grupo, cam(t), 92 + an.ancho / 2, 470, -0.3); an.vive(t, d.antes.t);
      H.pon((i, v) => { const u = sale((t - d.abre - 0.12 * azar(i * 1.9)) / 1.9, 2.6), a = i * 2.39996, r = 0.10 + (0.34 + 0.72 * azar(i * 2.1)) * u + 0.055 * Math.max(0, t - d.abre), z = -0.45 + (azar(i * 3.3) - 0.40) * 1.9 * u, X = Math.cos(a) * r, Y = Math.sin(a) * r * 1.5; v.s = u <= 0 ? 0 : 0.75 + 0.5 * azar(i * 4); const banda = Y > 0.02 && Y < 0.62 && Math.abs(X) < 0.8; const cerca = z > -0.1 && Math.abs(X) < 0.34 && Math.abs(Y) < 0.75; v.p.set(cx + (cerca ? Math.sign(X || 1) * 0.36 + X * 0.3 : X), cy + Y, banda ? Math.min(z, -0.62) : z); v.r.set(a + t * 0.9 + 3 * (1 - u), i + t * 0.7 + 4 * (1 - u), a * 0.5); });
      pi.act(t); },
    post: t => ({ resplandor: 0.8, umbral: 0.95, vineta: 0.34, grano: 0.02, croma: 0.012, tinte: '#fff6ea', destello: abre(t, d, 0.2) + 0.32 * golpe(t - d.abre, 0.05, 0.14) }) };
  return { ini: d.ini, fin: d.fin, plano };
};

// ————— 9 · «toda la data… dentro de Wikipedia»: miles de hojas levantan una torre; la cámara entra y es un túnel de hojas con la luz al fondo —————
export type D9 = Base & { antes: T5[]; data: T5; dentro: T5[]; grande: T5; entra: number };
export const torre = (c: Contexto, d: D9): Trozo => {
  const escena = new THREE.Scene(); escena.background = new THREE.Color('#040b10'); escena.fog = new THREE.Fog('#0d2a37', 3.2, 9); escena.environment = estudioNoche(c); const luces = new Estudio({ dir: [-0.8, 0.7, 0.7], tam: 0.5, llave: 0.72, color: '#ffe8cc', cielo: 0.34, arriba: '#9cc6d8', abajo: '#ff9a62', centro: [0, 0.1, 0], radio: 1.25, mapa: 2048 }); escena.add(luces.grupo);
  const POR = 16, FIL = 21, N = POR * FIL, R = 0.255, H = hojas(N, { w: 0.092, h: 0.118, rizo: 0.42, pasa: 0.02, variantes: 6 }); escena.add(H.grupo); const nu = halo('#ffa468', 1500, 5, 2.0), nu2 = halo('#2f8fb0', 4600, 4, 1.8), fin = halo('#ffd9a8', 2600, 6, 2.2), fin2 = halo('#ff8a55', 7000, 5, 2.0); nu.malla.position.z = -0.3; nu2.malla.position.z = -1.6; fin.malla.position.z = -8.2; fin2.malla.position.z = -8.3; for (const x of [nu, nu2, fin, fin2]) { (x.malla.material as THREE.Material).depthTest = true; escena.add(x.malla); }
  const po = polvo(150, [2.4, 3.2, 4.4], '#ffd9a8', 0.003, 21); escena.add(po.malla);
  const base = { cx: 540, cy: 960, s: 1 }, B = bloque({ antes: d.antes, grande: d.data, despues: [] }, { ancho: 660, cap: 200, velo: 0.95 }); poner(B.grupo, base, 540, 1452, 0.45); escena.add(B.grupo);
  const g = d.grande, W = bloque({ antes: d.dentro, grande: g, despues: [] }, { ancho: 800, cur: 112, orden: 150, velo: 0.8 }); poner(W.grupo, base, 540, 1010, 0.0); escena.add(W.grupo);
  const Z = v3(0, 0, 1), Y = v3(0, 1, 0), q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion(), eu = new THREE.Euler(), n = v3(0, 0, 1), m = v3(0, 0, 1), pt = v3(0, 0, 0);
  const cam = (t: number) => { const k = (t - d.ini) / (d.fin - d.ini), e = eseExpo(lim((t - d.entra) / 0.95), 3); return { cx: 540, cy: mez(mez(1010, 930, k), 960, e), s: mez(mez(0.94, 1.02, k), 1.0, e), yaw: mez(-7, 0, e), pitch: mez(9, 0, e), giro: mez(-1.5, 2.5 * k, e), fov: mez(30, 46, e) }; };
  en('V5', escena); en('V6', B.grupo, W.grupo);
  const plano: Plano = { escena, cam, luces, tomas: 40, apertura: t => mez(0.03, 0.02, lim((t - d.entra) / 0.6)), foco: t => mez(0.22, -0.4, suave(lim((t - d.entra) / 0.7))), obturador: 0.6,
    act: t => { const x = t - d.ini, gi = 0.42 * x + 1.5 * (1 - sale(x / 1.2, 3)), av = 2.1 * Math.max(0, t - d.entra);
      H.pon((i, v) => { const f = Math.floor(i / POR), j = i % POR, a = ((j + (f % 2) * 0.5) / POR) * Math.PI * 2, az = azar(i * 1.7), giro = gi * (f % 2 ? 1 : 0.82), u = sale((x + 0.34 - 0.030 * f - 0.16 * az) / 0.75, 3.2), e = eseExpo(lim((t - d.entra - 0.12 * az - 0.006 * f) / 0.78), 3);
        n.set(Math.sin(a + giro), 0, Math.cos(a + giro)); const y0 = -0.66 + f * 0.0775 + 0.006 * Math.sin(i * 3), lejos = 1.2 + 1.6 * azar(i * 2.9);
        v.p.copy(n).multiplyScalar(R * (1 + 0.05 * Math.sin(i * 5)) + (1 - u) * lejos); v.p.y = y0 + (1 - u) * (azar(i * 5) - 0.75) * 1.6;                                              // la torre, de abajo arriba
        q1.setFromUnitVectors(Z, n).multiply(q2.setFromEuler(eu.set((1 - u) * 5 * (az - 0.5) - 0.10, (1 - u) * 5 * (azar(i * 3) - 0.5), 0.05 * Math.sin(i * 7))));
        if (e > 0) { const b = a + 0.16 * f + 0.34 * (t - d.entra), RT = 0.60 + 0.07 * azar(i * 4.1), z = 1.4 - f * 0.40 + (av % 0.4); m.set(-Math.cos(b), -Math.sin(b), 0); pt.set(Math.cos(b) * RT, Math.sin(b) * RT * 1.28, z); q2.setFromUnitVectors(Z, m); q1.slerp(q2, e); v.p.lerp(pt, e); }
        v.q = q1.clone(); v.s = 0.95 + 0.18 * azar(i * 13) + 0.75 * e; void Y; });
      const e = eseExpo(lim((t - d.entra) / 0.95), 3); nu.u.k.value = 0.55 * lim(x / 0.6) * (1 - e); nu2.u.k.value = 0.12 * (1 - e); fin.u.k.value = 0.95 * e; fin2.u.k.value = 0.22 * e; po.act(t, 0.02); po.malla.position.z = (av * 0.6) % 1; B.act(t, d.entra + 0.1); W.act(t); H.luz(0.03 + 0.05 * e, '#ffcf9a'); },
    post: t => ({ resplandor: 0.65, umbral: 0.95, vineta: 0.55, grano: 0.022, croma: 0.014, tinte: '#fff7ee', destello: abre(t, d, 0.1) + 0.2 * golpe(t - g.t, 0.04, 0.14) }) };
  return { ini: d.ini, fin: d.fin, plano };
};

// ————— 10 · el cierre: una hoja que se posa y la pregunta de vuelta, pequeña —————
export type D10 = Base & { linea?: T5 };
export const cierre = (c: Contexto, d: D10): Trozo => {
  const escena = new THREE.Scene(); escena.background = new THREE.Color(CLARO); escena.environment = estudioClaro(c); const SU = -0.30; escena.add(ciclorama(CLARO, SU, -1.9, 1.2)); const luces = new Estudio({ dir: [-1.0, 0.8, 0.3], tam: 0.2, llave: 0.5, color: '#fff3e2', cielo: 0.20, arriba: '#eef4ff', abajo: '#e8d9c4', centro: [0, -0.2, 0], radio: 1.0 }); escena.add(luces.grupo);
  const H = hojas(1, { w: 0.3, h: 0.42, rizo: 0.55, variantes: 1 }); escena.add(H.grupo); const base = { cx: 540, cy: 960, s: 1 }, T = d.linea ? new Rotulo(d.linea.texto, { fuente: CUR, tam: 92, orden: 20, color: '#16262F' }) : null; if (T) { poner(T.grupo, base, 540, 800, 0); escena.add(T.grupo); }
  en('V5', escena); if (T) en('V6', T.grupo);
  const plano: Plano = { escena, luces, cam: t => ({ cx: 540, cy: 960, s: mez(1, 1.03, (t - d.ini) / (d.fin - d.ini)), pitch: 14, fov: 30 }), apertura: 0.014, foco: 0,
    act: t => { const u = lim((t - d.ini) / 0.75), e = sale(u, 2.4), b = 1 - e; H.pon((_, v) => { v.p.set(0.05 * Math.sin(u * 5) * b, SU + 0.036 + 0.55 * b, 0.1); v.r.set(-Math.PI / 2 + 0.7 * b * Math.cos(u * 6), 0.5 * b * Math.sin(u * 6), 0.42 - 0.5 * b); }); T?.vive(t, d.linea!.t); },
    post: t => ({ resplandor: 0.2, umbral: 1.1, vineta: 0.24, grano: 0.012, destello: abre(t, d, 1.2), negro: 0 }) };
  return { ini: d.ini, fin: d.fin, plano };
};
void ruido;
