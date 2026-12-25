// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/tema/Concepto.tsx — «Motions del tema» · la versión CONCEPTO de los protagonistas: 3D suave de estudio, un solo objeto grande que
// gira despacio, con sombra de contacto, luz blanda y pocos colores (el lenguaje de la referencia del dueño: producto sobre fondo liso).
//   puente   se construye tramo a tramo y lo cruzan fichas       balanza  se inclina y encuentra el equilibrio (naturaleza contra personas)
//   eco      una planta que brota de un engranaje                 archivador  un archivador que se abre en acordeón y levanta sus separadores
// Los acentos se templan (como en la porcelana del Estilo 9): nada a plena saturación.
// <Concepto> es transparente: el fondo (`fondo`) es opcional. <TextoConcepto>: pocas palabras, sans negrita + serif cursiva, que entran desde desenfocado.
import React, { useMemo } from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { clamp, golpe, mezcla, muelle, sale, sembrar, sobre } from './base';

export type ConceptoProps = {
  objeto: 'puente' | 'balanza' | 'eco' | 'archivador'; golpe?: number; progreso?: number; segundos?: number; ancho?: number; alto?: number; style?: React.CSSProperties;
  colores?: [string, string]; cuerpo?: string; claro?: boolean; fondo?: string; rejilla?: boolean; semilla?: number; giro?: number; zoom?: number; fichas?: string[]; rotulo?: string;
};
type Mat = { cuerpo: THREE.Material; a: THREE.Material; b: THREE.Material; hoja: THREE.Material; hoja2: THREE.Material; oscuro: THREE.Material; metal: THREE.Material; carton: THREE.Material; papel: THREE.Material; tierra: THREE.Material; piel: THREE.Material };
type P3 = { g: number; M: Mat; props: ConceptoProps };

