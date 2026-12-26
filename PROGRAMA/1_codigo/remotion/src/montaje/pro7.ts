// CineCaptions · By Cinema Productions
// montaje/pro7.ts — los planos PROPIOS del Estilo 7 para el montaje automático (MontajePro.tsx): «cartel de cine». Cada uno recibe los mismos datos que el genérico
// del mismo nombre (catálogo: 1_codigo/montaje_pro.py, TIPOS y _hacer) y los lleva a los planos del piloto (estilo7.tsx, TIPOS7), que ya valen para cualquier texto:
// plata y rojo, Anton hasta el borde, luz dura con sombra larga, golpes secos y cuadros que se congelan. `con67` declara qué necesita y qué hace si no lo hay.
import * as THREE from 'three';
import { staticFile } from 'remotion';
import { Contexto, Trozo } from './Montaje';
import { Cam, Plano, VH } from './motor';
import { aCabeza } from './planos/comunes';
import { azar, golpe, lim, mez, sale, suave, tramo } from './curvas';
import { enPantalla } from './letras';
import { como } from './pro23';
import { FUENTES7, Kit, Plano7, Texto7, TIPOS7 } from './estilo7';
import { BLANCO, Caption7, HUESO, NEGRO, ROJO, Rotulo7, lin, muelleSeco } from './mundo7';
import { aCapa } from './capas67';
import { Ttf, leerTtf } from './fuente67';
import { FILO, aMotions, capaDibujo, colorDe, con67, conDibujo, dibujo67, congela, D, enSerie, hay, Hacer, delante, lineasDe, rostro, sinElla, uno, vista } from './pro67';

const Y = (f: number) => f * VH, RD = (t: number, c: Contexto) => Math.round(t * c.fps) / c.fps;
const VACIO = { mapa: new Map(), letra: () => ({ formas: [], avance: 0 }) } as unknown as Ttf;
const kit = async (c: Contexto, d: D, bs?: D[]): Promise<Kit> => { const caps = lineasDe(c, bs, 21).map(({ q, fin }) => new Caption7(q.map((w, i) => ({ w: w.x.replace(/[.,;:]+$/, ''), ini: w.t, fin: q[i + 1]?.t ?? fin })), fin)); return { ...c, m: (s: number) => s, silencio: [d.fin, d.fin], caps, ttf: typeof FontFace === 'undefined' ? VACIO : await leerTtf(staticFile('fuentes/anton.ttf')).catch(() => VACIO), cuadro: async (t: number) => (await congela(c, t)).persona, est: '7' }; };
// la palabra grande, tal como se escribe en un cartel: en mayúsculas y con sus acentos
const may = (x: string) => x.trim().toLocaleUpperCase().replace(/ẞ/g, 'SS');
const corta = (x: string) => [...x].length <= 3;
/** Su cabeza en el sitio del cartel: la coronilla en `y` (fracción del alto), a escala s0 → s1. */
const cabeza = (c: Contexto, d: D, y: number, por: number, crece = 0.05, x = 0.5) => { const S = (d.escala || 1.42) * por, yy = rostro(y, S).pide; return (t: number): Cam => aCabeza(c.cabeza(t, 1.1), 1080 * x, Y(yy), S * (1 + crece * lim((t - d.ini) / Math.max(0.3, d.fin - d.ini))), 0, 0); };
const cara = (d: D, y: number, por: number) => rostro(y, (d.escala || 1.42) * por);
/** La palabra detrás: llena la caja sin deformarse (las cortas no se ensanchan) y su pie queda justo por detrás de la coronilla. */
const detras = (t: string, g: number, color: string, pie: number, o: Partial<Texto7> = {}): Texto7[] => { const n = [...t].length, alto = Math.min(Y(n <= 8 ? 0.285 : 0.265), Y(pie - 0.125)); return [{ t, ancho: 944, alto, x: 540, y: Y(pie), color, golpe: g, pintado: true, tope: corta(t) ? 1.3 : 1.6, ...o }]; };
/** Una palabra larga entra en dos mitades que chocan en su segundo. */
const mitades = (t: string, g: number, pie: number): Texto7[] => { const v = [...t], k = Math.ceil(v.length / 2), b = { ancho: 948, alto: Math.min(Y(0.275), Y(pie - 0.125)), x: 540, y: Y(pie), color: ROJO, golpe: g }; return [{ ...b, t: v.slice(0, k).join(''), de: -1 }, { ...b, t: v.slice(k).join(''), de: 1 }]; };
const SOBRE = 0.06, PIE = (d: D, por: number, y = 0.385) => Math.max(0.36, cara(d, y, por).cor + SOBRE);      // el pie de la palabra asoma por detrás de la coronilla
const CORONILLA = 0.385, LUZ = (k: number): [number, number, number] => (azar(k * 7.3) > 0.5 ? [-0.75, 0.12, 1] : [0.8, 0.1, 1]);
// el color de la pared de cada plano: nunca dos iguales seguidos (los que lo llevan puesto mandan)
const FIJOS: Record<string, string> = { gancho: 'papel', nombre: 'rojo', brote: 'papel', estudio: 'papel', balanza: 'papel', puente: 'rojo', muro: 'rojo', red: 'bandas', impacto: 'negro', cierre: 'negro' };
const pared = (c: Contexto, d: D) => colorDe(c, d, p => FIJOS[p.tipo] || (p.tipo === 'estampa' && p.luz !== 'oscura' ? 'papel' : undefined), ['rojo', 'papel']);
const usa = async (k: Kit, p: Plano7): Promise<Plano> => TIPOS7[p.tipo](k, { ...p, caps: k.caps });
const trozo = (d: D, plano: Plano): Trozo => ({ ini: d.ini, fin: d.fin, plano });

