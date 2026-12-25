// CineCaptions · By Cinema Productions
// montaje/profundidad.ts — a qué distancia está cada cosa del fondo REAL (mapas de 1_codigo/montaje_prof.py: blanco = cerca, ya sin la persona).
//   FondoProf      el Fondo de siempre con UN uso: 'desenfoque' (lo lejano se va), 'camara' (paralaje suave en planos quietos) o 'luz' (cae con la distancia)
//   tapaPorProf    una palabra u objeto queda detrás de lo que esté más cerca que `distancia`: le recorta el alfa, no pinta nada encima
// No añade pasadas: el desenfoque aprovecha las tomas del motor. Sin mapa (o con fuerza 0) la imagen es la de Fondo, píxel a píxel.
import * as THREE from 'three';
import { G, U, VH, VW } from './motor';
import { Fondo } from './persona';

export type UsoProf = 'desenfoque' | 'camara' | 'luz';
type Tex = { value: THREE.Texture | null };
const cambia = (s: string, de: string, a: string) => { if (s.split(de).length !== 2) throw new Error('profundidad.ts: Fondo ha cambiado, falta «' + de.slice(0, 40) + '»'); return s.replace(de, () => a); };

export class FondoProf extends Fondo {
  p: { prof: Tex; pFoco: { value: number }; pBlur: { value: number }; pCam: { value: THREE.Vector2 }; pLuz: { value: number }; pLejos: { value: THREE.Color }; pCaida: { value: number } };
  // foco: la distancia de la persona (medios.prof_persona); ponlo en cada cuadro con enfoca()
  constructor(tex: Tex, public prof: Tex, o: ConstructorParameters<typeof Fondo>[1] & { foco?: number } = {}) {
    super(tex, o);
    this.p = { prof, pFoco: { value: o.foco ?? 0.87 }, pBlur: { value: 0 }, pCam: { value: new THREE.Vector2() }, pLuz: { value: 0 }, pLejos: { value: new THREE.Color(0.38, 0.47, 0.75) }, pCaida: { value: 2.6 } };
    const m = this.malla.material as THREE.ShaderMaterial; Object.assign(this.u, this.p);
    let f = cambia(m.fragmentShader, 'void main(){', `uniform sampler2D prof; uniform float pFoco, pBlur, pLuz, pCaida; uniform vec2 pCam; uniform vec3 pLejos;
      float cerca(vec2 q){ return textureLod(prof, q, 0.).r; }
      void main(){ vec2 vU = vUv; float bor = borroso, zP = 0.;
        if (pBlur + pLuz + abs(pCam.x) + abs(pCam.y) > 0.) {
          for (int i=0;i<4;i++) vU = vUv + pCam*(cerca(vU)-pFoco);                                   // (lo lejano se corre más que lo cercano)
          zP = cerca(vU); bor += pBlur*clamp(.35 + (abs(zP-pFoco)-.05)/.6, 0., 1.); }`);
    f = cambia(f, 'vec2 uv = vUv + toma*borroso/', 'vec2 uv = vU + toma*bor/');
    f = cambia(f, 'log2(max(borroso,1.))', 'log2(max(bor,1.))');
    f = cambia(f, 'c = grado(c, p);', `c = grado(c, p);
        if (pLuz > 0.) { float g = exp(-pCaida*(max(0., pFoco-zP) + .35*max(0., zP-pFoco))); c = mix(c, c*(g*1.08 + (1.-g)*.34*pLejos), pLuz); }`);
    m.fragmentShader = f; m.uniforms = this.u; m.needsUpdate = true;
  }
  enfoca(d: number | null | undefined) { if (d != null && d >= 0) this.p.pFoco.value = d; }
  // `fuerza` 0..1. En 'camara', dx y dy (−1..1) es hacia dónde se asoma la cámara: que cambien despacio y no pasen de un vaivén por plano
  usa(uso: UsoProf | null, fuerza = 1, dx = 0, dy = 0) {
    const k = this.prof.value ? THREE.MathUtils.clamp(fuerza, 0, 1) : 0;
    this.p.pBlur.value = uso === 'desenfoque' ? 34 * k : 0; this.p.pLuz.value = uso === 'luz' ? k : 0;
    if (uso === 'camara') this.p.pCam.value.set(0.035 * k * dx, 0.035 * k * dy * (VW / VH)); else this.p.pCam.value.set(0, 0);
    const t = this.prof.value; if (t && t.wrapS !== THREE.MirroredRepeatWrapping) { t.wrapS = t.wrapT = THREE.MirroredRepeatWrapping; t.colorSpace = THREE.NoColorSpace; t.needsUpdate = true; }
  }
}

