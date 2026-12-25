// CineCaptions · By Cinema Productions
// montaje/recorte_gpu.ts — del cuadro del vídeo y su máscara (la que sea: MODNet o SAM) saca, en la tarjeta y en milisegundos, a la persona con el borde
// afinado por color y sin el color del fondo, y el fondo sin ella. Antes esto lo hacía numpy a 1-6 s por cuadro (scratchpad/montaje/refina.py).
import * as THREE from 'three';

const VS = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }';
// zonas: r = cerca de la persona (el fondo de ahí no se puede creer), g = dentro seguro
const COMUN = `varying vec2 vUv; uniform sampler2D img, mas; uniform vec2 px; float A(vec2 o){ return texture2D(mas, vUv + o*px).r; }
  vec2 zonas(){ float hi = A(vec2(0.)), lo = hi; for (int i=0;i<16;i++){ float a = float(i)*.3926991; vec2 d = vec2(cos(a), sin(a)); hi = max(hi, max(A(d*10.), A(d*5.5))); if (i < 12) lo = min(lo, min(A(d*5.), A(d*2.5))); } return vec2(step(.03, hi), step(.965, lo)); }`;

const BAJA = `varying vec2 vUv; uniform sampler2D tx; uniform vec2 px; void main(){ vec4 c = (texture2D(tx, vUv+px*vec2(-.5,-.5)) + texture2D(tx, vUv+px*vec2(.5,-.5)) + texture2D(tx, vUv+px*vec2(-.5,.5)) + texture2D(tx, vUv+px*vec2(.5,.5)))*.25;
  float a = min(1., c.a*4.); gl_FragColor = c.a > 1e-5 ? vec4(c.rgb*(a/c.a), a) : vec4(0.); }`;
const SUBE = `varying vec2 vUv; uniform sampler2D tx, arriba; void main(){ vec4 c = texture2D(tx, vUv), u = texture2D(arriba, vUv); vec3 v = c.rgb + (u.rgb/max(u.a, 1e-4))*(1.-c.a); gl_FragColor = vec4(v, 1.); }`;
// el fondo REAL sin ella, de montaje_placa.py, colocado en este cuadro y con su luz; a = ahí se ha llegado a ver. hay = 0: no lo hay y nada cambia
const PLACA = `uniform sampler2D pl; uniform vec3 mu, mv, gan; uniform float hay;
  vec4 P(vec2 o){ vec3 q = vec3(vUv + o*px, 1.); vec2 t = vec2(dot(mu, q), dot(mv, q)); vec4 c = texture2D(pl, t); float d = step(0., min(t.x, t.y))*step(max(t.x, t.y), 1.); return vec4(c.rgb*gan, c.a*d*hay); }`;
// la máscara sin los trozos de fondo que se le cuelan (junto a las manos): lo que en unos píxeles a la redonda es igual que la placa no es ella; su interior no se toca
const LIMPIA = `${COMUN} ${PLACA} void main(){ float m = A(vec2(0.)); vec4 c = P(vec2(0.)); float v = c.a, d = 0., n = 0., dentro = m;
    for (int i=0;i<12;i++){ float a = float(i)*.5235988; vec2 u = vec2(cos(a), sin(a)); dentro = min(dentro, min(A(u*30.), A(u*15.))); vec2 o = u*(i%2 == 0 ? 3. : 6.); vec4 q = P(o); vec3 c1 = texture2D(img, vUv + o*px).rgb; float e = length(c1 - q.rgb); v = min(v, q.a);
      for (int j=0;j<6;j++){ float b = float(j)*1.0471976; e = min(e, length(c1 - P(o + vec2(cos(b), sin(b))*2.2).rgb)); } d += e; n += 1.; }      // (perdona un par de píxeles: los bordes de una barandilla nunca casan del todo)
    float x = clamp((d/n - .050)/.060, 0., 1.), igual = (1. - x*x*(3.-2.*x))*v*step(dentro, .965); gl_FragColor = vec4(vec3(m*(1.-igual)), 1.); }`;
