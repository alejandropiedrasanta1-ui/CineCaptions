// CineCaptions · By Cinema Productions
// montaje/persona.ts — la persona recortada y su fondo limpio dentro del espacio 3D: color de cine, luz del entorno en su contorno, contraluces y
// la «onda» que devuelve el color a la imagen (todo por parámetros: vale para cualquier estilo).
import * as THREE from 'three';
import { G, U, VH, VW } from './motor';

const GRADO = `
uniform float exposicion, contraste, saturacion, apagado, sombraC; uniform vec3 tinteS, tinteL, canal; uniform vec3 onda; uniform float ondaAncho; uniform vec3 ondaCol;
vec3 aLineal(vec3 c){ return mix(c/12.92, pow((c+.055)/1.055, vec3(2.4)), step(.04045, c)); }
float luma(vec3 c){ return dot(c, vec3(.299,.587,.114)); }
vec3 grado(vec3 c, vec2 pant){
  vec3 o = c; float l = luma(c);
  c = mix(vec3(l), c, saturacion);
  c = clamp(c, 0., 1.); vec3 s = c*c*(3.-2.*c); c = mix(c, s, contraste);
  l = luma(c); c += tinteS*(1.-l)*(1.-l)*.5 + tinteL*l*l*.5;
  c = max(c, 0.)*canal; c = mix(c, c*c, sombraC);
  if (apagado > 0.) {                                  // sin gradar: gris, plano y lavado (como grabado en log); la onda lo devuelve a color
    vec3 g = mix(vec3(luma(o)), o, .10)*.46 + vec3(.085,.082,.10);
    float d = length((pant - onda.xy)*vec2(1.,1.7778)), k = apagado * smoothstep(onda.z - ondaAncho, onda.z, d);
    float f = exp(-pow((d-onda.z+ondaAncho*.4)/(ondaAncho*.55), 2.)) * step(.001, onda.z);
    c = mix(c, g, k) + ondaCol*f*(.25+luma(o));
  }
  return aLineal(c)*exposicion; }`;
