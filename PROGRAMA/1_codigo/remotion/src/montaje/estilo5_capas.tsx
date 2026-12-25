// CineCaptions · By Cinema Productions
// montaje/estilo5_capas.tsx — las CAPAS del montaje para el proyecto editable: cada toma se compone por pistas (V2…V7) y cada pista sale con su propia
// transparencia, de forma que apiladas dan EXACTAMENTE el vídeo final. De cada pareja «hasta aquí» / «hasta la anterior» se despeja la capa
// (color y alfa); el alfa nunca es menor que el recorte real del objeto, medido sobre negro y sobre blanco. Los cuadros van por HTTP al grabador local.
import React, { useLayoutEffect } from 'react';
import * as THREE from 'three';
import { AbsoluteFill, cancelRender, Composition, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { cargarFuentes, Contexto, MontajeProps, segundoDe, Trozo } from './Montaje';
import { Motor, Plano } from './motor';
import { armarE5 } from './estilo5';

const N: Record<string, number> = { V2: 2, V3: 3, V4: 4, V5: 5, V6: 6, HO: 7 };
const PHI = [0.6180339887, 0.7548776662, 0.5698402909, 0.4501, 0.8191725134, 0.6710436067];
const orden = (n: number, g: number) => { const v = Array.from({ length: n }, (_, k) => [((k + 1) * g) % 1, k] as [number, number]).sort((a, b) => a[0] - b[0]), r = new Array<number>(n); v.forEach(([, k], i) => { r[k] = i; }); return r; };
const disco = (i: number, n: number): [number, number] => { const r = Math.sqrt((i + 0.5) / n), a = i * 2.399963; return [r * Math.cos(a), r * Math.sin(a)]; };
const halton = (i: number, b: number) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
const DETRAS = [new THREE.Plane(new THREE.Vector3(0, 0, -1), 0)], DELANTE = [new THREE.Plane(new THREE.Vector3(0, 0, 1), 0)];

class MotorCapas extends Motor {
  salida: THREE.WebGLRenderTarget; ver: number[] | null = null; corte: THREE.Plane[] = []; cuadro: THREE.Mesh; pEsc = new THREE.Scene(); pCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); pMat: THREE.ShaderMaterial; capaRT: THREE.WebGLRenderTarget; negro: THREE.WebGLRenderTarget; blanco: THREE.WebGLRenderTarget;
  constructor(cv: HTMLCanvasElement, w: number, h: number) {
    super(cv, w, h); const rt = (type: THREE.TextureDataType) => new THREE.WebGLRenderTarget(w, h, { type, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    this.salida = rt(THREE.UnsignedByteType); this.capaRT = rt(THREE.UnsignedByteType); this.negro = rt(THREE.FloatType); this.blanco = rt(THREE.FloatType);
    const a0 = this.fin.a.bind(this.fin); this.fin.a = (r, t, b = true) => a0(r, t ?? this.salida, b);
    this.pMat = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, toneMapped: false, blending: THREE.NoBlending, uniforms: { modo: { value: 0 }, a: { value: null }, b: { value: null }, n: { value: null }, w: { value: null }, mate: { value: 0 } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: `varying vec2 vUv; uniform int modo; uniform sampler2D a, b, n, w; uniform float mate;
      void main(){ vec4 A = texture2D(a, vUv); if (modo == 0) { gl_FragColor = vec4(A.rgb, 1.); return; }
        vec3 B = texture2D(b, vUv).rgb, d = A.rgb - B; float al = 0.;
        if (mate > .5) { vec3 k = 1. - (texture2D(w, vUv).rgb - texture2D(n, vUv).rgb); al = clamp(dot(k, vec3(1./3.)), 0., 1.); if (al < .006) al = 0.; }
        vec3 q = mix(-d/max(B, vec3(1e-4)), d/max(1.-B, vec3(1e-4)), step(0., d)); float mi = clamp(max(q.r, max(q.g, q.b)), 0., 1.);
        if (max(abs(d.r), max(abs(d.g), abs(d.b))) < 1.2/255. && al == 0.) { gl_FragColor = vec4(0.); return; }
        al = ceil(max(al, mi)*255. - .02)/255.; gl_FragColor = vec4(clamp(B + d/max(al, 1./255.), 0., 1.), al); }` });
    this.cuadro = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.pMat); this.cuadro.frustumCulled = false; this.pEsc.add(this.cuadro);
  }
  dibujar(p: Plano, rt: THREE.WebGLRenderTarget) {
    if (rt === this.amb || !this.ver) { this.cam.layers.enableAll(); this.r.clippingPlanes = []; } else { this.cam.layers.set(0); this.ver.forEach(n => this.cam.layers.enable(n)); this.r.clippingPlanes = this.corte; }
    super.dibujar(p, rt);
  }
  // el «hasta aquí» de unas pistas, ya con su color de cine → destino
  hasta(p: Plano, t: number, fps: number, tomas: number, semilla: number, ver: number[], corte: THREE.Plane[], destino: THREE.WebGLRenderTarget) { this.ver = ver; this.corte = corte; this.salida = destino; this.pintar(t, fps, [{ plano: p, peso: 1 }], tomas, semilla); }
  // cobertura real de una pista: lo que tapa de un fondo blanco
  mate(p: Plano, t: number, fps: number, n: number, ver: number[], corte: THREE.Plane[]) {
    const r = this.r, val = (v: number | ((t: number) => number) | undefined, tt: number) => (v === undefined ? 0 : typeof v === 'function' ? v(tt) : v), o = PHI.map(g => orden(n, g)), fo = p.escena.background, ni = p.escena.fog; p.escena.fog = null; this.ver = ver; this.corte = corte;
    for (const [col, dst] of [['#000000', this.negro], ['#ffffff', this.blanco]] as [string, THREE.WebGLRenderTarget][]) {
      p.escena.background = new THREE.Color(col); r.setRenderTarget(dst); r.setClearColor(0, 0); r.clear();
      for (let k = 0; k < n; k++) { const tk = t + ((o[0][k] + 0.5) / n - 0.5) * (p.obturador ?? 0.5) / fps, ap = val(p.apertura, tk), [lx, ly] = disco(o[1][k], n), [bx, by] = disco(o[3][k], n); G.toma.value.set(bx, by); G.t.value = tk; p.act?.(tk); p.luces?.toma(o[4][k], o[2][k], n);
        this.poner(p.cam(tk), lx * ap, ly * ap, val(p.foco, tk), halton(k + 1, 2) - 0.5, halton(k + 1, 3) - 0.5); this.dibujar(p, this.escena); this.copia.mat.uniforms.tx.value = this.escena.texture; this.copia.mat.uniforms.p.value = 1 / n; this.copia.a(r, dst, false); } }
    p.escena.background = fo; p.escena.fog = ni;
  }
  capa(modo: number, a: THREE.WebGLRenderTarget, b: THREE.WebGLRenderTarget | null, conMate: boolean) { const u = this.pMat.uniforms; u.modo.value = modo; u.a.value = a.texture; u.b.value = b?.texture ?? null; u.n.value = this.negro.texture; u.w.value = this.blanco.texture; u.mate.value = conMate ? 1 : 0; this.r.setRenderTarget(this.capaRT); this.r.render(this.pEsc, this.pCam);
    const buf = new Uint8Array(this.ancho * this.alto * 4); this.r.readRenderTargetPixels(this.capaRT, 0, 0, this.ancho, this.alto, buf); return buf; }
}
import { G } from './motor';

