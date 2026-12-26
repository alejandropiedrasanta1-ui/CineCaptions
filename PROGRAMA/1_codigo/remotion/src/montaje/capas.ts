// CineCaptions · By Cinema Productions
// montaje/capas.ts — el mismo cuadro del motor, separado en CAPAS con transparencia para retocarlo en Premiere o DaVinci. Cada capa es lo que cambia
// la imagen al añadirla (sombras y resplandor incluidos), así que apiladas en orden vuelven a dar el vídeo final. Una columna por capa.
import * as THREE from 'three';
import { G, Motor, Plano, Post, POST } from './motor';

export type Capa = 'fondo' | 'detras' | 'persona' | 'motions' | 'textos' | 'acabado';
export const CAPAS: Capa[] = ['fondo', 'detras', 'persona', 'motions', 'textos', 'acabado'];              // = V2 … V7
// Dónde va cada objeto: `userData.capa` (en él o en un grupo que lo contenga; texto o función si cambia con el tiempo) y, si no hay, por lo que es.
// `escena.userData.entero = true`: el plano 3D no se separa (todo a «motions», ella incluida; los textos de delante, aparte).
// `escena.userData.corte = z`: lo marcado con userData.capa = 'partido' (materiales de three.js) va a «fondo» por detrás de z y a «motions» por delante.
const esLetra = (o: THREE.Object3D) => { const m = (o as THREE.Mesh).material as THREE.ShaderMaterial | undefined; return !!m && !Array.isArray(m) && !!m.uniforms?.brasa; };
// también por el nombre de su pista, como las llaman los estilos 4 y 5
const PISTAS: Record<string, string> = { V2: 'fondo', V3: 'detras', V4: 'persona', V5: 'motions', V6: 'textos', V7: 'acabado' };
const capaDe = (o: THREE.Object3D, entero: boolean): string => {
  for (let p: THREE.Object3D | null = o; p; p = p.parent) { const c = p.userData.capa; if (c) { const q = typeof c === 'function' ? c() : c; return PISTAS[q] || q; } }
  if (esLetra(o) && o.renderOrder >= 100) return 'textos';
  if (entero) return 'motions';
  if (o.userData.sinAmbiente && o.renderOrder >= 90) return 'persona';
  return o.renderOrder > 100 ? 'motions' : esLetra(o) ? 'detras' : 'fondo';
};
const VP = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }';
const pase = (fs: string, uniforms: Record<string, THREE.IUniform>, extra: Partial<THREE.ShaderMaterialParameters> = {}) => {
  const e = new THREE.Scene(), m = new THREE.ShaderMaterial({ vertexShader: VP, fragmentShader: fs, uniforms, depthTest: false, depthWrite: false, toneMapped: false, blending: THREE.NoBlending, ...extra }), q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m);
  q.frustumCulled = false; e.add(q); const c = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); return { u: uniforms, a: (r: THREE.WebGLRenderer, rt: THREE.WebGLRenderTarget | null) => { r.setRenderTarget(rt); r.render(e, c); } }; };
// de «antes» y «después» sale la capa: el alfa más pequeño que lo explica (o lo que de verdad tapa) y su color
const SOLO = `varying vec2 vUv; uniform sampler2D antes, luego, tapa; uniform float base, conTapa;
void main(){ vec2 u = vec2(vUv.x, 1.-vUv.y); vec3 b = clamp(texture2D(luego, u).rgb, 0., 1.); if (base > .5) { gl_FragColor = vec4(b, 1.); return; }
  vec3 a = clamp(texture2D(antes, u).rgb, 0., 1.), d = b-a, m = mix(-d/max(a, vec3(1e-4)), d/max(1.-a, vec3(1e-4)), step(0., d)); float x = max(m.r, max(m.g, m.b)), dm = max(abs(d.r), max(abs(d.g), abs(d.b)));
  x = clamp(x*1.004, 0., 1.)*smoothstep(.0012, .0045, dm); float k = conTapa > .5 ? clamp(texture2D(tapa, u).r, 0., 1.) : 0.; k = k > .996 ? 1. : k < .004 ? 0. : k; float al = max(x, k);
  gl_FragColor = al < .002 ? vec4(0.) : vec4(clamp(a + d/al, 0., 1.), al); }`;
const PHI = [0.6180339887, 0.7548776662, 0.5698402909, 0.4501, 0.8191725134, 0.6710436067];
const orden = (n: number, g: number) => { const v = Array.from({ length: n }, (_, k) => [((k + 1) * g) % 1, k] as [number, number]).sort((a, b) => a[0] - b[0]); const r = new Array<number>(n); v.forEach(([, k], i) => { r[k] = i; }); return r; };
const disco = (i: number, n: number): [number, number] => { const r = Math.sqrt((i + 0.5) / n), a = i * 2.399963; return [r * Math.cos(a), r * Math.sin(a)]; };
const halton = (i: number, b: number) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
const val = (v: number | ((t: number) => number) | undefined, tt: number, d: number) => (v === undefined ? d : typeof v === 'function' ? v(tt) : v);
const PARTIDO = 10, bit = (i: number) => 2 << i, TODO = 0xffffffff | 0;

