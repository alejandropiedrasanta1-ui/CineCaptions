// CineCaptions · By Cinema Productions
// montaje/motor.ts — el «cine» del montaje PRO en un solo lienzo WebGL (three.js): cada cuadro es la media de N tomas, y en cada toma se mueven un
// poco el tiempo (desenfoque de movimiento), la lente (profundidad de campo), el píxel (bordes) y las luces (sombra de contacto y luz de estudio
// suaves). La persona recortada, su fondo limpio, los objetos 3D y la letra viven en el mismo espacio: 1 unidad = 1000 px del vídeo de 1080×1920.
import * as THREE from 'three';

// el cuadro de diseño, en px del vídeo (el lado corto, 1080): 9:16 de fábrica; `ponerCuadro` lo cambia ANTES de armar los planos (4:5, 1:1, 16:9)
export let VW = 1080, VH = 1920;
export const U = 1000, ponerCuadro = (w: number, h: number) => { VW = Math.round(w); VH = Math.round(h); };
export const horizontal = () => VW > VH * 1.15;
export type Cam = { cx: number; cy: number; s: number; z?: number; giro?: number; yaw?: number; pitch?: number; fov?: number };
// ajustes de imagen del cuadro entero
export type Post = { destello: number; brillo: number; resplandor: number; umbral: number; vineta: number; grano: number; croma: number; sat: number; contraste: number;
                     fuga: number; fugaPos: number; fugaCol: [THREE.ColorRepresentation, THREE.ColorRepresentation]; tinte: THREE.ColorRepresentation; negro: number };
export const POST: Post = { destello: 0, brillo: 1, resplandor: 0.55, umbral: 0.95, vineta: 0.32, grano: 0.035, croma: 0.0, sat: 1, contraste: 1,
                            fuga: 0, fugaPos: 0.5, fugaCol: ['#FF2DCB', '#D6FF3B'], tinte: '#ffffff', negro: 0 };

export interface Plano {
  escena: THREE.Scene;
  cam: (t: number) => Cam;
  act?: (t: number) => void;                    // coloca todo en el segundo t (se llama en cada toma: ligero)
  cuadro?: (t: number) => void;                 // una vez por cuadro (lo pesado)
  previo?: (t: number) => Promise<void>;        // antes de pintar el cuadro: cargar una imagen, por ejemplo
  apertura?: number | ((t: number) => number);  // radio de la lente (unidades): 0 = todo a foco
  foco?: number | ((t: number) => number);      // z que está a foco (0 = la persona)
  obturador?: number;                           // fracción del cuadro (0,5 = 180°)
  luces?: Estudio;
  post?: (t: number) => Partial<Post>;
  tomas?: number | ((t: number) => number);     // 24 = las de la calidad pedida; más donde la cámara vuela
}

const PHI = [0.6180339887, 0.7548776662, 0.5698402909, 0.4501, 0.8191725134, 0.6710436067];
const orden = (n: number, g: number) => {                                    // una permutación bien repartida de 0…n-1
  const v = Array.from({ length: n }, (_, k) => [((k + 1) * g) % 1, k] as [number, number]).sort((a, b) => a[0] - b[0]);
  const r = new Array<number>(n); v.forEach(([, k], i) => { r[k] = i; }); return r;
};
const disco = (i: number, n: number): [number, number] => { const r = Math.sqrt((i + 0.5) / n), a = i * 2.399963; return [r * Math.cos(a), r * Math.sin(a)]; };
const halton = (i: number, b: number) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };

// lo que comparten todos los materiales propios
export const G = { toma: { value: new THREE.Vector2() }, res: { value: new THREE.Vector2(VW, VH) }, ambiente: { value: null as THREE.Texture | null }, t: { value: 0 } };

