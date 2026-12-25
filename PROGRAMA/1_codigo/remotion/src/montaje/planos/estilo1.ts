// CineCaptions · By Cinema Productions
// montaje/planos/estilo1.ts — el Estilo 1 en versión cine: sus letras (Cond, Serif cursiva, Script), lima / magenta / morado, con aire y profundidad.
import { Estilo } from './comunes';
export const E1: Estilo = {
  fuentes: { fuerte: 'Cond', sans: 'Inter', fina: 'Serif', mano: 'Script', pesoSans: '800' },
  colores: { acento: '#D6FF3B', segundo: '#FF2DCB', tercero: '#6B2BF2', tinta: '#14101E', claro: '#ECE8F6', noche: '#0B0716', hondo: '#1E0E42' },
  rellenos: {
    lima: [[0, '#FBFFD0'], [0.34, '#E4FF5E'], [0.72, '#C2F52A'], [1, '#8FD90F']],
    magenta: [[0, '#FFE3F8'], [0.36, '#FF86E4'], [0.72, '#FF2DCB'], [1, '#B01CC9']],
    blanco: [[0, '#FFFFFF'], [0.6, '#F4F0FF'], [1, '#CFC5EE']],
    morado: [[0, '#D9C8FF'], [0.45, '#8E5BFF'], [1, '#4A17B8']],
  },
};
