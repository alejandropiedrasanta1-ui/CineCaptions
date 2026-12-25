// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/estilo/Pildora.tsx — v6.14: la píldora bajo el caption, rehecha: una placa del material del estilo que se despliega desde un OBJETO que
// hace lo que se dice (la campana suena, el corazón late, el pin cae con su bandera, los billetes llegan mientras la cifra cuenta). La de antes medía un dedo
// y era igual en los nueve estilos. Mismas props que AcompananteT5 más `pielE` (la piel) y `golpe` (s del clip en que aterriza).
import React from 'react';
import { AbsoluteFill, staticFile, useCurrentFrame } from 'remotion';
import { arco, caida, Chispas, clamp, CORAZON, elp, F, golpe as chispa, io, L, Letrero, Lienzo, Luz, Onda, Persona, Piel, pol, rr, sale, tiembla, tr, useC, Visto } from '../tema/base';
import { conMiles, Cosa, Placa, placaDe, quieta, sobre, usarImagen, useCuadro, usarPiel } from './comun';
import { EmojiAnimado } from '../Emoji';
import type { AcompananteProps } from '../Acompanantes';

const ETIQUETAS: Record<string, [string, string]> = { seguir: ['Seguir', 'Siguiendo'], follow: ['Follow', 'Following'], like: ['Me gusta', 'Te gusta'], suscribir: ['Suscribirse', 'Suscrito'], subscribe: ['Subscribe', 'Subscribed'],
  comentar: ['Comentar', 'Comentado'], comment: ['Comment', 'Commented'], compartir: ['Compartir', 'Compartido'], share: ['Share', 'Shared'], guardar: ['Guardar', 'Guardado'], save: ['Save', 'Saved'] };
const CUAL: Record<string, string> = { follow: 'seguir', subscribe: 'suscribir', comment: 'comentar', share: 'compartir', save: 'guardar' };

