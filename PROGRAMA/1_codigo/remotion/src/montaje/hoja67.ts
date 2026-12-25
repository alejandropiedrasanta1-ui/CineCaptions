// CineCaptions · By Cinema Productions
// montaje/hoja67.ts — el plano que se va es una HOJA de papel (cartel o página) que se enrolla y deja ver el plano siguiente, vivo, debajo. Los dos planos se
// pintan en sus propios lienzos y un sombreador hace el rollo: el canto, el reverso del papel, la luz del cilindro y las sombras (Estilos 6 y 7).
import * as THREE from 'three';
import { Cam, G, Plano, U, VH, VW } from './motor';
import { Contexto, Trozo } from './Montaje';
import { lim, mez } from './curvas';

const FS = `varying vec2 vUv; uniform sampler2D a, b; uniform vec2 dir, res, toma; uniform float eje, fin0, r, reves, sombra; uniform vec3 papel;
vec3 A(vec2 p){ return texture2D(a, p/vec2(1.,1.77778)+.5).rgb; }
void main(){ vec2 p = (gl_FragCoord.xy + toma*.6)/res; p = (p-.5)*vec2(1.,1.77778); float s = dot(p, dir), d = s-eje; vec3 c;
  // fin0 = borde de la hoja en la dirección del rollo ; d < 0: todavía plana ; 0…r: el cilindro ; más allá: el plano nuevo
  vec3 bajo = texture2D(b, p/vec2(1.,1.77778)+.5).rgb;
  float so = exp(-max(0.,d-r*.6)/(r*1.5))*.62*sombra; bajo *= 1.-so;
  if (d >= r) c = bajo;
  else if (d >= 0.) { float f = asin(clamp(d/r,0.,1.)), s1 = eje + r*f, s2 = eje + r*(3.14159265-f);
    if (s2 <= fin0) { vec2 q = p + dir*(s2-s); vec3 re = mix(papel, A(q)*papel, reves); float l = .52+.62*pow(cos(f*.9),1.4); c = re*l; }
    else if (s1 <= fin0) { c = A(p + dir*(s1-s))*(1.-.38*sin(f)); } else c = bajo; }
  else { float s2 = eje + 3.14159265*r - d; if (s2 <= fin0) { vec2 q = p + dir*(s2-s); float k = clamp(-d/(r*2.4),0.,1.); c = mix(papel, A(q)*papel, reves)*mix(1.14, .97, k); } else { c = A(p); float e = s2-fin0; c *= 1.-.46*sombra*exp(-e/(r*.8)); } }
  gl_FragColor = vec4(c, 1.); }`;
// la cámara del motor (sin lente), con su temblor de medio píxel
const camara = (cam: THREE.PerspectiveCamera, c: Cam) => { const fov = c.fov || 28, tan = Math.tan((fov * Math.PI) / 360), d = VH / U / 2 / c.s / tan, o = new THREE.Vector3((c.cx - VW / 2) / U, (VH / 2 - c.cy) / U, 0), n = new THREE.Vector3(0, 0, 1).applyEuler(new THREE.Euler(-(c.pitch || 0) * Math.PI / 180, (c.yaw || 0) * Math.PI / 180, 0, 'YXZ'));
  cam.fov = fov; cam.aspect = VW / VH; cam.near = 0.03; cam.far = 80; cam.position.copy(o).addScaledVector(n, d); cam.up.set(0, 1, 0); cam.lookAt(o); cam.rotateZ(((c.giro || 0) * Math.PI) / 180); cam.updateProjectionMatrix(); cam.projectionMatrix.elements[8] += G.toma.value.x / G.res.value.x; cam.projectionMatrix.elements[9] += G.toma.value.y / G.res.value.y; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert(); cam.updateMatrixWorld(true); };

export type OpHoja = { antes: number; despues: number; angulo?: number; radio?: number; papel?: THREE.ColorRepresentation; reves?: number; curva?: (x: number) => number; sombra?: number };
/** Mete entre `x` e `y` (dos trozos seguidos) la hoja que se enrolla. `tA`/`tB`: el último cuadro de uno y el primero del otro (si el vídeo salta en el corte). */
export const hoja67 = (c: Contexto, x: Trozo, y: Trozo, tA: THREE.Texture[], tB: THREE.Texture[], o: OpHoja, tomas = 16): Trozo => { const corte = y.ini, ini = corte - o.antes, fin = corte + o.despues, an = ((o.angulo ?? 0) * Math.PI) / 180, dir = new THREE.Vector2(Math.cos(an), Math.sin(an)), alc = Math.abs(dir.x) * 0.5 + Math.abs(dir.y) * 0.88889, R = o.radio ?? 0.085;
  let r: THREE.WebGLRenderer | null = null, la: THREE.WebGLRenderTarget | null = null, lb: THREE.WebGLRenderTarget | null = null, i = 0; const cam = new THREE.PerspectiveCamera(), sc = new THREE.Scene();
  const u: Record<string, THREE.IUniform> = { a: { value: null }, b: { value: null }, dir: { value: dir }, res: G.res, toma: G.toma, eje: { value: 9 }, fin0: { value: alc }, r: { value: R }, reves: { value: o.reves ?? 0.1 }, sombra: { value: o.sombra ?? 1 }, papel: { value: new THREE.Color(o.papel || '#F3ECDF') } };
  const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: u, vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy,0.,1.); }', fragmentShader: FS, depthTest: false, depthWrite: false, toneMapped: false })); m.frustumCulled = false; m.onBeforeRender = q => { r = q; }; sc.add(m);
  const pinta = (p: Plano, t: number, rt: THREE.WebGLRenderTarget, k: number) => { p.act?.(t); p.luces?.toma(k % tomas, (k * 7 + 3) % tomas, tomas); camara(cam, p.cam(t)); r!.setRenderTarget(rt); r!.setClearColor((p.escena.background as THREE.Color) || 0, 1); r!.clear(); r!.render(p.escena, cam); };
  const plano: Plano = { escena: sc, cam: () => ({ cx: 540, cy: 960, s: 1 }), obturador: 0.5, act: t => { const e = (o.curva || (q => q))(lim((t - ini) / (fin - ini))); u.eje.value = mez(alc + 0.004, -alc - R - 0.02, e); if (!r) return; const w = G.res.value.x, h = G.res.value.y; la = la || new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: 4 }); lb = lb || new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: 4 });
      const T = [c.tex.persona, c.tex.fondo], v = T.map(q => q.value), pon = (s: (THREE.Texture | null)[]) => T.forEach((q, j) => { q.value = s[j] || v[j]; }), k = i++;
      if (t >= corte) pon(tA); pinta(x.plano, Math.min(t, corte + 0.9), la, k); pon(t < corte ? tB : v); pinta(y.plano, t, lb, k); pon(v); u.a.value = la.texture; u.b.value = lb.texture; }, post: t => (t < corte ? x.plano : y.plano).post?.(t) || {} };
  return { ini, fin, plano }; };
/** Coloca las hojas entre los trozos y recorta los vecinos. */
export const conHojas = (t: Trozo[], h: (Trozo | null)[]) => { const s: Trozo[] = []; t.forEach((x, i) => { const a = h[i - 1], b = h[i]; s.push({ ...x, ini: a ? a.fin : x.ini, fin: b ? b.ini : x.fin }); if (b) s.push(b); }); return s; };