const VERT = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`;

export type Grado = { exposicion: number; contraste: number; saturacion: number; apagado: number; sombraC: number; tinteS: THREE.Color; tinteL: THREE.Color; canal: THREE.Vector3; onda: THREE.Vector3; ondaAncho: number; ondaCol: THREE.Color };
const uGrado = (o: Partial<Record<keyof Grado, unknown>> = {}) => {
  const d: Record<string, unknown> = { exposicion: 1, contraste: 0.35, saturacion: 1.02, apagado: 0, sombraC: 0, tinteS: new THREE.Color(0, 0, 0), tinteL: new THREE.Color(0, 0, 0), canal: new THREE.Vector3(1, 1, 1), onda: new THREE.Vector3(0.5, 0.5, 0),
    ondaAncho: 0.22, ondaCol: new THREE.Color(0, 0, 0), ...o };
  const u: Record<string, THREE.IUniform> = {}; for (const k in d) u[k] = { value: d[k] }; return u;
};

// el fondo del vídeo SIN la persona, en su plano (z < 0): con la cámara del plano entero cuadra al píxel con ella
export class Fondo {
  malla: THREE.Mesh; u: Record<string, THREE.IUniform>;
  constructor(public tex: { value: THREE.Texture | null }, o: { z?: number; borroso?: number; fov?: number; grado?: Partial<Record<keyof Grado, unknown>> } = {}) {
    this.u = { ...uGrado(o.grado), map: tex, toma: G.toma, res: G.res, borroso: { value: o.borroso ?? 0 }, velo: { value: new THREE.Vector4(0, 0, 0, 0) } };
    const m = new THREE.ShaderMaterial({ uniforms: this.u, vertexShader: VERT, toneMapped: false, fragmentShader: `varying vec2 vUv; uniform sampler2D map; uniform vec2 toma, res; uniform float borroso; uniform vec4 velo; ${GRADO}
      void main(){ vec2 p = gl_FragCoord.xy/res; vec2 uv = vUv + toma*borroso/vec2(${VW}.,${VH}.); vec3 c = textureLod(map, uv, max(0., log2(max(borroso,1.))-1.6)).rgb;
        c = grado(c, p); c = mix(c, velo.rgb, velo.a); gl_FragColor = vec4(c, 1.); }` });
    // (el plano sobra por los lados: lo que falta se ve en espejo, y va borroso)
    const g = new THREE.PlaneGeometry((VW / U) * 1.8, (VH / U) * 1.8), uv = g.attributes.uv as THREE.BufferAttribute; for (let i = 0; i < uv.count; i++) uv.setXY(i, (uv.getX(i) - 0.5) * 1.8 + 0.5, (uv.getY(i) - 0.5) * 1.8 + 0.5);
    this.malla = new THREE.Mesh(g, m); this.poner(o.z ?? -2.4, o.fov);
  }
  poner(z: number, fov = 28, extra = 1) {      // más lejos = más grande, para que desde la cámara del plano entero se vea igual
    const d = VH / U / 2 / Math.tan((fov * Math.PI) / 360), k = ((d - z) / d) * extra;
    this.malla.position.set(0, 0, z); this.malla.scale.set(k, k, 1);
  }
}

export type Luz2D = { dir: [number, number]; color: THREE.ColorRepresentation; fuerza: number };
export class Persona {
  malla: THREE.Mesh; u: Record<string, THREE.IUniform>;
  constructor(public tex: { value: THREE.Texture | null }, o: { grado?: Partial<Record<keyof Grado, unknown>>; bano?: number; luces?: Luz2D[]; nitidez?: number; sombra?: boolean; orden?: number } = {}) {
    this.u = { ...uGrado(o.grado), map: tex, toma: G.toma, res: G.res, ambiente: G.ambiente, bano: { value: o.bano ?? 0.35 }, nitidez: { value: o.nitidez ?? 0.35 }, opac: { value: 1 }, pie: { value: 0 }, recorte: { value: new THREE.Vector4(-1, -1, 2, 2) },
      volumen: { value: new THREE.Vector3(0, 0, 0) }, luzDir: { value: [new THREE.Vector2(1, 0), new THREE.Vector2(-1, 0)] }, luzCol: { value: [new THREE.Color(0, 0, 0), new THREE.Color(0, 0, 0)] }, oscuro: { value: new THREE.Vector4(0, 0, 1, 0) } };
    this.luces(o.luces || []);
    const m = new THREE.ShaderMaterial({ uniforms: this.u, vertexShader: VERT, transparent: true, depthWrite: false, toneMapped: false, fragmentShader: `varying vec2 vUv; uniform sampler2D map, ambiente; uniform vec2 toma, res;
      uniform float bano, nitidez, opac, pie; uniform vec4 recorte, oscuro; uniform vec3 volumen; uniform vec2 luzDir[2]; uniform vec3 luzCol[2]; const vec2 T = vec2(${VW}.,${VH}.); ${GRADO}
      vec4 cr(vec2 uv){                                 // Catmull-Rom en 9 lecturas: ampliada ×1,5–2 sigue nítida
        vec2 p = uv*T - .5, f = fract(p), i = floor(p) + .5;
        vec2 w0 = f*(-.5+f*(1.-.5*f)), w1 = 1.+f*f*(-2.5+1.5*f), w2 = f*(.5+f*(2.-1.5*f)), w3 = f*f*(-.5+.5*f), w12 = w1+w2;
        vec2 a = (i-1.)/T, b = (i+w2/w12)/T, c = (i+2.)/T;
        return max(vec4(0.), (textureLod(map,vec2(a.x,a.y),0.)*w0.x + textureLod(map,vec2(b.x,a.y),0.)*w12.x + textureLod(map,vec2(c.x,a.y),0.)*w3.x)*w0.y
          + (textureLod(map,vec2(a.x,b.y),0.)*w0.x + textureLod(map,vec2(b.x,b.y),0.)*w12.x + textureLod(map,vec2(c.x,b.y),0.)*w3.x)*w12.y
          + (textureLod(map,vec2(a.x,c.y),0.)*w0.x + textureLod(map,vec2(b.x,c.y),0.)*w12.x + textureLod(map,vec2(c.x,c.y),0.)*w3.x)*w3.y); }
      float A(vec2 o, float l){ return textureLod(map, vUv + o/T, l).a; }
      vec3 borde(float e, float l){ vec2 g = vec2(0.); float s = 0.;
        for (int i=0;i<8;i++){ float a = float(i)*.7853982; vec2 d = vec2(cos(a),sin(a)); float v = A(d*e, l); g -= d*v; s += v; }
        return vec3(g/(length(g)+1e-4), clamp(2.-s/4., 0., 1.)); }
      void main(){
        if (vUv.x < recorte.x || vUv.y < recorte.y || vUv.x > recorte.z || vUv.y > recorte.w) discard;
        vec4 x = cr(vUv); float a = clamp(x.a, 0., 1.)*opac; if (pie > 0.) a *= smoothstep(0., pie, vUv.y); if (a < .004) discard;
        vec2 pant = gl_FragCoord.xy/res;
        vec3 c = x.rgb + (x.rgb - textureLod(map, vUv, 1.6).rgb)*nitidez;
        c = grado(clamp(c,0.,1.), pant); vec3 base = c;
        vec3 f = borde(7., 2.), g = borde(34., 4.2);
        c *= 1. + volumen.z*g.z*dot(g.xy, normalize(volumen.xy+1e-5));                          // un lado hacia la luz, el otro cae
        for (int i=0;i<2;i++){ vec2 d = normalize(luzDir[i]+1e-5); float r = pow(max(0.,dot(f.xy,d)),1.4)*f.z*f.z*.62 + pow(max(0.,dot(g.xy,d)),2.)*g.z*g.z*.42;
          c += luzCol[i]*r*(.16+base*2.1); }
        vec3 amb = textureLod(ambiente, pant + toma*vec2(.035,.02), 4.5).rgb;                   // la luz de lo que tiene detrás se le mete por el borde
        c += amb*bano*(f.z*.30+g.z*.30)*(.35+base*1.3);
        if (oscuro.w > 0.) c *= 1.-oscuro.w*exp(-dot((pant-oscuro.xy)*vec2(1.,1.7778)/oscuro.z,(pant-oscuro.xy)*vec2(1.,1.7778)/oscuro.z));
        gl_FragColor = vec4(c, a); }` });
    this.malla = new THREE.Mesh(new THREE.PlaneGeometry(VW / U, VH / U), m); this.malla.renderOrder = o.orden ?? 100; this.malla.userData.sinAmbiente = true; this.malla.frustumCulled = false;
    if (o.sombra) {
      this.malla.castShadow = true;
      this.malla.customDepthMaterial = new THREE.ShaderMaterial({ uniforms: { map: tex }, side: THREE.DoubleSide, vertexShader: VERT, fragmentShader: `#include <packing>
        varying vec2 vUv; uniform sampler2D map; void main(){ if (texture2D(map, vUv).a < .5) discard; gl_FragColor = packDepthToRGBA(gl_FragCoord.z); }` });
    }
  }
  luces(l: Luz2D[]) { for (let i = 0; i < 2; i++) { const x = l[i]; if (x) { this.u.luzDir.value[i].set(...x.dir); this.u.luzCol.value[i].set(x.color).multiplyScalar(x.fuerza); } else this.u.luzCol.value[i].setRGB(0, 0, 0); } }
}