/** Los objetos que la biblioteca del tema no tiene (o tiene de otra manera), en su cuadro de 400. */
const Pin: React.FC<{ g: number; pais: string }> = ({ g, pais }) => {
  const { id } = useC(), y = caida(g, 260), c = `${id}ban`;
  return <g><Onda x={0} y={150} r={130} g={g} plana /><g transform={`translate(0 ${y}) rotate(${tiembla(g, 20, 6) * 5} 0 150)`}>
    <F d="M0 150C-34 86-96 34-96-34A96 96 0 0 1 96-34C96 34 34 86 0 150Z" m="a" b="r" /><Luz d={elp(-40, -76, 22, 13)} o={0.5} t="rotate(-36 -40 -76)" />
    <F d={elp(0, -34, 64)} m="blanco" b="l" />{pais && <><clipPath id={c}><path d={elp(0, -34, 57)} /></clipPath>
      <image href={staticFile(`mapa/banderas/${pais}.svg`)} x={-86} y={-91} width={172} height={114} preserveAspectRatio="xMidYMid slice" clipPath={`url(#${c})`} transform={`skewY(${Math.sin(g * 5) * 1.6})`} /></>}</g></g>;
};
const Dona: React.FC<{ g: number; valor: number }> = ({ g, valor }) => {
  const q = io(clamp((g + 0.02) / 0.85)) * clamp(valor / 100);
  return <g transform={`rotate(${tiembla(g, 18, 5) * 4})`}><L d={arco(0, 0, 112, 0, 359.9)} m="gris" w={46} o={0.5} /><L d={arco(0, 0, 112, 0, Math.max(0.5, 359.9 * q))} m="a" w={46} />
    <g transform={`rotate(${360 * q})`}><F d={elp(0, -112, 31)} m="blanco" b="r" /></g><Chispas r={172} g={g - 0.82} n={12} /></g>;
};
const Corazon: React.FC<{ g: number; k: number }> = ({ g, k }) => {
  const { P } = useC();
  const s = (1 + 0.16 * chispa(g - 0.42, 7) + 0.045 * Math.max(0, Math.sin((g - 0.5) * 7)) * clamp((g - 0.8) / 0.3)) * 1.62;
  return <g><Chispas r={185} g={g - 0.42} n={12} /><g transform={`scale(${s}) translate(0 -6)`}><F d={CORAZON} m={k < 0.5 ? 'gris' : P.gama === 'natural' || P.gama === 'rojo' ? 'rojo' : 'a'} b="r" />{k > 0.5 && <Luz d={elp(-42, -40, 15, 9)} o={0.6} t="rotate(-38 -42 -40)" />}</g></g>;
};
const Marcador: React.FC<{ g: number; k: number; tinta?: boolean }> = ({ g, k, tinta }) => (          // (`tinta`: sobre un marcador claro, el visto blanco no se veía)
  <g transform={`translate(0 ${-26 * chispa(g - 0.42, 8)})`}><F d="M-78-140H78V140L0 78L-78 140Z" m={k > 0.5 ? 'a' : 'gris'} b="v" /><Luz d={rr(-58, -120, 18, 190, 9)} o={0.35} />{k > 0.5 && <Visto y={-32} s={110} q={tr(g, 0.46, 0.22)} m={tinta ? 'tinta' : 'blanco'} w={0.2} />}</g>
);
const Seguidor: React.FC<{ g: number; k: number }> = ({ g, k }) => (
  <g><g transform="translate(-22 26)"><Persona x={0} y={0} s={2.1} /></g><g transform={`translate(104 86) scale(${1 + 0.22 * chispa(g - 0.42, 8)})`}><F d={elp(0, 0, 58)} m={k > 0.5 ? 'verde' : 'a'} b="r" />
    {k > 0.5 ? <Visto s={84} q={tr(g, 0.44, 0.2)} /> : <L d="M-26 0H26M0-26V26" m="blanco" w={15} />}</g></g>
);
const Papel: React.FC<{ g: number; k: number }> = ({ g, k }) => {
  const v = clamp((g - 0.42) / 0.5), x = 150 * entraSuave(v) - 40 * Math.sin(clamp((g + 0.1) / 0.5) * Math.PI) * (1 - v);
  return <g>{v > 0 && <L d={`M${-190 + 40 * v} 120C-120 130-60 90 ${x - 90} ${40 - 70 * v}`} m="blanco" w={7} trama="4 18" o={1 - v * 0.6} />}
    <g transform={`translate(${x * 0.5} ${-60 * entraSuave(v) + quieta(g, 6)}) rotate(${-10 * v})`}><F d={pol([[-160, -10], [160, -130], [40, 140]])} m="blanco" b="d" /><F d={pol([[-160, -10], [160, -130], [-52, 40]])} m="claro" b="l" /><F d={pol([[-52, 40], [160, -130], [-30, 118]])} m={k > 0.5 ? 'a' : 'b'} b="v" /></g></g>;
};
const entraSuave = (q: number) => q * q * (3 - 2 * q);

export type PildoraProps = AcompananteProps & { pielE?: Partial<Piel>; golpe?: number };