// y las rayitas sueltas que queden (bordes de una barandilla), solo donde se conoce el fondo: el pelo de los demás sitios no se toca
const POLVO = `${COMUN} ${PLACA} void main(){ float m = A(vec2(0.)), s = 0., v = P(vec2(0.)).a; for (int i=0;i<12;i++){ float a = float(i)*.5235988; vec2 u = vec2(cos(a), sin(a)); s += A(u*4.) + A(u*8.); }
    float x = clamp((s/24. - .16)/.16, 0., 1.); gl_FragColor = vec4(vec3(m*mix(1., x*x*(3.-2.*x), v)), 1.); }`;
// de dónde sale el relleno: lo que se ve del fondo en este cuadro y, donde ella tapa, la placa (así no se nota dónde acaba una y empieza el otro)
const SIEMBRA = `${COMUN} ${PLACA} uniform float cual; void main(){ vec2 z = zonas(); vec3 c = texture2D(img, vUv).rgb; float w = z.y; if (cual < .5) { w = 1.-z.x; if (hay > 0. && z.x > .5) { vec4 q = P(vec2(0.)); c = q.rgb; w = q.a; } } gl_FragColor = vec4(c*w, w); }`;
const FINO = `${COMUN} ${PLACA} uniform sampler2D pf, pp; uniform float cual, afina; float sst(float a, float b, float x){ float u = clamp((x-a)/(b-a), 0., 1.); return u*u*(3.-2.*u); }
  void main(){ vec2 z = zonas(); vec3 I = texture2D(img, vUv).rgb, B = texture2D(pf, vUv).rgb; if (hay > 0.) { vec4 q = P(vec2(0.)); B = mix(B, q.rgb, q.a); } B = mix(I, B, z.x); if (cual > .5) { gl_FragColor = vec4(B, 1.); return; }
    vec3 F0 = mix(texture2D(pp, vUv).rgb, I, z.y), D = F0-B; float m = A(vec2(0.)), den = dot(D, D), k = dot(I-B, D)/max(den, 1e-4), con = sst(.0120, .0554, den);
    vec3 r = I-B-clamp(k, 0., 1.)*D; float cerca = 0.; for (int i=0;i<8;i++){ float a = float(i)*.7853982; cerca += A(vec2(cos(a), sin(a))*3.); } cerca /= 8.;
    con *= (1.-.8*sst(.086, .235, length(r)))*sst(.02, .16, cerca)*afina; k = clamp((k-.12)/.80, 0., 1.); float al = mix(m, k, con); al = z.y > .5 ? max(al, .999) : z.x < .5 ? 0. : al;
    vec3 F = clamp((I-(1.-al)*B)/max(al, .25), 0., 1.); F = mix(F0, F, sst(.45, .97, al)); if (z.y > .5) F = I; gl_FragColor = vec4(F, al); }`;

