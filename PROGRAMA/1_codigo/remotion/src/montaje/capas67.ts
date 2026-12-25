// CineCaptions · By Cinema Productions
// montaje/capas67.ts — a qué capa va cada objeto de los Estilos 6 y 7 (los nombres de capas.ts) y, para los pilotos, el cuadro «hasta n» y la máscara de n:
//  · «hasta n»: el cuadro con las capas ≤ n; lo de encima no se ve pero sigue dando su sombra · «mascara n»: la silueta de la capa n (blanco sobre negro).
// Con las dos, `capas67.py` despeja el color de cada capa: apiladas dan el cuadro final.
import * as THREE from 'three';
import { Trozo } from './Montaje';

export type Capa = { modo: 'hasta' | 'mascara'; n: number };
/** Pistas: 2 fondo · 3 palabras detrás · 4 persona · 5 motions · 6 textos · 7 acabado (polvo y luz). */
const NOM = ['', '', 'fondo', 'detras', 'persona', 'motions', 'textos', 'acabado'];
export const aCapa = <T extends THREE.Object3D>(n: number, ...o: T[]) => { o.forEach(x => { x.userData.capa = NOM[n]; }); return o[0]; };
/** El plano entero en una sola capa (cuando la luz y el 3D no se pueden separar). */
export const entero = (sc: THREE.Scene, n = 5) => { sc.userData.capa = NOM[n]; sc.userData.entero = true; };

const cada = (o: THREE.Object3D, n: number, f: (m: THREE.Mesh, n: number) => void) => { const k = o.userData.capa ? NOM.indexOf(o.userData.capa as string) : n; if ((o as THREE.Mesh).isMesh) f(o as THREE.Mesh, k); o.children.forEach(h => cada(h, k, f)); };
const lista = (m: THREE.Mesh) => (Array.isArray(m.material) ? m.material : [m.material]);
const poner = (m: THREE.Mesh, f: (x: THREE.Material) => THREE.Material) => { m.material = Array.isArray(m.material) ? m.material.map(f) : f(m.material); };
const oculto = (x: THREE.Material) => { const y = x.clone(); y.colorWrite = false; y.depthWrite = false; return y; };
const blanco = (x: THREE.Material) => { if ((x as THREE.ShaderMaterial).isShaderMaterial) { const s = x as THREE.ShaderMaterial; if (!s.userData.blanco) { s.userData.blanco = true; s.fragmentShader = s.fragmentShader.replace(/\}\s*$/, ' gl_FragColor.rgb = vec3(1.); }'); s.needsUpdate = true; } return s; }
  const l = x as THREE.MeshLambertMaterial, b = new THREE.MeshBasicMaterial({ color: '#ffffff', side: x.side, transparent: x.transparent, opacity: x.opacity, alphaMap: l.alphaMap || null, depthTest: x.depthTest, depthWrite: x.depthWrite }); if (l.alphaMap) b.onBeforeCompile = x.onBeforeCompile; return b; };
export const porCapas = (t: Trozo[], c: Capa) => { t.forEach(({ plano }) => { const sc = plano.escena, base = sc.userData.capa ? NOM.indexOf(sc.userData.capa as string) : 2;
    cada(sc, base, (m, n) => { if (c.modo === 'hasta') { if (n > c.n) poner(m, oculto); } else if (n === c.n && !lista(m).some(x => x.blending === THREE.AdditiveBlending)) poner(m, blanco); else m.visible = false; });
    if (c.modo === 'mascara') { sc.background = new THREE.Color(0, 0, 0); const act = plano.act; plano.act = q => { act?.(q); cada(sc, base, (m, n) => { if (n !== c.n) m.visible = false; }); }; plano.post = () => ({ destello: 0, brillo: 1, resplandor: 0, vineta: 0, grano: 0, croma: 0, sat: 1, contraste: 1, fuga: 0, negro: 0 }); } }); return t; };