/** Un color de estilo, templado para una maqueta: menos saturado y más claro, sin dejar de ser el suyo. */
export const templa = (c: string, q = 0.5) => { const k = new THREE.Color(c), h = { h: 0, s: 0, l: 0 }; k.getHSL(h); k.setHSL(h.h, Math.min(0.42, h.s * 0.46), mezcla(h.l, 0.66, 0.62)); return '#' + new THREE.Color('#EFE9DF').lerp(k, 1 - q * 0.36).getHexString(); };
/** El fondo de estudio de ese color: apagado, de media luz. */
const pared = (c: string) => { const h = { h: 0, s: 0, l: 0 }; new THREE.Color(c).getHSL(h); return '#' + new THREE.Color().setHSL(h.h, Math.min(0.36, h.s * 0.62), 0.6).getHexString(); };
const Entorno: React.FC<{ fuerza: number }> = ({ fuerza }) => {
  const { gl, scene } = useThree();
  useMemo(() => { const pm = new THREE.PMREMGenerator(gl); scene.environment = pm.fromScene(new RoomEnvironment(), 0.05).texture; scene.environmentIntensity = fuerza; gl.toneMapping = THREE.NeutralToneMapping; gl.toneMappingExposure = 1.0; gl.shadowMap.type = THREE.VSMShadowMap; }, [gl, scene, fuerza]);
  return null;
};
const Camara: React.FC<{ y: number; d: number; mira: number }> = ({ y, d, mira }) => { const { camera } = useThree(); camera.position.set(0, y, d); camera.lookAt(0, mira, 0); camera.updateProjectionMatrix(); return null; };
const useMats = (c1: string, c2: string, cuerpo: string): Mat => useMemo(() => {
  const m = (color: string, roughness = 0.56, metalness = 0, clearcoat = 0.22, x = {}) => new THREE.MeshPhysicalMaterial({ color, roughness, metalness, clearcoat, clearcoatRoughness: 0.45, sheen: 0.25, sheenRoughness: 0.6, sheenColor: new THREE.Color('#ffffff'), ...x });
  return { cuerpo: m(cuerpo), a: m(c1), b: m(c2), hoja: m('#A9C7AC', 0.6, 0, 0.12, { side: THREE.DoubleSide }), hoja2: m('#CFE0CB', 0.6, 0, 0.12, { side: THREE.DoubleSide }), oscuro: m('#7D8090', 0.6), metal: m('#D9D6CF', 0.42, 0.35, 0.2), carton: m('#EFEBE3', 0.85, 0, 0), papel: m('#F8F5EF', 0.7, 0, 0.05), tierra: m('#A98B73', 0.95, 0, 0), piel: m('#EADBCB', 0.6) };
}, [c1, c2, cuerpo]);
const useGeo = <T extends THREE.BufferGeometry>(f: () => T, d: unknown[]) => useMemo(f, d);   // eslint-disable-line
/** Una caja de cantos suaves. */
const Bloque: React.FC<{ p: [number, number, number]; t: [number, number, number]; m: THREE.Material; r?: number; rot?: [number, number, number]; s?: number }> = ({ p, t, m, r = 0.03, rot, s = 1 }) => {
  const geo = useGeo(() => new RoundedBoxGeometry(t[0], t[1], t[2], 4, Math.min(r, t[0] / 2.01, t[1] / 2.01, t[2] / 2.01)), [t[0], t[1], t[2], r]);
  return s <= 0.001 ? null : <mesh geometry={geo} material={m} position={p} rotation={rot} scale={s} castShadow receiveShadow />;
};
const Tubo: React.FC<{ pts: [number, number, number][]; r: number; m: THREE.Material; q?: number }> = ({ pts, r, m, q = 1 }) => {
  const geo = useGeo(() => new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p))), 90, r, 12, false), [JSON.stringify(pts), r]);
  geo.setDrawRange(0, Math.floor(90 * clamp(q)) * 12 * 6);
  return q <= 0 ? null : <mesh geometry={geo} material={m} castShadow />;
};
const Vara: React.FC<{ a: [number, number, number]; b: [number, number, number]; r: number; m: THREE.Material }> = ({ a, b, r, m }) => {
  const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), d = B.clone().sub(A), l = d.length(); if (l < 1e-4) return null;
  return <mesh position={A.add(B).multiplyScalar(0.5)} quaternion={new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize())} material={m} castShadow><cylinderGeometry args={[r, r, l, 14]} /></mesh>;
};
const Hoja3: React.FC<{ l: number; m: THREE.Material; s: number }> = ({ l, m, s }) => {
  const geo = useGeo(() => { const f = new THREE.Shape(); f.moveTo(0, 0); f.bezierCurveTo(l * 0.2, l * 0.34, l * 0.72, l * 0.36, l, 0); f.bezierCurveTo(l * 0.72, -l * 0.36, l * 0.2, -l * 0.34, 0, 0); const q = new THREE.ExtrudeGeometry(f, { depth: 0.012, bevelEnabled: true, bevelSize: 0.012, bevelThickness: 0.012, bevelSegments: 3, curveSegments: 24 }); const p = q.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i) / l, y = p.getY(i) / l; p.setZ(i, p.getZ(i) - 0.5 * l * x * x + 0.55 * l * y * y); } q.rotateX(-Math.PI / 2); q.computeVertexNormals(); return q; }, [l]);
  return s <= 0.01 ? null : <mesh geometry={geo} material={m} scale={s} castShadow receiveShadow />;
};
const engr = (r: number, n: number, alto: number, hondo: number) => { const f = new THREE.Shape(); for (let i = 0; i < n; i++) [[-0.3, 0], [-0.18, 1], [0.18, 1], [0.3, 0]].forEach(([a, q], k) => { const an = ((i + a) / n) * Math.PI * 2, R = r + q * alto, x = R * Math.cos(an), y = R * Math.sin(an); if (!i && !k) f.moveTo(x, y); else f.lineTo(x, y); }); f.closePath(); const h = new THREE.Path(); h.absarc(0, 0, r * 0.36, 0, Math.PI * 2, true); f.holes.push(h); for (let i = 0; i < 6; i++) { const a = (i / 6) * Math.PI * 2, p = new THREE.Path(); p.absarc(Math.cos(a) * r * 0.66, Math.sin(a) * r * 0.66, r * 0.13, 0, Math.PI * 2, true); f.holes.push(p); } const g = new THREE.ExtrudeGeometry(f, { depth: hondo, bevelEnabled: true, bevelSize: 0.02, bevelThickness: 0.02, bevelSegments: 4, curveSegments: 40 }); g.translate(0, 0, -hondo / 2); return g; };
const Engranaje3: React.FC<{ r: number; n: number; alto: number; hondo: number; m: THREE.Material; giro: number; p: [number, number, number]; s: number; rot?: [number, number, number] }> = ({ r, n, alto, hondo, m, giro, p, s, rot }) => { const geo = useGeo(() => engr(r, n, alto, hondo), [r, n, alto, hondo]); return s <= 0.01 ? null : <group position={p} rotation={rot} scale={s}><mesh geometry={geo} material={m} rotation={[0, 0, giro]} castShadow receiveShadow /></group>; };
const Torno: React.FC<{ perfil: [number, number][]; m: THREE.Material; p?: [number, number, number] }> = ({ perfil, m, p = [0, 0, 0] }) => { const geo = useGeo(() => new THREE.LatheGeometry(perfil.map(a => new THREE.Vector2(...a)), 56), [JSON.stringify(perfil)]); return <mesh geometry={geo} material={m} position={p} castShadow receiveShadow />; };
const Persona3: React.FC<{ x: number; z: number; s: number; m: THREE.Material; piel: THREE.Material }> = ({ x, z, s, m, piel }) => s <= 0.01 ? null : <group position={[x, 0, z]} scale={s}><mesh position={[0, 0.13, 0]} material={m} castShadow><capsuleGeometry args={[0.085, 0.13, 10, 24]} /></mesh><mesh position={[0, 0.335, 0]} material={piel} castShadow><sphereGeometry args={[0.075, 28, 22]} /></mesh></group>;
/** La cara de una ficha: blanca, con un dibujo sencillo del color del estilo. */
const useFicha = (c1: string, c2: string, n: number, texto?: string) => useMemo(() => {
  const c = document.createElement('canvas'); c.width = 384; c.height = 512; const x = c.getContext('2d')!; x.fillStyle = '#ffffff'; x.fillRect(0, 0, 384, 512); x.fillStyle = n % 2 ? c2 : c1; x.beginPath(); x.roundRect(30, 30, 324, 268, 26); x.fill(); x.fillStyle = sobre(n % 2 ? c2 : c1); x.strokeStyle = x.fillStyle; x.lineWidth = 20; x.lineCap = 'round'; x.lineJoin = 'round';
  const D = [() => { [90, 150, 110, 190].forEach((h, i) => { x.beginPath(); x.roundRect(86 + i * 56, 262 - h, 38, h, 8); x.fill(); }); }, () => { x.beginPath(); x.moveTo(122, 240); x.bezierCurveTo(90, 120, 200, 76, 282, 92); x.bezierCurveTo(290, 190, 220, 256, 122, 240); x.fill(); }, () => { x.font = '800 190px Segoe UI, Arial'; x.textAlign = 'center'; x.fillText('i', 192, 232); }, () => { x.beginPath(); x.roundRect(86, 86, 212, 128, 26); x.fill(); x.beginPath(); x.moveTo(126, 205); x.lineTo(126, 262); x.lineTo(186, 208); x.fill(); }, () => { x.beginPath(); x.arc(192, 164, 78, 0, 7); x.stroke(); x.beginPath(); x.ellipse(192, 164, 34, 78, 0, 0, 7); x.stroke(); x.beginPath(); x.moveTo(116, 164); x.lineTo(268, 164); x.stroke(); }]; D[n % 5]();
  x.fillStyle = '#1b1d24'; if (texto) { x.font = '800 66px Montserrat, Segoe UI, Arial'; x.textAlign = 'center'; x.fillText(texto.slice(0, 14), 192, 396, 330); x.fillStyle = '#c9ccd4'; x.beginPath(); x.roundRect(112, 436, 160, 18, 9); x.fill(); } else { x.fillStyle = '#c9ccd4'; [0, 1].forEach(i => { x.beginPath(); x.roundRect(46, 340 + i * 52, i ? 190 : 292, 26, 13); x.fill(); }); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}, [c1, c2, n, texto]);
const Ficha: React.FC<{ n: number; c1: string; c2: string; texto?: string; p: [number, number, number]; rot: [number, number, number]; s: number; canto: THREE.Material }> = ({ n, c1, c2, texto, p, rot, s, canto }) => {
  const t = useFicha(c1, c2, n, texto), geo = useGeo(() => new RoundedBoxGeometry(0.6, 0.8, 0.03, 4, 0.014), []), cara = useMemo(() => new THREE.MeshStandardMaterial({ map: t, roughness: 0.95, envMapIntensity: 0.6 }), [t]);
  return s <= 0.01 ? null : <group position={p} rotation={rot} scale={s}><mesh geometry={geo} material={canto} castShadow receiveShadow /><mesh position={[0, 0, 0.0165]} material={cara}><planeGeometry args={[0.575, 0.775]} /></mesh></group>;
};

/* ---------------------------------------------------------------------------------------------------- los cuatro */
const Puente3: React.FC<P3> = ({ g, M, props }) => {
  const T = 0.92, Y = 0.62, X = 1.85, N = 7, w = X / N, cab = (x: number) => { const a = Math.abs(x); return a <= T ? 0.76 + 1.0 * Math.pow(a / T, 2) : 1.76 - (1.76 - Y) * Math.pow((a - T) / (X - T), 0.86); }, tor = sale((g + 1.1) / 0.5), q = clamp((g + 0.62) / 0.7), c = (props.colores || ['#C8FF1E', '#FF3FC0']).map(x => templa(x));
  return <group position={[0, -0.02, 0]}>{[-1, 1].map(l => <group key={l}><Bloque p={[l * (X + 0.42), 0.27, 0]} t={[0.86, 0.54, 1.0]} m={M.cuerpo} r={0.08} s={sale((g + 1.25) / 0.4)} />{l < 0 ? [[-0.2, 0.42, 0.16], [0.08, 0.62, -0.14], [0.22, 0.32, 0.22]].map(([x, h, z], n) => <Bloque key={n} p={[l * (X + 0.42) + x, 0.54 + (h * muelle(g + 0.9 - n * 0.08)) / 2, z]} t={[0.2, h, 0.2]} m={n === 1 ? M.b : M.papel} r={0.025} s={muelle(g + 0.9 - n * 0.08) > 0.02 ? 1 : 0} />) : [[-0.18, 0.2, 1], [0.12, -0.16, 1.3], [0.26, 0.24, 0.8]].map(([x, z, s], n) => { const k = s * muelle(g + 0.85 - n * 0.08); return k > 0.02 && <group key={n} position={[X + 0.42 + x, 0.54, z]} scale={k}><mesh position={[0, 0.07, 0]} material={M.tierra} castShadow><cylinderGeometry args={[0.022, 0.03, 0.14, 12]} /></mesh><mesh position={[0, 0.27, 0]} material={n % 2 ? M.hoja : M.hoja2} castShadow><coneGeometry args={[0.13, 0.34, 28]} /></mesh></group>; })}
      {[-0.26, 0.26].map(z => <Bloque key={z} p={[l * T, (1.86 * tor) / 2, z]} t={[0.13, 1.86, 0.11]} m={M.a} r={0.035} s={tor > 0.02 ? 1 : 0} rot={[0, 0, 0]} />)}{tor > 0.95 && [1.74, 1.2].map(y => <Bloque key={y} p={[l * T, y, 0]} t={[0.1, 0.09, 0.44]} m={M.a} r={0.03} />)}
      {Array.from({ length: N }, (_, j) => { const t = g + 0.66 - 0.11 * j, x = l * (X - (j + 0.5) * w), y = t < 0 ? 0.75 * Math.pow(clamp(-t / 0.24), 2) : -0.03 * Math.exp(-9 * t) * Math.sin(26 * t); return t > -0.24 && <Bloque key={j} p={[x, Y + y, 0]} t={[w * 0.94, 0.09, 0.62]} m={M.cuerpo} r={0.025} rot={[0, 0, t < 0 ? l * 0.24 * clamp(-t / 0.24) : 0]} s={clamp((t + 0.24) / 0.1)} />; })}</group>)}
    {[-0.26, 0.26].map(z => <React.Fragment key={z}><Tubo pts={Array.from({ length: 33 }, (_, i) => { const x = -X + (2 * X * i) / 32; return [x, cab(x), z] as [number, number, number]; })} r={0.026} m={M.b} q={q} />{Array.from({ length: 23 }, (_, i) => { const x = -X + 0.15 + (i * (2 * X - 0.3)) / 22; return Math.abs(Math.abs(x) - T) > 0.09 && q * 23 > i + 1 && <Vara key={i} a={[x, Y + 0.03, z]} b={[x, cab(x), z]} r={0.009} m={M.metal} />; })}</React.Fragment>)}
    {g > 0.05 && [0, 1, 2, 3].map(n => { const p = ((g - 0.05) * 0.3 + n * 0.25) % 1, x = -X - 0.2 + (2 * X + 0.4) * p, s = clamp(Math.sin(Math.PI * p) * 6) * (g - 0.05 > n * 0.12 ? 1 : 0); return <Ficha key={n} n={n} c1={c[0]} c2={c[1]} p={[x, Y + 0.27 + 0.04 * Math.abs(Math.sin(p * 24)), 0]} rot={[0, 0.5, 0.05 * Math.sin(p * 24)]} s={0.42 * s} canto={M.papel} />; })}</group>;
};
const Balanza3: React.FC<P3> = ({ g, M }) => {
  const a = g < 0 ? -0.3 * sale((g + 0.4) / 0.4) : -0.3 * Math.exp(-1.5 * g) * Math.cos(4.6 * g), e = muelle(g + 0.75, 10, 7), B = 0.98, q = (n: number) => muelle(g + 0.18 - n * 0.09, 12, 8);
  const plato = (l: number) => { const x = l * B * Math.cos(a), y = 1.78 + l * B * Math.sin(a); return <group key={l} position={[x, y, 0]} rotation={[0, 0, -a * 0.25]}>{[0, 1, 2].map(n => { const an = (n / 3) * Math.PI * 2 + 0.5; return <Vara key={n} a={[0, 0, 0]} b={[Math.cos(an) * 0.42, -0.86, Math.sin(an) * 0.42]} r={0.008} m={M.metal} />; })}<Torno perfil={[[0, -1.0], [0.2, -0.99], [0.38, -0.93], [0.46, -0.84], [0.475, -0.84], [0.4, -0.955], [0.21, -1.02], [0, -1.03]]} m={M.a} />
    <group position={[0, -0.985, 0]}>{l < 0 ? <><mesh position={[0, 0.02, 0]} material={M.tierra} scale={[1, 0.42, 1]} castShadow><sphereGeometry args={[0.27, 32, 14, 0, Math.PI * 2, 0, Math.PI / 2]} /></mesh><Tubo pts={[[0, 0.1, 0], [0.02, 0.24, 0], [-0.01, 0.4, 0.01], [0.01, 0.52, 0]]} r={0.018} m={M.hoja} q={clamp((g + 0.2) / 0.5)} />{[[0.24, 0.6, 0.3], [0.34, 2.9, 0.32], [0.44, 4.9, 0.27], [0.5, 1.8, 0.24]].map(([h, r, t], n) => <group key={n} position={[0, h, 0]} rotation={[0, r, 0.45]}><Hoja3 l={t} m={n % 2 ? M.hoja2 : M.hoja} s={q(n)} /></group>)}</>
      : <group position={[0, 0.02, 0]}><Persona3 x={0} z={0.14} s={1.12 * q(0)} m={M.b} piel={M.piel} /><Persona3 x={-0.2} z={-0.06} s={0.95 * q(1)} m={M.cuerpo} piel={M.piel} /><Persona3 x={0.2} z={-0.06} s={0.95 * q(2)} m={M.oscuro} piel={M.piel} /></group>}</group></group>; };
  return <group scale={[1, e, 1]}><Torno perfil={[[0, 0], [0.56, 0], [0.58, 0.04], [0.55, 0.09], [0.34, 0.13], [0.16, 0.2], [0.09, 0.32], [0.075, 0.8], [0.11, 0.88], [0.075, 0.96], [0.06, 1.62], [0.1, 1.68], [0.06, 1.74], [0, 1.76]]} m={M.cuerpo} /><group position={[0, 1.78, 0]} rotation={[0, 0, a]}><Tubo pts={[[-B, 0, 0], [-0.6, 0.09, 0], [-0.2, 0, 0], [0, 0.03, 0], [0.2, 0, 0], [0.6, 0.09, 0], [B, 0, 0]]} r={0.042} m={M.cuerpo} />{[-1, 1].map(l => <mesh key={l} position={[l * B, 0, 0]} material={M.a} castShadow><sphereGeometry args={[0.062, 28, 20]} /></mesh>)}</group><mesh position={[0, 1.82, 0]} material={M.a} castShadow><sphereGeometry args={[0.115, 36, 28]} /></mesh>{[-1, 1].map(plato)}</group>;
};
const Eco3: React.FC<P3> = ({ g, M }) => {
  const e = muelle(g + 0.7, 10, 7), gi = g * 0.42, c = sale((g + 0.25) / 0.9), h = (n: number) => muelle(g - 0.05 - n * 0.09, 9.5, 7);
  return <group><Engranaje3 r={0.62} n={14} alto={0.15} hondo={0.24} m={M.cuerpo} giro={gi} p={[0, 0.8, 0]} s={e} /><Engranaje3 r={0.62 * 0.33} n={24} alto={0.012} hondo={0.3} m={M.a} giro={gi} p={[0, 0.8, 0]} s={e} /><Engranaje3 r={0.31} n={8} alto={0.12} hondo={0.2} m={M.b} giro={-gi * 1.75 + 0.22} p={[1.02, 0.5, 0.0]} s={muelle(g + 0.55, 10, 7)} />
    <Tubo pts={[[0, 0.84, 0], [-0.04, 1.1, 0.03], [0.05, 1.5, 0.02], [0.0, 1.95, 0], [0.03, 2.34, 0]]} r={0.04} m={M.hoja} q={c} />{[[1.5, 0.25, 0.86, 0.42], [1.58, 3.4, 0.86, 0.42], [1.76, -0.5, 0.72, 0.5], [1.84, 2.7, 0.72, 0.5], [2.0, 0.3, 0.6, 0.62], [2.06, 3.3, 0.6, 0.62], [2.2, -0.3, 0.42, 0.85], [2.24, 2.9, 0.42, 0.85]].map(([y, r, l, t], n) => <group key={n} position={[0.01, y, 0]} rotation={[0, r + 0.05 * Math.sin(g * 1.5 + n), t]}><group rotation={[n % 2 ? -0.85 : 0.85, 0, 0]}><Hoja3 l={l} m={n % 2 ? M.hoja2 : M.hoja} s={h(n)} /></group></group>)}
    <group position={[0.03, 2.36, 0]} scale={h(8)}><mesh material={M.a} castShadow><sphereGeometry args={[0.1, 30, 22]} /></mesh></group></group>;
};
const useEtiqueta = (texto: string) => useMemo(() => { const c = document.createElement('canvas'); c.width = 320; c.height = 96; const x = c.getContext('2d')!; x.fillStyle = '#5b5a63'; x.font = '700 54px Montserrat, Segoe UI, Arial'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(texto.slice(0, 12), 160, 50, 296); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }, [texto]);
const Separador: React.FC<{ k: number; n: number; a: number; sube: number; texto: string; m: THREE.Material; hoja: THREE.Material }> = ({ k, n, a, sube, texto, m, hoja }) => {
  const t = useEtiqueta(texto), x = -0.62 + (1.24 * (k + 0.5)) / n;
  return <group rotation={[a, 0, 0]}><Bloque p={[0, 0.52, 0]} t={[1.62, 0.96, 0.026]} m={m} r={0.012} /><Bloque p={[0, 0.5 + 0.34 * sube, -0.034]} t={[1.44, 0.9, 0.012]} m={hoja} r={0.005} /><Bloque p={[x, 1.06, 0]} t={[0.36, 0.17, 0.026]} m={m} r={0.012} /><mesh position={[x, 1.065, 0.0145]}><planeGeometry args={[0.33, 0.1]} /><meshBasicMaterial map={t} transparent /></mesh></group>;
};
/** El archivador: cerrado llega de canto, se abre en acordeón al golpe y sus hojas asoman una a una. */
const Archivador3: React.FC<P3> = ({ g, M, props }) => {
  const T0 = props.fichas?.length ? props.fichas : ['', '', '', '', ''], n = clamp(T0.length, 3, 7), ab = clamp(muelle(g + 0.14, 7.5, 5.5), 0, 1.08), e = g < -0.3 ? 1.5 * Math.pow(clamp((-0.3 - g) / 0.35), 2) : 0.03 * Math.exp(-8 * (g + 0.3)) * Math.sin(22 * (g + 0.3)), W0 = 0.92, ms = [M.a, M.cuerpo, M.b, M.papel, M.a, M.cuerpo, M.b], ang = (k: number) => (k / Math.max(1, n - 1) - 0.5) * -W0 * ab;
  return <group position={[0, e, 0]}><group rotation={[-(W0 / 2 + 0.1) * -1 * ab, 0, 0]}><Bloque p={[0, 0.5, 0.03]} t={[1.74, 1.0, 0.05]} m={M.cuerpo} r={0.02} /><Bloque p={[0, 0.62, 0.075]} t={[0.5, 0.2, 0.03]} m={M.a} r={0.05} /></group><group rotation={[-(W0 / 2 + 0.1) * ab, 0, 0]}><Bloque p={[0, 0.56, -0.03]} t={[1.74, 1.12, 0.05]} m={M.cuerpo} r={0.02} /></group><Bloque p={[0, 0.02, 0]} t={[1.74, 0.05, 0.16 + 0.1 * ab]} m={M.cuerpo} r={0.02} />
    {Array.from({ length: n }, (_, k) => <Separador key={k} k={n - 1 - k} n={n} a={ang(k) + 0.02 * Math.sin(g * 1.8 + k)} sube={muelle(g - 0.18 - (n - 1 - k) * 0.11, 9, 6.5)} texto={T0[n - 1 - k] || ''} m={ms[k % ms.length]} hoja={M.papel} />)}
    {g > 0.7 && [0, 1, 2].map(k => { const q = (g - 0.7) * 0.2 + k / 3, p = q % 1, s = clamp(Math.sin(Math.PI * p) * 4) * clamp((g - 0.7) * 3); return <Bloque key={k} p={[-0.7 + k * 0.7 + 0.14 * Math.sin(p * 6 + k), 1.25 + 1.1 * p, -0.1 + 0.2 * Math.cos(p * 5 + k)]} t={[0.3, 0.4, 0.01]} m={M.papel} r={0.004} rot={[0.4 * Math.sin(p * 5), p * 3 + k, 0.3 * Math.cos(p * 4 + k)]} s={s} />; })}</group>;
};
const COSAS: Record<string, { C: React.FC<P3>; y: number; d: number; mira: number; suelo: number; medio: number }> = { puente: { C: Puente3, y: 1.9, d: 8.6, mira: 0.8, suelo: 2.5, medio: 2.7 }, balanza: { C: Balanza3, y: 1.8, d: 6.7, mira: 1.0, suelo: 1.0, medio: 1.5 }, eco: { C: Eco3, y: 1.9, d: 7.0, mira: 1.25, suelo: 1.05, medio: 1.4 }, archivador: { C: Archivador3, y: 2.5, d: 7.2, mira: 0.85, suelo: 1.15, medio: 1.35 } };

/** La sombra de contacto: un borrón redondo pegado al suelo, más oscuro donde el objeto apoya. */
const Contacto: React.FC<{ r: number; o: number }> = ({ r, o }) => {
  const t = useMemo(() => { const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d')!, d = x.createRadialGradient(128, 128, 6, 128, 128, 126); d.addColorStop(0, 'rgba(0,0,0,.85)'); d.addColorStop(0.45, 'rgba(0,0,0,.42)'); d.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = d; x.fillRect(0, 0, 256, 256); return new THREE.CanvasTexture(c); }, []);
  return <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.002, 0]} scale={[r * 2.5, r * 1.25, 1]}><planeGeometry args={[1, 1]} /><meshBasicMaterial map={t} transparent opacity={o} depthWrite={false} /></mesh>;
};
export const Concepto: React.FC<ConceptoProps> = (props) => {
  const { objeto, golpe = 0.8, progreso, segundos = 3, colores = ['#C8FF1E', '#FF3FC0'], cuerpo, claro, fondo: fondo0, rejilla, semilla = 0, giro = 0.16, zoom = 1, style } = props;
  const f = useCurrentFrame(), { fps, width, height } = useVideoConfig(), W = Math.round(props.ancho || width), H = Math.round(props.alto || height), g = progreso !== undefined ? (progreso - 0.4) * segundos : f / fps - golpe, K = COSAS[objeto] || COSAS.puente, tem = useMemo(() => colores.map(x => templa(x)) as [string, string], [colores[0], colores[1]]), M = useMats(tem[0], tem[1], cuerpo || '#F1ECE3');
  const fondo = fondo0 === 'auto' ? pared(colores[0]) : fondo0;                       // («auto» = un tono apagado del acento, como los fondos del Estilo 9)
  sembrar(semilla); const d = Math.max(K.d, (K.medio * 1.06) / (Math.tan((13 * Math.PI) / 180) * (W / H))) / zoom, luz = claro ? 0.46 : 0.42;
  return <div style={{ position: 'relative', width: W, height: H, overflow: 'hidden', background: fondo || 'transparent', ...style }}>
    {rejilla && <AbsoluteFill style={{ backgroundImage: `linear-gradient(${claro ? 'rgba(0,0,0,.09)' : 'rgba(255,255,255,.09)'} 1px, transparent 1px), linear-gradient(90deg, ${claro ? 'rgba(0,0,0,.09)' : 'rgba(255,255,255,.09)'} 1px, transparent 1px)`, backgroundSize: `${W / 12}px ${W / 12}px`, WebkitMaskImage: 'radial-gradient(75% 60% at 50% 55%, #000, transparent)' }} />}
    <ThreeCanvas width={W} height={H} shadows gl={{ antialias: true, alpha: true, preserveDrawingBuffer: true }} camera={{ fov: 26, near: 0.1, far: 80 }} style={{ position: 'absolute', left: 0, top: 0 }}>
      <Entorno fuerza={luz} /><Camara y={K.y + 0.03 * Math.sin(g)} d={d} mira={K.mira} />
      <directionalLight position={[-4.2, 5.4, 3.6]} intensity={1.5} color="#fff6ea" castShadow shadow-mapSize={[2048, 2048]} shadow-bias={-0.0006} shadow-radius={11} shadow-blurSamples={18} shadow-camera-left={-4} shadow-camera-right={4} shadow-camera-top={4} shadow-camera-bottom={-4} /><directionalLight position={[4.5, 2.6, -3.5]} intensity={claro ? 0.35 : 0.8} color={tem[1]} /><directionalLight position={[-4.5, 1.6, -3]} intensity={claro ? 0.3 : 0.6} color={tem[0]} />
      <group rotation={[0, (objeto === 'archivador' ? -0.5 : objeto === 'puente' ? -0.42 : -0.34) + g * giro * 1, 0]}><K.C g={g} M={M} props={props} /></group>
      <Contacto r={K.suelo} o={(claro ? 0.36 : 0.6) * clamp((g + 1.1) / 0.5)} /><mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[30, 30]} /><shadowMaterial transparent opacity={claro ? 0.2 : 0.34} /></mesh>
    </ThreeCanvas></div>;
};

