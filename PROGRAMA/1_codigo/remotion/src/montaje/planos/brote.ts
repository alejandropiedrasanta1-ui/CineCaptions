// CineCaptions · By Cinema Productions
// montaje/planos/brote.ts — un objeto que se construye DETRÁS de ella (engranaje del que brotan hojas) y el texto en arco sobre su cabeza.
import * as THREE from 'three';
import { Contexto, Trozo } from '../Montaje';
import { aparece, enArco, enPantalla, poneBlur, ponerEn } from '../letras';
import { aCabeza, bloqueCaption, escenaReal, Estilo, letra, luzPunto, Renglon } from './comunes';
import { engranaje, entorno, vestir, hoja } from '../modelos';
import { Estudio, G, U } from '../motor';
import { azar, claves, golpe, lim, mez, muelle, sale, suave, suave5 } from '../curvas';

export type DatosBrote = { ini: number; fin: number; previo: Renglon[]; arco: { texto: string; t: number; tipo?: 'fuerte' | 'fina' | 'sans' }[]; objeto: number; brota: number };
export const brote = (c: Contexto, e: Estilo, d: DatosBrote): Trozo => {
  const C = (x: string) => (e.c ? e.c(x) : x);
  const { escena, fondo, persona } = escenaReal(c, { z: -2.2, borroso: 13, exposicionFondo: 0.3, bano: 0.5, gradoF: { canal: new THREE.Vector3(0.95, 0.72, 1.0) } });
  escena.environment = entorno(c.r, { fondo: C('#2a1c52'), suelo: C('#0a0616'), cajas: [{ dir: [-1, 0.6, 0.6], tam: [5, 9], color: C('#ffffff'), k: 6 }, { dir: [1, 0.1, 0.3], tam: [2, 9], color: C('#ff8be6'), k: 5 }, { dir: [0.1, 1, 0.1], tam: [8, 3], color: C('#e9ffb0'), k: 4 }] });
  const cab = c.cabeza((d.ini + d.fin) / 2, 1.4), S0 = 1.22, base = aCabeza(cab, 540, 800, S0, 0, 0), CY = 960, RT = 446;
  const luces = new Estudio({ dir: [-0.7, 0.9, 0.9], tam: 0.4, llave: 1.05, color: C('#FFFDF2'), cielo: 0.55, arriba: C('#CFC2FF'), abajo: C('#6a2bd0'), centro: [(base.cx - 540) / U, (960 - base.cy) / U, -0.2], radio: 1.1 }); escena.add(luces.grupo);
  // engranaje: metal morado oscuro que gira despacio detrás de la cabeza
  const raiz = new THREE.Group(); ponerEn(raiz, base, 540, CY, -0.34, 1); escena.add(raiz);
  const metal = new THREE.MeshPhysicalMaterial({ color: C('#5a34b8'), metalness: 0.92, roughness: 0.34, envMapIntensity: 1.25, clearcoat: 0.6, clearcoatRoughness: 0.25 });
  const en = new THREE.Mesh(engranaje(16, 0.15, 0.2, 0.42, 0), metal); en.castShadow = en.receiveShadow = true; const Rg = 0.258; en.scale.setScalar(Rg); raiz.add(en);
  const aro = new THREE.Mesh(new THREE.TorusGeometry(Rg * 0.66, 0.0045, 12, 120), new THREE.MeshBasicMaterial({ color: new THREE.Color(e.colores.segundo).multiplyScalar(1.6) })); aro.position.z = 0.032; raiz.add(aro);
  // las hojas: dos coronas que se abren desde abajo hacia arriba, cada una con su torsión
  const gh = hoja(0.46, 0.34), gh2 = hoja(0.40, 0.22), hojas: { p: THREE.Group; h: THREE.Mesh; t: number; l: number; a: number; s: number }[] = [];
  const mh = (col: string, tr: string) => new THREE.MeshPhysicalMaterial({ color: col, vertexColors: true, roughness: 0.42, side: THREE.DoubleSide, envMapIntensity: 0.7, clearcoat: 0.5, clearcoatRoughness: 0.3, emissive: new THREE.Color(tr), emissiveIntensity: 0.22 });
  const m1 = mh(C('#C4F230'), '#8FCB10'), m2 = mh(C('#4FB52A'), '#1c6b1c');
  const corona = (n: number, z: number, l: number, m: THREE.Material, g: THREE.BufferGeometry, ret: number, des: number) => { for (let i = 0; i < n; i++) {
    const a = ((i + des) / n) * Math.PI * 2, lej = Math.abs(((a + Math.PI) % (Math.PI * 2)) - Math.PI) / Math.PI;                    // 0 abajo … 1 arriba
    const p = new THREE.Group(), h = new THREE.Mesh(g, m); h.castShadow = h.receiveShadow = true; h.rotation.y = mez(-0.5, 0.5, azar(i + n)); p.add(h); p.rotation.z = a + Math.PI; p.position.set(Math.sin(a) * Rg * 0.93, -Math.cos(a) * Rg * 0.93, z); raiz.add(p);
    hojas.push({ p, h, t: d.brota + ret + lej * 0.42 + azar(i * 3 + n) * 0.07, l: l * mez(0.86, 1.1, azar(i * 7 + n)), a: a + Math.PI, s: azar(i + 40) }); } };
  corona(17, -0.03, 0.172, m1, gh, 0.06, 0.5); corona(17, -0.07, 0.205, m2, gh2, 0, 0); corona(13, -0.11, 0.25, m2, gh2, 0.12, 0.3);
  // hojas grandes fuera de foco en las esquinas (primer plano)
  const cerca: { g: THREE.Group; x: number; y: number; r: number; k: number }[] = [[-10, 1980, -0.5, 0.62], [150, 2060, 0.05, 0.5], [1090, 2000, 0.55, 0.66], [930, 2080, 0.12, 0.46]].map(([x, y, r, k]) => { const g = new THREE.Group(), h = new THREE.Mesh(gh, m1); h.rotation.x = 0.3; g.userData.capa = 'motions'; g.add(h); escena.add(g); return { g, x, y, r, k }; });
  const suelta = luzPunto(C('#B8FF4A'), 1500, 20, 2.2); ponerEn(suelta, base, 540, CY, -0.9); escena.add(suelta);
  const pv = bloqueCaption(e, base, escena, d.previo, 540, 1330);
  const ar = d.arco.map(x => letra(e, x.texto, x.tipo || 'fuerte', x.tipo === 'fina' ? 128 : 112, { relleno: x.tipo === 'fina' ? 'lima' : 'blanco', orden: 60, gana: 1.15, sombra: 0, aprieta: x.tipo === 'fina' ? -1 : 2 }));
  const L = ar.reduce((a, p) => a + p.ancho, 0) + 34 * (ar.length - 1); let x = -L / 2; const giros = ar.map(p => { const g = (x + p.ancho / 2) / RT; x += p.ancho + 34; return g; });
  ar.forEach(p => { ponerEn(p.grupo, base, 540, CY, -0.12, 1); escena.add(p.grupo); });
  const pz = enPantalla(base, 540, CY, -0.34); void pz;
  vestir(escena);
  return { ini: d.ini, fin: d.fin, plano: { escena, luces, tomas: 34, apertura: 0.05, foco: -0.05,
    cam: t => { const k = t - d.ini, b = d.arco[0].t - d.ini; return aCabeza(c.cabeza(t, 1.1), 540, 800, claves(k, [[0, 1.46], [0.45, 1.30], [b, 1.24], [b + 0.3, 1.19], [d.fin - d.ini, 1.24]], suave5), t, 0.9); },
    act: t => {
      const k = t - d.objeto, m = muelle(k, 0.7, 11);
      raiz.visible = k > 0; en.rotation.z = -1.8 * (1 - m) - (t - d.objeto) * 0.35; const s = mez(0.3, 1, m); en.scale.setScalar(Rg * s); raiz.position.z = -0.34; aro.scale.setScalar(s); aro.visible = k > 0.05;
      for (const h of hojas) { const q = muelle(t - h.t, 0.66, 12), v = Math.sin(t * 1.4 + h.s * 9) * 0.045; h.p.scale.setScalar(Math.max(0.0001, h.l * q)); h.p.rotation.z = h.a + v * 0.5 + (1 - q) * 0.9; h.h.rotation.x = mez(1.35, 0.12, q) + v; h.p.visible = t > h.t; }
      cerca.forEach((h, i) => { const q = suave5(lim((t - d.brota - 0.1 - i * 0.05) / 0.9)); ponerEn(h.g, base, h.x, h.y + (1 - q) * 520, 0.95, h.k); h.g.rotation.z = -h.r + Math.sin(t * 0.8 + i) * 0.04; });
      const lz = sale((t - d.brota) / 0.7, 2); (suelta.material as THREE.ShaderMaterial).uniforms.k.value = 0.34 * lz + 0.25 * golpe(t - d.arco[1].t, 0.04, 0.25);
      persona.luces([{ dir: [-0.8, 0.7], color: C('#F4FFD6'), fuerza: 0.45 * lz }, { dir: [0.9, 0.4], color: C('#FF9BEA'), fuerza: 0.45 }]);
      fondo.u.exposicion.value = mez(0.55, 0.26, suave((t - d.ini) / 0.5));
      pv.act(t, d.arco[0].t - 0.05);
      const sg = suave((t - d.fin + 0.2) / 0.2);
      ar.forEach((p, j) => { enArco(p, RT, giros[j] + 0.045 * (1 - sale((t - d.arco[0].t) / 1.2, 3)) + 0.5 * sg * sg); p.cada((l, i) => { const a = suave((t - d.arco[j].t - i * 0.028) / 0.17), b = suave((t - d.fin + 0.2 - i * 0.006) / 0.12); l.u.opac.value = a * (1 - b); poneBlur(l.u, (1 - a) * 22 + b * 10, 112); }); });
      G.t.value = t;
    },
    post: t => ({ destello: 0.12 * Math.exp(-Math.max(0, t - d.ini) / 0.05), resplandor: 0.55, vineta: 0.45, grano: 0.028 }) } };
};
