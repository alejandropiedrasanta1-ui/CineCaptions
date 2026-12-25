// CineCaptions · By Cinema Productions
// montaje/curvas.ts — las curvas del montaje PRO: entradas con peso (anticipación y asentamiento), nunca lineales.
export const lim = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const mez = (a: number, b: number, k: number) => a + (b - a) * k;
export const tramo = (t: number, a: number, b: number) => lim((t - a) / Math.max(1e-6, b - a));
export const suave = (x: number) => { x = lim(x); return x * x * (3 - 2 * x); };
export const suave5 = (x: number) => { x = lim(x); return x * x * x * (x * (x * 6 - 15) + 10); };
export const sale = (x: number, p = 4) => 1 - Math.pow(1 - lim(x), p);            // ease-out
export const entra = (x: number, p = 3) => Math.pow(lim(x), p);                   // ease-in
export const saleExpo = (x: number) => (x >= 1 ? 1 : x <= 0 ? 0 : (1 - Math.pow(2, -10 * x)) / (1 - Math.pow(2, -10)));
export const eseExpo = (x: number, p = 3) => { x = lim(x); return x < 0.5 ? Math.pow(2 * x, p) / 2 : 1 - Math.pow(2 - 2 * x, p) / 2; };
// muelle amortiguado (z = amortiguación 0–1, w = frecuencia): respuesta al escalón, 0 → 1
export const muelle = (t: number, z = 0.62, w = 14) => {
  if (t <= 0) return 0;
  if (z >= 1) return 1 - Math.exp(-w * t) * (1 + w * t);
  const wd = w * Math.sqrt(1 - z * z);
  return 1 - Math.exp(-z * w * t) * (Math.cos(wd * t) + ((z * w) / wd) * Math.sin(wd * t));
};
// golpe: sube en `a` s y cae con la constante `c`
export const golpe = (t: number, a = 0.03, c = 0.16) => (t <= 0 ? 0 : t < a ? t / a : Math.exp(-(t - a) / c));
export const anticipa = (x: number, k = 1.7) => { x = lim(x); return x * x * ((k + 1) * x - k); };       // se echa atrás antes de salir
export const pasa = (x: number, k = 1.5) => { x = lim(x) - 1; return x * x * ((k + 1) * x + k) + 1; };   // se pasa y vuelve
// azar repetible y ruido suave (cámara en mano)
export const azar = (n: number) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
export const ruido = (t: number, s = 0) => {
  const i = Math.floor(t), f = suave5(t - i);
  return mez(azar(i + s * 57), azar(i + 1 + s * 57), f) * 2 - 1;
};
// interpolación por claves [[t, v], …] con curva entre ellas
export const claves = (t: number, k: [number, number][], c: (x: number) => number = suave5) => {
  if (t <= k[0][0]) return k[0][1];
  for (let i = 1; i < k.length; i++) if (t <= k[i][0]) return mez(k[i - 1][1], k[i][1], c(tramo(t, k[i - 1][0], k[i][0])));
  return k[k.length - 1][1];
};
