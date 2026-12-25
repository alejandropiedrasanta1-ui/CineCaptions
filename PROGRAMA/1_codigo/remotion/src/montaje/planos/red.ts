// CineCaptions · By Cinema Productions
// montaje/planos/red.ts — «expandir»: de sus manos nace una red que llena el espacio, la palabra se abre hasta salirse y la cámara se aleja.
import * as THREE from 'three';
import { Contexto, Trozo } from '../Montaje';
import { aparece, enPantalla, poneBlur, ponerEn } from '../letras';
import { aCabeza, bajo, bloqueCaption, escenaReal, Estilo, letra, luzPunto, Renglon } from './comunes';
import { entorno, vestir } from '../modelos';
import { Estudio, U } from '../motor';
import { azar, claves, eseExpo, golpe, lim, mez, ruido, sale, suave, suave5 } from '../curvas';

export type DatosRed = { ini: number; fin: number; previo: Renglon[]; clave: { texto: string; t: number }; pie: { texto: string; t: number }[]; mano: [number, number] };
export const red = (c: Contexto, e: Estilo, d: DatosRed): Trozo => {
  const C = (x: string) => (e.c ? e.c(x) : x);
  const { escena, fondo, persona } = escenaReal(c, { z: -2.8, borroso: 11, exposicionFondo: 0.3, bano: 0.5, gradoF: { canal: new THREE.Vector3(0.92, 0.7, 1.0) } });
  escena.environment = entorno(c.r, { fondo: C('#3a2670'), suelo: C('#0d0720'), cajas: [{ dir: [-1, 0.6, 0.6], tam: [5, 9], color: C('#ffffff'), k: 6 }, { dir: [1, 0.2, 0.3], tam: [2, 9], color: C('#ff9be8'), k: 5 }] });
  const cab = c.cabeza((d.clave.t + d.fin) / 2, 1.2), S1 = 1.06, base = aCabeza(cab, 540, 800, S1, 0, 0), T0 = d.clave.t, O = new THREE.Vector3((cab.x + d.mano[0] - 540) / U, (960 - cab.y - d.mano[1]) / U, 0.02);
  const luces = new Estudio({ dir: [-0.7, 0.9, 0.9], tam: 0.3, llave: 0.9, cielo: 0.5, arriba: C('#CFC2FF'), abajo: C('#6a2bd0'), centro: [O.x, O.y, 0], radio: 2.4 }); escena.add(luces.grupo);
  // nudos: repartidos en capas alrededor de sus manos, más densos cerca; ninguno delante de su cara
  type N = { p: THREE.Vector3; r: number; t: number; d: number; k: number }; const ns: N[] = [{ p: O.clone(), r: 0.012, t: T0 - 0.05, d: 0, k: 0 }];
  const cara = new THREE.Vector2((cab.x - 540) / U, (960 - cab.y - 110) / U);
  for (let i = 0; ns.length < 150 && i < 4000; i++) { const a = azar(i) * Math.PI * 2, z = mez(-1.5, 0.75, azar(i + 5000)), ra = mez(0.12, 1.55, Math.pow(azar(i + 9000), 0.75)), p = new THREE.Vector3(O.x + Math.cos(a) * ra * 0.8, O.y + Math.sin(a) * ra * 1.1 + 0.1, z); if (z > -0.12 && (p.distanceTo(new THREE.Vector3(cara.x, cara.y, z)) < 0.42 + z * 0.3)) continue; if (z > 0.1 && ra < 0.55) continue;
    if (ns.some(q => q.p.distanceTo(p) < 0.17)) continue; ns.push({ p, r: mez(0.009, 0.026, Math.pow(azar(i + 700), 2.2)), t: T0 + 0.02 + 0.62 * Math.pow(p.distanceTo(O) / 1.7, 0.85) + azar(i + 33) * 0.05, d: p.distanceTo(O), k: Math.floor(azar(i + 77) * 9) }); }
  const ar: [number, number][] = []; ns.forEach((q, i) => { if (!i) return; const o = ns.map((x, j) => [x.p.distanceTo(q.p), j] as [number, number]).filter(([, j]) => j !== i && ns[j].d < q.d).sort((a, b) => a[0] - b[0]); o.slice(0, i % 3 === 0 ? 2 : 1).forEach(([, j]) => ar.push([j, i])); });
  const col = [new THREE.Color(C('#EDE7FF')), new THREE.Color(e.colores.acento), new THREE.Color(e.colores.segundo), new THREE.Color(C('#8E5BFF'))];
  const esf = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 28, 20), new THREE.MeshPhysicalMaterial({ roughness: 0.28, clearcoat: 0.6, envMapIntensity: 1 }), ns.length), brl = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 20, 14), new THREE.MeshBasicMaterial({ toneMapped: false }), ns.length);
  const lin = new THREE.InstancedMesh(new THREE.CylinderGeometry(1, 1, 1, 6, 1, true), new THREE.MeshBasicMaterial({ toneMapped: false }), ar.length), pul = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 12, 8), new THREE.MeshBasicMaterial({ toneMapped: false }), ar.length); esf.castShadow = esf.receiveShadow = true; escena.userData.corte = 0.012; [esf, brl, lin, pul].forEach(m => { m.frustumCulled = false; m.userData.capa = 'partido'; escena.add(m); });
  const tipo = (q: N) => (q.k === 0 ? 1 : q.k === 1 ? 2 : q.k < 4 ? 3 : 0); ns.forEach((q, i) => { const b = tipo(q) === 1 || tipo(q) === 2; esf.setColorAt(i, col[tipo(q)]); brl.setColorAt(i, col[tipo(q)].clone().multiplyScalar(b ? 1.9 : 1)); }); ar.forEach((_, i) => { lin.setColorAt(i, new THREE.Color(C('#B7A2FF')).multiplyScalar(0.75)); pul.setColorAt(i, col[i % 3 ? 1 : 2].clone().multiplyScalar(1.5)); });
  const cl = letra(e, d.clave.texto, 'fuerte', 250, { relleno: 'blanco', estira: 1.4, orden: 60, gana: 1.15 }), kc = 700 / cl.ancho; ponerEn(cl.grupo, base, 540, 640, -0.3, kc); escena.add(cl.grupo); const x0 = cl.letras.map(l => l.malla.position.x);
  const pv = bloqueCaption(e, base, escena, d.previo, 540, 1340);
  const pi = d.pie.map((p, i) => letra(e, p.texto, 'fina', 190, { relleno: C('#ffffff'), orden: 165 + i, sombra: 0.75, aprieta: -2 })); pi.forEach((p, i) => { ponerEn(p.grupo, base, 540, bajo(base, 1330 + i * 118), 0.06, Math.min(1, 830 / p.ancho)); escena.add(p.grupo); });
  const bri = luzPunto(C('#EDE6FF'), 520, 130, 2.8); bri.position.copy(O).setZ(0.06); escena.add(bri);
  const m4 = new THREE.Matrix4(), q4 = new THREE.Quaternion(), s3 = new THREE.Vector3(), v = new THREE.Vector3(), w = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), pos = ns.map(q => q.p.clone());
  void enPantalla;
  vestir(escena);
  return { ini: d.ini, fin: d.fin, plano: { escena, luces, tomas: 60, apertura: 0.02, foco: 0,
    cam: t => { const S = claves(t, [[d.ini, 1.62], [T0 - 0.1, 1.72], [T0 + 0.75, 1.12], [d.fin, 1.0]], suave5); return { ...aCabeza(c.cabeza(t, 1.1), 540, mez(700, 800, suave5((t - T0 + 0.1) / 0.85)), S, t, 1), yaw: mez(-2, 5, suave((t - T0) / (d.fin - T0))) }; },
    act: t => {
      ns.forEach((q, i) => { const u = sale((t - q.t + 0.12) / 0.5, 4), g = sale((t - q.t) / 0.3, 3); pos[i].lerpVectors(O, q.p, u); pos[i].x += ruido(t * 0.5, i) * 0.012 * u; pos[i].y += ruido(t * 0.45, i + 200) * 0.012 * u; const b = tipo(q) === 1 || tipo(q) === 2, r = Math.max(1e-5, q.r * g * (1 + 0.6 * golpe(t - q.t, 0.05, 0.12)));
        m4.compose(pos[i], q4.identity(), s3.setScalar(b ? 1e-5 : r)); esf.setMatrixAt(i, m4); m4.compose(pos[i], q4, s3.setScalar(b ? r : 1e-5)); brl.setMatrixAt(i, m4); });
      ar.forEach(([a, b], i) => { v.subVectors(pos[b], pos[a]); const l = v.length(), g = lim((t - ns[b].t + 0.05) / 0.12); if (l < 1e-4 || g <= 0) { m4.makeScale(1e-6, 1e-6, 1e-6); lin.setMatrixAt(i, m4); pul.setMatrixAt(i, m4); return; } q4.setFromUnitVectors(up, v.clone().divideScalar(l)); w.addVectors(pos[a], pos[b]).multiplyScalar(0.5); m4.compose(w, q4, s3.set(0.0016 * g, l, 0.0016 * g)); lin.setMatrixAt(i, m4);
        const f = ((t - ns[b].t) * 1.5 + azar(i)) % 1; w.lerpVectors(pos[a], pos[b], f); m4.compose(w, q4.identity(), s3.setScalar(0.0062 * g * Math.sin(Math.PI * f))); pul.setMatrixAt(i, m4); });
      [esf, brl, lin, pul].forEach(m => { m.instanceMatrix.needsUpdate = true; });
      // la palabra se separa: junta al decirla, abierta hasta los bordes después
      const ab = eseExpo((t - T0 - 0.22) / 0.95, 2.4); cl.cada((l, i) => { const a = suave((t - T0 - i * 0.012) / 0.13); l.malla.position.x = x0[i] * mez(0.94, 1.36, ab); const f = suave((t - T0 - 0.95 - 0.02 * Math.abs(i - 3.5)) / 0.3); l.u.opac.value = a * (1 - f); l.u.gana.value = 1.15 + 1.6 * golpe(t - T0, 0.03, 0.12); poneBlur(l.u, (1 - a) * 14 + f * 24, 250); }); cl.grupo.visible = t > T0 - 0.02;
      pv.act(t, T0 - 0.03); pi.forEach((p, i) => aparece(p, t, d.pie[i].t, 99, { blur: 16 }));
      const g = golpe(t - T0 + 0.03, 0.05, 0.28); (bri.material as THREE.ShaderMaterial).uniforms.k.value = 0.10 * suave((t - T0 + 0.35) / 0.3) + 0.42 * g; persona.luces([{ dir: [0.2, -1], color: C('#D9CCFF'), fuerza: 0.3 + 0.6 * g }, { dir: [-0.9, 0.5], color: C('#B79BFF'), fuerza: 0.7 }]); fondo.u.exposicion.value = mez(0.5, 0.25, suave((t - d.ini) / 0.5));
    },
    post: t => ({ destello: 0.4 * Math.exp(-Math.max(0, t - d.ini) / 0.045) + 0.16 * golpe(t - T0, 0.03, 0.08), croma: 0.05 * golpe(t - T0 - 0.02, 0.1, 0.25), resplandor: 0.6, vineta: 0.42, grano: 0.028 }) } };
};
