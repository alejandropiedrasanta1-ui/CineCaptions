// CineCaptions · By Cinema Productions
// montaje/planos/puente.ts — la escena estrella: un puente colgante que se construye tramo a tramo. Empieza con ella delante, en el tablero; la cámara
// se aleja y rodea la obra mientras encajan los últimos tramos (sin voz) y, al cerrarse, lo cruzan los datos.
import * as THREE from 'three';
import { Contexto, Trozo } from '../Montaje';
import { aparece, enciende, ponerEn } from '../letras';
import { aCabeza, bajo, bloqueCaption, Estilo, letra, Renglon, lineal } from './comunes';
import { entorno, lago, vestir, redondo, unir } from '../modelos';
import { Cam, Estudio, U } from '../motor';
import { Persona } from '../persona';
import { azar, claves, eseExpo, golpe, lim, mez, muelle, sale, suave, suave5 } from '../curvas';

export type DatosPuente = { ini: number; fin: number; previo: Renglon[]; clave: { texto: string; t: number }; pie: { texto: string; t: number }; vuelo: number; tramos: number[]; remate: number };
const caja = (w: number, h: number, d: number, x = 0, y = 0, z = 0, r = 0) => { const g = new THREE.BoxGeometry(w, h, d); if (r) g.rotateX(r); g.translate(x, y, z); return g; };
export const puente = (c: Contexto, e: Estilo, d: DatosPuente): Trozo => {
  const C = (x: string) => (e.c ? e.c(x) : x);
  const escena = new THREE.Scene(); escena.userData.entero = true; const cielo = C('#1a0f38'); escena.background = new THREE.Color(cielo); escena.fog = new THREE.FogExp2(new THREE.Color(C('#3b1c6e')), 0.030);
  escena.environment = entorno(c.r, { fondo: C('#5b37a8'), suelo: C('#0a0618'), cajas: [{ dir: [-0.6, 0.5, -1], tam: [14, 5], color: C('#ff9fe6'), k: 3.4 }, { dir: [1, 0.8, 0.6], tam: [5, 6], color: C('#d8ccff'), k: 4 }, { dir: [-1, 0.6, 0.5], tam: [4, 7], color: C('#ffffff'), k: 3 }] });
  const Y0 = -0.98, AN = 1.5, LS = 2, N = 9, ZF = -2 * N + 3;                                                         // tablero: nueve tramos de 2 desde z = +3
  const luces = new Estudio({ dir: [-0.8, 1.1, 0.35], tam: 0.22, llave: 1.5, color: C('#FFE3F6'), cielo: 0.42, arriba: C('#A48BFF'), abajo: C('#3a1a86'), centro: [0, 0, -6], radio: 13, mapa: 4096, bias: 0.03 }); escena.add(luces.grupo);
  const V = lineal(C);
  // cielo: degradado con el resplandor del horizonte
  const cup = new THREE.Mesh(new THREE.SphereGeometry(60, 48, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, vertexShader: 'varying vec3 p; void main(){ p=normalize(position); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: 'varying vec3 p; void main(){ float y=p.y; vec3 a='+V(.012,.006,.035)+', b='+V(.075,.028,.20)+', c='+V(.42,.10,.44)+', d='+V(1.0,.42,.62)+'; float h=clamp(y,0.,1.); vec3 k=mix(c,b,smoothstep(0.,.28,h)); k=mix(k,a,smoothstep(.2,.85,h)); float s=exp(-pow(y/.055,2.))*(.35+.65*smoothstep(-.2,1.,-p.z)); k+=d*s*.55; if(y<0.) k=mix(k,'+V(.05,.022,.12)+',smoothstep(0.,-.12,y)); gl_FragColor=vec4(k,1.); }' })); cup.renderOrder = -10; escena.add(cup);
  // agua: refleja la obra y el cielo
  const agua = lago(140, Y0 - 2.6, { hondo: C('#0a0522'), niebla: C('#3a1c66'), densidad: 0.028 }); escena.add(agua);
  const acero = new THREE.MeshPhysicalMaterial({ color: C('#5836b4'), metalness: 0.55, roughness: 0.42, envMapIntensity: 0.9, clearcoat: 0.4, clearcoatRoughness: 0.4 }), claro = new THREE.MeshPhysicalMaterial({ color: C('#E9E2FA'), metalness: 0.05, roughness: 0.5, envMapIntensity: 0.6 }),
    piso = new THREE.MeshPhysicalMaterial({ color: C('#2b1a5c'), metalness: 0.1, roughness: 0.62, envMapIntensity: 0.6 });
  const lima = new THREE.Color(e.colores.acento), mag = new THREE.Color(e.colores.segundo);
  // un tramo: losa, vigas con celosía, barandilla y dos tiras de luz
  const gLosa = redondo(AN * 2, 0.10, LS - 0.03, 0.02, 3), vig: THREE.BufferGeometry[] = [];
  for (const s of [-1, 1]) { vig.push(caja(0.09, 0.09, LS - 0.03, s * (AN - 0.05), -0.1), caja(0.09, 0.09, LS - 0.03, s * (AN - 0.05), -0.52)); for (let i = 0; i < 4; i++) vig.push(caja(0.05, 0.56, 0.05, s * (AN - 0.05), -0.31, -LS / 2 + (i + 0.5) * LS / 4, (i % 2 ? 1 : -1) * 0.82)); }
  for (let i = 0; i < 2; i++) vig.push(caja(AN * 2 - 0.1, 0.07, 0.07, 0, -0.52, -LS / 4 + i * LS / 2), caja(AN * 2, 0.12, 0.08, 0, -0.1, -LS / 4 + i * LS / 2));
  const bar: THREE.BufferGeometry[] = []; for (const s of [-1, 1]) { bar.push(caja(0.035, 0.035, LS, s * (AN - 0.06), 0.42), caja(0.02, 0.02, LS, s * (AN - 0.06), 0.24)); for (let i = 0; i < 4; i++) bar.push(caja(0.03, 0.4, 0.03, s * (AN - 0.06), 0.23, -LS / 2 + (i + 0.5) * LS / 4)); }
  const gVig = unir(vig), gBar = unir(bar), gTira = unir([-1, 1].map(s => caja(0.035, 0.02, LS, s * (AN - 0.2), 0.062))), gRaya = unir([0, 1].map(i => caja(0.05, 0.004, 0.46, 0, 0.054, -LS / 4 + i * LS / 2)));
  type T = { g: THREE.Group; luz: THREE.MeshBasicMaterial; ray: THREE.MeshBasicMaterial; t: number; desde: THREE.Vector3; gir: THREE.Vector3 };
  const tr: T[] = []; const ti = d.tramos; // los tramos 0–2 ya están (ella pisa el 1); los que faltan encajan a sus tiempos; el último cierra con la otra orilla
  for (let i = 0; i < N; i++) { const g = new THREE.Group(), luz = new THREE.MeshBasicMaterial({ fog: false }), ray = new THREE.MeshBasicMaterial({ color: C('#B9A6FF'), fog: true });
    const a = new THREE.Mesh(gLosa, piso), b = new THREE.Mesh(gVig, acero), h = new THREE.Mesh(gBar, claro); [a, b, h].forEach(m => { m.castShadow = m.receiveShadow = true; }); g.add(a, b, h, new THREE.Mesh(gTira, luz), new THREE.Mesh(gRaya, ray));
    const orden = i - 2, dentro = orden >= 0 && orden < ti.length; g.position.set(0, Y0 - 0.05, 3 - LS * (i + 0.5)); escena.add(g);
    const l = i % 2 ? 1 : -1; tr.push({ g, luz, ray, t: dentro ? ti[orden] : -9, desde: new THREE.Vector3(orden > 1 ? l * 0.5 : l * mez(3.4, 5, azar(i)), orden > 1 ? 5.2 : mez(2.2, 4.2, azar(i + 9)), orden > 1 ? 0 : 0.6), gir: new THREE.Vector3(orden > 1 ? 0.35 : mez(-0.9, 0.9, azar(i + 2)), orden > 1 ? l * 0.35 : l * 1.1, l * (orden > 1 ? 0.30 : -0.9)) }); }
  // dos torres con pórtico y los cables con sus tirantes
  const HT = 4.7, zT = [-3.2, 3 - LS * (N - 1) + 0.4], gt: THREE.BufferGeometry[] = [];
  for (const s of [-1, 1]) { const p = new THREE.CylinderGeometry(0.13, 0.22, HT + 3.6, 6); p.rotateY(Math.PI / 6); p.translate(s * (AN + 0.22), (HT - 3.6) / 2, 0); gt.push(p.toNonIndexed()); }
  [[HT - 0.35, 0.34], [HT * 0.56, 0.2], [-0.75, 0.22]].forEach(([y, a]) => gt.push(caja(AN * 2 + 0.5, a, 0.24, 0, y, 0).toNonIndexed())); const gTor = unir(gt);
  const torres = zT.map(z => { const m = new THREE.Mesh(gTor, acero); m.position.set(0, Y0, z); m.castShadow = m.receiveShadow = true; escena.add(m); const f = [-1, 1].map(s => { const l = new THREE.Mesh(new THREE.SphereGeometry(0.075, 16, 12), new THREE.MeshBasicMaterial({ color: mag.clone().multiplyScalar(4), fog: false })); l.position.set(s * (AN + 0.22), Y0 + HT + 0.14, z); escena.add(l); return l; }); return { m, f }; });
  const alto = (z: number) => { const [a, b] = zT; if (z > a) return mez(HT, 0.5, Math.pow((z - a) / 7.5, 0.82)); if (z < b) return mez(HT, 0.5, Math.pow((b - z) / 6.5, 0.82)); const u = (z - b) / (a - b) * 2 - 1; return mez(0.75, HT, u * u); };
  const cable = new THREE.MeshPhysicalMaterial({ color: C('#EFE8FF'), metalness: 0.2, roughness: 0.4, envMapIntensity: 0.8, emissive: lima, emissiveIntensity: 0 });
  for (const s of [-1, 1]) { const p: THREE.Vector3[] = []; for (let i = 0; i <= 120; i++) { const z = mez(4.2, -22, i / 120); p.push(new THREE.Vector3(s * (AN + 0.2), Y0 + alto(z), z)); } const m = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(p), 260, 0.022, 8), cable); m.castShadow = true; escena.add(m); }
  const tir: { m: THREE.Mesh; i: number }[] = []; for (let i = 0; i < N; i++) for (let k = 0; k < 2; k++) { const z = 3 - LS * i - (k + 0.5) * LS / 2, g = unir([-1, 1].map(s => { const h = alto(z) + 0.1; const q = new THREE.CylinderGeometry(0.012, 0.012, h, 6); q.translate(s * (AN + 0.1), h / 2, 0); return q; })); const m = new THREE.Mesh(g, claro); m.position.set(0, Y0, z); m.castShadow = true; escena.add(m); tir.push({ m, i }); }
  // la otra orilla: bloques con ventanas encendidas
  const ciudad: THREE.BufferGeometry[] = [], vent: THREE.BufferGeometry[] = []; for (let i = 0; i < 46; i++) { const x = (azar(i) - 0.5) * 26, z = -19 - azar(i + 7) * 16, h = 1.2 + azar(i + 3) ** 2 * 6.5, w = 0.8 + azar(i + 5) * 1.3; if (Math.abs(x) < 1.9 && z > -23) continue; ciudad.push(caja(w, h, w, x, Y0 - 1 + h / 2, z)); for (let k = 0; k < 9; k++) if (azar(i * 31 + k) > 0.42) vent.push(caja(w * 0.13, 0.07, 0.02, x + (Math.floor(azar(i * 5 + k) * 5) / 5 - 0.4) * w, Y0 - 0.6 + azar(i * 9 + k) * (h - 0.7), z + w / 2 + 0.01)); }
  const cm = new THREE.Mesh(unir(ciudad), new THREE.MeshPhysicalMaterial({ color: C('#2a1760'), roughness: 0.8 })), vMat = new THREE.MeshBasicMaterial({ color: C('#ffffff'), fog: false }), vm = new THREE.Mesh(unir(vent), vMat); escena.add(cm, vm);
  // los datos: fichas de luz que corren por los dos carriles
  const nD = 46, dG = redondo(0.2, 0.13, 0.34, 0.03, 3), dM = new THREE.InstancedMesh(dG, new THREE.MeshBasicMaterial({ fog: false, toneMapped: false }), nD), eG = new THREE.BoxGeometry(0.035, 0.008, 1), eM = new THREE.InstancedMesh(eG, new THREE.MeshBasicMaterial({ transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, fog: false }), nD);
  dM.frustumCulled = eM.frustumCulled = false; escena.add(dM, eM); const mt = new THREE.Matrix4(), q4 = new THREE.Quaternion(), v3 = new THREE.Vector3(), es = new THREE.Vector3(), co = new THREE.Color();
  for (let i = 0; i < nD; i++) { co.copy(i % 5 === 0 ? mag : i % 7 === 0 ? new THREE.Color('#ffffff') : lima); dM.setColorAt(i, co.clone().multiplyScalar(2.1)); eM.setColorAt(i, co.clone().multiplyScalar(0.8)); }
  // ella, en el tablero
  const persona = new Persona(c.tex.persona, { bano: 0.55, sombra: true, luces: [{ dir: [-1, 0.55], color: C('#FF9BE8'), fuerza: 0.95 }, { dir: [1, 0.3], color: C('#B7A4FF'), fuerza: 0.8 }], grado: { exposicion: 0.74, contraste: 0.5, saturacion: 0.9, tinteS: new THREE.Color(0.04, 0, 0.12), canal: new THREE.Vector3(1.0, 0.93, 1.06) } });
  persona.u.volumen.value.set(-0.8, 0.4, 0.28); escena.add(persona.malla);
  // al verla de lejos: sombra a sus pies y el corte de las piernas, fundido
  const pies = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 0.8), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { k: { value: 0 } }, vertexShader: 'varying vec2 u; void main(){ u=uv*2.-1.; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 u; uniform float k; void main(){ gl_FragColor=vec4(.02,.0,.06,k*pow(max(0.,1.-length(u)),1.3)); }' })); pies.rotation.x = -Math.PI / 2; pies.position.set(0.09, Y0 + 0.015, 0.02); pies.renderOrder = 90; escena.add(pies);
  const cab0 = c.cabeza(d.ini + 0.9, 1), FOV = 40, base: Cam = { ...aCabeza(cab0, 540, 760, 1.26, 0, 0), fov: FOV };
  const cl = letra(e, d.clave.texto, 'fuerte', 260, { relleno: 'lima', estira: 1.5, orden: 40, gana: 1.25 }).colores(C('#5E7A00'), C('#E6FF4A'), 2.6); ponerEn(cl.grupo, base, 540, 690, -1.1, 1000 / cl.ancho); escena.add(cl.grupo);
  const pv = bloqueCaption(e, base, escena, d.previo, 540, 1300);
  const pi = letra(e, d.pie.texto, 'fina', 138, { orden: 162, sombra: 0.7, aprieta: -2 }); ponerEn(pi.grupo, base, 540, bajo(base, 1330), 0.05); escena.add(pi.grupo);
  vestir(escena);
  return { ini: d.ini, fin: d.fin, plano: { escena, luces, apertura: t => mez(0.02, 0.085, suave((t - d.vuelo) / 0.8)), foco: t => mez(mez(0, -6, suave5((t - d.vuelo) / 1.0)), -0.6, suave5((t - d.remate - 0.1) / 0.8)), obturador: 0.5, tomas: t => (t > d.vuelo + 0.12 && t < d.vuelo + 0.95 ? 110 : 34),
    cam: t => {
      const a = aCabeza(c.cabeza(t, 1), 540, 760, claves(t, [[d.ini, 1.42], [d.ini + 0.5, 1.28], [d.vuelo, 1.22]], suave5), t, 0.8), v = eseExpo((t - d.vuelo) / 1.25, 3), w = suave((t - d.vuelo) / (d.fin - d.vuelo));
      // el vuelo: se aleja, sube y rodea la obra; después sigue derivando
      const r = suave5((t - d.remate + 0.1) / 1.1), s = Math.exp(mez(Math.log(a.s), Math.log(mez(0.118, 0.150, w) * mez(1, 1.34, r)), v)), ZM = mez(-7.4, -2.9, r);
      return { cx: mez(a.cx, 540 + mez(250, -150, w), v), cy: mez(a.cy, 960 - mez(-350, -100, w), v), z: ZM * v, s, fov: FOV, yaw: mez(0, mez(49, 27, w), v), pitch: mez(0, mez(27, 18, w), v), giro: mez(a.giro || 0, mez(-5, -1.5, w), v) + Math.sin(v * Math.PI) * -5 }; },
    act: t => {
      tr.forEach((x, i) => { const z = 3 - LS * (i + 0.5), q = t - x.t, dur = i > 3 ? 0.42 : 0.5; if (x.t < 0) { x.g.position.set(0, Y0 - 0.05, z); x.g.rotation.set(0, 0, 0); x.g.visible = true; } else {
          const u = lim((q + dur) / dur), k = 1 - Math.pow(1 - u, 2.2), r = q > 0 ? golpe(q, 0.02, 0.07) * Math.cos(q * 42) : 0; x.g.visible = u > 0;                   // vuela, frena y encaja: baja un pelo y vuelve
          const f = i > 3 ? 1 - u * u : Math.pow(1 - u, 1.6); x.g.position.set(x.desde.x * f, Y0 - 0.05 + x.desde.y * f - 0.05 * r, z + x.desde.z * f); x.g.rotation.set(x.gir.x * (1 - k), x.gir.y * (1 - k), x.gir.z * (1 - k)); }
        const on = x.t < 0 ? (i < 2 || i > 6 ? 0.45 : 0) : lim((q + 0.4) / 0.1) * 0.55, fi = t - d.remate - (N - i) * 0.035, l = on + (fi > 0 ? 0.75 + 1.6 * Math.exp(-fi / 0.18) : 0) + (q > 0 && x.t > 0 ? 2.2 * Math.exp(-q / 0.12) : 0);
        x.luz.color.copy(lima).multiplyScalar(0.04 + 1.9 * l); });
      tir.forEach(h => { const x = tr[h.i]; h.m.visible = x.t < 0 || t > x.t; if (x.t > 0) h.m.scale.y = 1; });
      const rf = t - d.remate, on = lim(rf / 0.25); cable.emissiveIntensity = 0.35 * on + 1.1 * golpe(rf, 0.04, 0.3); vMat.color.set(C('#FFE9B8')).multiplyScalar(0.7 + 0.9 * on);
      torres.forEach((o, i) => o.f.forEach(l => (l.material as THREE.MeshBasicMaterial).color.copy(mag).multiplyScalar(3 + 5 * golpe(rf - i * 0.06, 0.03, 0.3))));
      for (let i = 0; i < nD; i++) { const car = i % 2 ? 1 : -1, ve = mez(7, 12, azar(i + 3)), fase = azar(i) * 26, ini = d.remate + azar(i + 11) * 0.35, rec = (t - ini) * ve + fase, z = car > 0 ? -21 + (rec % 26) : 4 - (rec % 26), nace = t > ini && rec > 0 ? sale((t - ini) / 0.25) : 0;
        v3.set(car * mez(0.35, 1.05, azar(i + 21)), Y0 + 0.2 + 0.05 * Math.sin(t * 6 + i), z); es.setScalar(Math.max(1e-4, nace)); mt.compose(v3, q4, es); dM.setMatrixAt(i, mt); const lar = 1.5 * nace; v3.z -= car * (0.2 + lar / 2); v3.y -= 0.05; es.set(1, 1, Math.max(1e-4, lar)); mt.compose(v3, q4, es); eM.setMatrixAt(i, mt); }
      dM.instanceMatrix.needsUpdate = eM.instanceMatrix.needsUpdate = true;
      pv.act(t, d.clave.t - 0.04); enciende(cl, t, d.clave.t, d.vuelo + 0.25, { ent: 0.17, porLetra: 0.018, gana: 1.2, pico: 2.4, sal: 0.25 }); aparece(pi, t, d.pie.t, d.vuelo - 0.02);
      // en el plano general mira a cámara (un recorte no se ve de lado)
      const cm2 = lim((t - d.vuelo) / 1.25); persona.u.pie.value = 0.055 * cm2; persona.malla.position.y = -0.03 * cm2; (pies.material as THREE.ShaderMaterial).uniforms.k.value = 1.4 * cm2; void U;
    },
    post: t => ({ destello: 0.35 * Math.exp(-Math.max(0, t - d.ini) / 0.05) + 0.16 * golpe(t - d.remate, 0.04, 0.12), resplandor: 0.8, umbral: 0.9, vineta: 0.42, grano: 0.03, croma: 0.04 * golpe(t - d.vuelo - 0.2, 0.3, 0.25) }) } };
};