// ————— luces de estudio: una caja de luz grande (sombra suave) y una cúpula (luz de cielo con su sombra de contacto) —————
export class Estudio {
  llave = new THREE.DirectionalLight('#ffffff', 2.4);
  cupula = new THREE.DirectionalLight('#ffffff', 1);
  grupo = new THREE.Group();
  constructor(public o: { dir: [number, number, number]; tam?: number; llave?: number; color?: THREE.ColorRepresentation; cielo?: number; arriba?: THREE.ColorRepresentation;
                          abajo?: THREE.ColorRepresentation; centro?: [number, number, number]; radio?: number; mapa?: number; bias?: number; contacto?: number }) {
    for (const l of [this.llave, this.cupula]) {
      l.castShadow = true;
      const m = l === this.llave ? o.mapa || 2048 : Math.round((o.mapa || 2048) / 3);
      l.shadow.mapSize.set(m, m);
      l.shadow.radius = l === this.llave ? 2.5 : 7; if (l !== this.llave) l.shadow.intensity = o.contacto ?? 0.75; const R = o.radio || 2.2, c = l.shadow.camera;
      c.left = -R; c.right = R; c.top = R; c.bottom = -R; c.near = 0.1; c.far = 24;
      l.shadow.normalBias = o.bias ?? 0.006; l.shadow.bias = -0.0004;
      this.grupo.add(l, l.target);
    }
    this.llave.intensity = (o.llave ?? 1) * Math.PI;
    if (o.color) this.llave.color.set(o.color);
  }
  toma(kl: number, kc: number, n: number) {
    const o = this.o, c = new THREE.Vector3(...(o.centro || [0, 0, 0]));
    const d = new THREE.Vector3(...o.dir).normalize(), a = new THREE.Vector3().crossVectors(d, new THREE.Vector3(0, 1, 0.001)).normalize(), b = new THREE.Vector3().crossVectors(a, d);
    const [x, y] = disco(kl, n), r = o.tam ?? 0.35;
    const p = d.clone().addScaledVector(a, x * r).addScaledVector(b, y * r).normalize();
    this.llave.position.copy(c).addScaledVector(p, 11); this.llave.target.position.copy(c);
    // la cúpula: direcciones repartidas por el hemisferio de arriba (con peso de coseno), y algo desde abajo como rebote
    const u = (kc + 0.5) / n, an = kc * 2.399963, sy = Math.sqrt(1 - u), rr = Math.sqrt(u);
    const q = new THREE.Vector3(rr * Math.cos(an), Math.max(0.06, sy), rr * Math.sin(an) * 0.75 + 0.35).normalize();
    this.cupula.position.copy(c).addScaledVector(q, 11); this.cupula.target.position.copy(c);
    this.cupula.color.set(o.abajo || '#ffffff').lerp(new THREE.Color(o.arriba || '#ffffff'), lim01(q.y));
    this.cupula.intensity = (o.cielo ?? 0.8) * Math.PI;
    this.llave.target.updateMatrixWorld(); this.cupula.target.updateMatrixWorld();
  }
}
const lim01 = (x: number) => Math.min(1, Math.max(0, x));

// ————— pases de pantalla —————
const VPANT = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }';
class Pase {
  esc = new THREE.Scene(); cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); mat: THREE.ShaderMaterial;
  constructor(fs: string, uniforms: Record<string, THREE.IUniform>, extra: Partial<THREE.ShaderMaterialParameters> = {}) {
    this.mat = new THREE.ShaderMaterial({ vertexShader: VPANT, fragmentShader: fs, uniforms, depthTest: false, depthWrite: false, toneMapped: false, ...extra });
    const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mat); m.frustumCulled = false; this.esc.add(m);
  }
  a(r: THREE.WebGLRenderer, rt: THREE.WebGLRenderTarget | null, borrar = true) { r.setRenderTarget(rt); if (borrar) r.clear(); r.render(this.esc, this.cam); }
}

const BAJA = `varying vec2 vUv; uniform sampler2D tx; uniform vec2 px; uniform float umbral;
void main(){ vec3 c = vec3(0.); float w = 0.;
  for (int j=-1;j<=1;j++) for (int i=-1;i<=1;i++){ vec2 o = vec2(float(i),float(j)); float k = (i==0?2.:1.)*(j==0?2.:1.);
    vec3 s = min(texture2D(tx, vUv + o*px).rgb, vec3(24.));
    if (umbral > 0.) { float l = max(s.r, max(s.g, s.b)); s *= max(0., l-umbral)/max(l,1e-4); k /= (1. + l*.15); }
    c += s*k; w += k; }
  gl_FragColor = vec4(c/w, 1.); }`;
const SUBE = `varying vec2 vUv; uniform sampler2D tx; uniform sampler2D mas; uniform vec2 px; uniform float peso;
void main(){ vec3 c = vec3(0.); float w = 0.;
  for (int j=-1;j<=1;j++) for (int i=-1;i<=1;i++){ float k = (i==0?2.:1.)*(j==0?2.:1.); c += texture2D(tx, vUv + vec2(float(i),float(j))*px).rgb*k; w += k; }
  gl_FragColor = vec4(texture2D(mas, vUv).rgb + c/w*peso, 1.); }`;