/** Ella y su aire: tres mundos (su sitio en plata, a oscuras con la pared que se enciende en la palabra fuerte, papel con sombra que gira). */
const limpio7: Hacer = async (c, _e, d) => { const k = await kit(c, d, d.bloques), sin = sinElla(c, d), v = vista(), s = (Number(d.semilla) || 0) % 3, E = typeof d.empuje === 'number' && d.empuje > d.ini + 0.3 && d.empuje < d.fin - 0.2 ? RD(d.empuje, c) : 0;
  const base = { ini: d.ini, fin: d.fin, sin_persona: sin, captionY: Y(0.69), camf: cabeza(c, d, 0.36, 0.96, 0.07) }; if (sin || (v !== 'noche' && v !== 'dia' && s === 0 && !E)) return trozo(d, await usa(k, { ...base, tipo: 'lugar' }));
  if (v === 'dia' || (v !== 'noche' && s === 2 && !E)) return trozo(d, await usa(k, { ...base, tipo: 'cartel', campo: 'hueso', luz: LUZ(d.ini) }));
  const cam = base.camf; return trozo(d, await usa(k, { ...base, tipo: 'cartel', campo: E && pared(c, d) === 'papel' ? 'apagado_papel' : 'apagado', luz: LUZ(d.ini), golpe: E || undefined, camf: t => { const q = cam(t); return E && t >= E - 0.5 / c.fps ? { ...q, s: q.s * 1.10 } : q; } })); };

/** El cartel: ella delante de la pared con LA palabra pintada; hasta que la dice, está a oscuras. Si es larga, dos mitades que chocan. */
const estampa7: Hacer = async (c, _e, d) => { const k = await kit(c, d, d.bloques), g = RD(d.clave.t, c), t = may(d.clave.texto), osc = d.luz === 'oscura', pap = pared(c, d) === 'papel', larga = [...t].length > 9, sin = sinElla(c, d), pie = sin ? 0.60 : PIE(d, 1.0);
  const tx = osc && larga ? mitades(t, g, pie) : detras(t, g, osc && !pap ? BLANCO : NEGRO, pie); return trozo(d, await usa(k, { tipo: 'cartel', ini: d.ini, fin: d.fin, sin_persona: sin, campo: osc ? (larga ? 'negro' : pap ? 'apagado_papel' : 'apagado') : 'hueso', golpe: osc && !larga ? g : undefined, luz: LUZ(d.ini + 3), textos: tx, captionY: Y(0.70), camf: cabeza(c, d, CORONILLA, 1.0, 0.05) })); };

