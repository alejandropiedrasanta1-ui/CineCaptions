// CineCaptions · By Cinema Productions
// montaje/ayudantes.ts — hilos aparte de la página para lo que no es dibujar: bajar y abrir las imágenes de los cuadros que vienen y mandar los píxeles
// al programa. En el hilo del dibujo, cada cuadro esperaba 50-70 ms a eso con la tarjeta parada; aquí van a la vez y el dibujo no espera.
const CODIGO = `onmessage = async e => { const { id, url, opc, cuerpo } = e.data; try {
  const p = fetch(url, cuerpo ? { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: cuerpo } : undefined), r = await p;
  if (!r.ok) throw new Error(r.status + ' ' + (await r.text()).slice(0, 200));
  if (cuerpo) { await r.arrayBuffer(); postMessage({ id, da: cuerpo }, [cuerpo.buffer]); } else { const b = await createImageBitmap(await r.blob(), opc); postMessage({ id, da: b }, [b]); }
} catch (x) { postMessage({ id, mal: String((x && x.message) || x) }); } };`;

type Espera = { ok: (x: unknown) => void; mal: (e: Error) => void };

export class Ayudantes {
  private hilos: Worker[] = []; private esperan = new Map<number, Espera>(); private n = 0;
  constructor(cuantos: number) {
    const u = URL.createObjectURL(new Blob([CODIGO], { type: 'text/javascript' }));
    for (let i = 0; i < cuantos; i++) {
      const w = new Worker(u); w.onmessage = e => { const x = this.esperan.get(e.data.id); this.esperan.delete(e.data.id); if (e.data.mal !== undefined) x?.mal(new Error(e.data.mal)); else x?.ok(e.data.da); };
      w.onerror = e => { const m = new Error('un hilo de la página: ' + (e.message || 'no arrancó')); this.esperan.forEach(x => x.mal(m)); this.esperan.clear(); }; this.hilos.push(w);
    }
  }
  private pide<T>(url: string, resto: object, pasa: Transferable[] = []) {
    const id = ++this.n; return new Promise<T>((ok, mal) => { this.esperan.set(id, { ok: ok as (x: unknown) => void, mal }); this.hilos[id % this.hilos.length].postMessage({ id, url: new URL(url, location.href).href, ...resto }, pasa); });
  }
  imagen(url: string, opc?: ImageBitmapOptions) { return this.pide<ImageBitmap>(url, { opc }); }
  /** Manda esos bytes y los devuelve para volver a usarlos (mientras viajan no se pueden tocar). */
  manda(url: string, b: Uint8Array) { return this.pide<Uint8Array>(url, { cuerpo: b }, [b.buffer as ArrayBuffer]); }
}
