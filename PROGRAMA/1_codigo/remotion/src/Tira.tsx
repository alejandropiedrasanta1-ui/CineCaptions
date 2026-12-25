// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/Tira.tsx — v6.13: muchos clips cortos en UNA composición, uno detrás de otro. Preparar un clip (abrir sus páginas, cargar las
// animaciones, arrancar el codificador) costaba 2,5-3 s, más que pintarlo. render.mjs pinta la tira entera en pocos trozos (`frameRange`) y
// edicion_pro_tiras.py la corta después en los clips de siempre, sin volver a comprimir (en ProRes cada fotograma va suelto).
// Cada clip va en su <Sequence>: su fotograma 0 es el suyo, y useVideoConfig le dice SU duración, como cuando se pinta solo.
import React from 'react';
import { AbsoluteFill, Sequence, useCurrentFrame } from 'remotion';

export type ClipTira = { id: string; props: Record<string, unknown>; desde: number; frames: number };

export const crearTira = (piezas: Record<string, React.FC<any>>, defecto: (id: string) => Record<string, unknown>): React.FC<{ clips?: ClipTira[] }> =>
  ({ clips = [] }) => {
    const f = useCurrentFrame();
    const c = clips.find(x => f >= x.desde && f < x.desde + x.frames);
    if (!c) return null;
    const C = piezas[c.id];
    if (!C) throw new Error('Tira: no existe la pieza ' + c.id);
    return (
      <Sequence key={c.desde} from={c.desde} durationInFrames={c.frames} layout="none">
        <AbsoluteFill><C {...defecto(c.id)} {...c.props} /></AbsoluteFill>
      </Sequence>
    );
  };