/** Un verbo con fuerza: a oscuras con lo de antes; en la palabra se enciende la pared y su sombra la cruza. */
const vertigo7: Hacer = async (c, _e, d) => { const pap = pared(c, d) === 'papel'; const g = RD(d.clave.t, c), t = may(d.clave.texto), sin = sinElla(c, d), k = await kit(c, d, [{ filas: uno(d.previo), fin: g }, { filas: uno(d.pie), fin: d.fin }]);
  return trozo(d, await usa(k, { tipo: 'cartel', ini: d.ini, fin: d.fin, sin_persona: sin, campo: pap ? 'apagado_papel' : 'apagado', golpe: g, luz: LUZ(d.ini), textos: detras(t, g, pap ? ROJO : BLANCO, sin ? 0.6 : PIE(d, 1.0)), captionY: Y(0.70), camf: cabeza(c, d, CORONILLA, 1.0, 0.09) })); };

/** Una palabra corta o una cifra: primer plano, negro, y la palabra roja que cae delante y detrás de un golpe. */
const impacto7: Hacer = async (c, _e, d) => { const g = RD(Math.max(d.ini + 0.1, d.clave.t), c), t = may(d.clave.texto), sin = sinElla(c, d), k = await kit(c, d, [{ filas: uno(d.previo), fin: g }, { filas: uno(d.pie), fin: d.fin }]);
  return trozo(d, await usa(k, { tipo: 'cartel', ini: d.ini, fin: d.fin, sin_persona: sin, campo: 'negro', luz: LUZ(d.ini + 1), captionY: Y(0.70), textos: [{ t, ancho: 900, alto: Y(0.17), x: 540, y: sin ? Y(0.58) : Y(delante(cara(d, 0.24, 1.18), 0.775, 0.17)), color: BLANCO, golpe: g, delante: true, sombra: [18, 22], tope: 1.45 }], camf: cabeza(c, d, sin ? 0.38 : 0.24, 1.18, 0.10) })); };

/** La primera frase: tres carteles en tres cortes secos (rojo, negro, papel), cada uno en su palabra. */
const gancho7: Hacer = async (c, _e, d) => { const sin = sinElla(c, d), g = RD(d.clave.t, c), rem = hay(d.remate) && d.remate.t < d.fin - 0.25 ? RD(d.remate.t, c) : 0, pie = hay(d.pie) && d.pie.t < d.fin - 0.2 ? RD(d.pie.t, c) : 0, L = uno(d.linea), tc = may(d.clave.texto), larga = [...tc].length > 8;
  const c1 = RD(Math.min(g - 0.10, d.fin - 0.4), c), c2 = pie && (rem || d.fin) - pie > 0.3 && pie > g + 0.34 ? pie : rem > g + 0.34 ? rem : 0, frio = await congela(c, d.ini + 0.02), k = await kit(c, d), quieto = { ...k, tex: { ...k.tex, persona: frio.persona } }, com = { sin_persona: sin, captionY: Y(0.70) }, yG = (por: number) => (sin ? 0.52 : PIE(d, por));
  const ult = L.length === 1 && !corta(L[0].texto) ? L[0] : undefined, k1 = { ...quieto, caps: ult ? [] : (await kit(c, d, [{ filas: L, fin: c1 }])).caps };
  const v = [{ desde: d.ini, plano: await usa(k1, { ...com, tipo: 'cartel', ini: d.ini, fin: c1, campo: 'rojo', luz: [-0.75, 0.12, 1], camf: cabeza(c, { ...d, fin: c1 }, CORONILLA, 1.05, 0.04), textos: [...detras(may(d.grande.texto), d.ini + 0.1, BLANCO, yG(1.05), { ya: true }), ...(ult ? [{ t: may(ult.texto), ancho: 944, alto: Y(0.14), x: 540, y: Y(delante(cara(d, CORONILLA, 1.05), 0.79, 0.14)), color: BLANCO, golpe: RD(ult.t, c), ya: true, delante: true, sombra: [16, 20] as [number, number], tope: 1.4 }] : [])] }) }];
  v.push({ desde: c1, plano: await usa({ ...quieto, caps: [] }, { ...com, tipo: 'cartel', ini: c1, fin: c2 || d.fin, campo: 'negro', luz: [0.8, 0.1, 1], camf: cabeza(c, { ...d, ini: c1, fin: c2 || d.fin }, CORONILLA, 1.14, 0.05), textos: larga ? mitades(tc, g, yG(1.14)) : detras(tc, g, ROJO, yG(1.14), { pintado: false }) }) });
  if (c2) { const kk = await kit(c, d, pie ? [{ filas: [d.pie], fin: rem || d.fin }] : []), tr = rem ? may(d.remate.texto) : ''; v.push({ desde: c2, plano: await usa(kk, { ...com, tipo: 'cartel', ini: c2, fin: d.fin, campo: 'hueso', luz: [-0.9, -0.05, 1], camf: cabeza(c, { ...d, ini: c2 }, CORONILLA, 0.90, 0.05), textos: tr ? detras(tr, rem, NEGRO, yG(0.9)) : [] }) }); }
  return enSerie(d.ini, d.fin, v, c.fps); };