export const PildoraE: React.FC<PildoraProps> = ({ tipo = 'sticker', texto = '', kicker = '', valor = '', unidad = '', signo = '', pais = '', sticker = '', accion = 'seguir', y = 66, escala = 1, pielE, golpe = 0.3 }) => {
  usarImagen(tipo === 'lugar' && pais ? `mapa/banderas/${pais}.svg` : '');
  const { P, clase, css, mide, brinca } = usarPiel(pielE), f = useCurrentFrame(), { fps, width: W, height: H, durationInFrames } = useCuadro(), t = f / fps, dur = durationInFrames / fps, g = t - golpe;
  const U = (Math.min(W, H) / 1080) * escala, q = placaDe(P), que = CUAL[accion] || accion, boton = tipo === 'redes', hecho = boton && g > 0.42, k = hecho ? 1 : 0;
  // lo que dice
  const limpio = String(valor || '').replace(/,/g, ''), n = parseFloat(limpio), dec = (limpio.split('.')[1] || '').length, cuenta = isFinite(n) ? conMiles(n * io(clamp((g + 0.05) / 0.85)), dec) : valor;
  const pre = tipo === 'dinero' ? signo || '$' : '', post = tipo === 'cifra' && signo === '%' ? '%' : '', [antes, despues] = ETIQUETAS[accion] || [texto || 'Seguir', texto || 'Seguir'];
  const esCifra = tipo === 'cifra' || tipo === 'dinero' || tipo === 'tiempo', grande = esCifra ? `${pre}${cuenta}${post}` : boton ? (hecho ? despues : antes) : texto;
  const final = esCifra ? `${pre}${isFinite(n) ? conMiles(n, dec) : valor}${post}` : boton ? (mide(antes, 10) > mide(despues, 10) ? antes : despues) : texto, chica = esCifra ? unidad : kicker;
  // medidas (en unidades del lienzo: 1 = 1 px de un video de 1080)
  const h = 124, lado = 236, hueco = tipo === 'cifra' && !post ? 172 : tipo === 'dinero' || tipo === 'tiempo' ? 142 : boton && que === 'comentar' ? 178 : boton && que !== 'like' && que !== 'seguir' ? 138 : 134, tope = 620 - hueco, px0 = esCifra ? 78 : 58, pxG = Math.min(px0, (px0 * (tope - 40)) / Math.max(1, mide(final, px0) + (esCifra && chica ? 16 + mide(chica, 36, true) : 0)));
  const pxC = Math.min(36, pxG * 0.6), anG = mide(final, pxG), anC = chica ? mide(chica, pxC, true) : 0, an = hueco + (esCifra ? anG + (chica ? 14 + anC : 0) : Math.max(anG, anC)) + 44, dx = 30;
  // la vida: el objeto cae, la placa sale de debajo, y al irse se recoge
  const s = io(clamp((t - (dur - 0.24)) / 0.24)), abre = Math.max(0, brinca(g + 0.16)) * (1 - s), wn = Math.max(0, an * Math.min(abre, 1.04)), aprieta = boton ? Math.sin(clamp((g - 0.36) / 0.2) * Math.PI) : 0;
  const x0 = -an / 2 + dx, objeto = clamp((g + 0.24) / 0.1) * (1 - s), flota = quieta(g, 2.2);
  const letraBoton = P.acabado === 'neon' || P.acabado === 'linea' ? '#fff' : sobre(P.c1), txt = boton && !hecho ? letraBoton : q.letra, uid = tipo + accion;
  const cursor = sale(clamp((g + 0.05) / 0.42)), cx = W / 2, cy = (H * y) / 100;
  const obj = (nodo: React.ReactNode) => <div style={{ position: 'absolute', left: cx + (x0 + 34) * U - (lado * U) / 2, top: cy - (lado * U) / 2 - 10 * U, opacity: objeto, transform: `scale(${1 - 0.5 * s})` }}><Lienzo P={P} lado={lado * U} uid={'pi' + uid}>{nodo}</Lienzo></div>;
  const deLaCaja = (o: string, v: any = {}) => <Cosa o={o} P={P} cx={cx + (x0 + 34) * U} cy={cy - 8 * U} lado={lado * 1.06 * U} g={g} v={v} uid={uid} style={{ opacity: objeto, transform: `scale(${1 - 0.5 * s})` }} />;
  const horas = /^(seg|min|hor|h$|s$|sec|hou|std|heure|ore)/i.test(unidad || '');
  return <AbsoluteFill className={clase}><style>{css}</style>
    <div style={{ position: 'absolute', left: cx - 200 * U, top: cy - 200 * U + flota * U }}><Lienzo P={P} lado={400 * U} uid={'pl' + uid}>
      <Placa x={x0} y={-h / 2} w={wn} h={h} m={boton && !hecho && P.acabado !== 'neon' && P.acabado !== 'linea' ? 'a' : undefined} hunde={aprieta} />
      <clipPath id={'pc' + uid}><path d={rr(x0, -h / 2 - 12, Math.max(1, wn - 10), h + 30, h * q.r)} /></clipPath>
      <g clipPath={`url(#pc${uid})`} opacity={clamp((g + 0.06) / 0.12) * (1 - s)} transform={`translate(${-26 * (1 - sale(clamp((g + 0.06) / 0.3)))} ${aprieta * 7})`}>
        {esCifra ? <><Letrero x={x0 + hueco} y={2} px={pxG} ancla="start" color={q.vivo}>{grande}</Letrero>{chica && <Letrero x={x0 + hueco + mide(grande, pxG) + 14} y={pxG * 0.14} px={pxC} ancla="start" fina color={q.letra} o={0.86 * clamp((g - 0.12) / 0.2)}>{chica}</Letrero>}</>
          : <>{chica && <Letrero x={x0 + hueco} y={-h * 0.24} px={pxC * 0.8} ancla="start" fina color={q.letra} o={0.7}>{chica}</Letrero>}<Letrero x={x0 + hueco} y={chica ? h * 0.12 : 2} px={pxG} ancla="start" color={txt}>{grande}</Letrero></>}
      </g>
      {boton && <g transform={`translate(${x0 + an * 0.72 + 150 * (1 - cursor)} ${h * 0.3 + 120 * (1 - cursor) + aprieta * 9}) scale(${1.5 - 0.16 * aprieta})`} opacity={clamp((g + 0.05) / 0.1) * (1 - clamp((g - 0.95) / 0.2))}>
        <path d="M0 0V44L11 34L19 52L28 48L20 31H35Z" fill="#fff" stroke="#111318" strokeWidth={3.4} strokeLinejoin="round" /></g>}
    </Lienzo></div>
    {tipo === 'lugar' ? obj(<Pin g={g} pais={pais} />) : tipo === 'cifra' && post ? obj(<Dona g={g} valor={isFinite(n) ? n : 0} />)
      : tipo === 'dinero' ? deLaCaja(n >= 1000 ? 'billetes' : 'monedas', { moneda: signo || '$' }) : tipo === 'tiempo' ? deLaCaja(horas ? 'cronometro' : 'calendario', { texto: String(valor) }) : tipo === 'cifra' ? deLaCaja('grafico')
      : que === 'like' ? obj(<Corazon g={g} k={k} />) : que === 'guardar' ? obj(<Marcador g={g} k={k} tinta={letraBoton !== '#fff' && letraBoton !== '#ffffff'} />) : boton && que === 'seguir' ? obj(<Seguidor g={g} k={k} />) : que === 'compartir' ? obj(<Papel g={g} k={k} />)
      : que === 'suscribir' ? deLaCaja('campana') : boton ? deLaCaja('chat')
      : <EmojiAnimado id={sticker || 'waving_hand'} lado={lado * 0.74 * U} style={{ position: 'absolute', left: cx + (x0 + 34) * U - lado * 0.37 * U, top: cy - lado * 0.37 * U + caida(g, 150) * U, opacity: objeto,
          transform: `scale(${(1 - 0.5 * s) * (1 + 0.14 * chispa(g, 8))}) rotate(${tipo === 'saludo' ? Math.sin(g * 11) * 16 * clamp(g / 0.2) * (1 - clamp((g - 1.4) / 0.4)) : tiembla(g, 16, 6) * 8}deg)`, filter: `drop-shadow(0 ${6 * U}px ${9 * U}px rgba(0,0,0,.4))` }} />}
  </AbsoluteFill>;
};
