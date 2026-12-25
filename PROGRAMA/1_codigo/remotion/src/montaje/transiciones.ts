// CineCaptions · By Cinema Productions
// montaje/transiciones.ts — cómo entra y sale cada plano: la cámara arranca o frena con fuerza (el barrido lo pone el obturador del motor).
import { Cam, Plano } from './motor';
import { Trozo } from './Montaje';
import { lim, mez } from './curvas';

// dx, dy = px de pantalla que recorre; z = cuánto cambia el tamaño (1,4 = se acerca un 40 %); s = segundos
export type Paso = { dx?: number; dy?: number; z?: number; s?: number; giro?: number };
export const conPasos = (tr: Trozo, ent?: Paso, sal?: Paso): Trozo => {
  if (!ent && !sal) return tr; const cam = tr.plano.cam;
  const mueve = (c: Cam, p: Paso, k: number): Cam => ({ ...c, cx: c.cx + ((p.dx || 0) * k) / c.s, cy: c.cy + ((p.dy || 0) * k) / c.s, s: c.s * Math.exp(Math.log(p.z || 1) * k), giro: (c.giro || 0) + (p.giro || 0) * k });
  const plano: Plano = { ...tr.plano, cam: t => { let c = cam(t);
    if (ent) { const x = lim((t - tr.ini) / (ent.s || 0.28)); if (x < 1) c = mueve(c, ent, Math.pow(1 - x, 3.2)); }                    // llega rápido y se asienta
    if (sal) { const d = sal.s || 0.16, x = lim((t - tr.fin + d) / d); if (x > 0) c = mueve(c, sal, Math.pow(x, 2.6)); }                 // toma carrerilla y sale
    return c; } };
  void mez; return { ...tr, plano };
};