/** Quién habla: su sitio en plata y, en el nombre, el cuadro se para: cartel rojo, su silueta con sombra dura, nombre detrás, apellido delante y la faja del lugar. */
const nombre7: Hacer = async (c, _e, d) => { const [n, a] = d.nombre as { texto: string; t: number }[], g = RD(Math.max(d.ini, n.t), c), sin = sinElla(c, d), pre = uno(d.previo), antes = g - d.ini > 0.28, k = await kit(c, d, antes ? [{ filas: pre, fin: g }] : []), cam = cabeza(c, d, 0.34, 1.0, 0.07), v: { desde: number; plano: Plano }[] = [];
  if (antes) v.push({ desde: d.ini, plano: await usa(k, { tipo: 'lugar', ini: d.ini, fin: g, sin_persona: sin, captionY: Y(0.69), camf: cabeza(c, { ...d, fin: g }, 0.36, 0.93, 0.05) }) });
  const ap = may(a?.texto || ''), r0 = cara(d, 0.34, 1.0), aA = [...ap].length > 12 ? 0.10 : 0.142, yA = sin ? 0.728 : delante(r0, 0.728, aA), yN = sin ? 0.50 : Math.max(0.36, r0.cor + 0.062), lu = hay(d.lugar) ? [{ t: may(d.lugar.texto), ancho: Math.min(560, 90 + 62 * [...d.lugar.texto].length), alto: Y(0.05), x: 610, y: Y(Math.min(0.87, yA + 0.065)), color: BLANCO, golpe: RD(d.lugar.t, c), delante: true, tope: 1.3 }] : [], fija = cam(g + 0.05);
  v.push({ desde: antes ? g : d.ini, plano: await usa({ ...k, caps: [] }, { tipo: 'congelado', ini: g, fin: d.fin, congela: g + 0.05, sin_persona: sin, camf: t => ({ ...fija, s: fija.s * (1 + 0.07 * lim((t - g) / 1.3)) }), textos: [{ t: may(n.texto), ancho: 916, alto: Y(Math.min(0.27, yN - 0.125)), x: 534, y: Y(yN), color: BLANCO, sombra: [24, 28], golpe: g, tope: 1.35 }, { t: ap || ' ', ancho: Math.min(900, 330 + 86 * [...ap].length), alto: Y(aA), x: 540, y: Y(yA), color: BLANCO, sombra: [18, 22], golpe: RD(Math.max(g + 0.12, a?.t ?? d.fin), c), delante: true, tope: 1.35 }, ...lu] }) });
  return enSerie(d.ini, d.fin, v, c.fps); };