const TAPA = `uniform sampler2D tapaProf; uniform mat3 tapaM; uniform vec2 tapaRes; uniform vec2 tapaD;
  float tapa(){ vec3 q = tapaM*vec3(gl_FragCoord.xy/tapaRes*2.-1., 1.); return tapaD.y <= 0. ? 1. : 1.-smoothstep(tapaD.x-tapaD.y, tapaD.x+tapaD.y, texture2D(tapaProf, q.xy/q.z).r); }\n`;
// Llama una vez por malla, después de crearla. `distancia`: 0 lejos … 1 cerca; entre la del fondo de detrás y la de lo que la tiene que tapar.
export const tapaPorProf = (malla: THREE.Mesh, fondo: Fondo, prof: Tex, distancia: number, blando = 0.035) => {
  const u = { tapaProf: prof, tapaM: { value: new THREE.Matrix3() }, tapaRes: G.res, tapaD: { value: new THREE.Vector2(distancia, blando) } };
  const fin = (s: string) => { const i = s.lastIndexOf('}'); return s.slice(0, i) + ' gl_FragColor.a *= tapa(); ' + s.slice(i); };
  const pon = (m: THREE.Material) => {
    m.transparent = true;
    if (m instanceof THREE.ShaderMaterial) { Object.assign(m.uniforms, u); m.fragmentShader = fin(TAPA + m.fragmentShader); m.needsUpdate = true; return; }
    const antes = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { antes.call(m, s, r); Object.assign(s.uniforms, u); s.fragmentShader = fin(TAPA + s.fragmentShader); };
    const clave = m.customProgramCacheKey(); m.customProgramCacheKey = () => clave + '|tapaPorProf'; m.needsUpdate = true;
  };
  (Array.isArray(malla.material) ? malla.material : [malla.material]).forEach(pon);
  // de la pantalla al fondo: el rayo de cada píxel cortado con su plano (cambia en cada toma: la cámara del motor se mueve)
  const c = new THREE.Vector3(), q = [0, 1, 2].map(() => new THREE.Vector3()), antes = malla.onBeforeRender;
  malla.onBeforeRender = (r, e, cam, ...x) => {
    antes.call(malla, r, e, cam, ...x); c.setFromMatrixPosition(cam.matrixWorld); q[0].set(0, 0, 0.5); q[1].set(1, 0, 0.5); q[2].set(0, 1, 0.5); q.forEach(v => v.unproject(cam).sub(c));
    const f = fondo.malla, h = f.position.z - c.z, w = (f.scale.x * VW) / U, a = (f.scale.y * VH) / U;
    const fila = (g: (v: THREE.Vector3) => number) => [g(q[1]) - g(q[0]), g(q[2]) - g(q[0]), g(q[0])] as const;
    const X = fila(v => (h * v.x + (c.x - f.position.x) * v.z) / w + 0.5 * v.z), Y = fila(v => (h * v.y + (c.y - f.position.y) * v.z) / a + 0.5 * v.z), Z = fila(v => v.z);
    u.tapaM.value.set(...X, ...Y, ...Z); u.tapaD.value.y = prof.value ? blando : 0; (Array.isArray(malla.material) ? malla.material : [malla.material]).forEach(m => { if (m instanceof THREE.ShaderMaterial) m.uniformsNeedUpdate = true; });
  };
  return { distancia: (d: number) => { u.tapaD.value.x = d; } };
};
