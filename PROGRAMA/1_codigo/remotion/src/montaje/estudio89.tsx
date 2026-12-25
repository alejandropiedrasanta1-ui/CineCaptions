// CineCaptions · By Cinema Productions
// montaje/estudio89.tsx — el «plató» 3D de los Estilos 8 y 9: cada cuadro es la media de N tomas de la misma escena con la luz, la lente y el
// tiempo un poco movidos. De ahí salen solos la sombra blanda, la sombra de contacto, el desenfoque de lente y el de movimiento.
import React, { useLayoutEffect, useRef, useState } from 'react';
import { continueRender, delayRender, staticFile } from 'remotion';
import * as THREE from 'three';
import { Font } from 'three/examples/jsm/loaders/FontLoader.js';

export type V3 = [number, number, number];
export type Toma = { pos: V3; mira: V3; fov: number; foco?: number; lente?: number; giro?: number };   // foco en m; lente = radio en m (0 = todo nítido)
export type Luz = { dir: V3; tam: number; color: string; fuerza: number };                              // dir: desde dónde viene; tam: radio aparente
export type Escena = {
  escena: THREE.Scene;
  toma: (t: number) => Toma;
  mover?: (t: number) => void;
  luz: Luz | ((t: number) => Luz);
  cielo: { arriba: string; lado?: string; dirLado?: V3; fuerza: number; rebote: string; fuerzaRebote: number; atras?: boolean };   // atras: también llega luz por detrás
  caja?: number; centro?: V3;                    // lo que abarcan los mapas de sombra (m)
  exposicion?: number;
};
export type Recursos = { letra: Record<string, Font>; tex: Record<string, THREE.Texture>; gl: THREE.WebGLRenderer };

const R2 = (i: number, s = 0): [number, number] => [(0.5 + s + i * 0.7548776662466927) % 1, (0.5 + s * 1.7 + i * 0.5698402909980532) % 1];
const disco = ([u, v]: [number, number]): [number, number] => { const r = Math.sqrt(u), a = v * Math.PI * 2; return [r * Math.cos(a), r * Math.sin(a)]; };

// el entorno que se refleja en el esmalte, el latón y el vidrio: ventanal a la izquierda, tira fina a la derecha, techo suave
export type Entorno = { base: string; ventana: string; fVentana: number; tira: string; fTira: number; techo: string; fTecho: number; suelo: string };
const entorno = (gl: THREE.WebGLRenderer, e: Entorno) => {
  const s = new THREE.Scene(); s.background = new THREE.Color(e.base);
  const pon = (w: number, h: number, p: V3, c: string, f: number) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(f), side: THREE.DoubleSide }));
    m.position.set(...p); m.lookAt(0, 0, 0); s.add(m);
  };
  for (const [dx, dy] of [[-1, 0.2], [1, 0.2], [-1, 1.35], [1, 1.35]]) pon(1.75, 2.0, [-5.2, 1.2 + dy * 2.1, 2.6 + dx * 1.05], e.ventana, e.fVentana);   // ventanal con sus cuatro vidrios
  pon(0.55, 6.5, [5.2, 1.2, 1.6], e.tira, e.fTira); pon(7, 4, [0, 6, 1], e.techo, e.fTecho); pon(14, 14, [0, -4, 0], e.suelo, 1);
  const g = new THREE.PMREMGenerator(gl); const rt = g.fromScene(s, 0.012, 0.1, 50, { size: 512 } as any); g.dispose(); return rt.texture;
};