/** La cifra cuenta a oscuras y, al llegar, se enciende la pared: el número blanco, enorme, con la sombra de ella encima. */
const cifra7: Hacer = async (c, _e, d) => { const pap = pared(c, d) === 'papel'; const g = RD(d.golpe, c), sin = sinElla(c, d), k = await kit(c, d, [...(d.bloques || []), ...(hay(d.pie) ? [{ filas: [d.pie], fin: Math.min(d.fin, ...(d.bloques || []).flatMap((b: D) => b.filas.map((f: D) => f.t)).filter((t: number) => t > d.pie.t)) }] : [])]);
  const pone = (v: number) => { const f = v.toFixed(d.decimales || 0).split('.'), m = f[0].replace(/\B(?=(\d{3})+(?!\d))/g, d.miles ?? '.'); return `${d.antes || ''}${m}${f[1] ? (d.coma ?? ',') + f[1] : ''}${d.despues || ''}`.trim(); }, pie = sin ? 0.58 : PIE(d, 1.0), y = Y(pie), al = Math.min(Y(0.25), Y(pie - 0.125)), fin = may(pone(d.valor));
  const plano = await usa(k, { tipo: 'cartel', ini: d.ini, fin: d.fin, sin_persona: sin, campo: pap ? 'apagado_papel' : 'apagado', golpe: g, luz: LUZ(d.ini), textos: detras(fin, g, pap ? NEGRO : BLANCO, pie, { alto: al, tope: 1.35 }), captionY: Y(0.70), camf: cabeza(c, d, CORONILLA, 1.0, 0.07) }), T0 = Math.max(d.ini, g - 0.55), N = 8, act = plano.act, ref = plano.cam((d.ini + d.fin) / 2);
  const ps = Array.from({ length: N }, (_, i) => { const r = new Rotulo7(may(pone(d.valor * (0.10 + 0.86 * sale(i / (N - 1), 2.2)))), { ancho: 944, alto: al, color: ROJO, luz: 1.2, gasta: 0.2, tope: 1.35, orden: -2 }); plano.escena.add(aCapa(3, r.grupo)); return r; });
  return trozo(d, { ...plano, act: t => { act?.(t); const f = Math.round(t * c.fps) / c.fps, u = lim((f - T0) / Math.max(0.1, g - T0)), i = f < g - 1e-4 && f >= T0 ? Math.min(N - 1, Math.floor(u * N)) : -1; ps.forEach((p, j) => { p.grupo.visible = j === i; if (j === i) p.en(ref, 540, y, -0.605); }); } }); };

/** Un dibujo recortado como en un cartel: su sombra dura (`canto`) y, si hace falta separarlo del fondo, un `filo`. */
const LISO = 'uniform vec3 col; void main(){ float a=texture2D(map,u).a*k; if(a<.004) discard; gl_FragColor=vec4(col,a); }';
const recorte7 = (c: Contexto, o: D, orden: number, canto: string, filo?: string, adelanta = 0) => { const D7 = dibujo67(c, o, orden, adelanta), G = new THREE.Group(); for (let j = 1; j <= 9; j++) { const s = capaDibujo(D7.map, orden - 0.2, LISO, { col: { value: lin(canto) } }); s.malla.position.set(0.0042 * j, -0.0046 * j, -0.0002); G.add(s.malla); } if (filo) G.add(capaDibujo(D7.map, orden - 0.1, FILO, { col: { value: lin(filo) }, g: { value: 0.011 } }).malla); G.add(D7.malla); return { G, previo: D7.previo, pon: (ve: boolean, x: number, y: number, z: number, s: number, giro: number) => { G.visible = ve && !!D7.map.value; G.position.set(x, y, z); G.scale.set(s, s / D7.pr, s); G.rotation.z = giro; } }; };