const FINAL = `varying vec2 vUv; uniform sampler2D tx; uniform sampler2D br; uniform vec2 res; uniform float semilla, destello, brillo, resplandor, vineta, grano, croma, sat, contraste, fuga, fugaPos, negro;
uniform vec3 fugaA, fugaB, tinte;
float h(vec2 p){ vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q, q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float gauss(vec2 p){ return (h(p)+h(p+17.3)+h(p+41.7)+h(p+73.1)-2.)*1.2; }
vec3 cv1(vec3 c){ vec3 a = min(c, vec3(.72)); vec3 b = max(c-.72, vec3(0.)); return a + .28*(1.-exp(-b/.28)); }
vec3 curva(vec3 c){                                   // las luces altas se van a blanco SIN cambiar de tono (un rojo muy expuesto no se vuelve naranja)
  float m = max(c.r, max(c.g, c.b)); if (m < .72) return c; vec3 k = c*(cv1(vec3(m)).r/m); float w = smoothstep(1.05, 5., m); return mix(mix(k, cv1(c), .35), vec3(1.), w*.8); }
vec3 srgb(vec3 c){ c = clamp(c,0.,1.); return mix(c*12.92, 1.055*pow(c, vec3(1./2.4))-.055, step(.0031308, c)); }
void main(){
  vec2 d = vUv-.5; vec3 c;
  if (croma > 0.) { vec2 o = d*dot(d,d)*croma; c = vec3(texture2D(tx, vUv+o).r, texture2D(tx, vUv).g, texture2D(tx, vUv-o).b); } else c = texture2D(tx, vUv).rgb;
  vec3 b = texture2D(br, vUv).rgb;
  c += b*resplandor;
  float r = dot(d*vec2(.92,.72), d*vec2(.92,.72)); c *= 1. - vineta*smoothstep(.06,.42,r);
  c *= brillo*tinte;
  if (fuga > 0.) {                                    // la fuga de luz: dos manchas de color que cruzan y queman la película
    float x = vUv.x*.8 + vUv.y*.35, a = exp(-pow((x-fugaPos)/.30,2.)), e = exp(-pow((x-fugaPos+.22)/.42,2.)), n = exp(-pow((x-fugaPos)/.13,2.));
    vec3 f = fugaA*e*2.2 + fugaB*a*1.6 + vec3(1.)*n*2.4; c = c*(1.+fuga*2.*e) + f*fuga; }
  if (destello > 0.) c = c*(1.+destello*3.2) + vec3(destello*(.3+destello*1.1));
  float l = dot(c, vec3(.2126,.7152,.0722)); c = max(vec3(0.), mix(vec3(l), c, sat));
  c = srgb(curva(c));
  c = mix(vec3(.5), c, contraste);
  c *= 1.-negro;
  float L = dot(c, vec3(.3,.6,.1)); vec2 p = floor(vUv*res) ;
  float g = gauss(p + semilla*vec2(37.,17.))*.62 + gauss(floor(p/2.)+semilla*vec2(11.,53.))*.38;
  c += g*grano*(.35+1.1*sqrt(clamp(L,0.,1.))*(1.-.75*L));
  c += (h(p+semilla)-.5)/255.;
  gl_FragColor = vec4(c, 1.); }`;