/** Pocas palabras: la primera línea en sans negrita y la segunda en serif cursiva, entrando desde desenfocado, letra a letra. */
export const TextoConcepto: React.FC<{ linea: string; clave: string; golpe?: number; px?: number; color?: string; acento?: string; sans?: string; serif?: string; sale?: number; style?: React.CSSProperties }> =
  ({ linea, clave, golpe = 0.4, px = 96, color = '#ffffff', acento = '#C8FF1E', sans = "'CCInter', 'Segoe UI', sans-serif", serif = "'CCDisplay', Georgia, serif", sale: fin, style }) => {
    const f = useCurrentFrame(), { fps } = useVideoConfig(), t = f / fps, s = fin ? clamp((t - fin) / 0.25) : 0;
    const letras = (txt: string, t0: number, paso: number) => [...txt].map((c, k) => { const q = sale((t - t0 - k * paso) / 0.42); return <span key={k} style={{ display: 'inline-block', whiteSpace: 'pre', opacity: q * (1 - s), filter: `blur(${((1 - q) * 0.22 + s * 0.16) * px}px)`, transform: `translateY(${(1 - q) * 0.22 * px}px) scale(${1.12 - 0.12 * q})` }}>{c}</span>; });
    return <div style={{ textAlign: 'center', lineHeight: 0.98, ...style }}><div style={{ fontFamily: sans, fontWeight: 700, fontSize: px * 0.62, color, letterSpacing: '-0.03em' }}>{letras(linea, golpe - 0.3, 0.014)}</div><div style={{ fontFamily: serif, fontStyle: 'italic', fontSize: px * 1.28, color: acento, letterSpacing: '-0.02em', marginTop: -px * 0.08 }}>{letras(clave, golpe - 0.08, 0.022)}</div></div>;
  };