/** Lo que se nombra, recortado como en un cartel: cae de golpe con su sombra dura detrás de ella (o a su lado) y, si hay palabra, va delante. */
const objeto7: Hacer = async (c, _e, d) => { const o = d.objeto, g = RD(d.golpe, c), sin = sinElla(c, d), cl = hay(d.clave) ? d.clave : null, k = await kit(c, d, d.bloques), campo = pared(c, d) === 'papel' ? 'hueso' : 'rojo', lado = !cl && d.sitio === 'lado' && !sin, r0 = cara(d, 0.43, 0.92), yC = sin ? 0.72 : delante(r0, 0.70, 0.125);
  const plano = await usa(k, { tipo: 'cartel', ini: d.ini, fin: d.fin, sin_persona: sin, campo, luz: LUZ(d.ini), captionY: Y(cl ? yC + 0.075 : 0.70), textos: cl ? [{ t: may(cl.texto), ancho: 900, alto: Y(0.125), x: 540, y: Y(yC), color: BLANCO, sombra: [16, 20], delante: true, golpe: RD(cl.t, c), tope: 1.4 }] : [], camf: cabeza(c, d, sin ? 0.4 : lado ? 0.40 : 0.43, lado ? 0.95 : 0.92, 0.05, lado ? 0.40 : 0.5) });
  const P = recorte7(c, o, lado ? 119 : -1.4, NEGRO); plano.escena.add(aCapa(lado ? 5 : 3, P.G));
  const act = plano.act, ref = plano.cam((d.ini + d.fin) / 2), an = lado ? 520 : cl ? 760 : 820, px = lado ? 806 : 540, py = Y(lado ? 0.40 : sin ? 0.42 : 0.285);
  return trozo(d, { ...plano, previo: P.previo, act: t => { act?.(t); const q = t - (g - 0.06), z = lado ? 0.06 : -0.55, p = enPantalla(ref, px, py, z), e = muelleSeco(q, 0.14); P.pon(q >= 0, p.x, p.y, z, (an / 1000) * p.k * mez(1.4, 1, e) * (1 + 0.03 * golpe(t - g - 0.1, 0.02, 0.1)), mez(-0.16, lado ? 0.05 : -0.03, e) + 0.012 * Math.sin(t * 1.3)); } }); };

/** Un brote que nace (de un engranaje si se habla de industria o técnica; si no, de su maceta) sobre papel; la letra está pintada en el suelo. */
const brote7: Hacer = async (c, _e, d) => { const [a, b] = d.arco as { texto: string; t: number }[], dos = hay(b), k = await kit(c, d, [{ filas: uno(d.previo), fin: a.t }]), dicho = [a.texto, dos ? b.texto : '', ...uno(d.previo).map(x => x.texto)].join(' ');
  return trozo(d, await usa(k, { tipo: 'brote', ini: d.ini, fin: d.fin, maceta: !/ing[eé]n|engin|ind[uú]str|m[aá]quin|machin|tecn|techn|f[aá]bric|fabrik|motor|mec[aá]n|инженер|техн/i.test(dicho), camf: () => ({ cx: 540, cy: 960, s: 1 }), captionY: 0, textos: [{ t: may(a.texto), golpe: RD(a.t, c) }, ...(dos ? [{ t: may(b.texto), golpe: RD(Math.max(a.t + 0.28, b.t), c) }] : [])] as Texto7[] })); };

/** Lo aprendido, tomo a tomo: cada idea cae como un libro y su lomo la dice; los golpes que sobran son tomos lisos. */
const estudio7: Hacer = async (c, _e, d) => { const con = [d.clave, d.pie, d.remate].filter(hay).filter((x: D) => x.t < d.fin - 0.15).sort((x: D, y: D) => x.t - y.t), ts = con.map((x: D) => ({ t: may(x.texto), golpe: RD(x.t, c) })), k = await kit(c, d, [{ filas: uno(d.previo), fin: d.fin }]);
  for (const t of (d.caen || []) as number[]) { if (ts.length >= 5) break; if (ts.every(x => Math.abs(x.golpe - t) > 0.42) && t < d.fin - 0.3) ts.push({ t: ' ', golpe: RD(t, c) }); } ts.sort((x, y) => x.golpe - y.golpe); return trozo(d, await usa(k, { tipo: 'libros', ini: d.ini, fin: d.fin, textos: ts as Texto7[], camf: () => ({ cx: 540, cy: 960, s: 1 }), captionY: Y(0.20) })); };

