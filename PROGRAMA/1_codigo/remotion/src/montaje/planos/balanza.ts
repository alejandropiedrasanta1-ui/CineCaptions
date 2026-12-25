// CineCaptions · By Cinema Productions
// montaje/planos/balanza.ts — ella recortada en un estudio claro y, detrás, una balanza enorme: la palabra va de pie sobre la barra y se inclina con ella.
import * as THREE from 'three';
import COND from '../cond3d.json';
import { Contexto, Trozo } from '../Montaje';
import { aparece, enPantalla, ponerEn } from '../letras';
import { aCabeza, bloqueCaption, Estilo, letra, pegatina, Renglon } from './comunes';
import { ciclorama, entorno, vestir, hoja, mate, peon, texto3D } from '../modelos';
import { Estudio } from '../motor';
import { Persona } from '../persona';
import { claves, golpe, lim, mez, muelle, suave, suave5 } from '../curvas';

export type DatosBalanza = { ini: number; fin: number; previo: Renglon[]; clave: { texto: string; t: number }; izq: { texto: string; t: number }; der: { texto: string; t: number } };
export const balanza = (c: Contexto, e: Estilo, d: DatosBalanza, contornos: unknown = COND): Trozo => {
  const C = (x: string) => (e.c ? e.c(x) : x);
  const escena = new THREE.Scene(); escena.background = new THREE.Color(C('#E6E0F2'));
  escena.environment = entorno(c.r, { fondo: C('#efeaf8'), suelo: C('#b9aed6'), cajas: [{ dir: [-1, 0.7, 0.8], tam: [6, 8], color: C('#ffffff'), k: 3.6 }, { dir: [1, 0.3, 0.5], tam: [2, 8], color: C('#f2e9ff'), k: 2.8 }, { dir: [0, 1, 0.3], tam: [8, 2], color: C('#ffffff'), k: 2 }] });
  const cab = c.cabeza((d.ini + d.fin) / 2, 1.4), S0 = 1.14, base = { ...aCabeza(cab, 540, 850, S0, 0, 0), fov: 26 }, Z = -0.42;
  const P = (x: number, y: number, z = Z) => enPantalla(base, x, y, z), cen = P(540, 700);
  escena.add(ciclorama(C('#EFEAF9'), P(0, 2400).y, -1.08, 0.9)); const luces = new Estudio({ dir: [-0.6, 0.95, 1.15], tam: 0.30, llave: 0.80, color: C('#FFFAF2'), cielo: 0.56, arriba: C('#FFFFFF'), abajo: C('#CDBDF2'), centro: [cen.x, cen.y - 0.2, -0.6], radio: 1.5, mapa: 3072, contacto: 0.2 }); escena.add(luces.grupo);
  const oro = new THREE.MeshPhysicalMaterial({ color: C('#6A35E0'), metalness: 0.35, roughness: 0.3, envMapIntensity: 1.0, clearcoat: 0.8, clearcoatRoughness: 0.2 }), hueso = mate(C('#F2EDFB'), 0.45, 0, 0.6), k = cen.k;
  const sm = (m: THREE.Mesh) => { m.castShadow = m.receiveShadow = true; return m; };
  // columna y barra
  const YB = P(540, 640).y, XB = 0.385 * k, col = sm(new THREE.Mesh(new THREE.CylinderGeometry(0.017 * k, 0.026 * k, 2.4, 40), oro)); col.position.set(cen.x, YB - 1.2, Z); escena.add(col);
  const br = new THREE.Group(); br.position.set(cen.x, YB, Z); escena.add(br);
  const perfil = new THREE.Shape(); const n = 40; for (let i = 0; i <= n; i++) { const u = i / n * 2 - 1, g = (0.010 + 0.012 * Math.pow(1 - Math.abs(u), 0.8)) * k; if (i === 0) perfil.moveTo(u * XB, g); else perfil.lineTo(u * XB, g); } for (let i = n; i >= 0; i--) { const u = i / n * 2 - 1; perfil.lineTo(u * XB, -(0.010 + 0.012 * Math.pow(1 - Math.abs(u), 0.8)) * k); }
  const gb = new THREE.ExtrudeGeometry(perfil, { depth: 0.028 * k, bevelEnabled: true, bevelSize: 0.004, bevelThickness: 0.004, bevelSegments: 3 }); gb.translate(0, 0, -0.014 * k); br.add(sm(new THREE.Mesh(gb, oro)));
  const nudo = sm(new THREE.Mesh(new THREE.SphereGeometry(0.036 * k, 40, 28), hueso)); br.add(nudo); [-1, 1].forEach(s => { const b = sm(new THREE.Mesh(new THREE.SphereGeometry(0.017 * k, 28, 20), hueso)); b.position.x = s * XB; br.add(b); });
  // la palabra, maciza, apoyada en la barra
  const cara = mate(C('#7B2FF7'), 0.34, 0, 0.8), lado = mate(C('#3E12A0'), 0.5, 0, 0.5), T = texto3D(contornos, d.clave.texto, 0.735 * k, 1.5, 0.26, [cara, lado], 0.03); T.grupo.position.y = 0.030 * k; T.grupo.userData.capa = 'detras'; br.add(T.grupo); const y0 = T.letras.map(() => 0);
  // platos colgados
  const RP = 0.128 * k, LC = 0.30 * k; const plato = (s: number) => { const g = new THREE.Group(); const pf: THREE.Vector2[] = []; for (let i = 0; i <= 20; i++) { const u = i / 20; pf.push(new THREE.Vector2(RP * u, RP * 0.20 * u * u)); } for (let i = 20; i >= 0; i--) { const u = i / 20; pf.push(new THREE.Vector2(Math.max(0.0001, RP * u * 0.985), RP * 0.20 * u * u + RP * 0.055)); }
    const p = sm(new THREE.Mesh(new THREE.LatheGeometry(pf, 72), hueso)); (p.material as THREE.Material).side = THREE.DoubleSide; p.position.y = -LC; g.add(p); const aro = sm(new THREE.Mesh(new THREE.TorusGeometry(RP * 0.995, RP * 0.032, 14, 90), oro)); aro.rotation.x = Math.PI / 2; aro.position.y = -LC + RP * 0.225; g.add(aro);
    for (let i = 0; i < 3; i++) { const a = i / 3 * Math.PI * 2 + (s > 0 ? 0.5 : -0.1), x = Math.cos(a) * RP * 0.99, z = Math.sin(a) * RP * 0.99, v = new THREE.Vector3(x, -LC + RP * 0.225, z), l = v.length(), c2 = sm(new THREE.Mesh(new THREE.CylinderGeometry(0.0028 * k, 0.0028 * k, l, 8), oro)); c2.position.copy(v).multiplyScalar(0.5); c2.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), v.clone().normalize()); g.add(c2); }
    escena.add(g); return g; };
  const pI = plato(-1), pD = plato(1), YP = -LC + RP * 0.09;
  const gente = [[-0.42, 0.18, C('#FF38C8'), 1.0], [0.40, 0.22, C('#D6FF3B'), 0.92], [0.0, -0.28, C('#6A35E0'), 1.14]].map(([x, z, col2, h], i) => { const q = peon(col2 as string, 0.158 * k * (h as number)); q.position.set((x as number) * RP, 0, (z as number) * RP); pI.add(q); return { q, t: d.izq.t - 0.02 + i * 0.09, y: YP + 0.012 * k }; });
  const arbol = new THREE.Group(); { const tie = sm(new THREE.Mesh(new THREE.SphereGeometry(RP * 0.62, 40, 20, 0, Math.PI * 2, 0, Math.PI / 2), mate(C('#4A2A7A'), 0.9))); tie.scale.y = 0.34; arbol.add(tie); const tr = sm(new THREE.Mesh(new THREE.CylinderGeometry(RP * 0.035, RP * 0.06, RP * 1.05, 14), mate(C('#8FD21C'), 0.5))); tr.position.y = RP * 0.62; arbol.add(tr); }
  const mh = new THREE.MeshPhysicalMaterial({ color: C('#B7EC2A'), vertexColors: true, side: THREE.DoubleSide, roughness: 0.42, clearcoat: 0.4 }), hs = [[0.55, 0.95, 0.9], [-0.6, 0.9, 0.8], [0.25, 1.05, 1.12], [-0.25, 1.05, 1.06], [0.95, 0.7, 0.62], [-1.0, 0.7, 0.56]].map(([a, l, y], i) => { const q = new THREE.Group(), h = sm(new THREE.Mesh(hoja(0.55, 0.42), mh)); h.scale.setScalar((l as number) * RP); h.rotation.y = (i % 2 ? 1 : -1) * 0.5; q.add(h); q.position.y = (y as number) * RP; q.rotation.z = a as number; arbol.add(q); return q; }); arbol.position.y = YP; pD.add(arbol);
  const persona = new Persona(c.tex.persona, { bano: 0.12, sombra: false, luces: [{ dir: [-1, 0.5], color: C('#ffffff'), fuerza: 0.22 }], grado: { exposicion: 1.0, contraste: 0.38, saturacion: 0.98 } }); persona.u.volumen.value.set(-0.8, 0.5, 0.12); escena.add(persona.malla);
  // su sombra en la pared: una mancha blanda (la de un recorte plano salía a rayas)
  const som = new THREE.Mesh(new THREE.PlaneGeometry(1.9, 2.7), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec2 u; void main(){ u=uv*2.-1.; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 u; void main(){ gl_FragColor=vec4(.16,.10,.30,.30*pow(max(0.,1.-length(u)),1.5)); }' })); som.position.set((cab.x - 540) / 1000 + 0.20, (960 - cab.y) / 1000 - 0.78, -0.9); som.renderOrder = 2; escena.add(som);
  const pv = bloqueCaption(e, base, escena, d.previo, 540, 1340);
  // cada plato lleva colgada su palabra, en pegatina
  const so = pegatina(e, d.izq.texto, { tam: 72, papel: e.colores.segundo, tinta: C('#ffffff'), orden: 60 }), am = pegatina(e, d.der.texto, { tam: 58, papel: e.colores.acento, orden: 62 }); [so, am].forEach((p, i) => { p.grupo.position.set((i ? -0.012 : 0.012) * k, -LC - 0.105 * k, RP * 1.02); p.grupo.scale.setScalar(k); (i ? pD : pI).add(p.grupo); });
  // el giro de la barra: entra oscilando, cae a la izquierda con la gente, y con el árbol encuentra el equilibrio
  const giro = (t: number) => { const a = t - d.clave.t, b = t - d.izq.t - 0.10, f = t - d.der.t - 0.12; return 0.05 * Math.exp(-Math.max(0, t - d.ini) * 1.6) * Math.sin((t - d.ini) * 6) + (a > 0 ? 0.035 * Math.exp(-a * 5) * Math.sin(a * 17) : 0) + 0.135 * muelle(b, 0.42, 9) * (1 - muelle(f, 0.36, 8.5)); };
  vestir(escena);
  return { ini: d.ini, fin: d.fin, plano: { escena, luces, tomas: 36, apertura: 0.02, foco: -0.1,
    cam: t => { const q = t - d.ini; return { ...aCabeza(c.cabeza(t, 1.1), 540, 850, claves(q, [[0, 1.42], [0.6, 1.20], [d.clave.t - d.ini, 1.15], [d.fin - d.ini, 1.10]], suave5), t, 0.8), fov: 26, yaw: mez(3.2, -2.6, suave((t - d.ini) / (d.fin - d.ini))), pitch: 1.5 }; },
    act: t => {
      const g = giro(t), baja = 1 - muelle(t - d.ini + 0.1, 0.75, 7); br.rotation.z = g; br.position.y = YB + baja * 0.55; col.position.y = YB - 1.2 + baja * 0.55;
      [pI, pD].forEach((p, i) => { const s = i ? 1 : -1; p.position.set(cen.x + s * XB * Math.cos(g), br.position.y + s * XB * Math.sin(g), Z); const v = (giro(t) - giro(t - 0.05)) * 1.6; p.rotation.z = -v * 1.1 + 0.02 * Math.sin(t * 2.2 + i); });
      T.letras.forEach((l, i) => { const q = t - d.clave.t - i * 0.028, u = lim((q + 0.22) / 0.22), cae = (1 - u * u) * 0.9, reb = q > 0 ? 0.055 * Math.abs(Math.sin(q * 19)) * Math.exp(-q * 13) : 0; l.visible = u > 0; l.position.y = y0[i] + cae + reb; l.rotation.z = (1 - u) * (i % 2 ? 0.25 : -0.25); l.rotation.x = (1 - u) * -0.6; });
      gente.forEach(o => { const q = t - o.t, u = lim((q + 0.26) / 0.26); o.q.visible = u > 0; o.q.position.y = o.y + (1 - u * u) * 0.7 + (q > 0 ? 0.03 * Math.abs(Math.sin(q * 17)) * Math.exp(-q * 11) : 0); });
      { const q = t - d.der.t, u = muelle(q + 0.16, 0.6, 15); arbol.visible = q > -0.16; arbol.position.y = YP; arbol.scale.set(Math.max(1e-4, u), Math.max(1e-4, muelle(q + 0.10, 0.55, 11)), Math.max(1e-4, u));      // brota en su plato
        hs.forEach((h, i) => { const m = muelle(q - 0.06 - i * 0.03, 0.55, 13); h.scale.setScalar(Math.max(1e-4, m)); h.children[0].rotation.x = mez(1.1, 0.2, m) + 0.04 * Math.sin(t * 2 + i); }); }
      pv.act(t, d.clave.t - 0.04); [[so, d.izq.t], [am, d.der.t]].forEach(([p, q], i) => { const u = t - (q as number), m = muelle(u, 0.58, 16); (p as typeof so).set(lim(u / 0.06), lim(m)); (p as typeof so).grupo.scale.setScalar(k * mez(1.4, 1, m)); (p as typeof so).grupo.rotation.z = (i ? 0.05 : -0.05) + (1 - m) * 0.2; });
    },
    post: t => ({ destello: 0.5 * Math.exp(-Math.max(0, t - d.ini) / 0.05) + 0.05 * golpe(t - d.clave.t, 0.03, 0.08), resplandor: 0.3, umbral: 1.08, vineta: 0.20, grano: 0.02 }) } };
};