// sombra de UNA lectura por toma: el punto gira en cada píxel y en cada toma (el número de toma viaja en el radio: radio + 100 × toma). La media de las
// tomas la deja lisa y cuesta la quinta parte que el filtro de fábrica.
const SOMBRA = (() => { const c = THREE.ShaderChunk.shadowmap_pars_fragment, i = c.indexOf('vec2 texelSize = vec2( 1.0 ) / shadowMapSize;'), j = c.indexOf(') * 0.2;', i);
  if (i < 0 || j < 0) return c; const e = c.lastIndexOf('bool inFrustum', i);       // la inclinación de la cara corrige la profundidad del punto movido: sin motas
  return c.slice(0, e) + `vec3 dX=dFdx(shadowCoord.xyz), dY=dFdy(shadowCoord.xyz); float dt=dX.x*dY.y-dX.y*dY.x; vec2 gz=abs(dt)>1e-12? vec2(dY.y*dX.z-dX.y*dY.z, dX.x*dY.z-dY.x*dX.z)/dt : vec2(0.);
			` + c.slice(e, i) + `float toma=floor(shadowRadius*.01), R=shadowRadius-100.*toma, f1=fract(sin(dot(gl_FragCoord.xy+toma*vec2(1.37,2.11),vec2(12.9898,78.233)))*43758.5453), f2=fract(sin(dot(gl_FragCoord.xy+toma*vec2(2.71,1.13),vec2(39.346,11.135)))*24634.6345);
				vec2 g=vec2(cos(f1*6.2832),sin(f1*6.2832))*sqrt(f2)*R/shadowMapSize; shadow=texture(shadowMap,vec3(shadowCoord.xy+g,shadowCoord.z+clamp(dot(gz,g),-.012,.012)-.0002));` + c.slice(j + 8); })();
const LUZ_MAPA = THREE.ShaderChunk.lights_fragment_maps.replace('irradiance += getIBLIrradiance( geometryNormal );', '');
export const ligero = (f: string) => f.replace('#include <lights_fragment_maps>', LUZ_MAPA).replace('#include <shadowmap_pars_fragment>', SOMBRA);
// el reflejo del entorno sí; su luz difusa no (la da el cielo con sombra)
export const sinDifusa = <T extends THREE.Material>(m: T): T => { m.onBeforeCompile = (s) => { s.fragmentShader = ligero(s.fragmentShader); }; return m; };

const VS = 'varying vec2 u; void main(){ u=uv; gl_Position=vec4(position.xy,0.,1.); }';
const FS_SUMA = 'uniform sampler2D a; uniform float k; varying vec2 u; void main(){ vec4 c=texture2D(a,u); c.a=min(c.a,1.); gl_FragColor=c*k; }';
const FS_BRILLO = 'uniform sampler2D a; uniform float umbral; varying vec2 u; void main(){ vec4 c=texture2D(a,u); gl_FragColor=vec4(min(max(c.rgb-umbral,0.),vec3(6.)),1.); }';
const FS_BLUR = 'uniform sampler2D a; uniform vec2 paso; varying vec2 u; void main(){ vec3 c=vec3(0.); float t=0.; for(int i=-12;i<=12;i++){ float x=float(i)/12.; float w=exp(-x*x*3.2); c+=texture2D(a,u+paso*x).rgb*w; t+=w; } gl_FragColor=vec4(c/t,1.); }';
const FS_FIN = `uniform sampler2D a, b1, b2; uniform float exp0, halo, cine; varying vec2 u;
vec3 filmica(vec3 x){ return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); }
vec3 neutro(vec3 c){ float x=min(c.r,min(c.g,c.b)); float o=x<.08? x-6.25*x*x : .04; c-=o; float p=max(c.r,max(c.g,c.b)); const float s=.76; if(p<s) return c;
  float d=1.-s; float n=1.-d*d/(p+d-s); c*=n/p; float g=1.-1./(.15*(p-n)+1.); return mix(c,vec3(n),g); }
void main(){ vec4 c=texture2D(a,u); vec3 h=texture2D(b1,u).rgb*.6+texture2D(b2,u).rgb*.7;
  vec3 x=c.rgb; float al=c.a; x+=h*halo; x*=exp0; vec3 y=al>1e-4? x/al : x; if(cine>.5){ y=filmica(y); float ls=dot(y,vec3(.3,.6,.1)); y+=vec3(-.004,.005,.017)*exp(-ls*9.)*smoothstep(0.,.004,ls+.002); y=max(y,vec3(0.)); } else y=neutro(y); y=mix(12.92*y,1.055*pow(max(y,vec3(0.)),vec3(1./2.4))-.055,step(vec3(.0031308),y)); gl_FragColor=vec4(y*al,al); }`;