/** La idea grande: la palabra SON los pilares, lo que sigue es el tablero, y ella arriba, delante del sol. Sin voz, otro ángulo y la sombra gira. */
const puente7: Hacer = async (c, _e, d) => { const g = RD(d.clave.t, c), sin = sinElla(c, d), tr = ((d.tramos || []) as number[]).filter(t => t > g + 0.2), vu = RD(d.vuelo && d.vuelo > g + 0.6 && d.vuelo < d.fin - 0.25 ? d.vuelo : d.fin, c), hp = hay(d.pie) && d.pie.t < vu - 0.1, gp = RD(Math.min(vu - 0.3, Math.max(g + 0.42, hp ? d.pie.t : tr[0] ?? g + 0.5)), c), h = c.cabeza((d.ini + d.fin) / 2, 1.2);
  const antes = g - d.ini > 0.45, k = await kit(c, d, antes ? [{ filas: uno(d.previo), fin: g }] : []), v: { desde: number; plano: Plano }[] = []; if (antes) v.push({ desde: d.ini, plano: await usa(k, { tipo: 'cartel', ini: d.ini, fin: g, sin_persona: sin, campo: 'apagado', luz: LUZ(d.ini), captionY: Y(0.69), camf: cabeza(c, { ...d, fin: g }, 0.34, 1.12, 0.10) }) });
  v.push({ desde: antes ? g : d.ini, plano: await usa({ ...k, caps: [], silencio: [vu, d.fin] }, { tipo: 'puente', ini: antes ? g : d.ini, fin: d.fin, sin_persona: sin, silencio: [vu, Math.max(d.fin, vu + 0.6)], remate: d.remate ? RD(d.remate, c) : undefined, cabeza: { x: h.x, y: h.y, alto: Number(c.plan.cabeza) || 0.11 }, camf: () => ({ cx: 540, cy: 960, s: 1 }), textos: [{ t: may(d.clave.texto), golpe: g }, { t: hp ? may(d.pie.texto) : ' ', golpe: gp }] as Texto7[] }) });
  const s = enSerie(d.ini, d.fin, v, c.fps); aMotions(s.plano); return s; };

/** Dos cosas que se comparan: ella es el fiel; las dos cuelgan de la viga y se nivelan al decir la segunda. */
const balanza7: Hacer = async (c, _e, d) => { const sin = sinElla(c, d), yJ = sin ? 0.33 : Math.max(0.28, cara(d, CORONILLA - 0.01, 0.70).cor - 0.045), k = await kit(c, d, [{ filas: uno(d.previo), fin: d.clave.t }]), g1 = RD(d.izq.t, c), g2 = RD(Math.max(d.der.t, d.izq.t + 0.3), c);
  return trozo(d, await usa(k, { tipo: 'balanza', ini: d.ini, fin: d.fin, sin_persona: sin, captionY: Y(0.8), camf: cabeza(c, d, CORONILLA - 0.01, 0.70, 0.05), textos: [{ t: may(d.clave.texto), ancho: 944, alto: Y(Math.min(0.165, yJ - 0.125)), x: 540, y: Y(yJ), golpe: RD(d.clave.t, c), tope: 1.6 }, { t: may(d.izq.texto), golpe: g1 }, { t: may(d.der.texto), golpe: g2 }] as Texto7[] })); };

/** Crecer, llegar a más: la palabra se multiplica en bandas que se estiran desde ella hasta salirse del cuadro. */
const red7: Hacer = async (c, _e, d) => { const g = RD(Math.max(d.ini + 0.12, d.clave.t), c), pie = uno(d.pie), k = await kit(c, d, [{ filas: uno(d.previo), fin: g }, { filas: pie, fin: d.fin }]); return trozo(d, await usa(k, { tipo: 'expande', ini: d.ini, fin: d.fin, golpe: g, sin_persona: sinElla(c, d), captionY: Y(0.70), camf: cabeza(c, d, 0.33, 1.0, -0.10), textos: [{ t: may(d.clave.texto), golpe: g }] as Texto7[] })); };

/** Mucha información: un muro de teclas de todas las lenguas que escribe la palabra; si da tiempo, saltan y forman un tomo enorme con ella en la tapa. */
const muro7: Hacer = async (c, _e, d) => { const g = RD(d.clave.t, c), t = may(d.clave.texto), tomo = d.fin - g > 1.55, gW = RD(Math.min(d.fin - 0.5, Math.max(g + 1.05, d.fin - 0.95)), c), k = await kit(c, d, [{ filas: uno(d.previo), fin: g }]); return trozo(d, await usa(k, { tipo: 'data', ini: d.ini, fin: d.fin, solo_muro: !tomo, camf: () => ({ cx: 540, cy: 960, s: 1 }), captionY: Y(0.2), textos: [{ t, golpe: g }, { t, golpe: tomo ? gW : d.fin + 9 }] as Texto7[] })); };

