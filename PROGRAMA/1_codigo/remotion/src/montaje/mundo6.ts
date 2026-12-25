// CineCaptions · By Cinema Productions
// montaje/mundo6.ts — las piezas del Estilo 6 («revista de lujo»: Instrument Serif alta y fina, papel, tinta y verde de noche): la persona con luz de
// retrato, fotos que son páginas, líneas que se dibujan, hojas que pasan y bodegones de papel, latón y marfil.
import * as THREE from 'three';
import { Cam, G, U, VH, VW } from './motor';
import { enPantalla } from './letras';
import { lim, mez, suave, suave5, sale, tramo } from './curvas';
import { OpRotulo, RUIDO, Rotulo7, lin, tinta } from './mundo7';

export const CREMA = '#F3ECDF', TINTA = '#13211A', VERDE = '#1C3A2D', NOCHE = '#0F211A', LIMA = '#DDF25E', ARCILLA = '#B4503A', LATON = '#B8924E', SALVIA = '#C3CBB4', MARFIL = '#EFE6D3';
export const SERIF6 = "'CCSerif6'", SERIF6I = "'CCSerif6i'";
const VERT = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }`;

// una línea en Instrument Serif: `tam` = px del em, `alta` = cuánto se estira hacia arriba (la del pack es alta)
let med: CanvasRenderingContext2D | null = null;
export const serif6 = (texto: string, tam: number, o: { alta?: number; cursiva?: boolean; aprieta?: number } & Partial<OpRotulo> = {}) => { const m = (med = med || document.createElement('canvas').getContext('2d')!), fu = o.cursiva ? SERIF6I : SERIF6; m.font = `400px ${fu}`; (m as unknown as { letterSpacing: string }).letterSpacing = `${(o.aprieta ?? -0.012) * 400}px`; const an = tinta(m, texto)[1], cap = m.measureText('H').actualBoundingBoxAscent;
  return new Rotulo7(texto, { ancho: (an * tam) / 400, alto: ((cap * tam) / 400) * (o.alta ?? 1.12), gasta: 0, luz: 1, color: TINTA, orden: 20, ...o, fuente: fu, aprieta: o.aprieta ?? -0.012 }); };
export const ancho6 = (t: string, em: number, cur?: boolean) => { const m = (med = med || document.createElement('canvas').getContext('2d')!); m.font = `400px ${cur ? SERIF6I : SERIF6}`; (m as unknown as { letterSpacing: string }).letterSpacing = '-4.8px'; return (tinta(m, t)[1] * em) / 400; };
export const izq = (r: Rotulo7) => r.ancho / 2;              // medio ancho: para alinear por la izquierda

// ————— la persona: retrato de revista (negros mates, piel cálida, el rojo hacia arcilla) —————
export type Marco = [number, number, number, number];         // ventana en px del vídeo: x0, y0 (arriba), x1, y1
export class Persona6 {
  malla: THREE.Mesh; u: Record<string, THREE.IUniform>;
  constructor(tex: { value: THREE.Texture | null }, o: { expo?: number; dir?: [number, number]; lado?: number; canto?: [THREE.ColorRepresentation, number]; marco?: Marco; libre?: boolean; orden?: number; sombra?: boolean; frio?: number } = {}) {
    const M = o.marco || [-9e3, -9e3, 9e3, 9e3];
    this.u = { map: tex, res: G.res, expo: { value: o.expo ?? 1 }, lado: { value: o.lado ?? 0.3 }, dir: { value: new THREE.Vector2(...(o.dir || [-1, 0.5])) }, canto: { value: lin(o.canto?.[0] || '#fff', o.canto?.[1] ?? 0) }, marco: { value: new THREE.Vector4(...M) }, libre: { value: o.libre === false ? 0 : 1 }, opac: { value: 1 }, frio: { value: o.frio ?? 0 } };
    const m = new THREE.ShaderMaterial({ uniforms: this.u, vertexShader: VERT, transparent: true, depthWrite: false, toneMapped: false, fragmentShader: `varying vec2 vUv; uniform sampler2D map; uniform vec2 res, dir; uniform float expo, lado, libre, opac, frio; uniform vec3 canto; uniform vec4 marco; const vec2 T = vec2(${VW}.,${VH}.);
      vec4 cr(vec2 uv){ vec2 p = uv*T-.5, f = fract(p), i = floor(p)+.5; vec2 w0 = f*(-.5+f*(1.-.5*f)), w1 = 1.+f*f*(-2.5+1.5*f), w2 = f*(.5+f*(2.-1.5*f)), w3 = f*f*(-.5+.5*f), w12 = w1+w2; vec2 a = (i-1.)/T, b = (i+w2/w12)/T, c = (i+2.)/T;
        #define L(x,y) textureLod(map, vec2(x,y), 0.)
        return max(vec4(0.), (L(a.x,a.y)*w0.x+L(b.x,a.y)*w12.x+L(c.x,a.y)*w3.x)*w0.y + (L(a.x,b.y)*w0.x+L(b.x,b.y)*w12.x+L(c.x,b.y)*w3.x)*w12.y + (L(a.x,c.y)*w0.x+L(b.x,c.y)*w12.x+L(c.x,c.y)*w3.x)*w3.y); }
      vec3 borde(float e, float l){ vec2 g = vec2(0.); float s = 0.; for (int i=0;i<8;i++){ float a = float(i)*.7853982; vec2 d = vec2(cos(a),sin(a)); float v = textureLod(map, vUv + d*e/T, l).a; g -= d*v; s += v; } return vec3(g/(length(g)+1e-4), clamp(2.-s/4.,0.,1.)); }
      void main(){ vec2 px = vec2(vUv.x, 1.-vUv.y)*T; if (px.x < marco.x || px.x > marco.z || px.y > marco.w || (libre < .5 && px.y < marco.y)) discard;      // (la cabeza puede salirse del marco por arriba)
        vec4 x = cr(vUv); float a = clamp(x.a,0.,1.)*opac; if (a < .004) discard; vec3 o = x.rgb; o = clamp(o + (o-textureLod(map,vUv,1.4).rgb)*.35, 0., 1.);
        float l = dot(o, vec3(.299,.587,.114)); float r = smoothstep(.34,.58,(o.r-max(o.g,o.b))/(o.r+.02));
        vec3 c = mix(vec3(l), o, .86); c = mix(c, vec3(l)*vec3(1.42,.60,.47)+vec3(.05,.0,.0), r*.62);                               // rojo de camisa → arcilla
        vec3 s = c*c*(3.-2.*c); c = mix(c, s, .42); c = c*.955 + vec3(.018,.024,.021); c += vec3(.030,.014,-.018)*l*l; c = mix(c, vec3(dot(c,vec3(.33)))*vec3(.96,1.0,.98), frio);
        vec3 g = borde(40., 4.4), f = borde(6., 1.6); c = pow(max(c,0.), vec3(2.2))*expo; c *= 1. + lado*g.z*dot(g.xy, normalize(dir))*1.35;
        c += canto*pow(max(0.,dot(f.xy,normalize(dir))),1.4)*f.z*f.z*(.12+c*2.);
        gl_FragColor = vec4(c, a); }` });
    this.malla = new THREE.Mesh(new THREE.PlaneGeometry(VW / U, VH / U), m); this.malla.renderOrder = o.orden ?? 100; this.malla.frustumCulled = false; this.malla.userData.sinAmbiente = true;
    if (o.sombra !== false) { this.malla.castShadow = true; m.shadowSide = THREE.DoubleSide; this.malla.customDepthMaterial = new THREE.ShaderMaterial({ uniforms: { map: tex, marco: this.u.marco }, side: THREE.DoubleSide, vertexShader: VERT, fragmentShader: `#include <packing>
        varying vec2 vUv; uniform sampler2D map; uniform vec4 marco; void main(){ vec2 px = vec2(vUv.x,1.-vUv.y)*vec2(${VW}.,${VH}.); if (px.x < marco.x || px.x > marco.z || px.y > marco.w || texture2D(map, vUv).a < .5) discard; gl_FragColor = packDepthToRGBA(gl_FragCoord.z); }` }); }
  }
}
// la foto: el sitio real por una ventana (mismo encuadre que ella), con luz de salvia y su canto de papel
export const foto6 = (tex: { value: THREE.Texture | null }, marco: Marco, o: { borroso?: number; luz?: number; orden?: number; sat?: number } = {}) => { const w = marco[2] - marco[0], h = marco[3] - marco[1], g = new THREE.PlaneGeometry(w / U, h / U), uv = g.attributes.uv as THREE.BufferAttribute; for (let i = 0; i < 4; i++) uv.setXY(i, (marco[0] + uv.getX(i) * w) / VW, 1 - (marco[1] + (1 - uv.getY(i)) * h) / VH);
  const u: Record<string, THREE.IUniform> = { map: tex, toma: G.toma, borroso: { value: o.borroso ?? 5 }, luz: { value: o.luz ?? 1 }, sat: { value: o.sat ?? 0.32 } }, m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: u, vertexShader: VERT, toneMapped: false, transparent: true, fragmentShader: `varying vec2 vUv; uniform sampler2D map; uniform vec2 toma; uniform float borroso, luz, sat;
    void main(){ vec3 c = textureLod(map, vUv + toma*borroso/vec2(${VW}.,${VH}.), max(0.,log2(max(borroso,1.))-1.4)).rgb; float l = dot(c, vec3(.34,.5,.16)); vec3 v = mix(vec3(l), c, sat); v = v*mix(vec3(.80,.90,.80), vec3(1.05,1.02,.92), l); v = mix(v, v*v*(3.-2.*v), .25)*.94+.03; gl_FragColor = vec4(pow(v, vec3(2.2))*luz, 1.); }` }));
  m.position.set(((marco[0] + marco[2]) / 2 - VW / 2) / U, (VH / 2 - (marco[1] + marco[3]) / 2) / U, 0); m.renderOrder = o.orden ?? 10; m.castShadow = true; m.material.shadowSide = THREE.DoubleSide; return { malla: m, u }; };

// ————— papel, telas y materiales —————
export const grano6 = (color: string, fibra = 0.05, r = 1024) => { const c = document.createElement('canvas'); c.width = c.height = r; const k = c.getContext('2d')!; k.fillStyle = '#fff'; k.fillRect(0, 0, r, r); let s = 5; const az = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  for (let i = 0; i < 5200; i++) { const v = az() > 0.5 ? 0 : 255; k.strokeStyle = `rgba(${v},${v},${v},${fibra * az()})`; k.lineWidth = 0.5 + az() * 0.9; const x = az() * r, y = az() * r, a = az() * 6.3, l = 4 + az() * 22; k.beginPath(); k.moveTo(x, y); k.quadraticCurveTo(x + Math.cos(a) * l * 0.5 + az() * 4, y + Math.sin(a) * l * 0.5 + az() * 4, x + Math.cos(a) * l, y + Math.sin(a) * l); k.stroke(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; void color; return t; };
export const papel6 = (color: string, z: number, lado = 6) => { const t = grano6(color); t.repeat.set(lado / 0.9, lado / 0.9); const m = new THREE.Mesh(new THREE.PlaneGeometry(lado, lado), new THREE.MeshLambertMaterial({ color, map: t })); m.position.z = z; m.receiveShadow = true; return m; };
export const mate6 = (color: THREE.ColorRepresentation, o: Partial<THREE.MeshStandardMaterialParameters> = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.6, ...o });
// línea fina: curva o recta que se dibuja (k 0 → 1)
export const trazo6 = (pts: [number, number, number][] | THREE.Curve<THREE.Vector3>, grosor: number, mat: THREE.Material, seg = 120) => { const c = pts instanceof THREE.Curve ? pts : pts.length === 2 ? new THREE.LineCurve3(new THREE.Vector3(...pts[0]), new THREE.Vector3(...pts[1])) : new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p))), n = pts instanceof THREE.Curve || pts.length > 2 ? seg : 1, r = 8;
  const g = new THREE.TubeGeometry(c, n === 1 ? 24 : n, grosor, r), m = new THREE.Mesh(g, mat), tot = g.index!.count, paso = r * 6; m.castShadow = m.receiveShadow = true; return { malla: m, curva: c, k: (v: number) => { const q = Math.round((tot * lim(v)) / paso) * paso; m.visible = q > 0; g.setDrawRange(0, q); } }; };
export const tinta6 = (color: THREE.ColorRepresentation = TINTA) => new THREE.MeshLambertMaterial({ color });
// filete de papel (recto, plano): crece desde un extremo
export const filete6 = (largo: number, grueso: number, color: THREE.ColorRepresentation, orden = 15) => { const g = new THREE.PlaneGeometry(largo / U, grueso / U); g.translate(largo / U / 2, 0, 0); const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: lin(color), transparent: true, depthWrite: false })); m.renderOrder = orden; return { malla: m, k: (v: number) => { m.scale.x = Math.max(0.0001, lim(v)); m.visible = v > 0.001; } }; };

// ————— la hoja que pasa: el final de un plano lo cubre la página siguiente, con la sombra de su canto —————
export const pagina6 = (color: THREE.ColorRepresentation, lado: 1 | -1 = 1) => { const g = new THREE.Group(), hoja = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 2.4), new THREE.MeshBasicMaterial({ color: lin(color), depthTest: false, transparent: true })), so = new THREE.Mesh(new THREE.PlaneGeometry(0.34, 2.4), new THREE.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, vertexShader: VERT, uniforms: { l: { value: lado } }, fragmentShader: 'varying vec2 vUv; uniform float l; void main(){ float x = l > 0. ? vUv.x : 1.-vUv.x; gl_FragColor = vec4(vec3(.01,.02,.015), .42*pow(x,2.6)); }' }));
  const canto = new THREE.Mesh(new THREE.PlaneGeometry(0.003, 2.4), new THREE.MeshBasicMaterial({ color: lin('#ffffff'), transparent: true, opacity: 0.35, depthTest: false })); hoja.position.x = lado * 0.75; so.position.x = -lado * 0.17; canto.position.x = lado * 0.0015; hoja.renderOrder = 902; so.renderOrder = 901; canto.renderOrder = 903; g.add(hoja, so, canto);
  return { grupo: g, poner: (c: Cam, e: number) => { g.visible = e > 0.0005; const p = enPantalla(c, 540 + lado * mez(560, -560, e), 960, 0.1); g.position.set(p.x, p.y, 0.1); g.scale.setScalar(p.k); } }; };

// pegado a la lente: el punto (sx, sy) de la pantalla, aunque la cámara esté girada (letra delante de un bodegón visto de lado)
const EU = new THREE.Euler(), QC = new THREE.Quaternion(), V1 = new THREE.Vector3(), V2 = new THREE.Vector3(), V3 = new THREE.Vector3();
export const aLente = (o: THREE.Object3D, c: Cam, sx: number, sy: number, cerca = 0) => { const tan = Math.tan(((c.fov || 28) * Math.PI) / 360), d = VH / U / 2 / c.s / tan; QC.setFromEuler(EU.set(-(c.pitch || 0) * Math.PI / 180, (c.yaw || 0) * Math.PI / 180, 0, 'YXZ')); V1.set((c.cx - VW / 2) / U, (VH / 2 - c.cy) / U, 0); V2.set(0, 0, d).applyQuaternion(QC).add(V1); V3.set((sx - VW / 2) / U / c.s, (VH / 2 - sy) / U / c.s, 0).applyQuaternion(QC).add(V1); o.position.copy(V3.lerp(V2, cerca)); o.quaternion.copy(QC); o.scale.setScalar((1 - cerca) / c.s); };

// ————— bodegones —————
// la hoja de laurel: textura con sus nervios y relieve
export const hojaBotanica = () => { const W = 1024, H = 2048, hacer = (rel: boolean) => { const c = document.createElement('canvas'); c.width = W; c.height = H; const k = c.getContext('2d')!; if (rel) { k.fillStyle = '#808080'; k.fillRect(0, 0, W, H); } else { const g = k.createLinearGradient(0, 0, W, 0); g.addColorStop(0, '#2C5A3C'); g.addColorStop(0.47, '#3F7550'); g.addColorStop(0.53, '#356848'); g.addColorStop(1, '#234B33'); k.fillStyle = g; k.fillRect(0, 0, W, H); let s = 3; const az = () => { s = (s * 16807) % 2147483647; return s / 2147483647; }; for (let i = 0; i < 9000; i++) { k.fillStyle = `rgba(${az() > 0.5 ? '190,220,150' : '10,40,25'},${0.05 * az()})`; k.beginPath(); k.arc(az() * W, az() * H, 1 + az() * 7, 0, 7); k.fill(); } }
      const tono = (a: number) => (rel ? `rgba(255,255,255,${a})` : `rgba(196,214,150,${a})`); k.lineCap = 'round'; const nervio = (n: number, lado: number) => { const y0 = H * (0.94 - n * 0.082); k.beginPath(); k.moveTo(W / 2, y0); k.bezierCurveTo(W / 2 + lado * W * 0.16, y0 - H * 0.035, W / 2 + lado * W * 0.36, y0 - H * 0.075, W / 2 + lado * W * 0.52, y0 - H * 0.155); k.stroke(); };
      for (let n = 0; n < 11; n++) for (const l of [-1, 1]) { k.strokeStyle = tono(rel ? 0.5 : 0.34); k.lineWidth = 7; nervio(n + (l > 0 ? 0.35 : 0), l); k.strokeStyle = tono(rel ? 0.16 : 0.10); k.lineWidth = 2.4; for (let j = 1; j < 4; j++) nervio(n + (l > 0 ? 0.35 : 0) + j * 0.25, l); }
      k.strokeStyle = tono(rel ? 1 : 0.75); k.lineWidth = 15; k.beginPath(); k.moveTo(W / 2, H); k.lineTo(W / 2, 0); k.stroke(); const t = new THREE.CanvasTexture(c); t.colorSpace = rel ? THREE.NoColorSpace : THREE.SRGBColorSpace; t.anisotropy = 8; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; return t; };
  const nu = 70, nv = 28, L = 0.92, A = 0.40, g = new THREE.PlaneGeometry(1, 1, nv, nu), p = g.attributes.position as THREE.BufferAttribute; for (let i = 0; i < p.count; i++) { const v = ((i % (nv + 1)) / nv) * 2 - 1, u = 1 - Math.floor(i / (nv + 1)) / nu, w = A * Math.pow(Math.sin(Math.PI * Math.pow(Math.min(0.9999, u * 0.985 + 0.004), 0.82)), 0.78) * (1 - 0.18 * u); p.setXYZ(i, v * w * 0.5 + Math.sin(u * 2.6) * 0.035, (u - 0.5) * L, 0.055 + Math.sin(u * Math.PI) * 0.045 + Math.abs(v) * 0.045 * Math.sin(u * 3.0) + Math.sin(u * 19 + v * 2) * 0.004 * Math.abs(v) + u * u * 0.03); } g.computeVertexNormals();
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: hacer(false), bumpMap: hacer(true), bumpScale: 1.6, roughness: 0.46, side: THREE.DoubleSide })); m.castShadow = m.receiveShadow = true; const gr = new THREE.Group(); gr.add(m); const t = trazo6([[0.0, -0.46, 0.055], [-0.006, -0.56, 0.05], [-0.03, -0.66, 0.03]], 0.0065, mate6('#557A48'), 30); gr.add(t.malla); return gr; };
export { lim, mez, suave, suave5, sale, tramo, RUIDO };
