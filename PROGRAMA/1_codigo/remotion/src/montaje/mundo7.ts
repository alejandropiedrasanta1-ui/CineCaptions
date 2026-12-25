// CineCaptions · By Cinema Productions
// montaje/mundo7.ts — las piezas del Estilo 7 («cartel de cine»: Anton, negro, rojo y blanco): la persona en blanco y negro donde SOLO vive el rojo,
// rótulos que llenan su caja, captions de golpe, humo con luz dura y objetos de cartel (engranaje, planta, libros, losetas).
import * as THREE from 'three';
import { Cam, G, U, VH, VW } from './motor';
import { enPantalla } from './letras';
import { lim, mez, suave } from './curvas';

let med: CanvasRenderingContext2D | null = null;
export const ROJO = '#E2061F', NEGRO = '#070607', HUESO = '#F1ECE4', BLANCO = '#FFFFFF';
export const FUENTE7 = "'CCAnton7','Cond',Impact,'Arial Narrow','Yu Gothic UI','Hiragino Sans','Malgun Gothic','Microsoft YaHei',sans-serif";      // (con reserva para lo que Anton no tiene: cirílico, griego, japonés…)
/** Lo que ocupa de verdad un texto (con la tinta, no con el avance): [lo que sale por la izquierda, el ancho]. */
export const tinta = (m: CanvasRenderingContext2D, t: string): [number, number] => { const q = m.measureText(t), i = q.actualBoundingBoxLeft ?? 0; return [i, Math.max(1, (q.actualBoundingBoxRight ?? q.width) + i)]; };
/** Ancho natural (a 400 px) de un texto en Anton: para partir una palabra en dos mitades que casan. */
export const mide7 = (t: string) => { const m = (med = med || document.createElement('canvas').getContext('2d')!); m.font = `400px ${FUENTE7}`; (m as unknown as { letterSpacing: string }).letterSpacing = '-2px'; return tinta(m, t)[1]; };
export const lin = (c: THREE.ColorRepresentation, k = 1) => new THREE.Color(c).multiplyScalar(k);
export const RUIDO = `float h1(vec2 p){ vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q, q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h1(i),h1(i+vec2(1.,0.)),f.x), mix(h1(i+vec2(0.,1.)),h1(i+vec2(1.,1.)),f.x), f.y); }
float fbm(vec2 p){ float a = .5, s = 0.; for (int i=0;i<5;i++){ s += a*vn(p); p = mat2(1.6,1.2,-1.2,1.6)*p + 3.1; a *= .5; } return s; }`;
const VERT = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }`;

// ————— la persona: plata y rojo —————
export class Persona7 {
  malla: THREE.Mesh; u: Record<string, THREE.IUniform>;
  constructor(tex: { value: THREE.Texture | null }, o: { expo?: number; contraste?: number; rojo?: number; lado?: number; dir?: [number, number]; cae?: [number, number]; canto?: [THREE.ColorRepresentation, number]; canto2?: [THREE.ColorRepresentation, number];
              dir2?: [number, number]; tinta?: number; silueta?: number; sombra?: boolean; orden?: number; piso?: number } = {}) {
    this.u = { map: tex, res: G.res, expo: { value: o.expo ?? 1 }, contraste: { value: o.contraste ?? 0.75 }, rojo: { value: o.rojo ?? 1 }, lado: { value: o.lado ?? 0.35 }, dir: { value: new THREE.Vector2(...(o.dir || [-1, 0.5])) }, dir2: { value: new THREE.Vector2(...(o.dir2 || [1, 0.3])) },
      cae: { value: new THREE.Vector2(...(o.cae || [2, 3])) }, canto: { value: lin(o.canto?.[0] || '#fff', o.canto?.[1] ?? 0) }, canto2: { value: lin(o.canto2?.[0] || '#fff', o.canto2?.[1] ?? 0) }, tinta: { value: o.tinta ?? 0 }, silueta: { value: o.silueta ?? 0 }, piso: { value: o.piso ?? 0.012 },
      opac: { value: 1 }, colR: { value: lin(ROJO) } };
    const m = new THREE.ShaderMaterial({ uniforms: this.u, vertexShader: VERT, transparent: true, depthWrite: false, toneMapped: false, fragmentShader: `varying vec2 vUv; uniform sampler2D map; uniform vec2 res, dir, dir2, cae; uniform float expo, contraste, rojo, lado, tinta, silueta, piso, opac; uniform vec3 canto, canto2, colR;
      const vec2 T = vec2(${VW}.,${VH}.);
      vec4 cr(vec2 uv){ vec2 p = uv*T-.5, f = fract(p), i = floor(p)+.5; vec2 w0 = f*(-.5+f*(1.-.5*f)), w1 = 1.+f*f*(-2.5+1.5*f), w2 = f*(.5+f*(2.-1.5*f)), w3 = f*f*(-.5+.5*f), w12 = w1+w2; vec2 a = (i-1.)/T, b = (i+w2/w12)/T, c = (i+2.)/T;
        #define L(x,y) textureLod(map, vec2(x,y), 0.)
        return max(vec4(0.), (L(a.x,a.y)*w0.x+L(b.x,a.y)*w12.x+L(c.x,a.y)*w3.x)*w0.y + (L(a.x,b.y)*w0.x+L(b.x,b.y)*w12.x+L(c.x,b.y)*w3.x)*w12.y + (L(a.x,c.y)*w0.x+L(b.x,c.y)*w12.x+L(c.x,c.y)*w3.x)*w3.y); }
      float A(vec2 o, float l){ return textureLod(map, vUv + o/T, l).a; }
      vec3 borde(float e, float l){ vec2 g = vec2(0.); float s = 0.; for (int i=0;i<8;i++){ float a = float(i)*.7853982; vec2 d = vec2(cos(a),sin(a)); float v = A(d*e, l); g -= d*v; s += v; } return vec3(g/(length(g)+1e-4), clamp(2.-s/4.,0.,1.)); }
      void main(){ vec4 x = cr(vUv); float a = clamp(x.a,0.,1.)*opac; if (a < .004) discard;
        vec3 o = x.rgb, d1 = textureLod(map, vUv, 1.3).rgb, d3 = textureLod(map, vUv, 3.6).rgb; o = clamp(o + (o-d1)*.40 + (d1-d3)*.22, 0., 1.);
        vec3 q = mix(d1, o, .4); float m = max(q.g, q.b), r = smoothstep(.40,.58,(q.r-m)/(q.r+.02))*smoothstep(.10,.24,q.r)*rojo;
        float l = dot(o, vec3(.42,.46,.12)); float s = l*l*(3.-2.*l); l = mix(l, s, contraste); l = mix(l, smoothstep(.20,.62,l)*.96, tinta);
        vec3 f = borde(6., 1.6), g = borde(40., 4.4), n = vec3(g.xy, 0.);
        float luz = 1. + lado*g.z*dot(g.xy, normalize(dir))*1.5;                          // la luz dura viene de un lado: el otro cae
        float v = pow(max(l,0.), 2.05)*luz*expo + piso;
        float lr = dot(o, vec3(.55,.3,.15)); vec3 cr7 = mix(colR*(.10+1.55*pow(lr,1.25))*luz*expo, vec3(1.)*expo, smoothstep(.74,1.1,lr)*.30);
        vec3 c = mix(vec3(v)*vec3(1.,.985,.965), cr7, r);
        float k1 = pow(max(0.,dot(f.xy,normalize(dir2))),1.3)*f.z*f.z, k2 = pow(max(0.,dot(g.xy,normalize(dir2))),2.)*g.z*g.z, j1 = pow(max(0.,dot(f.xy,normalize(dir))),1.3)*f.z*f.z;
        c *= 1.-smoothstep(cae.x, cae.y, 1.-vUv.y);
        c = mix(c, vec3(.004), silueta);
        c += canto2*(k1*1.1+k2*.5)*(.22+v*1.6) + canto*j1*(.25+v*1.8);
        gl_FragColor = vec4(c, a); }` });
    this.malla = new THREE.Mesh(new THREE.PlaneGeometry(VW / U, VH / U), m); this.malla.renderOrder = o.orden ?? 100; this.malla.frustumCulled = false; this.malla.userData.sinAmbiente = true;
    if (o.sombra !== false) { this.malla.castShadow = true; m.shadowSide = THREE.DoubleSide;
      this.malla.customDepthMaterial = new THREE.ShaderMaterial({ uniforms: { map: tex }, side: THREE.DoubleSide, vertexShader: VERT, fragmentShader: `#include <packing>
        varying vec2 vUv; uniform sampler2D map; void main(){ if (texture2D(map, vUv).a < .5) discard; gl_FragColor = packDepthToRGBA(gl_FragCoord.z); }` }); }
  }
}
// la misma silueta, plana, de un color (la sombra dura de un recorte de cartel)
export const silueta7 = (tex: { value: THREE.Texture | null }, color: THREE.ColorRepresentation, orden = 95, opac = 1) => { const u = { map: tex, col: { value: lin(color) }, opac: { value: opac } };
  const m = new THREE.Mesh(new THREE.PlaneGeometry(VW / U, VH / U), new THREE.ShaderMaterial({ uniforms: u, vertexShader: VERT, transparent: true, depthWrite: false, toneMapped: false, fragmentShader: 'varying vec2 vUv; uniform sampler2D map; uniform vec3 col; uniform float opac; void main(){ float a = texture2D(map,vUv).a*opac; if (a<.004) discard; gl_FragColor = vec4(col,a); }' }));
  m.renderOrder = orden; m.frustumCulled = false; return { malla: m, u }; };

// el lugar de verdad, en plata y a oscuras (el rojo es solo de ella)
export const lugar7 = (tex: { value: THREE.Texture | null }, o: { z?: number; luz?: number; borroso?: number; fov?: number } = {}) => {
  const u: Record<string, THREE.IUniform> = { map: tex, res: G.res, toma: G.toma, luz: { value: o.luz ?? 0.5 }, borroso: { value: o.borroso ?? 7 } }, z = o.z ?? -2, d = VH / U / 2 / Math.tan(((o.fov || 28) * Math.PI) / 360), k = (d - z) / d;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(VW / U, VH / U), new THREE.ShaderMaterial({ uniforms: u, vertexShader: VERT, toneMapped: false, fragmentShader: `varying vec2 vUv; uniform sampler2D map; uniform vec2 toma, res; uniform float luz, borroso;
    void main(){ vec2 uv = vUv + toma*borroso/vec2(${VW}.,${VH}.); vec3 c = textureLod(map, uv, max(0.,log2(max(borroso,1.))-1.6)).rgb; float l = dot(c, vec3(.55,.35,.10)); l = mix(l, l*l*(3.-2.*l), .8); vec2 p = gl_FragCoord.xy/res;
      float f = 1.-smoothstep(.12,.72,length((p-vec2(.52,.6))*vec2(1.,1.25))); gl_FragColor = vec4(vec3(pow(l,2.4)*luz*(.10+f)), 1.); }` }));
  m.scale.set(k, k, 1); m.position.z = z; return { malla: m, u }; };

// humo y haz de luz dura (suma luz: detrás o delante de ella)
export const humo7 = (o: { ancho: number; alto: number; color: THREE.ColorRepresentation; fuerza: number; foco?: [number, number]; abre?: number; giro?: number; densidad?: number; vel?: number; orden?: number; semilla?: number }) => {
  const u: Record<string, THREE.IUniform> = { t: G.t, col: { value: lin(o.color) }, fuerza: { value: o.fuerza }, foco: { value: new THREE.Vector2(...(o.foco || [0.1, 1.1])) }, abre: { value: o.abre ?? 0.32 }, giro: { value: o.giro ?? -0.9 }, dens: { value: o.densidad ?? 2.2 }, vel: { value: o.vel ?? 0.05 }, asp: { value: o.alto / o.ancho }, se: { value: o.semilla ?? 0 } };
  const m = new THREE.Mesh(new THREE.PlaneGeometry(o.ancho, o.alto), new THREE.ShaderMaterial({ uniforms: u, vertexShader: VERT, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, fragmentShader: `varying vec2 vUv; uniform float t, fuerza, abre, giro, dens, vel, asp, se; uniform vec3 col; uniform vec2 foco; ${RUIDO}
    void main(){ vec2 p = vUv*vec2(1.,asp), c = p - foco*vec2(1.,asp); float r = length(c), an = atan(c.y,c.x) - giro; an = atan(sin(an),cos(an));
      float haz = exp(-pow(an/abre,2.)*2.2)*exp(-r*.55)*smoothstep(0.,.12,r); vec2 q = p*dens + vec2(t*vel*1.6,-t*vel) + se; float n = fbm(q + fbm(q*1.7 - t*vel)*1.3);
      float rayo = .75+.5*vn(vec2(an*26.+se, t*.25)); float v = haz*(.25+1.25*smoothstep(.25,.85,n))*rayo; vec2 b = smoothstep(vec2(0.),vec2(.08),vUv)*smoothstep(vec2(0.),vec2(.08),1.-vUv);
      gl_FragColor = vec4(col*v*fuerza*b.x*b.y, 1.); }` }));
  m.renderOrder = o.orden ?? -5; m.userData.sinAmbiente = true; return { malla: m, u }; };

// ————— rótulos: Anton estirada hasta llenar SU caja (ancho × alto de mayúscula, en px), con tinta de imprenta y sombra dura de bloque —————
const VR = `varying vec2 vUv; varying vec2 vP; uniform vec2 toma, res; uniform float blur; void main(){ vUv = uv; vP = position.xy; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); gl_Position.xy += toma*blur*2./res*(res.x/${VW}.)*gl_Position.w; }`;
const FR = `varying vec2 vUv; varying vec2 vP; uniform sampler2D map; uniform vec3 col; uniform float opac, gasta, lod; uniform vec4 ver; uniform float t7; ${RUIDO}
void main(){ float a = textureLod(map, vUv, lod).a; if (gasta > 0.) { vec2 vP = vP + floor(t7*10.)*vec2(.31,.17); float n = fbm(vP*7.)*.45 + fbm(vP*46.+9.)*.35 + fbm(vP*190.+3.)*.20; a *= 1.-gasta*1.5*smoothstep(.565,.63,n)*smoothstep(.42,.60,fbm(vP*3.+5.)); } if (vUv.x < ver.x || vUv.y < ver.y || vUv.x > ver.z || vUv.y > ver.w) discard; a *= opac; if (a < .004) discard; gl_FragColor = vec4(col, a); }`;
export type OpRotulo = { ancho: number; alto: number; color?: THREE.ColorRepresentation; luz?: number; sombra?: [number, number]; sombraCol?: THREE.ColorRepresentation; gasta?: number; orden?: number; fuente?: string; aprieta?: number; prueba?: boolean; tope?: number; pintado?: boolean; mide?: boolean };      // mide: false = no cuenta en la prueba de «¿se lee?» (bandas que se salen a propósito)
export class Rotulo7 {
  grupo = new THREE.Group(); cara: THREE.Mesh; u: Record<string, THREE.IUniform>; us?: Record<string, THREE.IUniform>; ancho: number; alto: number; hAlto = 0;
  constructor(public texto: string, public o: OpRotulo) {
    const m = (med = med || document.createElement('canvas').getContext('2d')!), F = 400, fu = o.fuente || FUENTE7; m.font = `${F}px ${fu}`; (m as unknown as { letterSpacing: string }).letterSpacing = `${(o.aprieta ?? -0.005) * F}px`;
    const q = m.measureText(texto), [izq, anc] = tinta(m, texto), cap = m.measureText('H').actualBoundingBoxAscent, sube = Math.max(cap, q.actualBoundingBoxAscent), baja = Math.max(0, q.actualBoundingBoxDescent);
    let kx = o.ancho / anc; const ky = o.alto / cap; if (o.tope && kx > ky * o.tope) kx = ky * o.tope;                       // `tope`: no ensanchar más de esto
    const W = anc * kx, S = sube * ky, B = baja * ky, [sx, sy] = o.sombra || [0, 0], p = 6, res = Math.min(1.5, 3600 / Math.max(W, S)); this.ancho = W; this.alto = o.alto;
    const hoja = (bloque: boolean) => { const c = document.createElement('canvas'), cw = W + p * 2 + Math.abs(sx), ch = S + B + p * 2 + Math.abs(sy); c.width = Math.ceil(cw * res); c.height = Math.ceil(ch * res); const d = c.getContext('2d')!; d.scale(res, res); d.fillStyle = '#fff'; (d as unknown as { letterSpacing: string }).letterSpacing = `${(o.aprieta ?? -0.005) * F}px`;
      const n = bloque ? Math.ceil(Math.hypot(sx, sy) * 1.2) : 0; for (let i = 0; i <= n; i++) { const f = n ? i / n : 0; d.save(); d.translate(p + Math.max(0, -sx) + sx * f, p + S + Math.max(0, -sy) + sy * f); d.scale(kx, ky); d.font = `${F}px ${fu}`; d.fillText(texto, izq, 0); d.restore(); }
      const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 8;
      const x0 = -W / 2 - p - Math.max(0, -sx), y1 = S + p + Math.max(0, -sy), g = new THREE.PlaneGeometry(cw / U, ch / U); g.translate((x0 + cw / 2) / U, (y1 - ch / 2) / U, 0); return { t, g }; };
    const mat = (t: THREE.Texture, col: THREE.Color, gasta: number) => { const u: Record<string, THREE.IUniform> = { map: { value: t }, col: { value: col }, opac: { value: 1 }, gasta: { value: gasta }, t7: G.t, ...(o.mide === false ? {} : { brasa: { value: 1 } }), blur: { value: 0 }, lod: { value: 0 }, toma: G.toma, res: G.res, ver: { value: new THREE.Vector4(0, 0, 1, 1) } };
      return { u, m: new THREE.ShaderMaterial({ uniforms: u, vertexShader: VR, fragmentShader: FR, transparent: true, depthWrite: false, depthTest: o.prueba !== false, toneMapped: false, side: THREE.DoubleSide }) }; };
    if (o.sombra) { const h = hoja(true), s = mat(h.t, lin(o.sombraCol || NEGRO), 0), x = new THREE.Mesh(h.g, s.m); x.renderOrder = (o.orden ?? -2) - 0.01; x.position.z = -0.0006; this.us = s.u; this.grupo.add(x); }
    if (o.pintado) { const h = hoja(false), m2 = new THREE.MeshLambertMaterial({ color: o.color || BLANCO, alphaMap: h.t, transparent: true, depthWrite: false }); this.cara = new THREE.Mesh(h.g, m2); this.cara.receiveShadow = true; this.cara.renderOrder = o.orden ?? -2; this.u = { col: { value: m2.color }, opac: { value: 1 }, blur: { value: 0 }, lod: { value: 0 }, ver: { value: new THREE.Vector4(0, 0, 1, 1) } }; this.hAlto = (h.g.parameters as { height: number }).height; const v4 = this.u.ver;
      m2.onBeforeCompile = s => { s.uniforms.ver7 = v4; s.fragmentShader = 'uniform vec4 ver7;\n' + s.fragmentShader.replace('#include <alphamap_fragment>', 'if (vAlphaMapUv.y < ver7.y || vAlphaMapUv.x > ver7.z || vAlphaMapUv.x < ver7.x) discard;\n#include <alphamap_fragment>'); }; this.grupo.add(this.cara); return; }
    const h = hoja(false); this.hAlto = (h.g.parameters as { height: number }).height; const c = mat(h.t, lin(o.color || BLANCO, o.luz ?? 0.96), o.gasta ?? 0.35); this.u = c.u; this.cara = new THREE.Mesh(h.g, c.m); this.cara.renderOrder = o.orden ?? -2; this.grupo.add(this.cara);
  }
  blur(b: number) { for (const u of [this.u, this.us]) if (u) { u.blur.value = b; u.lod.value = b > 2 ? Math.max(0, Math.log2(b * 0.5)) : 0; } return this; }
  opac(a: number) { this.u.opac.value = a; if (this.o.pintado) (this.cara.material as THREE.MeshLambertMaterial).opacity = a; if (this.us) this.us.opac.value = a; this.grupo.visible = a > 0.003; return this; }
  // asoma desde su línea base, como tras el filo de una página (e: 0 → 1)
  asoma(e: number) { const f = 1 - lim(e); this.cara.position.y = -f * this.hAlto; (this.u.ver.value as THREE.Vector4).y = f; this.grupo.visible = e > 0.004; return this; }
  color(c: THREE.ColorRepresentation, k = 0.96) { this.u.col.value.copy(lin(c, k)); return this; }
  en(c: Cam, x: number, y: number, z: number, k = 1, giro = 0) { const p = enPantalla(c, x, y, z); this.grupo.position.set(p.x, p.y, p.z); this.grupo.scale.setScalar(p.k * k); this.grupo.rotation.z = giro; return this; }
}

// ————— el caption del Estilo 7: Anton blanca sobre una faja negra; la palabra que se dice, en rojo; entra y sale de golpe —————
export type Dicha = { w: string; ini: number; fin: number };
export class Caption7 {
  grupo = new THREE.Group(); pal: { u: THREE.IUniform; d: Dicha }[] = []; ini: number; fin: number;
  constructor(public dichas: Dicha[], fin: number, o: { alto?: number; tope?: number } = {}) {
    const m = (med = med || document.createElement('canvas').getContext('2d')!); (m as unknown as { letterSpacing: string }).letterSpacing = '0px'; m.font = `400px ${FUENTE7}`; const cap = m.measureText('H').actualBoundingBoxAscent; let F = ((o.alto ?? 92) / cap) * 400; m.font = `${F}px ${FUENTE7}`;
    const esp = F * 0.2; let an = dichas.map(d => m.measureText(d.w).width), tot = an.reduce((a, b) => a + b, 0) + esp * (an.length - 1); const tope = o.tope ?? 860; if (tot > tope) { F *= tope / tot; an = an.map(a => (a * tope) / tot); tot = tope; }
    this.ini = dichas[0].ini; this.fin = fin; let x = -tot / 2; const e = esp * Math.min(1, F / (((o.alto ?? 92) / cap) * 400)), R = 2.2, pad = F * 0.2, H = F * 1.75, y0 = F * 1.25;
    dichas.forEach((d, i) => { const W = an[i] + pad * 2, hoja = (col: string) => { const c = document.createElement('canvas'); c.width = Math.ceil(W * R); c.height = Math.ceil(H * R); const k = c.getContext('2d')!; k.scale(R, R); k.font = `${F}px ${FUENTE7}`; k.lineJoin = 'round'; const g = F * 0.075, sx = F * 0.05, sy = F * 0.068;
        k.fillStyle = col; k.fillText(d.w, pad, y0); void g; void sx; void sy;
        const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; return t; };
      const u: Record<string, THREE.IUniform> = { a: { value: hoja('#ffffff') }, b: { value: hoja('#FF2D3F') }, k: { value: 0 } }, g = new THREE.PlaneGeometry(W / U, H / U); g.translate((x + an[i] / 2) / U, (y0 - H / 2) / U, 0);
      const me = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: u, vertexShader: VERT, transparent: true, depthTest: false, depthWrite: false, toneMapped: false, fragmentShader: 'varying vec2 vUv; uniform sampler2D a, b; uniform float k; void main(){ vec4 c = k > .5 ? texture2D(b,vUv) : texture2D(a,vUv); if (c.a < .004) discard; gl_FragColor = c; }' }));
      me.renderOrder = 401 + i; this.grupo.add(me); this.pal.push({ u: u.k, d }); x += an[i] + e; });
    const f = new THREE.Mesh(new THREE.PlaneGeometry((tot + F * 0.52) / U, (F * 1.36) / U), new THREE.MeshBasicMaterial({ color: lin(NEGRO), depthTest: false, transparent: true })); f.position.y = (F * 0.40) / U; f.renderOrder = 400; this.grupo.add(f);
  }
  poner(c: Cam, t: number, y = 1290, x = 540) { const v = t >= this.ini && t < this.fin; this.grupo.visible = v; if (!v) return; const p = enPantalla(c, x, y, 0.02); this.grupo.position.set(p.x, p.y, p.z); this.grupo.scale.setScalar(p.k); this.grupo.rotation.set(-(c.pitch || 0) * Math.PI / 180, (c.yaw || 0) * Math.PI / 180, 0, 'YXZ'); let j = 0; this.pal.forEach((q, i) => { if (t >= q.d.ini - 0.01) j = i; }); this.pal.forEach((q, i) => { q.u.value = i === j ? 1 : 0; }); }
}

// ————— materiales y objetos con cuerpo —————
export const mate = (color: THREE.ColorRepresentation, o: Partial<THREE.MeshStandardMaterialParameters> = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.62, metalness: 0, ...o });
export const suelo7 = (color: THREE.ColorRepresentation, y: number, lado = 14) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(lado, lado), new THREE.MeshLambertMaterial({ color })); m.rotation.x = -Math.PI / 2; m.position.y = y; m.receiveShadow = true; return m; };
export const pared7 = (color: THREE.ColorRepresentation, z: number, lado = 8) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(lado, lado), new THREE.MeshLambertMaterial({ color })); m.position.z = z; m.receiveShadow = true; return m; };
export const foco7 = (x = 0.5, y = 0.4, r = 0.5, borde = 0.16, grumo = 0.02) => { const c = document.createElement('canvas'); c.width = c.height = 1024; const k = c.getContext('2d')!, g = k.createRadialGradient(x * 1024, y * 1024, 0, x * 1024, y * 1024, r * 1024), b = Math.round(borde * 255);
  g.addColorStop(0, '#fff'); g.addColorStop(0.35, '#e2e2e2'); g.addColorStop(1, `rgb(${b},${b},${b})`); k.fillStyle = g; k.fillRect(0, 0, 1024, 1024); const d = k.getImageData(0, 0, 1024, 1024) || { data: [] }; let s = 7; const az = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  for (let i = 0; i < d.data.length; i += 4) { const v = 1 - grumo * az(); d.data[i] *= v; d.data[i + 1] *= v; d.data[i + 2] *= v; } if (d.data.length) k.putImageData(d, 0, 0); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; return t; };
export const engranaje7 = (r: number, dientes: number, hondo: number, mat: THREE.Material) => {
  const s = new THREE.Shape(), n = dientes, P = (a: number, q: number) => [Math.cos(a) * q, Math.sin(a) * q] as [number, number];
  for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2, p = (Math.PI * 2) / n; const v = [P(a - p * 0.27, r * 0.82), P(a - p * 0.17, r), P(a + p * 0.17, r), P(a + p * 0.27, r * 0.82)]; v.forEach((q, j) => (i === 0 && j === 0 ? s.moveTo(...q) : s.lineTo(...q))); const z = P(a + p * 0.73, r * 0.82), m = P(a + p * 0.5, r * 0.835); s.quadraticCurveTo(m[0], m[1], z[0], z[1]); }
  const h = new THREE.Path(); h.absarc(0, 0, r * 0.4, 0, Math.PI * 2, true); s.holes.push(h);
  const g = new THREE.ExtrudeGeometry(s, { depth: hondo, bevelEnabled: true, bevelSize: 0.008, bevelThickness: 0.008, bevelSegments: 2, curveSegments: 40 }); g.rotateX(-Math.PI / 2);
  const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; const gr = new THREE.Group(); gr.add(m);
  const aro = new THREE.Mesh(new THREE.TorusGeometry(r * 0.56, r * 0.022, 12, 90), mat); aro.rotation.x = Math.PI / 2; aro.position.y = hondo + 0.008; aro.castShadow = aro.receiveShadow = true; gr.add(aro); return gr; };
// una maceta: tronco de cono con su reborde
export const maceta7 = (r: number, h: number, mat: THREE.Material) => { const g = new THREE.LatheGeometry([[0, 0], [r * 0.70, 0], [r * 0.90, h * 0.74], [r * 1.04, h * 0.74], [r * 1.06, h], [r * 0.93, h], [r * 0.90, h * 0.86], [0, h * 0.86]].map(([x, y]) => new THREE.Vector2(x, y)), 72), m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; const o = new THREE.Group(); o.add(m); return o; };
// una hoja: nervio curvo y dos medias alas; `crece` 0–1
export const hoja7 = (largo: number, ancho: number, cae: number, mat: THREE.Material) => { const nu = 26, nv = 10, g = new THREE.PlaneGeometry(1, 1, nv, nu), p = g.attributes.position as THREE.BufferAttribute;
  const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true;
  const forma = (k: number) => { for (let i = 0; i < p.count; i++) { const v = (i % (nv + 1)) / nv * 2 - 1, u = 1 - Math.floor(i / (nv + 1)) / nu, w = ancho * Math.pow(Math.sin(Math.PI * Math.pow(u, 0.72)), 0.85) * k, L = largo * k, y = L * (u * 0.9 - cae * u * u * 0.9 * k), z = L * (u * 0.42 + cae * u * u * 0.8); p.setXYZ(i, v * w * 0.5, y + Math.abs(v) * w * 0.16 + Math.sin(u * 22) * 0.0015, z); } p.needsUpdate = true; g.computeVertexNormals(); };
  forma(1); return { malla: m, forma }; };
export const libro7 = (w: number, h: number, d: number, tapa: THREE.Material, papel: THREE.Material) => { const g = new THREE.Group(), e = Math.min(0.022, h * 0.1);
  const caja = (a: number, b: number, c: number, m: THREE.Material, x: number, y: number, z: number, r = 0.008) => { const s = new THREE.Shape(), X = a / 2 - r, Y = b / 2 - r; s.moveTo(-X, -b / 2); s.lineTo(X, -b / 2); s.absarc(X, -Y, r, -Math.PI / 2, 0, false); s.lineTo(a / 2, Y); s.absarc(X, Y, r, 0, Math.PI / 2, false); s.lineTo(-X, b / 2); s.absarc(-X, Y, r, Math.PI / 2, Math.PI, false); s.lineTo(-a / 2, -Y); s.absarc(-X, -Y, r, Math.PI, Math.PI * 1.5, false);
    const q = new THREE.ExtrudeGeometry(s, { depth: c - 0.008, bevelEnabled: true, bevelSize: 0.004, bevelThickness: 0.004, bevelOffset: -0.004, bevelSegments: 2 }); q.translate(0, 0, -c / 2 + 0.004); const o = new THREE.Mesh(q, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; g.add(o); return o; };
  caja(w, e, d, tapa, 0, e / 2, 0, e / 2.2); caja(w, e, d, tapa, 0, h - e / 2, 0, e / 2.2); caja(w, h - e * 0.4, 0.035, tapa, 0, h / 2, d / 2 - 0.012, 0.018); caja(w - 0.05, h - e * 2, d - 0.05, papel, 0, h / 2, -0.012, 0.003); return g; };
// motas de polvo en la luz (fuera de foco cuando están cerca de la lente)
export const polvo7 = (n: number, o: { caja: [number, number, number]; z0: number; tam?: number; fuerza?: number; color?: THREE.ColorRepresentation; orden?: number }) => { const g = new THREE.Group(), u = { col: { value: lin(o.color || '#fff', o.fuerza ?? 0.5) } }, m = new THREE.ShaderMaterial({ uniforms: u, vertexShader: VERT, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, fragmentShader: 'varying vec2 vUv; uniform vec3 col; void main(){ float r = length(vUv-.5)*2.; gl_FragColor = vec4(col*smoothstep(1.,.55,r), 1.); }' }), ge = new THREE.PlaneGeometry(1, 1);
  let s = 11; const az = () => { s = (s * 16807) % 2147483647; return s / 2147483647; }; const P = Array.from({ length: n }, () => { const q = new THREE.Mesh(ge, m); q.renderOrder = o.orden ?? 130; q.scale.setScalar((o.tam ?? 0.006) * (0.4 + 1.6 * az() * az())); g.add(q); return { q, x: az(), y: az(), z: az(), v: 0.3 + az(), f: az() * 6 }; }); g.userData.sinAmbiente = true;
  return { grupo: g, u, act: (t: number) => P.forEach(p => { const [a, b, c] = o.caja, fr = (x: number) => x - Math.floor(x); p.q.position.set((fr(p.x + Math.sin(t * 0.5 * p.v + p.f) * 0.03 + t * 0.012) - 0.5) * a, (fr(p.y + t * 0.03 * p.v) - 0.5) * b, o.z0 + p.z * c); }) }; };
// losetas con letras de muchas lenguas: del muro a la esfera
export const LENGUAS = 'WΩИ維あشñक한กéЖ文ß字سאगמçФ語ふøΣ한数ДЯλ界ऊмمЮκõ書ンअ國ΨБ'.split('');
export const muelleSeco = (t: number, d = 0.12) => 1 - Math.pow(2, -10 * lim(t / d));              // llega de golpe y se clava
export const tiembla = (t: number, golpe: number, a: number, cae = 0.09) => { const d = t - golpe; return d < 0 || d > cae * 6 ? 0 : a * Math.exp(-d / cae) * Math.sin(d * 95 + 0.6); };
export { lim, mez, suave };
