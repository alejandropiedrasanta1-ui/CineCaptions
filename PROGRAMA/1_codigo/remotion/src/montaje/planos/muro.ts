// CineCaptions · By Cinema Productions
// montaje/planos/muro.ts — «dentro de»: fichas de enciclopedia que vuelan desde la cámara y se ordenan en un muro curvo detrás de ella.
import * as THREE from 'three';
import { Contexto, Trozo } from '../Montaje';
import { aparece, enciende, ponerEn } from '../letras';
import { aCabeza, bajo, bloqueCaption, Estilo, letra, Renglon } from './comunes';
import { Persona } from '../persona';
import { azar, claves, lim, mez, suave, suave5, golpe } from '../curvas';
import { G, U } from '../motor';

export type DatosMuro = { ini: number; fin: number; previo: Renglon[]; clave: { texto: string; t: number }; fichas: { titulo: string; dibujo: string }[]; ordena: number };
// una ficha: papel, título con remates, foto dibujada y renglones
const PW = 384, PH = 512;
const dibujos: Record<string, (c: CanvasRenderingContext2D, w: number, h: number, a: string[], s: number) => void> = {
  montes: (c, w, h, a, s) => { const g = c.createLinearGradient(0, 0, 0, h); g.addColorStop(0, a[0]); g.addColorStop(1, a[1]); c.fillStyle = g; c.fillRect(0, 0, w, h); c.fillStyle = '#fff8'; c.beginPath(); c.arc(w * 0.72, h * 0.3, h * 0.13, 0, 7); c.fill(); for (let k = 0; k < 3; k++) { c.fillStyle = [a[2], a[3], a[4]][k]; c.beginPath(); c.moveTo(0, h); for (let i = 0; i <= 8; i++) c.lineTo((i / 8) * w, h * (0.42 + k * 0.17 - 0.22 * azar(i * 3 + k * 17 + s) * (i % 2 ? 1 : 0.25))); c.lineTo(w, h); c.fill(); } },
  hojas: (c, w, h, a) => { c.fillStyle = a[1]; c.fillRect(0, 0, w, h); for (let i = 0; i < 9; i++) { c.save(); c.translate(w * (0.1 + 0.1 * i), h * (0.95 - 0.05 * (i % 3))); c.rotate(-0.9 + i * 0.22); c.fillStyle = [a[2], a[3], a[4]][i % 3]; c.beginPath(); c.moveTo(0, 0); c.quadraticCurveTo(-h * 0.2, -h * 0.4, 0, -h * 0.8); c.quadraticCurveTo(h * 0.2, -h * 0.4, 0, 0); c.fill(); c.strokeStyle = '#fff6'; c.lineWidth = 2; c.beginPath(); c.moveTo(0, 0); c.lineTo(0, -h * 0.7); c.stroke(); c.restore(); } },
  agua: (c, w, h, a) => { const g = c.createLinearGradient(0, 0, 0, h); g.addColorStop(0, a[0]); g.addColorStop(0.5, a[1]); g.addColorStop(1, a[4]); c.fillStyle = g; c.fillRect(0, 0, w, h); c.strokeStyle = '#ffffffaa'; c.lineWidth = 3; for (let k = 0; k < 7; k++) { c.globalAlpha = 0.25 + k * 0.1; c.beginPath(); for (let x = 0; x <= w; x += 6) c.lineTo(x, h * (0.5 + k * 0.075) + Math.sin(x * 0.045 + k * 1.7) * (3 + k)); c.stroke(); } c.globalAlpha = 1; },
  barras: (c, w, h, a) => { c.fillStyle = '#F3EFFA'; c.fillRect(0, 0, w, h); for (let i = 0; i < 9; i++) { const v = 0.18 + 0.07 * i + 0.12 * azar(i); c.fillStyle = i === 7 ? a[3] : a[2]; c.fillRect(w * (0.07 + i * 0.1), h * (0.92 - v), w * 0.07, h * v); } },
  red: (c, w, h, a) => { c.fillStyle = a[4]; c.fillRect(0, 0, w, h); const p = Array.from({ length: 16 }, (_, i) => [w * (0.08 + 0.84 * azar(i + 4)), h * (0.1 + 0.8 * azar(i + 90))]); c.strokeStyle = '#ffffff66'; c.lineWidth = 2; p.forEach((q, i) => p.slice(i + 1).forEach(r => { if (Math.hypot(q[0] - r[0], q[1] - r[1]) < w * 0.32) { c.beginPath(); c.moveTo(q[0], q[1]); c.lineTo(r[0], r[1]); c.stroke(); } })); p.forEach((q, i) => { c.fillStyle = i % 4 ? '#fff' : a[3]; c.beginPath(); c.arc(q[0], q[1], i % 3 ? 5 : 9, 0, 7); c.fill(); }); },
  mapa: (c, w, h, a, s) => { c.fillStyle = a[0]; c.fillRect(0, 0, w, h); for (let k = 0; k < 7; k++) { c.strokeStyle = a[2]; c.globalAlpha = 0.35 + k * 0.08; c.lineWidth = 2; c.beginPath(); for (let i = 0; i <= 60; i++) { const t = (i / 60) * Math.PI * 2, r = h * (0.08 + k * 0.075) * (1 + 0.22 * Math.sin(t * 3 + s) + 0.12 * Math.sin(t * 5 + s * 2)); c.lineTo(w * 0.52 + Math.cos(t) * r * 1.5, h * 0.52 + Math.sin(t) * r); } c.closePath(); c.stroke(); } c.globalAlpha = 1; c.fillStyle = a[3]; c.beginPath(); c.arc(w * 0.56, h * 0.44, 9, 0, 7); c.fill(); },
  sol: (c, w, h, a) => { const g = c.createRadialGradient(w / 2, h * 0.62, 6, w / 2, h * 0.62, w * 0.6); g.addColorStop(0, '#FFF7D0'); g.addColorStop(0.16, '#FFE27A'); g.addColorStop(0.17, a[1]); g.addColorStop(1, a[4]); c.fillStyle = g; c.fillRect(0, 0, w, h); c.fillStyle = '#0006'; c.fillRect(0, h * 0.78, w, h); },
};
const PAL = [['#BFD9FF', '#F6D7F0', '#8E7BE8', '#5B3FC4', '#2B1766'], ['#E7F6B8', '#D5EFA0', '#8FC92A', '#4E9A1E', '#1F5A1B'], ['#CFE8FF', '#7CC0F2', '#3E7FD6', '#FF4FC9', '#152A6B'], ['#FFE3F6', '#FFC1EC', '#C64FD8', '#D6FF3B', '#3A1377'], ['#EFE7D8', '#E2D3B8', '#A07B52', '#FF38C8', '#4A3222']];
const ficha = (e: Estilo, titulo: string, dib: string, k: number) => {
  const cv = document.createElement('canvas'); cv.width = PW; cv.height = PH; const c = cv.getContext('2d')!; c.fillStyle = '#FCFAFF'; c.fillRect(0, 0, PW, PH); const m = 26;
  c.fillStyle = '#17122A'; c.font = `46px "${e.fuentes.fina}"`; c.textBaseline = 'alphabetic'; let f = 46; while (c.measureText(titulo).width > PW - m * 2 && f > 20) { f -= 2; c.font = `${f}px "${e.fuentes.fina}"`; } c.fillText(titulo, m, 62); c.fillStyle = '#17122A33'; c.fillRect(m, 78, PW - m * 2, 2);
  const der = k % 2 === 0, iw = der ? 190 : PW - m * 2, ih = der ? 170 : 178, ix = der ? PW - m - iw : m, iy = 96; c.save(); c.beginPath(); c.rect(ix, iy, iw, ih); c.clip(); c.translate(ix, iy); dibujos[dib](c, iw, ih, PAL[k % PAL.length], k); c.restore();
  c.font = `600 9px "${e.fuentes.sans}"`; let y = der ? 104 : iy + ih + 22; for (let i = 0; y < PH - 24; i++, y += 15) { const corta = der && y < iy + ih + 10, w = (corta ? PW - m * 2 - iw - 16 : PW - m * 2) * (azar(i * 7 + k) > 0.86 ? 0.55 : mez(0.92, 1, azar(i + k * 13))); c.fillStyle = azar(i * 3 + k * 5) > 0.88 ? '#6B2BF2aa' : '#17122A55'; c.fillRect(m, y, w, 6.5); }
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; return t;
};
export const muro = (c: Contexto, e: Estilo, d: DatosMuro): Trozo => {
  const C = (x: string) => (e.c ? e.c(x) : x);
  const escena = new THREE.Scene(); escena.background = new THREE.Color(C('#07040f'));
  const cab = c.cabeza((d.ini + d.fin) / 2, 1), FOV = 38, base = { ...aCabeza(cab, 540, 800, 1.24, 0, 0), fov: FOV }, X0 = (base.cx - 540) / U, Y0 = (960 - base.cy) / U;
  const tx = d.fichas.map((f, i) => ficha(e, f.titulo, f.dibujo, i)), gp = new THREE.PlaneGeometry(0.75, 1, 6, 1), fic: { m: THREE.Mesh; u: Record<string, THREE.IUniform>; a: THREE.Vector3; ra: THREE.Euler; b: THREE.Vector3; rb: number; t: number; k: number }[] = [];
  const COL = 11, FIL = 6, R = 3.6, W = 0.62; let i = 0;
  for (let f = 0; f < FIL; f++) for (let q = 0; q < COL; q++, i++) {
    const an = (q - (COL - 1) / 2) * 0.150 + (f % 2 ? 0.03 : -0.03), y = Y0 + 1.55 - f * 0.70 + (azar(i + 60) - 0.5) * 0.05, u: Record<string, THREE.IUniform> = { map: { value: tx[(q * 5 + f * 3) % tx.length] }, luz: { value: 1 }, gir: { value: 0 }, toma: G.toma, res: G.res, blur: { value: 0 } };
    const mt = new THREE.ShaderMaterial({ uniforms: u, side: THREE.DoubleSide, toneMapped: false, vertexShader: 'varying vec2 vUv; varying float nz; uniform vec2 toma,res; uniform float blur,gir; void main(){ vUv=uv; vec3 p=position; p.z+=gir*(p.x*p.x)*1.2; nz=normalize(normalMatrix*normal).z; gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.); gl_Position.xy+=toma*blur*2./res*(res.x/1080.)*gl_Position.w; }',
      fragmentShader: 'varying vec2 vUv; varying float nz; uniform sampler2D map; uniform float luz,blur; void main(){ vec2 u=gl_FrontFacing?vUv:vec2(1.-vUv.x,vUv.y); vec3 c=textureLod(map,u,blur>2.?log2(blur*.7):0.).rgb; if(blur<=2.) c=texture2D(map,u).rgb; c*=gl_FrontFacing?1.:.55; gl_FragColor=vec4(c*luz*(.45+.55*abs(nz)),1.); }' });
    const m = new THREE.Mesh(gp, mt); m.scale.setScalar(W); m.frustumCulled = false; m.userData.capa = () => (m.position.z > 0.05 ? 'motions' : 'fondo'); escena.add(m); const s = azar(i * 3 + 1), cerca = i % 6 === 0;
    fic.push({ m, u, b: new THREE.Vector3(X0 + Math.sin(an) * R, y, 1.1 - Math.cos(an) * R), rb: -an, a: new THREE.Vector3(X0 + (azar(i + 5) > 0.5 ? 1 : -1) * mez(0.5, 2.6, azar(i + 17)), Y0 + mez(-1.8, 1.8, azar(i + 29)), cerca ? mez(0.5, 1.1, s) : mez(-1.2, 1.4, s)), ra: new THREE.Euler(mez(-1.1, 1.1, azar(i + 41)), mez(-1.8, 1.8, azar(i + 43)), mez(-1.2, 1.2, azar(i + 47))), t: d.ini - 0.35 + 0.55 * azar(i + 71), k: azar(i + 83) });
  }
  const persona = new Persona(c.tex.persona, { bano: 0.8, luces: [{ dir: [-1, 0.5], color: C('#E6DEFF'), fuerza: 0.9 }, { dir: [1, 0.4], color: C('#FF9BE8'), fuerza: 0.7 }], grado: { exposicion: 0.86, contraste: 0.45, saturacion: 0.95, tinteS: new THREE.Color(0.02, 0, 0.07) } }); persona.u.volumen.value.set(-0.8, 0.4, 0.24); escena.add(persona.malla);
  const pv = bloqueCaption(e, base, escena, d.previo, 540, 1320);
  const cl = letra(e, d.clave.texto, 'fina', 270, { relleno: 'blanco', estira: 1.1, orden: 165, gana: 1.25, sombra: 0.95, aprieta: -4 }).colores(C('#7A0A5A'), C('#FF5FD6'), 2.6); ponerEn(cl.grupo, base, 540, bajo(base, 1400), 0.10, 940 / cl.ancho); escena.add(cl.grupo);
  return { ini: d.ini, fin: d.fin, plano: { escena, apertura: 0.011, foco: -0.4, obturador: 0.5,
    cam: t => { const k = t - d.ini; return { ...aCabeza(c.cabeza(t, 1), 540, 800, claves(k, [[0, 1.62], [0.75, 1.27], [d.fin - d.ini, 1.20]], suave5), t, 0.8), fov: FOV, yaw: mez(-6, 3, suave(k / (d.fin - d.ini))) }; },
    act: t => {
      const lz = suave((t - d.clave.t) / 0.4);
      for (const f of fic) { const u = suave5(lim((t - f.t) / d.ordena)), l = Math.pow(u, 0.9), q = Math.sin(Math.PI * u); f.m.position.set(mez(f.a.x, f.b.x, l), mez(f.a.y, f.b.y, l) + q * 0.25 * (f.k - 0.5), mez(f.a.z, f.b.z, l) + 0.02 * Math.sin(t * 1.3 + f.k * 20)); f.m.rotation.set(f.ra.x * (1 - u), mez(f.ra.y, f.rb, u), f.ra.z * (1 - u) + (f.k - 0.5) * 0.03 * u); f.u.gir.value = q * (f.k - 0.5) * 1.6; f.u.luz.value = mez(0.62, mez(0.17, 0.30, f.k) + 0.10 * lz, u) + 0.35 * golpe(t - d.clave.t - f.k * 0.25, 0.05, 0.2) * u; }
      pv.act(t, d.clave.t - 0.04); enciende(cl, t, d.clave.t, 99, { ent: 0.17, porLetra: 0.018, gana: 1.2, pico: 2.2 });
    },
    post: t => ({ destello: 0.22 * Math.exp(-Math.max(0, t - d.ini) / 0.045), resplandor: 0.6, vineta: 0.46, grano: 0.028, fuga: 0.9 * suave((t - d.fin + 0.22) / 0.2), fugaPos: mez(-0.3, 0.75, lim((t - d.fin + 0.22) / 0.22)) }) } };
};