export class MotorCapas {
  suma: THREE.WebGLRenderTarget[] = []; tapa: THREE.WebGLRenderTarget[] = []; vis: THREE.WebGLRenderTarget[] = []; sal: THREE.WebGLRenderTarget; buf: Uint8Array;
  masAlfa: ReturnType<typeof pase>; solo: ReturnType<typeof pase>; corta = new THREE.Plane(new THREE.Vector3(0, 0, -1), 0);
  constructor(public m: Motor, public lista: Capa[]) {
    const rt = (type: THREE.TextureDataType) => new THREE.WebGLRenderTarget(m.ancho, m.alto, { type, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }), n = lista.filter(c => c !== 'acabado').length;
    for (let i = 0; i < n; i++) { this.suma.push(rt(THREE.FloatType)); this.tapa.push(rt(THREE.FloatType)); this.vis.push(rt(THREE.HalfFloatType)); } this.vis.push(rt(THREE.HalfFloatType));
    this.sal = rt(THREE.UnsignedByteType); this.buf = new Uint8Array(m.ancho * m.alto * 4);
    this.masAlfa = pase('varying vec2 vUv; uniform sampler2D tx; uniform float p; void main(){ gl_FragColor = vec4(vec3(clamp(texture2D(tx, vUv).a, 0., 1.)*p), p); }', { tx: { value: null }, p: { value: 1 } },
      { transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation });
    this.solo = pase(SOLO, { antes: { value: null }, luego: { value: null }, tapa: { value: null }, base: { value: 0 }, conTapa: { value: 0 } });
  }
  // cada objeto a su capa (`layers`, bits 1…6); las luces, a todas. Lo de una capa que no se pide baja a la de debajo
  repartir(p: Plano) {
    const ent = !!p.escena.userData.entero, donde = (c: string) => { for (let j = CAPAS.indexOf(c as Capa); j >= 0; j--) { const i = this.lista.indexOf(CAPAS[j]); if (i >= 0) return i; } return 0; };
    p.escena.traverse(o => { if ((o as THREE.Light).isLight) { o.layers.enableAll(); return; } if (!(o as THREE.Mesh).isMesh && !(o as THREE.Points).isPoints && !(o as THREE.Line).isLine) return;
      const c = capaDe(o, ent); if (c === 'partido') o.layers.set(PARTIDO); else o.layers.set(donde(c) + 1); });
  }
  mascara(p: Plano, mk: number) { this.m.cam.layers.mask = mk; p.escena.traverse(o => { const c = o as unknown as { isReflector?: boolean; getReflectionCamera?: (x: THREE.Camera) => THREE.Camera }; if (c.isReflector && c.getReflectionCamera) c.getReflectionCamera(this.m.cam).layers.mask = mk; }); }
  cortar(z: number | null, delante = false) { if (z === null) { this.m.r.clippingPlanes = []; return; } this.corta.normal.set(0, 0, delante ? 1 : -1); this.corta.constant = delante ? -z : z; this.m.r.clippingPlanes = [this.corta]; }
  pintar(t: number, fps: number, planos: { plano: Plano; peso: number }[], tomas: number, semilla: number, lienzos: CanvasRenderingContext2D[], da?: (rt: THREE.WebGLRenderTarget, columna: number) => void) {
    const m = this.m, r = m.r, n = tomas, K = this.suma.length, [oT, oL, oC, oB, oK, oP] = PHI.map(g => orden(n, g)), total = planos.reduce((a, x) => a + x.peso, 0), iMot = this.lista.indexOf('motions');
    for (const { plano } of planos) plano.cuadro?.(t);
    { const p = planos[planos.length - 1].plano; G.toma.value.set(0, 0); G.t.value = t; for (const x of planos) { x.plano.act?.(t); this.repartir(x.plano); } p.act?.(t); p.luces?.toma(0, 0, n); m.poner(p.cam(t));
      const oc: THREE.Object3D[] = []; p.escena.traverse(o => { if (o.userData.sinAmbiente && o.visible) { oc.push(o); o.visible = false; } }); G.ambiente.value = null; this.mascara(p, TODO); m.dibujar(p, m.amb); oc.forEach(o => { o.visible = true; }); G.ambiente.value = m.amb.texture; }
    for (const x of [...this.suma, ...this.tapa]) { r.setRenderTarget(x); r.setClearColor(0, 0); r.clear(); }
    for (let k = 0; k < n; k++) {
      const u = ((oP[k] + 0.5) / n) * total; let acc = 0, plano = planos[0].plano; for (const x of planos) { acc += x.peso; if (u <= acc) { plano = x.plano; break; } }
      const tk = t + ((oT[k] + 0.5) / n - 0.5) * (plano.obturador ?? 0.5) / fps, ap = val(plano.apertura, tk, 0), [lx, ly] = disco(oL[k], n), [bx, by] = disco(oB[k], n), z = plano.escena.userData.corte as number | undefined, part = z !== undefined ? 1 << PARTIDO : 0;
      G.toma.value.set(bx, by); G.t.value = tk; plano.act?.(tk); plano.luces?.toma(oK[k], oC[k], n); m.poner(plano.cam(tk), lx * ap, ly * ap, val(plano.foco, tk, 0), halton(k + 1, 2) - 0.5, halton(k + 1, 3) - 0.5);
      const fo = plano.escena.background, sumadas: THREE.Object3D[] = []; plano.escena.traverse(o => { const q = (o as THREE.Mesh).material as THREE.Material; if (q && !Array.isArray(q) && q.blending === THREE.AdditiveBlending && o.visible) sumadas.push(o); });
      let mk = 0;
      for (let i = 0; i < K; i++) {
        const antes = mk; mk |= bit(i); const detras = part && (iMot < 0 || i < iMot);
        this.cortar(detras ? z! : null); this.mascara(plano, mk | part); m.dibujar(plano, m.escena);                                                    // acumulado hasta esta capa
        m.copia.mat.uniforms.tx.value = m.escena.texture; m.copia.mat.uniforms.p.value = 1 / n; m.copia.a(r, this.suma[i], false);
        if (!i) continue;
        // lo que tapa de verdad: la profundidad de lo de abajo y, encima, solo esta capa (sin luces sumadas)
        plano.escena.background = null; r.shadowMap.autoUpdate = false; r.setRenderTarget(m.escena); r.setClearColor(0, 0); r.clear();
        this.cortar(part && i <= iMot ? z! : null); this.mascara(plano, antes | part); r.render(plano.escena, m.cam); r.clear(true, false, false);
        const mio = part && i === iMot; this.cortar(mio ? z! : null, true); this.mascara(plano, bit(i) | (mio ? part : 0)); sumadas.forEach(o => { o.visible = false; });
        r.setRenderTarget(m.escena); r.render(plano.escena, m.cam); sumadas.forEach(o => { o.visible = true; }); this.cortar(null); plano.escena.background = fo; r.shadowMap.autoUpdate = true;
        this.masAlfa.u.tx.value = m.escena.texture; this.masAlfa.u.p.value = 1 / n; this.masAlfa.a(r, this.tapa[i]);
      }
    }
    const po: Post = { ...POST }; for (const { plano, peso } of planos) { const q = plano.post?.(t) || {}; for (const k in q) { const v = (q as Record<string, unknown>)[k], b = (POST as unknown as Record<string, number>)[k]; (po as unknown as Record<string, unknown>)[k] = typeof v === 'number' && planos.length > 1 ? b + (v - b) * (peso / total) : v; } }
    const LIMPIO: Partial<Post> = { destello: 0, vineta: 0, grano: 0, croma: 0, fuga: 0, negro: 0 };
    for (let i = 0; i <= K; i++) this.acabar(this.suma[Math.min(i, K - 1)].texture, i < K ? { ...po, ...LIMPIO } : { ...po, grano: 0 }, semilla, this.vis[i]);
    this.lista.forEach((c, j) => {
      const s = this.solo.u, i = c === 'acabado' ? K : j; s.base.value = i === 0 ? 1 : 0; s.antes.value = i ? this.vis[i - 1].texture : null; s.luego.value = this.vis[i].texture; s.conTapa.value = i > 0 && i < K ? 1 : 0; s.tapa.value = i > 0 && i < K ? this.tapa[i].texture : null;
      this.solo.a(r, this.sal); if (da) { da(this.sal, j); return; } r.readRenderTargetPixels(this.sal, 0, 0, m.ancho, m.alto, this.buf); lienzos[j].putImageData(new ImageData(new Uint8ClampedArray(this.buf), m.ancho, m.alto), 0, 0); });
    m.cam.layers.mask = TODO;
  }
  // resplandor y color del motor, sobre un acumulado cualquiera
  acabar(tx: THREE.Texture, po: Post, semilla: number, rt: THREE.WebGLRenderTarget) {
    const m = this.m, r = m.r; let src = tx, w = m.ancho, h = m.alto;
    m.br.forEach((b, i) => { const u = m.baja.mat.uniforms; u.tx.value = src; u.px.value.set(1 / w, 1 / h); u.umbral.value = i === 0 ? po.umbral : 0; m.baja.a(r, b); src = b.texture; w = b.width; h = b.height; });
    let ac = m.br[6].texture; for (let i = 5; i >= 0; i--) { const u = m.sube.mat.uniforms; u.tx.value = ac; u.mas.value = m.br[i].texture; u.px.value.set(1 / m.br[i + 1].width, 1 / m.br[i + 1].height); u.peso.value = 0.82; m.sube.a(r, m.br2[i]); ac = m.br2[i].texture; }
    const f = m.fin.mat.uniforms; f.tx.value = tx; f.br.value = ac; f.semilla.value = semilla; for (const k of ['destello', 'brillo', 'vineta', 'grano', 'croma', 'sat', 'contraste', 'fuga', 'fugaPos', 'negro'] as const) f[k].value = po[k];
    f.resplandor.value = po.resplandor * 0.3; f.fugaA.value.set(po.fugaCol[0]); f.fugaB.value.set(po.fugaCol[1]); f.tinte.value.set(po.tinte); m.fin.a(r, rt);
  }
}