const cache: { letra: Record<string, Promise<Font>>; tex: Record<string, Promise<THREE.Texture>> } = { letra: {}, tex: {} };
const cargaLetra = (f: string) => cache.letra[f] ??= fetch(staticFile('fuentes/' + f)).then((r) => r.json()).then((j) => new Font(j));
export const imagen = (f: string) => new THREE.ImageLoader().loadAsync(staticFile(f));
const cargaTex = (f: string) => cache.tex[f] ??= new THREE.TextureLoader().loadAsync(staticFile(f)).then((t) => { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; t.premultiplyAlpha = false; return t; });

export const Estudio: React.FC<{
  t: number; ancho: number; alto: number; muestras: number; crear: (r: Recursos) => Escena; letras?: Record<string, string>; texturas?: Record<string, string>; cuadros?: Record<string, string>;   // cuadros: imágenes que cambian en cada fotograma (la persona, el fondo)
  umbral?: number; cine?: boolean; opaco?: boolean;      // cine: curva de película (Estilo 8); si no, la neutra de producto  entorno: Entorno; obturador?: number; halo?: number; sombra?: number; estilo?: React.CSSProperties; semilla?: number;
}> = ({ t, ancho, alto, muestras, crear, letras = {}, texturas = {}, cuadros = {}, umbral = 0.92, cine = false, opaco = true, entorno: ent, obturador = 1 / 60, halo = 0, sombra = 1024, estilo, semilla = 0 }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  const est = useRef<any>(null);
  const [h] = useState(() => delayRender('plató 3D: montar', { timeoutInMilliseconds: 110000 }));
  const [listo, setListo] = useState(false);
  // montar una sola vez
  useLayoutEffect(() => {
    let vivo = true;
    (async () => {
      const gl = new THREE.WebGLRenderer({ canvas: ref.current!, alpha: true, antialias: false, preserveDrawingBuffer: true, premultipliedAlpha: true });
      gl.setPixelRatio(1); gl.setSize(ancho, alto, false); gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFShadowMap; gl.toneMapping = THREE.NoToneMapping; gl.outputColorSpace = THREE.LinearSRGBColorSpace; gl.autoClear = false;
      const r: Recursos = { letra: {}, tex: {}, gl };
      await Promise.all([...Object.entries(letras).map(async ([k, f]) => { r.letra[k] = await cargaLetra(f); }), ...Object.entries(texturas).map(async ([k, f]) => { r.tex[k] = await cargaTex(f); })]);
      for (const [k, f] of Object.entries(cuadros)) { const x = new THREE.Texture(await imagen(f)); x.colorSpace = THREE.SRGBColorSpace; x.anisotropy = 4; x.generateMipmaps = true; x.minFilter = THREE.LinearMipmapLinearFilter; x.needsUpdate = true; r.tex[k] = x; }
      if (!vivo) return;
      const e = crear(r); e.escena.environment = entorno(gl, ent);
      const tipo = gl.extensions.has('EXT_float_blend') && gl.extensions.has('EXT_color_buffer_float') ? THREE.FloatType : THREE.HalfFloatType;
      const A = new THREE.WebGLRenderTarget(ancho, alto, { type: THREE.HalfFloatType, depthBuffer: true }), B = new THREE.WebGLRenderTarget(ancho, alto, { type: tipo, depthBuffer: false });
      const cam = new THREE.PerspectiveCamera(30, ancho / alto, 0.05, 60), plano = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), malla = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), post = new THREE.Scene(); malla.frustumCulled = false; post.add(malla);
      const suma = new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: FS_SUMA, uniforms: { a: { value: A.texture }, k: { value: 1 } }, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor, depthTest: false, depthWrite: false, transparent: true });
      const chico = (k: number) => new THREE.WebGLRenderTarget(Math.round(270 / k), Math.round(270 / k * alto / ancho), { type: THREE.HalfFloatType, depthBuffer: false }), q = [chico(1), chico(1), chico(4), chico(4)], pase = (f: string, u: any) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: f, uniforms: u, blending: THREE.NoBlending, depthTest: false, depthWrite: false });
      const brillo = pase(FS_BRILLO, { a: { value: B.texture }, umbral: { value: umbral } }), blur = pase(FS_BLUR, { a: { value: null }, paso: { value: new THREE.Vector2() } });
      const fin = pase(FS_FIN, { a: { value: B.texture }, b1: { value: q[0].texture }, b2: { value: q[2].texture }, exp0: { value: 1 }, halo: { value: halo }, cine: { value: cine ? 1 : 0 } });
      const luz = (fuerza: number) => { const l = new THREE.DirectionalLight('#fff', fuerza), c = l.shadow.camera, z = e.caja ?? 3; l.castShadow = true; l.shadow.mapSize.set(sombra, sombra); c.left = -z; c.right = z; c.top = z; c.bottom = -z; c.near = 0.1; c.far = 24; l.shadow.bias = -0.0006; l.shadow.normalBias = 0.006 * z / 3 * (1024 / sombra); l.shadow.radius = 3; e.escena.add(l, l.target); return l; };
      const sol = luz(1), dom = luz(1);  const amb = new THREE.HemisphereLight('#000', e.cielo.rebote, e.cielo.fuerzaRebote); e.escena.add(amb);
      est.current = { r, q, brillo, blur, gl, e, A, B, cam, plano, malla, post, suma, fin, sol, dom };
      setListo(true);
    })();
    return () => { vivo = false; est.current?.gl.dispose(); est.current?.gl.forceContextLoss(); };
    // eslint-disable-next-line
  }, []);
  // pintar el cuadro
  const cuadro = Math.round(t * 30 + 1000);
  const clave = Object.values(cuadros).join('|');
  useLayoutEffect(() => {
    if (!listo) return;
    const hc = delayRender('plató 3D: cuadro', { timeoutInMilliseconds: 110000 }); let fuera = false;
    (async () => {
      const R = est.current; if (R.clave !== clave) { await Promise.all(Object.entries(cuadros).map(async ([k, f]) => { const im = await imagen(f); if (!fuera) { R.r.tex[k].image = im; R.r.tex[k].needsUpdate = true; } })); R.clave = clave; }
      if (!fuera) pinta(); continueRender(hc);
    })();
    return () => { fuera = true; continueRender(hc); };
  });
  const pinta = () => {
    const { q: Q, brillo, blur, gl, e, A, B, cam, plano, malla, post, suma, fin, sol, dom } = est.current as any; const E: Escena = e;
    const c0 = new THREE.Vector3(...(E.centro ?? [0, 1, 0])), v = new THREE.Vector3(), u = new THREE.Vector3(), w = new THREE.Vector3(), q = new THREE.Vector3();
    const arriba = new THREE.Color(E.cielo.arriba), lado = new THREE.Color(E.cielo.lado ?? E.cielo.arriba), dl = new THREE.Vector3(...(E.cielo.dirLado ?? [-1, 0.3, 0.6])).normalize();
    gl.setRenderTarget(B); gl.setClearColor('#000', 0); gl.clear();
    for (let i = 0; i < muestras; i++) {
      const tt = t + ((i + 0.5) / muestras - 0.5) * obturador; E.mover?.(tt);
      const T = E.toma(tt), L = typeof E.luz === 'function' ? E.luz(tt) : E.luz;
      cam.fov = T.fov; cam.position.set(...T.pos); cam.up.set(Math.sin(T.giro ?? 0), Math.cos(T.giro ?? 0), 0); cam.lookAt(...T.mira); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
      const [jx, jy] = R2(i, 0.13), P = cam.projectionMatrix.elements; P[8] += (jx - 0.5) * 2 / ancho; P[9] += (jy - 0.5) * 2 / alto;
      if (T.lente) { const [lx, ly] = disco(R2(i, 0.37)), f = T.foco ?? cam.position.distanceTo(v.set(...T.mira)); u.setFromMatrixColumn(cam.matrixWorld, 0); w.setFromMatrixColumn(cam.matrixWorld, 1);
        cam.position.addScaledVector(u, lx * T.lente).addScaledVector(w, ly * T.lente); cam.updateMatrixWorld(); P[8] -= lx * T.lente / f * P[0]; P[9] -= ly * T.lente / f * P[5]; }
      cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
      // sol: un punto distinto de la ventana en cada toma
      v.set(...L.dir).normalize(); u.set(0, 1, 0).cross(v).normalize(); w.copy(v).cross(u); const [sx, sy] = disco(R2(i, 0.71 + semilla));
      q.copy(v).addScaledVector(u, sx * L.tam).addScaledVector(w, sy * L.tam).normalize(); sol.position.copy(c0).addScaledVector(q, 11); sol.target.position.copy(c0); sol.color.set(L.color); sol.intensity = L.fuerza;
      // cielo: cada toma, una dirección de la media esfera
      const [a, b] = R2(i, 0.29 + semilla), y = 0.06 + 0.94 * a, rr = Math.sqrt(Math.max(0, 1 - y * y)), an = b * Math.PI * 2; q.set(rr * Math.cos(an), y, rr * Math.sin(an)); if (q.z < -0.25 && !E.cielo.atras) q.z *= -1;
      dom.position.copy(c0).addScaledVector(q, 11); dom.target.position.copy(c0); dom.color.copy(arriba).lerp(lado, Math.max(0, q.dot(dl)) ** 1.5); dom.intensity = E.cielo.fuerza;
      const nt = i + muestras * (cuadro % 5); const ab = Math.max(1, Math.sqrt(24 / muestras)) * 0.8; const texel = 2 * (E.caja ?? 3) / sombra, rs = (0.004 + 0.0016 * ab * (E.caja ?? 3)), rd = 0.008 + 0.0065 * ab * (E.caja ?? 3); sol.shadow.radius = Math.min(60, rs / texel) + 100 * nt; dom.shadow.radius = Math.min(60, rd / texel) + 100 * nt; sol.shadow.normalBias = texel * 1.2; dom.shadow.normalBias = texel * 1.6; sol.target.updateMatrixWorld(); dom.target.updateMatrixWorld();
      gl.setRenderTarget(A); gl.setClearColor('#000', opaco ? 1 : 0); gl.clear(); gl.render(E.escena, cam);
      gl.setRenderTarget(B); suma.uniforms.k.value = 1 / muestras; malla.material = suma; gl.render(post, plano);
    }
    if (halo > 0) { const pasa = (m: any, z: any) => { malla.material = m; gl.setRenderTarget(z); gl.render(post, plano); }, bl = (a: any, z: any, x: number, y: number) => { blur.uniforms.a.value = a.texture; blur.uniforms.paso.value.set(x, y); pasa(blur, z); }, pr = ancho / alto;
      pasa(brillo, Q[0]); bl(Q[0], Q[1], 0.035, 0); bl(Q[1], Q[0], 0, 0.035 * pr); bl(Q[0], Q[3], 0.06, 0); bl(Q[3], Q[2], 0, 0.06 * pr); bl(Q[2], Q[3], 0.17, 0); bl(Q[3], Q[2], 0, 0.17 * pr); }
    gl.setRenderTarget(null); gl.setClearColor('#000', 0); gl.clear(); fin.uniforms.exp0.value = E.exposicion ?? 1; malla.material = fin; gl.render(post, plano);
    { const px = new Uint8Array(4), c = gl.getContext(); c.readPixels(0, 0, 1, 1, c.RGBA, c.UNSIGNED_BYTE, px); } continueRender(h);   // (la lectura espera a que la gráfica acabe)
  };
  return <canvas ref={ref} width={ancho} height={alto} style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', ...estilo }} />;
};
