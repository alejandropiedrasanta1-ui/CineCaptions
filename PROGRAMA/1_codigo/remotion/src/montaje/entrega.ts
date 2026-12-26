// CineCaptions · By Cinema Productions
// montaje/entrega.ts — los cuadros, de la tarjeta al programa (montaje_directo.py) sin esperar a cada uno: mientras uno viaja, el siguiente ya se pinta.
// El vídeo final sale ya en YUV 4:2:0 (lo que pide el H.264): pesa la tercera parte y Python no tiene que convertirlo. Las capas, en RGBA (llevan alfa).
// Leer de la tarjeta «a la espera» (readPixels sobre un búfer suyo y una señal de que acabó) no para el dibujo; leer directamente, sí.
import * as THREE from 'three';
import { Ayudantes } from './ayudantes';

const VP = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }';
// BT.709 de rango limitado. Cada píxel de salida lleva cuatro bytes seguidos: primero la luz (alto filas), luego U y V enteras, como las lee ffmpeg (yuv420p).
// El color va a la mitad: media de dos filas y, a lo ancho, 1-2-1 sobre la columna par (donde el H.264 dice que está)
const I420 = `uniform sampler2D tx; uniform ivec2 tam;
vec3 px(int x, int y){ return texelFetch(tx, ivec2(clamp(x, 0, tam.x-1), tam.y-1-clamp(y, 0, tam.y-1)), 0).rgb; }
float luz(vec3 c){ return dot(c, vec3(.2126, .7152, .0722)); }
float byte_(int x, int y){
  if (y < tam.y) return (16. + 219.*luz(px(x, y)))/255.;
  int i = (y-tam.y)*tam.x + x, w = tam.x/2, n = w*(tam.y/2); bool v = i >= n; if (v) i -= n; int cx = 2*(i % w), cy = 2*(i / w);
  vec3 c = (px(cx-1, cy) + 2.*px(cx, cy) + px(cx+1, cy) + px(cx-1, cy+1) + 2.*px(cx, cy+1) + px(cx+1, cy+1))/8.; float l = luz(c);
  return (128. + 224.*(v ? (c.r-l)/1.5748 : (c.b-l)/1.8556))/255.; }
void main(){ ivec2 p = ivec2(gl_FragCoord.xy); int x = p.x*4; gl_FragColor = vec4(byte_(x, p.y), byte_(x+1, p.y), byte_(x+2, p.y), byte_(x+3, p.y)); }`;

type Hueco = { pbo: WebGLBuffer; b: Uint8Array };
let canal: MessageChannel | null = null; const esperan: (() => void)[] = [];      // (se abre al usarlo y no al cargar el módulo: un canal abierto no deja terminar a Node, y las pruebas en seco se quedaban esperando)
/** Deja pasar lo que esté esperando en la página (lo que llega por la red, las señales de la tarjeta) y sigue enseguida. */
export const cede = () => new Promise<void>(ok => {
  if (typeof MessageChannel === 'undefined') { setTimeout(ok, 0); return; }
  if (!canal) { canal = new MessageChannel(); canal.port1.onmessage = () => esperan.shift()?.(); }
  esperan.push(ok); canal.port2.postMessage(0); });

export class Entrega {
  salida: THREE.WebGLRenderTarget; yuv: boolean; error: unknown = null;
  private gl: WebGL2RenderingContext; private pq?: THREE.WebGLRenderTarget; private esc = new THREE.Scene(); private cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); private mat: THREE.ShaderMaterial;
  private libres: Hueco[] = []; private viajan = new Set<Promise<void>>(); private hilo = new Ayudantes(1);
  constructor(private r: THREE.WebGLRenderer, private W: number, private H: number, private url: string, private tope = 4) {
    this.gl = r.getContext() as WebGL2RenderingContext; this.yuv = W % 4 === 0 && H % 2 === 0;
    const rt = (w: number, h: number) => new THREE.WebGLRenderTarget(w, h, { type: THREE.UnsignedByteType, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    this.salida = rt(W, H); if (this.yuv) this.pq = rt(W / 4, H * 3 / 2);
    this.mat = new THREE.ShaderMaterial({ vertexShader: VP, fragmentShader: I420, uniforms: { tx: { value: this.salida.texture }, tam: { value: new THREE.Vector2(W, H) } }, depthTest: false, depthWrite: false, toneMapped: false, blending: THREE.NoBlending });
    const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mat); m.frustumCulled = false; this.esc.add(m);
  }
  /** El cuadro n, ya pintado en `salida`. */
  async video(n: number) {
    if (!this.yuv) return this.lee(this.salida, this.W, this.H, `n=${n}&c=0&v=1`);
    this.r.setRenderTarget(this.pq!); this.r.render(this.esc, this.cam); return this.lee(this.pq!, this.W / 4, this.H * 3 / 2, `n=${n}&c=0&f=yuv`);
  }
  /** Una capa (columna c) del cuadro n. */
  capa(rt: THREE.WebGLRenderTarget, n: number, c: number) { return this.lee(rt, this.W, this.H, `n=${n}&c=${c}&v=0`); }
  private async lee(rt: THREE.WebGLRenderTarget, w: number, h: number, q: string) {
    const gl = this.gl; let hu = this.libres.pop(); if (!hu) { hu = { pbo: gl.createBuffer()!, b: new Uint8Array(w * h * 4) }; gl.bindBuffer(gl.PIXEL_PACK_BUFFER, hu.pbo); gl.bufferData(gl.PIXEL_PACK_BUFFER, hu.b.length, gl.STREAM_READ); } else gl.bindBuffer(gl.PIXEL_PACK_BUFFER, hu.pbo);
    this.r.setRenderTarget(rt); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, 0); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); const s = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0)!; gl.flush(); this.r.setRenderTarget(null);
    const viaje: Promise<void> = this.lleva(hu, s, q).catch(e => { this.error = this.error || e; }).finally(() => { this.viajan.delete(viaje); }); this.viajan.add(viaje);
    while (this.viajan.size >= this.tope && !this.error) await Promise.race(this.viajan);
    if (this.error) throw this.error;
  }
  private async lleva(hu: Hueco, s: WebGLSync, q: string) {
    const gl = this.gl; for (let i = 0; ; i++) { const e = gl.clientWaitSync(s, 0, 0); if (e === gl.ALREADY_SIGNALED || e === gl.CONDITION_SATISFIED) break; if (e === gl.WAIT_FAILED || gl.isContextLost()) throw new Error('la tarjeta dejó de contestar (GL)'); await new Promise(ok => setTimeout(ok, i < 200 ? 1 : 15)); }
    gl.deleteSync(s); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, hu.pbo); gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, hu.b); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    hu.b = await this.hilo.manda(`${this.url}?${q}`, hu.b).catch(e => { throw new Error('entrega directa: ' + (e?.message || e)); }); this.libres.push(hu);
  }
  async acaba() { while (this.viajan.size) await Promise.all(this.viajan); if (this.error) throw this.error; }
}
