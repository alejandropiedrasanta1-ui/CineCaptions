// CineCaptions · By Cinema Productions
// montaje/planos/estudio.ts — «lo aprendido»: la imagen real se encoge hasta ser un cuadro en un estudio claro (ella asoma por arriba) y al lado se
// apila, golpe a golpe, lo que sabe: libros, engranaje y la bombilla encendida.
import * as THREE from 'three';
import { Contexto, Trozo } from '../Montaje';
import { aparece, enPantalla, ponerEn } from '../letras';
import { aCabeza, Estilo, letra, luzPunto } from './comunes';
import { bombilla, ciclorama, engranaje, entorno, vestir, hoja, libro, mate } from '../modelos';
import { Cam, Estudio, U, VH, VW } from '../motor';
import { Fondo, Persona } from '../persona';
import { claves, eseExpo, golpe, lim, mez, muelle, ruido, sale, suave, suave5 } from '../curvas';

export type DatosEstudio = { ini: number; fin: number; previo: { texto: string; t: number }; clave: { texto: string; t: number }; pie: { texto: string; t: number }; remate: { texto: string; t: number }; caen: number[]; sIni: number };
export const estudio = (c: Contexto, e: Estilo, d: DatosEstudio): Trozo => {
  const C = (x: string) => (e.c ? e.c(x) : x);
  const escena = new THREE.Scene(); escena.userData.entero = true; escena.background = new THREE.Color(C('#E6E0F2'));
  escena.environment = entorno(c.r, { fondo: C('#efeaf8'), suelo: C('#b9aed6'), cajas: [{ dir: [-1, 0.7, 0.8], tam: [6, 8], color: C('#ffffff'), k: 3.4 }, { dir: [1, 0.3, 0.5], tam: [2, 8], color: C('#f2e9ff'), k: 2.6 }] });
  const base: Cam = { cx: 540, cy: 960, s: 1, fov: 24, pitch: 0 }, SUELO = -0.62;
  const cic = ciclorama(C('#EFEAF9'), SUELO, -1.5, 1.1); escena.add(cic); const luces = new Estudio({ dir: [-0.75, 1.15, 0.95], tam: 0.32, llave: 0.80, color: C('#FFFAF2'), cielo: 0.58, arriba: C('#FFFFFF'), abajo: C('#CDBDF2'), centro: [0.05, -0.2, 0], radio: 1.5, mapa: 3072 }); escena.add(luces.grupo);
  // el cuadro: ventana del vídeo con esquinas redondas y canto grueso; la persona sale por arriba
  const marco = new THREE.Group(); escena.add(marco); const uv = { value: new THREE.Vector4(0, 0, 1, 1) }, tam = { value: new THREE.Vector2(1, 1) }, rad = { value: 0.05 };
  const vs = 'varying vec2 q; uniform vec2 tam; void main(){ q = (uv-.5)*tam; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }', sd = 'uniform vec2 tam; uniform float rad; varying vec2 q; float caja(){ vec2 d = abs(q)-tam*.5+rad; return length(max(d,0.))+min(max(d.x,d.y),0.)-rad; }';
  const zb = { value: 1 }; const canto: THREE.Mesh[] = []; for (let i = 0; i < 9; i++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ uniforms: { tam, rad, col: { value: new THREE.Color(i > 7 ? C('#F7F3FF') : '#5B2AB0').multiplyScalar(i > 7 ? 1 : 0.55 + i * 0.05) } }, vertexShader: vs, fragmentShader: `${sd} uniform vec3 col; void main(){ if (caja()>0.) discard; gl_FragColor = vec4(col,1.); }` })); m.position.z = -0.034 + i * 0.0036; marco.add(m); canto.push(m); }
  const fo = new Fondo(c.tex.fondo, { borroso: 9, grado: { exposicion: 0.66, contraste: 0.45, saturacion: 0.86, canal: new THREE.Vector3(1.02, 0.84, 1.02), tinteS: new THREE.Color(0.05, 0, 0.12) } }); const fm = fo.malla.material as THREE.ShaderMaterial;
  const cara = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ uniforms: { ...fo.u, tam, rad: { value: 0 }, vent: uv, zb }, vertexShader: vs.replace('uniform vec2 tam;', 'uniform vec2 tam; uniform vec4 vent; uniform float zb; varying vec2 vUv;').replace('q = (uv-.5)*tam;', 'q = (uv-.5)*tam; vUv = mix(vent.xy, vent.zw, (uv-.5)*zb+.5);'),
    fragmentShader: `${sd}\n${fm.fragmentShader.replace('void main(){', 'void main(){ if (caja()>0.) discard;')}` })); (cara.material as THREE.ShaderMaterial).uniforms.rad = rad; cara.position.z = 0.0006; cara.renderOrder = 2; marco.add(cara);
  const sombra = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 0.03), new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false })); sombra.castShadow = true; sombra.position.z = -0.02; marco.add(sombra);
  const persona = new Persona(c.tex.persona, { bano: 0.18, sombra: false, orden: 100, grado: { exposicion: 1.02, contraste: 0.4, saturacion: 0.98, tinteL: new THREE.Color(0.03, 0.012, -0.01) } }); marco.add(persona.malla);
  // la pila de lo aprendido
  const PX = 822, pila = new THREE.Group(); pila.scale.setScalar(0.90); const p0 = enPantalla(base, PX, 0, 0.02); escena.add(pila); pila.position.set(p0.x, SUELO, 0.1);
  const l1 = libro(0.43, 0.088, 0.30, C('#5B2AC8'), '#D6FF3B'), l2 = libro(0.37, 0.07, 0.27, '#FF38C8'), l3 = libro(0.33, 0.095, 0.25, C('#F3EEFF'), '#6B2BF2'), en = new THREE.Group();
  const eng = new THREE.Mesh(engranaje(13, 0.18, 0.26, 0.5, 0), new THREE.MeshPhysicalMaterial({ color: C('#3a2a66'), metalness: 0.85, roughness: 0.3, envMapIntensity: 1.2 })); eng.castShadow = eng.receiveShadow = true; eng.scale.setScalar(0.135); eng.rotation.x = -Math.PI / 2; en.add(eng);
  const br = new THREE.Group(); [[0.5, 0.17, C('#A9E01E')], [-0.55, 0.14, C('#7BC61A')], [0.05, 0.2, C('#C4F230')]].forEach(([a, l, col]) => { const q = new THREE.Group(), h = new THREE.Mesh(hoja(0.5, 0.4), new THREE.MeshPhysicalMaterial({ color: col as string, vertexColors: true, side: THREE.DoubleSide, roughness: 0.45, clearcoat: 0.4 })); h.castShadow = h.receiveShadow = true; h.scale.setScalar(l as number); q.rotation.z = a as number; q.add(h); br.add(q); });
  const bo = bombilla({ alto: 0.25, luz: C('#FFC928'), metal: C('#B9AEDB'), solido: 0.85 }), halo = luzPunto(C('#FFD36A'), 620, 119, 2.8); void mate; br.position.set(-0.15, 0.0, -0.06);
  const piezas: { o: THREE.Object3D; y: number; x: number; z: number; g: number }[] = [{ o: l1, y: 0.044, x: 0, z: 0, g: 0.10 }, { o: l2, y: 0.088 + 0.035, x: 0.012, z: 0.0, g: -0.16 }, { o: l3, y: 0.158 + 0.0475, x: -0.01, z: 0, g: 0.24 }, { o: en, y: 0.253 + 0.018, x: 0.0, z: 0.01, g: 0.4 }];
  piezas.forEach(p => pila.add(p.o)); pila.add(br); escena.add(bo.grupo, halo); br.position.y = 0.255;
  const pr = letra(e, d.previo.texto, 'sans', 72, { relleno: e.colores.tinta, orden: 160, aprieta: -1.5, profundo: false }), cl = letra(e, d.clave.texto, 'fuerte', 178, { relleno: C('#2B0F6B'), estira: 1.35, orden: 161, profundo: false }), pi = letra(e, d.pie.texto, 'sans', 62, { relleno: e.colores.tinta, orden: 162, aprieta: -1.5 }), re = letra(e, d.remate.texto, 'fina', 178, { relleno: C('#C00F92'), orden: 163, aprieta: -3 });
  ponerEn(pr.grupo, base, 540, 300, 0.1); ponerEn(cl.grupo, base, 540, 482, 0.1, 930 / cl.ancho); ponerEn(pi.grupo, base, 812, 640, 0.1); ponerEn(re.grupo, base, 812, 768, 0.1); [pr, cl, pi, re].forEach(p => escena.add(p.grupo));
  const DUR = 0.62, fin2 = { w: 0.53, h: 0.80, x: 322, y: 1030 };
  vestir(escena);
  return { ini: d.ini, fin: d.fin, plano: { escena, luces, apertura: 0.012, foco: 0.1,
    cam: t => { const k = t - d.ini, a = suave5(k / DUR), b = sale((k - DUR * 0.6) / 2.2, 2); return { ...base, s: mez(1, 1.0, a) * mez(1, 1.05, b), cy: mez(960, 985, b), cx: 540 + ruido(t * 0.5, 1) * 4, yaw: mez(0, mez(-4, 2.5, b), a), pitch: mez(0, 3.5, a) }; },
    act: t => {
      const k = t - d.ini, a = eseExpo(k / DUR, 3), m = muelle(k - DUR * 0.45, 0.72, 10), h = c.cabeza(t, 0.9), v = aCabeza(h, 540, 730, d.sIni, t, 1);
      // ventana del vídeo: de la pantalla entera (el encuadre del plano anterior) a un recorte alrededor de ella
      const s1 = 0.80, w0 = VW / v.s, h0 = VH / v.s, w1 = (fin2.w * U) / s1, h1 = (fin2.h * U) / s1, ww = mez(w0, w1, a), hh = mez(h0, h1, a), cx = mez(v.cx, h.x + 6, a), y0 = mez(v.cy - h0 / 2, h.y + 92, a);
      uv.value.set((cx - ww / 2) / VW, 1 - (y0 + hh) / VH, (cx + ww / 2) / VW, 1 - y0 / VH);
      const W = mez(VW / U, fin2.w, a), H = mez(VH / U, fin2.h, a); tam.value.set(W, H); rad.value = mez(0.001, 0.045, a); cara.scale.set(W, H, 1); canto.forEach((x, i) => { const b = i > 7 ? 0.0 : 0; x.scale.set(W + b, H + b, 1); }); sombra.scale.set(W * 0.98, H * 0.98, 1);
      zb.value = mez(1.7, 1, a); fo.u.exposicion.value = mez(0.42, 0.66, suave(k / 0.35));      // el fondo arranca como en el plano anterior (gran angular) y se asienta
      const p = enPantalla(base, mez(540, fin2.x, a), mez(960, fin2.y, a), 0); marco.position.set(p.x, p.y + 0.004 * Math.sin(t * 1.7), mez(0, 0.02, a)); marco.rotation.y = mez(0, 0.30, m) + 0.02 * Math.sin(t * 0.8); marco.rotation.x = 0;
      cic.position.y = -0.75 * (1 - suave5((k - DUR * 0.25) / (DUR * 0.6))); marco.position.z += 0.0;
      const kp = W / ww * U; persona.malla.scale.setScalar(kp); persona.malla.position.set(((VW / 2 - cx) / U) * kp, ((y0 + hh / 2 - VH / 2) / U) * kp, 0.004 + 0.03 * a);
      persona.u.recorte.value.set(uv.value.x, uv.value.y, uv.value.z, 2);
      piezas.forEach((q, i) => { const x = t - d.caen[i], u = lim((x + 0.30) / 0.30), cae = (1 - u * u) * 1.5, reb = x > 0 ? 0.030 * Math.abs(Math.sin(x * 15)) * Math.exp(-x * 11) : 0, ap = piezas.slice(i + 1).reduce((s, _, j) => { const y = t - d.caen[i + 1 + j]; return s + (y > 0 ? 0.004 * Math.exp(-y * 14) * Math.cos(y * 40) : 0); }, 0);
        q.o.visible = u > 0; q.o.position.set(q.x, q.y + cae + reb - ap, q.z); q.o.rotation.set(0, q.g + (1 - u) * 0.9, (1 - u) * 0.22 + (x > 0 ? 0.03 * Math.exp(-x * 9) * Math.sin(x * 30) : 0)); });
      br.children.forEach((q, i) => { const g = muelle(t - d.caen[3] - 0.05 - i * 0.06, 0.6, 13); q.scale.setScalar(Math.max(1e-4, g)); q.children[0].rotation.x = mez(1.2, 0.15, g) + 0.04 * Math.sin(t * 1.6 + i); });
      const q = t - d.caen[4], g = muelle(q, 0.6, 12), on = q > 0.16 ? lim((q - 0.16) / 0.06) * (q > 0.24 && q < 0.27 ? 0.4 : 1) : 0, luz = on * (0.85 + 0.9 * golpe(q - 0.16, 0.02, 0.2)); bo.grupo.visible = q > 0; bo.grupo.scale.setScalar(Math.max(1e-4, g));
      bo.grupo.position.set(p0.x + 0.03, SUELO + 0.475 + 0.012 * Math.sin(t * 2.0) + 0.05, 0.12); bo.grupo.rotation.set(0.05, 0.4, -0.16 + 0.05 * Math.sin(t * 1.5)); bo.encender(luz * 0.9); halo.position.copy(bo.grupo.position).add(new THREE.Vector3(0, 0.03, -0.02)); (halo.material as THREE.ShaderMaterial).uniforms.k.value = 0.16 * luz;
      aparece(pr, t, d.previo.t, 99); aparece(cl, t, d.clave.t, 99, { blur: 20 }); aparece(pi, t, d.pie.t, 99); aparece(re, t, d.remate.t, 99, { blur: 18 });
    },
    post: t => ({ resplandor: 0.35, umbral: 1.05, vineta: 0.20 * suave((t - d.ini) / 0.5) + 0.36 * (1 - suave((t - d.ini) / 0.5)), grano: 0.02, brillo: claves(t, [[d.ini, 1], [d.ini + 0.5, 1.02]]) }) } };
};