/** El cierre: humo rojo, el título pequeño y una línea que lo subraya; en claro, tinta sobre papel. Si el vídeo tiene su dibujo, cae encima como un recorte. */
const cierre7: Hacer = async (c, _e, d) => { const L = uno(d.lineas), k = await kit(c, d), cla = d.luz === 'clara', dib = conDibujo(d), pie = hay(d.pie), n = L.length - 1, lar = Math.max(...L.map(x => [...x.texto].length), 1), alto = Math.min(118, 1500 / lar + 26), hT = alto * (1.42 + n * 1.45) + (pie ? 92 : 0), an = dib ? Math.min(640, 1100 - hT) : 0, arriba = 920 - (an + 100 + hT) / 2, y0 = dib ? arriba + an + 100 + alto : 960 - (n * alto * 1.45) / 2 + alto * 0.3, yl = y0 + n * alto * 1.45 + alto * 0.42;
  const tx: Texto7[] = L.map((x, i) => ({ t: may(x.texto), ancho: 780, alto, tope: 1.0, x: 540, y: y0 + i * alto * 1.45, golpe: RD(x.t, c) })); if (pie) tx.push({ t: may(d.pie.texto), ancho: 620, alto: 44, tope: 1.05, x: 540, y: yl + 92, golpe: RD(d.pie.t, c), color: '#D9D2C8' });
  const plano = await usa(k, { tipo: 'titulo', ini: d.ini, fin: d.fin, clara: cla, linea: yl, textos: tx }); if (!dib) return trozo(d, plano);
  const g = RD(d.golpe ?? d.ini + 0.12, c), P = recorte7(c, d.objeto, 9, cla ? NEGRO : ROJO, cla ? undefined : HUESO, 0.5), act = plano.act, p = enPantalla(plano.cam(d.ini), 540, arriba + an / 2, 0.004); plano.escena.add(aCapa(5, P.G)); return trozo(d, { ...plano, previo: P.previo, act: t => { act?.(t); const e = muelleSeco(t - g + 0.05, 0.14); P.pon(t >= g - 0.05, p.x, p.y, 0.004, (an / 1000) * p.k * mez(1.45, 1, e) * (1 + 0.03 * golpe(t - g - 0.1, 0.02, 0.1)), mez(-0.16, -0.02, e) + 0.010 * Math.sin(t * 1.3)); } }); };

const F = FUENTES7, sin = (t: string) => ({ sin: t });
export const PLANOS7: Record<string, Hacer> = {
  limpio: con67(F, sin('su vídeo entero en plata, con más luz'), limpio7), estampa: con67(F, sin('la palabra sola, a media altura, en la pared'), estampa7), vertigo: con67(F, sin('la palabra sola en la pared que se enciende'), vertigo7), impacto: con67(F, sin('la palabra roja en el centro'), impacto7),
  gancho: con67(F, sin('los tres carteles, sin nadie delante'), gancho7), nombre: con67(F, sin('el cartel rojo con el nombre y la faja'), nombre7), cifra: con67(F, sin('la cifra sola en la pared'), cifra7), objeto: con67(F, { objeto: true, sin: 'sin dibujo: ella en su sitio con lo que dice' }, objeto7, (c, e, d) => limpio7(c, e, { ...d, bloques: [...(d.bloques || []), ...(hay(d.clave) && !(d.bloques || []).length ? [{ filas: [d.clave], fin: d.fin }] : [])] })),
  brote: con67(F, sin('no la necesita'), brote7), estudio: con67(F, sin('no la necesita'), estudio7), puente: con67(F, sin('el puente y el sol, sin nadie arriba'), puente7), balanza: con67(F, sin('la viga y los dos pesos'), balanza7), red: con67(F, sin('las bandas solas'), red7), muro: con67(F, sin('no la necesita'), muro7), cierre: con67(F, sin('no la necesita'), cierre7) };
void como; void HUESO; void lin; void suave; void tramo;