export class RecorteGPU {
  esc = new THREE.Scene(); cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); malla: THREE.Mesh; m: Record<string, THREE.ShaderMaterial> = {}; niv: THREE.WebGLRenderTarget[][] = [[], []]; sub: THREE.WebGLRenderTarget[][] = [[], []];
  persona!: THREE.WebGLRenderTarget; fondo!: THREE.WebGLRenderTarget; mascara!: THREE.WebGLRenderTarget; mascara2!: THREE.WebGLRenderTarget; w = 0; h = 0;
  constructor(public r: THREE.WebGLRenderer) {
    const mat = (fs: string, u: string[]) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: fs, uniforms: Object.fromEntries(u.map(k => [k, { value: k === 'px' ? new THREE.Vector2() : k === 'mu' || k === 'mv' || k === 'gan' ? new THREE.Vector3() : k === 'cual' || k === 'afina' || k === 'hay' ? 0 : null }])), depthTest: false, depthWrite: false, toneMapped: false, blending: THREE.NoBlending });
    this.m = { siembra: mat(SIEMBRA, ['img', 'mas', 'px', 'cual', 'pl', 'mu', 'mv', 'gan', 'hay']), polvo: mat(POLVO, ['mas', 'px', 'pl', 'mu', 'mv', 'gan', 'hay']), baja: mat(BAJA, ['tx', 'px']), sube: mat(SUBE, ['tx', 'arriba']), fino: mat(FINO, ['img', 'mas', 'px', 'pf', 'pp', 'cual', 'afina', 'pl', 'mu', 'mv', 'gan', 'hay']), limpia: mat(LIMPIA, ['img', 'mas', 'px', 'pl', 'mu', 'mv', 'gan', 'hay']) };
    this.malla = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.m.baja); this.malla.frustumCulled = false; this.esc.add(this.malla);
  }
  medidas(w: number, h: number) {
    if (w === this.w && h === this.h) return; this.w = w; this.h = h; [...this.niv.flat(), ...this.sub.flat()].forEach(t => t.dispose()); this.niv = [[], []]; this.sub = [[], []];
    const rt = (a: number, b: number, type: THREE.TextureDataType, mip = false) => new THREE.WebGLRenderTarget(a, b, { type, depthBuffer: false, generateMipmaps: mip, minFilter: mip ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter, magFilter: THREE.LinearFilter });
    for (const k of [0, 1]) { let a = w >> 1, b = h >> 1; while (a >= 1 && b >= 1) { this.niv[k].push(rt(a, b, THREE.HalfFloatType)); this.sub[k].push(rt(a, b, THREE.HalfFloatType)); if (a === 1 && b === 1) break; a = Math.max(1, a >> 1); b = Math.max(1, b >> 1); } }
    this.mascara = rt(w, h, THREE.UnsignedByteType); this.mascara2 = rt(w, h, THREE.UnsignedByteType); this.persona = rt(w, h, THREE.UnsignedByteType, true); this.fondo = rt(w, h, THREE.UnsignedByteType, true); this.fondo.texture.wrapS = THREE.MirroredRepeatWrapping;
  }
  pase(m: THREE.ShaderMaterial, u: Record<string, unknown>, rt: THREE.WebGLRenderTarget) { for (const k in u) { const v = u[k]; if (Array.isArray(v)) m.uniforms[k].value.fromArray(v); else m.uniforms[k].value = v; } this.malla.material = m; this.r.setRenderTarget(rt); this.r.render(this.esc, this.cam); }
  // rellena lo que no se sabe a partir de lo de alrededor (bajar y subir por mitades)
  rellena(k: number, img: THREE.Texture, mas: THREE.Texture, pl: Record<string, unknown>) {
    const N = this.niv[k], S = this.sub[k], px = [1 / this.w, 1 / this.h]; this.pase(this.m.siembra, { img, mas, px, cual: k, ...pl }, N[0]);
    for (let i = 1; i < N.length; i++) this.pase(this.m.baja, { tx: N[i - 1].texture, px: [1 / N[i - 1].width, 1 / N[i - 1].height] }, N[i]);
    let up = N[N.length - 1].texture; for (let i = N.length - 2; i >= 0; i--) { this.pase(this.m.sube, { tx: N[i].texture, arriba: up }, S[i]); up = S[i].texture; } return up;
  }
  // placa: {tex, m}: m = [a, b, c, d, e, f] del cuadro a la placa (en uv) y los tres cambios de luz (medios.placa_m[n])
  hacer(img: THREE.Texture, mas: THREE.Texture, afina = 1, placa?: { tex: THREE.Texture; m: number[] }) {
    const i = img.image as { width: number; height: number }; this.medidas(i.width, i.height); const px = [1 / this.w, 1 / this.h], ac = this.r.autoClear; this.r.autoClear = false;
    const pl = placa ? { pl: placa.tex, mu: placa.m.slice(0, 3), mv: placa.m.slice(3, 6), gan: placa.m.slice(6, 9), hay: 1 } : { hay: 0 };
    if (placa) { this.pase(this.m.limpia, { img, mas, px, ...pl }, this.mascara); this.pase(this.m.polvo, { mas: this.mascara.texture, px, ...pl }, this.mascara2); mas = this.mascara2.texture; }
    const pf = this.rellena(0, img, mas, pl), pp = this.rellena(1, img, mas, pl); this.pase(this.m.fino, { img, mas, px, pf, pp, cual: 1, afina, ...pl }, this.fondo); this.pase(this.m.fino, { img, mas, px, pf, pp, cual: 0, afina, ...pl }, this.persona); this.r.setRenderTarget(null); this.r.autoClear = ac;
    return { persona: this.persona.texture, fondo: this.fondo.texture };
  }
}