export class Motor {
  r: THREE.WebGLRenderer; cam = new THREE.PerspectiveCamera(28, VW / VH, 0.02, 60);
  escena: THREE.WebGLRenderTarget; suma: THREE.WebGLRenderTarget; amb: THREE.WebGLRenderTarget; ambBlur: THREE.WebGLRenderTarget; br: THREE.WebGLRenderTarget[] = []; br2: THREE.WebGLRenderTarget[] = [];
  copia: Pase; baja: Pase; sube: Pase; fin: Pase;
  destino: THREE.WebGLRenderTarget | null = null;      // dónde queda el cuadro acabado: el lienzo de la página o, al grabar seguido, una textura (entrega.ts)
  constructor(public lienzo: HTMLCanvasElement, public ancho: number, public alto: number) {
    this.r = new THREE.WebGLRenderer({ canvas: lienzo, antialias: false, alpha: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
    this.r.setPixelRatio(1); this.r.setSize(ancho, alto, false); this.r.autoClear = false; this.r.toneMapping = THREE.NoToneMapping;
    this.r.shadowMap.enabled = true; this.r.shadowMap.type = THREE.PCFShadowMap;
    this.r.getContext().getExtension('EXT_float_blend'); this.r.getContext().getExtension('OES_texture_float_linear');
    const rt = (w: number, h: number, type: THREE.TextureDataType, prof = false, mip = false) => new THREE.WebGLRenderTarget(w, h, { type, depthBuffer: prof, generateMipmaps: mip,
      minFilter: mip ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter, magFilter: THREE.LinearFilter });
    this.escena = rt(ancho, alto, THREE.HalfFloatType, true); this.suma = rt(ancho, alto, THREE.FloatType);
    this.amb = rt(ancho >> 1, alto >> 1, THREE.HalfFloatType, true, true); this.ambBlur = rt(ancho >> 4, alto >> 4, THREE.HalfFloatType);
    for (let i = 1; i <= 7; i++) { this.br.push(rt(Math.max(2, ancho >> i), Math.max(2, alto >> i), THREE.HalfFloatType)); this.br2.push(rt(Math.max(2, ancho >> i), Math.max(2, alto >> i), THREE.HalfFloatType)); }
    this.copia = new Pase('varying vec2 vUv; uniform sampler2D tx; uniform float p; void main(){ vec4 c = texture2D(tx, vUv); gl_FragColor = vec4(min(max(c.rgb,0.),vec3(60.))*p, p); }',
      { tx: { value: null }, p: { value: 1 } }, { transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation });
    this.baja = new Pase(BAJA, { tx: { value: null }, px: { value: new THREE.Vector2() }, umbral: { value: 0 } });
    this.sube = new Pase(SUBE, { tx: { value: null }, mas: { value: null }, px: { value: new THREE.Vector2() }, peso: { value: 1 } });
    const u: Record<string, THREE.IUniform> = { tx: { value: null }, br: { value: null }, res: { value: new THREE.Vector2(ancho, alto) }, semilla: { value: 0 },
      fugaA: { value: new THREE.Color() }, fugaB: { value: new THREE.Color() }, tinte: { value: new THREE.Color() } };
    for (const k of ['destello', 'brillo', 'resplandor', 'vineta', 'grano', 'croma', 'sat', 'contraste', 'fuga', 'fugaPos', 'negro']) u[k] = { value: 0 };
    this.fin = new Pase(FINAL, u);
    G.res.value.set(ancho, alto);
  }
  // la cámara con su lente (lx, ly = punto de la lente; el plano z = foco no se mueve) y el temblor de medio píxel de los bordes
  poner(c: Cam, lx = 0, ly = 0, foco = 0, jx = 0, jy = 0) {
    const cam = this.cam, tan = Math.tan(((c.fov || 28) * Math.PI) / 360), d = VH / U / 2 / c.s / tan;
    const obj = new THREE.Vector3((c.cx - VW / 2) / U, (VH / 2 - c.cy) / U, c.z || 0);          // z = a qué profundidad mira (la escala s vale ahí)
    const dir = new THREE.Vector3(0, 0, 1).applyEuler(new THREE.Euler(-(c.pitch || 0) * Math.PI / 180, (c.yaw || 0) * Math.PI / 180, 0, 'YXZ'));
    cam.fov = c.fov || 28; cam.aspect = VW / VH; cam.near = 0.03; cam.far = 80;
    cam.position.copy(obj).addScaledVector(dir, d); cam.up.set(0, 1, 0); cam.lookAt(obj); cam.rotateZ(((c.giro || 0) * Math.PI) / 180);
    const der = new THREE.Vector3(1, 0, 0).applyQuaternion(cam.quaternion), arr = new THREE.Vector3(0, 1, 0).applyQuaternion(cam.quaternion);
    cam.position.addScaledVector(der, lx).addScaledVector(arr, ly);
    cam.updateProjectionMatrix();
    const f = Math.max(0.1, d - foco + (c.z || 0)), P = cam.projectionMatrix.elements;
    P[8] += -(P[0] * lx) / f + (2 * jx) / this.ancho; P[9] += -(P[5] * ly) / f + (2 * jy) / this.alto;
    cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert(); cam.updateMatrixWorld(true);
  }
  dibujar(p: Plano, rt: THREE.WebGLRenderTarget) { this.r.setRenderTarget(rt); this.r.setClearColor((p.escena.background as THREE.Color) || 0x000000, 1); this.r.clear(); this.r.render(p.escena, this.cam); }
  // el cuadro del segundo t: `planos` = [{plano, peso}] (dos a la vez = fundido repartido entre las tomas)
  pintar(t: number, fps: number, planos: { plano: Plano; peso: number }[], tomas: number, semilla: number) {
    const r = this.r, n = tomas, oT = orden(n, PHI[0]), oL = orden(n, PHI[1]), oC = orden(n, PHI[2]), oB = orden(n, PHI[3]), oK = orden(n, PHI[4]), oP = orden(n, PHI[5]);
    const val = (v: number | ((t: number) => number) | undefined, tt: number, d: number) => (v === undefined ? d : typeof v === 'function' ? v(tt) : v);
    let suma = 0; const total = planos.reduce((a, x) => a + x.peso, 0);
    for (const { plano } of planos) plano.cuadro?.(t);
    // lo que rodea a la persona, borroso: su luz le baña el contorno (y es lo que se ve a través del vidrio)
    { const p = planos[planos.length - 1].plano; G.toma.value.set(0, 0); G.t.value = t; p.act?.(t); p.luces?.toma(0, 0, n); this.poner(p.cam(t));
      const ocultos: THREE.Object3D[] = []; p.escena.traverse(o => { if (o.userData.sinAmbiente && o.visible) { ocultos.push(o); o.visible = false; } });
      G.ambiente.value = null; const sh = r.shadowMap.autoUpdate; this.dibujar(p, this.amb); r.shadowMap.autoUpdate = sh;
      ocultos.forEach(o => { o.visible = true; }); G.ambiente.value = this.amb.texture; }
    r.setRenderTarget(this.suma); r.setClearColor(0, 0); r.clear();
    for (let k = 0; k < n; k++) {
      const u = ((oP[k] + 0.5) / n) * total; let acc = 0, plano = planos[0].plano;
      for (const x of planos) { acc += x.peso; if (u <= acc) { plano = x.plano; break; } }
      const tk = t + ((oT[k] + 0.5) / n - 0.5) * (plano.obturador ?? 0.5) / fps, ap = val(plano.apertura, tk, 0), [lx, ly] = disco(oL[k], n), [bx, by] = disco(oB[k], n);
      G.toma.value.set(bx, by); G.t.value = tk;
      plano.act?.(tk); plano.luces?.toma(oK[k], oC[k], n);
      this.poner(plano.cam(tk), lx * ap, ly * ap, val(plano.foco, tk, 0), halton(k + 1, 2) - 0.5, halton(k + 1, 3) - 0.5);
      this.dibujar(plano, this.escena);
      this.copia.mat.uniforms.tx.value = this.escena.texture; this.copia.mat.uniforms.p.value = 1 / n; this.copia.a(r, this.suma, false); suma++;
    }
    // resplandor: baja y sube por mitades (sin cuadros a la vista)
    const po: Post = { ...POST }; for (const { plano, peso } of planos) { const q = plano.post?.(t) || {}; for (const k in q) { const v = (q as Record<string, unknown>)[k]; (po as unknown as Record<string, unknown>)[k] = typeof v === 'number' && planos.length > 1 ? mezN((POST as unknown as Record<string, number>)[k], v, peso / total) : v; } }
    let src: THREE.Texture = this.suma.texture, w = this.ancho, h = this.alto;
    this.br.forEach((b, i) => { const m = this.baja.mat.uniforms; m.tx.value = src; m.px.value.set(1 / w, 1 / h); m.umbral.value = i === 0 ? po.umbral : 0; this.baja.a(r, b); src = b.texture; w = b.width; h = b.height; });
    let ac = this.br[6].texture;
    for (let i = 5; i >= 0; i--) { const m = this.sube.mat.uniforms; m.tx.value = ac; m.mas.value = this.br[i].texture; m.px.value.set(1 / this.br[i + 1].width, 1 / this.br[i + 1].height); m.peso.value = 0.82; this.sube.a(r, this.br2[i]); ac = this.br2[i].texture; }
    const f = this.fin.mat.uniforms; f.tx.value = this.suma.texture; f.br.value = ac; f.semilla.value = semilla;
    for (const k of ['destello', 'brillo', 'vineta', 'grano', 'croma', 'sat', 'contraste', 'fuga', 'fugaPos', 'negro'] as const) f[k].value = po[k];
    f.resplandor.value = po.resplandor * 0.3; f.fugaA.value.set(po.fugaCol[0]); f.fugaB.value.set(po.fugaCol[1]); f.tinte.value.set(po.tinte);
    this.fin.a(r, this.destino);
    return suma;
  }
}
const mezN = (a: number, b: number, k: number) => a + (b - a) * k;