const imagen = async (url: string) => { const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status); return createImageBitmap(await r.blob(), { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); };
const textura = (b: ImageBitmap) => { const t = new THREE.Texture(b); t.flipY = false; t.premultiplyAlpha = false; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.needsUpdate = true; return t; };
type Vivo = { m: MotorCapas; ctx: Contexto; tr: Trozo[]; C: THREE.WebGLRenderTarget[]; n: number };
type CapasProps = MontajeProps & { an: number; al: number; servidor: string; desde: number; entero: boolean };
let vivo: Promise<Vivo> | null = null, turno: Promise<unknown> = Promise.resolve();
const Capas: React.FC<CapasProps> = ({ plan, medios, tomas = 24, fuentes = [], an, al, servidor, desde, entero }) => {
  const f = useCurrentFrame() + desde, { fps } = useVideoConfig(), t = f / fps;
  useLayoutEffect(() => {
    const h = delayRender(`capas ${f}`, { timeoutInMilliseconds: 170000 });
    const pintar = async () => {
      vivo = vivo || (async () => { await cargarFuentes(fuentes); const cv = document.createElement('canvas'); cv.width = an; cv.height = al; const m = new MotorCapas(cv, an, al), cab = medios.cabeza || [];
        const ctx: Contexto = { r: m.r, tex: { persona: { value: null }, fondo: { value: null } }, fps, plan, medios, src: x => segundoDe(medios, x), cabeza: (x, s = 0.35) => { let a = 0, b = 0, w = 0; const T = medios.tramos.find(q => x < q.t1) || medios.tramos[medios.tramos.length - 1];
          for (let i = -8; i <= 8; i++) { const u = Math.min(T.t1, Math.max(T.t0, x + (i / 8) * s * 2)), j = Math.min(cab.length - 1, Math.max(0, Math.round((T.src + (u - T.t0) * (T.vel ?? 1)) * medios.fps))), k = Math.exp(-(i * i) / 32); a += cab[j][0] * k; b += cab[j][1] * k; w += k; } return { x: a / w, y: b / w }; } };
        const tr = await armarE5(ctx); tr.forEach(q => { const baja = (o: THREE.Object3D, c: string) => { const k = (o.userData.capa as string) || c; if (!(o as THREE.Light).isLight && ((o as THREE.Mesh).isMesh)) o.layers.set(N[k]); o.children.forEach(x => baja(x, k)); }; baja(q.plano.escena, 'V2'); });
        const rt = () => new THREE.WebGLRenderTarget(an, al, { type: THREE.UnsignedByteType, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); return { m, ctx, tr, C: Array.from({ length: 7 }, rt), n: -1 }; })();
      const v = await vivo, m = v.m, n = Math.max(0, Math.min(medios.total - 1, Math.round(segundoDe(medios, t) * medios.fps)));
      if (n !== v.n) { const k = String(n).padStart(4, '0'), [p, q] = await Promise.all([imagen(staticFile(`${medios.persona}/${k}.webp`)), imagen(staticFile(`${medios.fondo}/${k}.jpg`))]); v.ctx.tex.persona.value?.dispose(); v.ctx.tex.fondo.value?.dispose(); v.ctx.tex.persona.value = textura(p); v.ctx.tex.fondo.value = textura(q); v.n = n; }
      const tz = v.tr[0], P = tz.plano, tm = P.tomas ? Math.round((tomas * P.tomas) / 24) : tomas, sem = Math.round(t * fps) % 997, sin: Plano = { ...P, post: x => ({ ...(P.post?.(x) || {}), destello: 0 }) }, mt = Math.max(10, Math.round(tm / 2));
      const manda = async (c: string, b: Uint8Array) => { await fetch(`${servidor}/${c}/${f}`, { method: 'POST', mode: 'no-cors', body: b as unknown as BodyInit }); };
      await manda('CAM', new TextEncoder().encode(JSON.stringify(P.cam(t))));                 // (para el vídeo original con su zoom editable)
      const usa = new Set<number>(); P.escena.traverse(o => { if ((o as THREE.Mesh).isMesh) [2, 3, 4, 5, 6, 7].forEach(k => { const l = new THREE.Layers(); l.set(k); if (o.layers.test(l)) usa.add(k); }); });
      let ult: THREE.WebGLRenderTarget;
      if (entero) { m.hasta(sin, t, fps, tm, sem, [2, 3, 4, 5, 7], [], v.C[0]); await manda('V5', m.capa(0, v.C[0], null, false)); ult = v.C[0]; }
      else {
        m.hasta(sin, t, fps, tm, sem, [2], [], v.C[0]); await manda('V2', m.capa(0, v.C[0], null, false)); ult = v.C[0]; const acu = [2];
        for (const [c, ids, corte, soloCorte] of [['V3', [3, 7], DETRAS, DETRAS], ['V4', [4], DETRAS, []], ['V5', [5, 7], [], DELANTE]] as [string, number[], THREE.Plane[], THREE.Plane[]][]) { const hay = ids.filter(i => usa.has(i)); if (!hay.length) continue; hay.forEach(i => { if (!acu.includes(i)) acu.push(i); });
          const d = v.C[Number(c[1]) - 2]; m.hasta(sin, t, fps, tm, sem, acu, corte, d); m.mate(sin, t, fps, mt, hay, soloCorte); await manda(c, m.capa(1, d, ult, true)); ult = d; }
      }
      if (usa.has(6)) { m.hasta(sin, t, fps, tm, sem, [2, 3, 4, 5, 6, 7], [], v.C[4]); m.mate(sin, t, fps, mt, [6], []); await manda('V6', m.capa(1, v.C[4], ult, true)); ult = v.C[4]; }
      const de = P.post?.(t).destello || 0; if (de > 0.0015) { m.hasta(P, t, fps, tm, sem, [2, 3, 4, 5, 6, 7], [], v.C[5]); await manda('V7', m.capa(1, v.C[5], ult, false)); ult = v.C[5]; } else await manda('V7', new Uint8Array(0));
      await manda('FINAL', m.capa(0, ult, null, false));
    };
    turno = turno.then(pintar).then(() => continueRender(h)).catch(e => cancelRender(e));
  }, [f]);
  return <AbsoluteFill style={{ background: '#000' }} />;
};
/* eslint-disable @typescript-eslint/no-explicit-any */
export const ComposicionCapas5: React.FC = () => <Composition id="Capas5" component={Capas as any} width={64} height={64} fps={30} durationInFrames={10} defaultProps={{} as any} calculateMetadata={({ props }: any) => ({ durationInFrames: props.cuadros || 1 })} />;
