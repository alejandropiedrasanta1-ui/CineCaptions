# CineCaptions · By Cinema Productions
# 1_codigo/go_vivo/plano.py — v6.14: «Plano». El botón rojo se vuelve una máquina con ojos que se come el vídeo y lo devuelve subtitulado.
"""
Colores planos, sin brillo. Se dibuja en dos partes:

  · La tarjeta gráfica (dibujar_gl): el fondo, su trama, las manchas de color que lo cruzan, los arcos de la voz y el número. En una sola pasada, porque el número
    cambia de color justo donde lo pisa la mancha.
  · QPainter (pintar): el botón, la máquina, la cinta y lo que vuela. Solo toca su trozo de la imagen.

Nada depende de un reloj fijo: `_Obra` mira en qué anda el GO y va apuntando sucesos (cae una ficha, aterriza una letra, golpea el sello…). Mientras un paso dura, sus
sucesos se repiten a su ritmo; al cambiar de paso, los que estaban en el aire terminan solos.
"""
import math
import random
import sys
import threading
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QImage, QPainter, QPainterPath, QPainterPathStroker, QPen, QRawFont, QTransform, QVector2D, QVector4D

from go_vivo import recurso

NOMBRE = 'Plano'
CLARO = True
UMBRAL, BRILLO, GRANO, VINETA = 50.0, 0.0, 0.0, 0.0
FRAG = 'vec3 escena(vec2 uv){ return vec3(0.); }'                # (el fondo de verdad lo pone dibujar_gl, que necesita sus propios datos)

AZUL, NARANJA, MORADO, MANGO, TINTA = '2459D3', 'E4441D', '7E27BD', 'FFC93D', '1B2140'
CIAN, CIELO, BLANCO, LILA, NOCHE, LADRILLO, SOMBRA, PIZARRA = '05D6E6', 'B5E4EA', 'FFFFFF', 'E3C8F7', '0D1128', 'AE2C0E', 'DADFF3', '3B4370'
CLAROS = (BLANCO, MANGO, CIAN, CIELO, LILA)
LIGERO = .6                                                     # por debajo de esta calidad se ahorran los adornos (y el suavizado de las fotos)
SUELO, MX, NX, NY, PXN = 905.0, 1482.0, 112.0, 730.0, 512       # el «taller», en sus medidas: cinta, centro de la máquina, número (x, renglón, cuerpo)
VUELO = .56                                                     # lo que tarda una mancha en cruzar la pantalla
GOLPE = .30                                                     # el primer golpe del sello, contado desde que empieza su paso
BUM = .24                                                       # la máquina revienta, contado desde el final


# ---------------------------------------------------------------- curvas y color
def C(h, a=1.0):
    c = QColor('#' + h)
    if a < 1:
        c.setAlphaF(max(0.0, a))
    return c


def lim(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def tr(t, a, b):
    return lim((t - a) / (b - a))


def sal(x):
    return 1 - (1 - lim(x)) ** 4


def ent(x):
    return lim(x) ** 3


def sua(x):
    x = lim(x)
    return x * x * (3 - 2 * x)


def mez(a, b, k):
    return a + (b - a) * k


def muelle(t, f=2.6, a=6.5):
    """0 → 1 con rebote, saliendo parado."""
    if t <= 0:
        return 0.0
    if t > 4:
        return 1.0
    w = 2 * math.pi * f
    return 1 - math.exp(-a * t) * (math.cos(w * t) + a / w * math.sin(w * t))


def temb(t, f=4.0, a=7.0):
    """Un golpe: sale de 0, tiembla y muere."""
    return math.exp(-a * t) * math.sin(2 * math.pi * f * t) if 0 < t < 3 else 0.0


# ---------------------------------------------------------------- letras
# la letra del sistema para los alfabetos que Clash no tiene: (desde, hasta, la de Windows, la de Mac). Se pide por su nombre la que lo sabe escribir, porque si
# falta un signo Qt repasa todas las letras instaladas y la animación se para un par de segundos.
ALFABETOS = ((0x3040, 0x30FF, 'Yu Gothic UI', 'Hiragino Sans'), (0xAC00, 0xD7AF, 'Malgun Gothic', 'Apple SD Gothic Neo'), (0x3400, 0x9FFF, 'Microsoft YaHei UI', 'PingFang SC'),
             (0x0900, 0x0DFF, 'Nirmala UI', 'Kohinoor Devanagari'), (0x0E00, 0x0EFF, 'Leelawadee UI', 'Thonburi'), (0x1780, 0x17FF, 'Leelawadee UI', 'Khmer Sangam MN'),
             (0x0590, 0x08FF, 'Segoe UI', 'Geeza Pro'), (0x0000, 0x10FFFF, 'Segoe UI Black', 'Helvetica Neue'))


@lru_cache(None)
def _familia():
    return (QFontDatabase.applicationFontFamilies(QFontDatabase.addApplicationFont(str(recurso('clash.ttf')))) or ['Arial'])[0]


@lru_cache(64)
def fuente(px, familia=None):
    """La nuestra (Clash, negrita) o, si se da otra, esa en su peso más fuerte."""
    f = QFont(familia or _familia())
    if not familia:
        f.setVariableAxis(QFont.Tag('wght'), 700)
    f.setWeight(QFont.Weight.Black if familia == 'Segoe UI Black' else QFont.Weight.Bold)
    f.setPixelSize(int(px))
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    return f


@lru_cache(None)
def _cruda():
    return QRawFont(str(recurso('clash.ttf')), 40)


@lru_cache(256)
def _quien(s):
    """Qué letra sabe escribir ese texto: None es la nuestra."""
    if all(ch.isspace() or _cruda().supportsCharacter(ord(ch)) for ch in s):
        return None
    if sys.platform not in ('win32', 'darwin'):
        return 'Arial'
    return next(x[2 if sys.platform == 'win32' else 3] for x in ALFABETOS if any(x[0] <= ord(ch) <= x[1] for ch in s if not ch.isspace()))


@lru_cache(256)
def letra(s, px):
    """(silueta, ancho, alto) de un texto, con la esquina de arriba a la izquierda de lo que se VE en 0,0."""
    c = QPainterPath()
    c.addText(0, 0, fuente(px, _quien(s)), s)
    b = c.boundingRect()
    return c.translated(-b.x(), -b.y()), max(1.0, b.width()), max(1.0, b.height())


@lru_cache(256)
def renglon(s, px):
    """(silueta, ancho, arriba, abajo): como letra(), pero apoyada en su renglón (y=0)."""
    c = QPainterPath()
    c.addText(0, 0, fuente(px, _quien(s)), s)
    b = c.boundingRect()
    return c.translated(-b.x(), 0), max(1.0, b.width()), b.top(), b.bottom()


@lru_cache(32)
def contorno(s, px, g):
    k = QPainterPathStroker()
    k.setWidth(g)
    k.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    c = k.createStroke(renglon(s, px)[0])
    c.setFillRule(Qt.FillRule.WindingFill)
    return c


@lru_cache(None)
def triangulo(r, redondo=0.24):
    """Un «play» de esquinas redondas centrado en su centro de masas."""
    pts = [QPointF(r * math.cos(a), r * math.sin(a)) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)]
    c = QPainterPath()
    for i in range(3):
        a, b, d = pts[i - 1], pts[i], pts[(i + 1) % 3]
        p1, p2 = b + (a - b) * redondo, b + (d - b) * redondo
        c.moveTo(p1) if i == 0 else c.lineTo(p1)
        c.quadTo(b, p2)
    c.closeSubpath()
    return c


@lru_cache(None)
def palabra_go(px):
    """GO, con el hueco de la O hecho «play»."""
    g, gw, gh = letra('G', px)
    o, ow, oh = letra('O', px)
    fuera = QPainterPath()
    fuera.addPolygon(max(o.toSubpathPolygons(), key=lambda q: q.boundingRect().width()))
    fuera.closeSubpath()
    fuera.addPath(triangulo(oh * .27).translated(ow / 2 - oh * .02, oh / 2))
    sep = px * .035
    c = QPainterPath(g.simplified().translated(-(gw + sep + ow) / 2, -gh / 2))
    c.setFillRule(Qt.FillRule.OddEvenFill)
    c.addPath(fuera.translated(-(gw + sep + ow) / 2 + gw + sep, -oh / 2))
    return c


def trozos(palabra):
    """La palabra partida en las fichas que caen en la bandeja: letra a letra, salvo en los alfabetos que se escriben unidos."""
    s = ''.join(ch for ch in palabra if ch.isalnum() or ord(ch) > 0x2FF) or palabra.strip() or '…'
    if any(0x0590 <= ord(ch) <= 0x109F or 0x1780 <= ord(ch) <= 0x17FF for ch in s):
        return (s[:14],)
    return tuple(s[:10])


# ---------------------------------------------------------------- pinceladas
def rr(x, y, w, h, r):
    c = QPainterPath()
    c.addRoundedRect(QRectF(x, y, w, h), r, r)
    return c


def redondo(p, x, y, w, h, r, col):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C(col) if isinstance(col, str) else col)
    p.drawRoundedRect(QRectF(x, y, w, h), r, r)


def circ(p, x, y, r, col, ry=None):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C(col) if isinstance(col, str) else col)
    p.drawEllipse(QPointF(x, y), r, r if ry is None else ry)


def rell(p, c, col):
    p.fillPath(c, C(col) if isinstance(col, str) else col)


def lapiz(col, g):
    return QPen(C(col) if isinstance(col, str) else col, g, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)


def raya(p, x1, y1, x2, y2, g, col):
    p.setPen(lapiz(col, g))
    p.drawLine(QPointF(x1, y1), QPointF(x2, y2))


def en(c, x, y, sx=1.0, sy=None, g=0.0):
    return QTransform().translate(x, y).rotate(g).scale(sx, sx if sy is None else sy).map(c)


def en_sitio(p, x, y, g=0.0, sx=1.0, sy=None):
    p.save()
    p.translate(x, y)
    if g:
        p.rotate(g)
    p.scale(sx, sx if sy is None else sy)


def estallido(p, x, y, q, r0, r1, n, col, g=16, dur=.34, fase=0.0):
    """Rayitas que salen de un golpe."""
    if not 0 < q < dur * .64:
        return
    a, b = sal(q / dur), sal(max(0, q / dur - .25) / .75)
    for i in range(n):
        an = 2 * math.pi * (i + fase) / n
        raya(p, x + mez(r0, r1, b) * math.cos(an), y + mez(r0, r1, b) * math.sin(an), x + mez(r0, r1, a) * math.cos(an), y + mez(r0, r1, a) * math.sin(an), g * (1 - q / dur) ** .5, col)


# ---------------------------------------------------------------- el fondo, en la tarjeta gráfica
FONDO = '''
uniform vec4 uMa[6],uFo[6],uTr[6],uNu[6],uGa[4],uGb[4],uAr[8]; uniform vec2 uCe[6],uSac,uBoca; uniform float uNC,uNG,uNA;
// lo contrario del acabado del motor: para que el color que sale sea exactamente el del logo
vec3 exacto(vec3 s){ vec3 y=pow(clamp(s,0.,1.),vec3(2.2)); vec3 a=2.51-2.43*y,b=.03-.59*y; return (-b+sqrt(b*b+.56*a*y))/(2.*a)/.85; }
float borde(vec2 d,float r,float lob,float s){ float a=atan(d.y,d.x); return r*(1.+lob*(.50*sin(2.*a+s*1.7)+.42*sin(3.*a+s*3.1)+.30*sin(5.*a+s*5.3)))-length(d); }
float trama(vec2 P,vec2 c,int cual,float f,float px){
  vec2 d=P-c; float r=length(d);
  if(cual==1){ float a=atan(d.y,d.x)/6.2831853*14.+f; return clamp((abs(fract(a)-.5)-.25)*r*.4488/px+.5,0.,1.); }                    // rayos
  if(cual==2||cual==3){ float paso=cual==2?210.:190., g=cual==2?74.:62.; float q=abs(mod(r-f+paso*.5,paso)-paso*.5); return clamp((min(g,r*.5)*.5-q)/px+.5,0.,1.); }   // ondas
  if(cual==4){ float y=P.y-f, j=floor(y/124.); vec2 q=vec2(mod(P.x+62.*mod(j,2.),124.),mod(y,124.))-62.; return clamp((19.-length(q))/px+.5,0.,1.); }                 // lunares
  if(cual==5){ vec2 i=floor(P/190.); vec2 h=h22(i+3.); vec2 q=mod(P,190.)-95.-(h-.5)*vec2(60.,20.)-vec2(0.,24.-46.*abs(sin(f+h.x*20.))); return clamp((14.+30.*h.y-length(q))/px+.5,0.,1.)*step(.28,h.x); }   // bolas
  if(cual==6){ float x=P.x+f, k=mod(floor(x/64.),4.); float q=mod(x,64.); return clamp((min(q,(k<.5?26.:10.)-q))/px+.5,0.,1.); }                                        // regla
  return 0.; }
vec3 escena(vec2 uv){
  float px=1080./uRes.y; vec2 P=vec2(vUv.x*uRes.x*px,(1.-vUv.y)*1080.)-uSac;
  vec3 col=vec3(0.),num=vec3(1.); float hay=0.;
  for(int i=0;i<int(uNC);i++){
    vec4 m=uMa[i]; vec2 d=P-m.xy; float a=1.;
    if(m.z>0.){ a=clamp(borde(d,m.z,uFo[i].a,m.w)/px+.5,0.,1.); if(a<=0.) continue; }
    int cual=int(uTr[i].a+.5); vec3 c=uFo[i].rgb;
    if(cual>0) c=mix(c,uTr[i].rgb,trama(P,uCe[i],cual,uNu[i].a,px));
    if(cual==3) for(int j=0;j<int(uNA);j++){ vec4 q=uAr[j]; vec2 e=P-uBoca; float l=length(e), an=atan(e.y,-e.x);                        // la voz sale de la bocina
      float r=abs(an)<q.z?abs(l-q.x):length(e-q.x*vec2(-cos(q.z),sign(e.y)*sin(q.z))); int k=int(q.w*4.)%4; float al=fract(q.w*4.);
      c=mix(c,k==0?vec3(1.,.788,.239):k==1?vec3(1.):vec3(.02,.84,.90),clamp((q.y-r)/px+.5,0.,1.)*al); }
    col=mix(col,c,a); num=mix(num,uNu[i].rgb,a); }
  for(int i=0;i<int(uNG);i++){ vec4 g=uGa[i],h=uGb[i]; vec2 d=P-g.xy; d=vec2(d.x*h.x+d.y*h.y,-d.x*h.y+d.y*h.x)/g.zw+.5;
    if(d.x>0.&&d.x<1.&&d.y>0.&&d.y<1.) hay=max(hay,texture(uTex0,vec2(h.z+d.x*h.w,1.-d.y),-.7).r); }
  return exacto(mix(col,num,hay)); }
'''
TRAMAS = {'liso': 0, 'rayos': 1, 'anillos': 2, 'ondas': 3, 'puntos': 4, 'bolas': 5, 'reglas': 6}
# qué mancha trae cada momento: fondo, trama, número, borde, dibujo
CAPAS = {'reposo': (MANGO, 'FFD45F', TINTA, None, 'rayos'),
         'clic': (NARANJA, 'EC5431', BLANCO, BLANCO, 'anillos'),
         1: (MORADO, '8D37CD', MANGO, LILA, 'ondas'),
         2: (CIELO, 'C9EEF2', TINTA, BLANCO, 'puntos'),
         3: (AZUL, '3368E2', BLANCO, MANGO, 'rayos'),
         4: (TINTA, '262E57', CIAN, NARANJA, 'bolas'),
         5: ('FFC9BA', 'FFD5C9', MORADO, BLANCO, 'reglas'),
         'final': (MANGO, 'FFD45F', TINTA, BLANCO, 'rayos'),
         'error': (PIZARRA, '434B7A', 'AEB6D6', TINTA, 'rayos')}


def _fase(cual, t):
    """Por dónde va la trama, siempre dentro de una vuelta (así puede pasarse horas moviéndose)."""
    if cual == 'rayos':
        return (-t * .24) % 1
    if cual == 'anillos':
        return (t * 90) % 210
    if cual == 'ondas':
        return (t * 420) % 190
    if cual == 'puntos':
        return (t * 110) % 248
    if cual == 'bolas':
        return (t * 4.2) % (2 * math.pi)
    return (t * 110) % 256


# ---------------------------------------------------------------- lo que está pasando
MODELOS = ((MANGO, TINTA, '1A429F'), (AZUL, BLANCO, TINTA), (NARANJA, BLANCO, LADRILLO), (BLANCO, MORADO, 'C9B4DC'), (CIAN, TINTA, '0494A0'))
FICHAS_LETRA = ((NARANJA, BLANCO, LADRILLO), (MANGO, TINTA, 'DDA41C'), (MORADO, BLANCO, '5B178C'), (AZUL, BLANCO, '1A429F'))
CLIPS = ((AZUL, '1A429F'), (MORADO, '5B178C'), (CIAN, '0494A0'), (MANGO, 'DDA41C'))


class _Obra(threading.local):
    """La memoria de la escena: cuándo empezó cada paso y qué anda por el aire. Se vacía al volver al reposo.
    Una por hilo: Inicio y la muestra de Ajustes pueden estar dibujando esta animación a la vez, cada uno con su motor."""

    def __init__(self):
        self.foto = self.imagen = None
        self.clip = {}
        self.vaciar()
        self.giro = self.corre = 0.0
        self.W, self.px = 1920.0, 1.0

    def vaciar(self):
        self.t = None
        self.clic = self.fin = self.error = None
        self.T = {}
        self.manchas = []                                        # [(cuándo, clave de CAPAS)]
        self.cae, self.arcos, self.bolas, self.sellos = [], [], [], []
        self.letras, self.letras_antes, self.i_palabra, self.modelo = None, None, 0, 0
        self.sig = 0.0
        self.pilula = None                                       # (cuándo, palabra, modelo)

    def al_dia(self, e):
        t = e['t']
        if self.t == t:
            return
        self.t, self.e, dt = t, e, e['dt']
        parado = sua(e['error'] / .5) if e['modo'] == 'error' else 0.0
        self.giro = (self.giro + dt * 150 * (1 - parado)) % 360
        self.corre = (self.corre + dt * 420 * (1 - parado)) % 68
        if self.clic is not None and (e['modo'] == 'reposo' or abs(t - e['clic'] - self.clic) > .05):      # cancelado, o GO otra vez sin pasar por el reposo
            self.vaciar()
            self.t, self.e = t, e
        if e['modo'] == 'reposo':
            return
        if self.clic is None:
            self.clic = t - e['clic']
            self.manchas.append((self.clic + .02, 'clic'))
            self.cae.append((self.clic + .40, -1))
            self.sig = self.clic + 2.1
        if e['clic'] >= .55 and e['k'] not in self.T:
            self.empieza(e['k'], t - e['paso_t'])
        if e['modo'] == 'final' and self.fin is None:
            self.fin = t - e['fin']
            self.manchas.append((self.fin + BUM, 'final'))
        if e['modo'] == 'error' and self.error is None:
            self.error = t - e['error']
            self.manchas.append((self.error + .10, 'error'))
            if self.letras:                                      # las letras se quedan atascadas donde estén
                self.letras = (self.letras[0], self.letras[1], None if self.letras[2] and t < self.letras[2] else self.letras[2])
        if e['modo'] == 'trabaja':
            self.trabaja(e['k'], t)
        self.cae = [x for x in self.cae if t - x[0] < 2.5]
        self.arcos = [x for x in self.arcos if t - x[0] < .9]
        self.bolas = [x for x in self.bolas if t - x[0] < 1.6]
        self.sellos = [x for x in self.sellos if t - x < 2.5]
        while len(self.manchas) > 1 and t > self.manchas[1][0] + VUELO + .2:
            self.manchas.pop(0)

    def palabra(self):
        ps = [x for x in self.e['palabras'] if x.strip()] or ['Listo']
        return ps[self.i_palabra % len(ps)].strip()

    def empieza(self, k, t0):
        self.T[k] = t0
        cuando = {1: .06, 2: .12, 3: GOLPE, 4: .20, 5: .06}.get(k)
        if cuando is not None:
            self.manchas.append((t0 + cuando, k))
        self.sig = t0 + {0: 1.55, 1: .05, 2: 0.0, 3: GOLPE, 4: .03, 5: 9e9}[k]
        if k == 3 and self.letras:                               # las que falten por caer, a su hueco antes de que baje el sello
            pal, tie, _ = self.letras
            self.letras = (pal, tuple(min(x, t0 + .03 * (i + 1)) for i, x in enumerate(tie)), None)

    def trabaja(self, k, t):
        """La acción del paso, en bucle: cada una con su respiración."""
        if self.sig < t - .5:                                    # (la ventana estuvo oculta: no se recupera lo perdido)
            self.sig = t
        while self.sig <= t:
            s = self.sig
            if k == 0:                                           # más clips a la tolva
                self.cae.append((s, len(self.cae) + int(s)))
                self.sig = s + 1.5
            elif k == 1:                                         # la voz habla a frases: seis ondas y un respiro
                n = int(round((s - self.T[1]) / .13)) % 11
                self.arcos.append((s, n % 3)) if n < 7 else None
                self.sig = s + .13
            elif k == 2:                                         # palabra a palabra: caen, encajan, se leen y se las traga
                tz = trozos(self.palabra())
                paso = min(.13, .62 / len(tz))
                tie = tuple(s + .16 + i * paso for i in range(len(tz)))
                self.letras_antes = self.letras if self.letras and self.letras[2] else None
                self.letras = (tz, tie, tie[-1] + 1.25)
                self.i_palabra += 1
                self.sig = tie[-1] + 1.40
            elif k == 3:                                         # el sello prueba estilos
                self.sellos.append(s)
                self.modelo += 1 if self.pilula else 0
                self.i_palabra = self.i_palabra - 1 if not self.pilula and self.letras else self.i_palabra
                self.pilula = (s, self.palabra(), MODELOS[self.modelo % len(MODELOS)])
                self.i_palabra += 1
                self.sig = s + 2.1
            elif k == 4:                                         # cinco bolitas, un respiro
                n = int(round((s - self.T[4]) / .115))
                self.bolas.append((s, (MANGO, NARANJA, BLANCO, CIAN, LILA)[n % 5]))
                self.sig = s + (.115 if (n % 14) < 4 else .115 * 10)
            else:
                self.sig = 9e9

    def capas(self):
        """Las capas del fondo de este cuadro, de abajo arriba: (cuándo empezó o None si ya lo cubre todo, clave)."""
        if self.clic is None:
            return [(None, 'reposo')]
        m = [x for x in self.manchas if self.t >= x[0]]
        base = [(None, 'reposo')] if not m or m[0][1] == 'clic' else []
        return base + m


O = _Obra()


# ---------------------------------------------------------------- medidas de la ventana
def _medidas(W):
    """(escala del taller, x del centro, y del suelo) para que número y máquina quepan en cualquier ventana."""
    s = min(.93, (W - 60) / 1810)
    return s, W / 2, 512 + 400 * s


def _al_lienzo(x, y, W):
    s, cx, sy = _medidas(W)
    return cx + (x - 989) * s, sy + (y - SUELO) * s


def _boton(W):
    return W / 2, 500.0, 262.0


def zona_go(W, H):
    x, y, r = _boton(W)
    return x, y + 10, r + 34


def _centro_mancha(clave, W):
    if clave in ('reposo', 'clic'):
        x, y, _ = _boton(W)
        return x, y + 30
    x, y = {1: (MX - 390, SUELO - 380), 2: (MX, SUELO - 150), 3: (MX, SUELO - 150), 4: (NX + 380, 330), 5: (NX, SUELO - 40), 'final': (MX, SUELO - 360), 'error': (MX, SUELO - 700)}[clave]
    return _al_lienzo(x, y, W)


def _final(W):
    """Centro y escala del cartel del final."""
    return W / 2, 520.0, .84


# ---------------------------------------------------------------- motor: arranque y pasada del fondo
def iniciar(motor):
    """El programa del fondo y la lámina con las cifras."""
    from go_vivo.motor import CAB, MAIN, VERT
    prog = motor.programa(VERT, CAB + FONDO + MAIN, NOMBRE)
    celdas, x = {}, 0
    for ch in '0123456789%':
        px = PXN if ch != '%' else 138 * 2
        c, w, ar, ab = renglon(ch, px)
        celdas[ch] = (x, c, w, ar, ab, px)
        x += int(w) + 24
    lam = QImage(x, 448, QImage.Format.Format_ARGB32)
    lam.fill(0xFF000000)
    p = QPainter(lam)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    cif = {}
    for ch, (x0, c, w, ar, ab, px) in celdas.items():
        p.fillPath(c.translated(x0 + 12, 12 - ar), Qt.GlobalColor.white)
        cif[ch] = ((x0 + 4) / x, (w + 16) / x, w, ar, ab)        # dónde está en la lámina, y sus medidas
    p.end()
    motor._plano = {'prog': prog, 'lamina': motor.textura(lam), 'cifras': cif, 'loc': {}}
    O.__init__()
    for px in (258,):
        palabra_go(px)


def reiniciar():
    O.vaciar()


def foto(motor, im):
    O.imagen = im if im is not None and not im.isNull() else None
    O.clip.clear()


def recorte(w, h, cy=.5, zoom=1.0):
    """El fotograma del usuario llenando w x h (centrado; `cy` es qué altura del cuadro queda en medio)."""
    clave = (w, h, cy, zoom)
    if clave not in O.clip:
        if len(O.clip) > 12:                                     # (al estirar la ventana cambian las medidas)
            O.clip.clear()
        im = O.imagen
        k = max(w / im.width(), h / im.height()) * zoom
        g = im.scaled(int(im.width() * k) + 1, int(im.height() * k) + 1, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        O.clip[clave] = g.copy(int((g.width() - w) / 2), int(lim(g.height() * cy - h / 2, 0, g.height() - h)), int(w), int(h)).convertToFormat(QImage.Format.Format_RGB32)
    return O.clip[clave]


def _rgb(h):
    return int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255


def _sacudida(e):
    """Los golpes mueven el cuadro entero: (x, y)."""
    t = O.t
    s = 16 * temb(e['clic'], 9, 9)
    for g in O.sellos[-1:]:
        s += (24 if len(O.sellos) == 1 and e['paso_t'] < 1.5 else 9) * temb(t - g, 9, 8)
    if O.fin is not None:
        s += 22 * temb(t - O.fin - BUM, 8, 7)
    if O.error is not None:
        s += 14 * temb(t - O.error, 9, 6)
    return s * .3, s


def _numero(motor, e, W):
    """Cada cifra, con su bote y su aplaste: [(x, y, ancho, alto, giro, u0, du)] en el lienzo."""
    t = O.t
    a = muelle(e['clic'] - .32, 2.4, 7)
    if a <= .01 or O.clic is None:
        return []
    bum = t - O.fin - BUM if O.fin is not None else -9
    if bum > .9:
        return []
    cif = motor._plano['cifras']
    s, _, _ = _medidas(W)
    txt = str(e['pct'])
    x, sitios = 0.0, []
    for ch in txt:
        sitios.append((ch, x))
        x += cif[ch][2] + PXN * .022
    ancho, sal_ = x, []
    enc = min(1.0, 855 / ancho)
    fall = muelle(t - O.error - .25, 1.6, 4) if O.error is not None else 0.0
    for i, (ch, x) in enumerate(sitios):
        u0, du, w, ar, ab = cif[ch]
        sy, dy = 1.0, 0.0
        if e['k'] == 1:
            sy += .07 * e['voz'] * math.sin(t * 34 - i * 1.5)
        for n, g in enumerate(O.sellos):
            f = 1.0 if g - O.T.get(3, 0) < .5 else .35
            dy -= 150 * f * abs(temb(t - g - .03 - .05 * i, 1.5, 4.6))
            sy -= .16 * f * temb(t - g - .36 - .05 * i, 3.4, 9)
        for b, _c in O.bolas:
            sy -= .13 * temb(t - b - .26 - .24 * (len(txt) - 1 - i), 4.2, 11)
        sy += .05 * temb(t - O.T.get(e['k'], -9) - .05 * i, 3.0, 8)
        fx = fy = giro = 0.0
        if O.fin is not None:
            sy -= .10 * sua(tr(t, O.fin, O.fin + BUM))
        if bum > 0:                                              # al reventar, salen volando
            fx, fy, giro = (-900 + 260 * i) * bum, (-1500 + 300 * i) * bum + 4600 * bum * bum, (-190 + 130 * i) * bum
        if fall and i == len(txt) - 1:                           # algo se ha roto: la última se vence
            giro, dy = 13 * fall, dy + 16 * fall
        kx, ky = a * enc * (1 + (1 - sy) * .55), a * enc * sy
        X, Y = _al_lienzo(NX + (ancho / 2 + (x + w / 2 - ancho / 2) * a) * enc + fx, NY + dy + fy, W)
        g = math.radians(giro)
        cy = (ar + ab) / 2 * ky * s
        sal_.append((X - cy * math.sin(g), Y + cy * math.cos(g), (w + 16) * kx * s, 448 * ky * s, g, u0, du, ar, ab, ky * s))
    if e['pct'] < 100 and bum < 0:
        u0, du, w, ar, ab = cif['%']
        k = .5 * muelle(e['clic'] - .45, 2.6, 7)
        X, Y = _al_lienzo(NX + ancho * enc + 12 + w / 4, NY - PXN * .705 * enc, W)
        sal_.append((X, Y + (ab - ar) / 2 * k * s, (w + 16) * k * s, 448 * k * s, 0.0, u0, du, ar, ab, k * s))
    return sal_


def dibujar_gl(motor, e):
    from go_vivo.motor import GL
    O.al_dia(e)
    P, W, t = motor._plano, motor.W, O.t
    p = P['prog']
    p.bind()
    motor._de_estado(p, e)

    def v4(nombre, *v):
        loc = P['loc'].get(nombre)
        if loc is None:
            loc = P['loc'][nombre] = p.uniformLocation(nombre)
        p.setUniformValue(loc, QVector4D(*v) if len(v) == 4 else QVector2D(*v))
    n = 0
    for t0, clave in O.capas()[-3:]:
        f, d, num, orla, cual = CAPAS[clave]
        cx, cy = _centro_mancha(clave, W)
        centro = _final(W)[:2] if clave == 'final' else (cx, cy)          # (de dónde salen los rayos: en el final, de detrás del vídeo)
        lejos = max(math.hypot(cx - x, cy - y) for x in (0, W) for y in (0, 1080)) * 1.30
        for ret, primera in ((0, True), (.075, False)):
            if t0 is None and primera:
                continue
            q = 9.0 if t0 is None else t - t0 - ret
            if q <= 0:
                continue
            llena = q > VUELO + .12
            if primera and llena and t - t0 > VUELO + .2:
                continue
            av = lim(q / VUELO)
            r = 0.0 if t0 is None or (llena and not primera) else lejos * (1 - (1 - av) ** 2.3) + .01
            if r == 0.0:
                n = 0                                            # ya lo cubre todo: lo de debajo sobra
            v4(f'uCe[{n}]', *centro)
            v4(f'uMa[{n}]', cx, cy, r, 11.0 + 2.7 * (list(CAPAS).index(clave)))
            v4(f'uFo[{n}]', *_rgb(orla if primera else f), mez(.22, .08, av))
            v4(f'uTr[{n}]', *_rgb(d), 0.0 if primera else float(TRAMAS[cual]))
            v4(f'uNu[{n}]', *_rgb((TINTA if orla in CLAROS else BLANCO) if primera else num), _fase(cual, t if clave != 'error' else 0.0))
            n += 1
    ga = _numero(motor, e, W)
    for i, (x, y, w, h, g, u0, du, ar, ab, ky) in enumerate(ga[:4]):
        # la celda de la lámina mide 448 de alto con la letra 12 px bajo el borde: su centro no es el de la letra
        baja = (448 / 2 - 12 - (ab - ar) / 2) * ky
        v4(f'uGa[{i}]', x - baja * math.sin(g), y + baja * math.cos(g), w, h)
        v4(f'uGb[{i}]', math.cos(g), math.sin(g), u0, du)
    s = _medidas(W)[0]
    ar_ = [(t - t0, c) for t0, c in O.arcos if t > t0][-8:]
    for i, (q, c) in enumerate(ar_):
        q /= .74
        al = lim(1 - ent(tr(q, .6, 1)), 0, .999) if q < 1 else 0.0
        v4(f'uAr[{i}]', (110 + 1250 * q) * s, mez(23, 7, lim(q)) * s, math.radians(30 - 6 * q), (c + al) / 4)
    bx, by = _al_lienzo(MX - 330, SUELO - 372, W)
    motor.uniformes(p, uNC=n, uNG=min(4, len(ga)), uNA=len(ar_), uSac=_sacudida(e), uBoca=(bx, by))
    motor.poner(p, 'uTex0', 2, P['lamina'].textureId())
    motor.g.glDrawArrays(GL['TRI'], 0, 3)


# ---------------------------------------------------------------- piezas
def logo(p, k, t, voz=0.0):
    """Las cuatro barras de CineCaptions, que hablan."""
    for i, (col, dx) in enumerate(((AZUL, -14), (CIAN, 14), (NARANJA, -14), (MORADO, 14))):
        w = 66 + 10 * math.sin(t * 2.4 + i * 1.3) + 26 * voz * math.sin(t * 13 + i * 2)
        redondo(p, (dx - w / 2) * k, (-49 + i * 26) * k, w * k, 20 * k, 10 * k, col)


def ficha(p, w, h, t, borde=12, r=34, zoom=1.0, cy=.5, sombra=0.0, escala=1.0):
    """El vídeo: el fotograma del usuario o, si aún no hay, el logo."""
    if sombra:
        redondo(p, -w / 2 - borde + 16, -h / 2 - borde + 26, w + 2 * borde, h + 2 * borde, r + borde * .7, C('9A6A00', sombra))
    redondo(p, -w / 2 - borde, -h / 2 - borde, w + 2 * borde, h + 2 * borde, r + borde * .7, BLANCO)
    if O.imagen is None:
        redondo(p, -w / 2, -h / 2, w, h, r, TINTA)
        redondo(p, -w * .36, -h * .13 - w * .36, w * .72, w * .72, w * .16, BLANCO)
        p.save()
        p.translate(0, -h * .13)
        logo(p, w / 185, t)
        p.restore()
        return
    p.save()
    p.setClipPath(rr(-w / 2, -h / 2, w, h, r))
    ve = 1.06 * escala * O.px                                    # reducida de una vez al tamaño al que se ve: más nítida y más rápida
    p.drawImage(QRectF(-w * zoom / 2, -h * zoom / 2, w * zoom, h * zoom), recorte(int(w * ve), int(h * ve), cy))
    p.restore()


def clip(p, i):
    """Un clip sin cara, con su «play»."""
    col, canto = CLIPS[i % len(CLIPS)]
    redondo(p, -112, -134 + 18, 224, 268, 44, canto)
    redondo(p, -112, -134, 224, 268, 44, col)
    rell(p, triangulo(56).translated(-4, 0), BLANCO if col not in CLAROS else TINTA)


def onda(p, w, h, t, voz, col, n=7, g=15):
    for i in range(n):
        x = -w / 2 + w * i / (n - 1)
        a = (.25 + .75 * abs(math.sin(t * 6.2 + i * 1.7)) * (.45 + .55 * voz)) * (1 - .55 * abs(i / (n - 1) - .5) * 1.5)
        raya(p, x, -h / 2 * a, x, h / 2 * a, g, col[i % len(col)])


def losa(p, s, ancho, alto, col, tinta, canto):
    """Una letra (o una palabra corta) en su ficha, con canto."""
    r = min(ancho, alto) * .24
    redondo(p, -ancho / 2, -alto / 2 + alto * .09, ancho, alto, r, canto)
    redondo(p, -ancho / 2, -alto / 2, ancho, alto, r, col)
    c, w, h = letra(s, 100)
    k = min(ancho * .74 / w, alto * .50 / h, alto * .0072)
    rell(p, en(c.translated(-w / 2, -h / 2), 0, 0, k), tinta)


def sello(p):
    """El sello, con la suela en y=0."""
    redondo(p, -46, -330, 92, 200, 30, LADRILLO)
    redondo(p, -46, -330, 60, 200, 30, NARANJA)
    circ(p, 0, -350, 84, NARANJA)
    circ(p, -26, -376, 20, 'FFD0C2')
    redondo(p, -190, -160, 380, 104, 44, TINTA)
    redondo(p, -190, -160, 380, 26, 13, '333C6B')
    redondo(p, -236, -72, 472, 72, 22, CIAN)
    redondo(p, -236, -26, 472, 26, 13, '04B4C6')


def ojo(p, x, y, r, mx, my, abre):
    circ(p, x, y + 7, r, SOMBRA)
    circ(p, x, y, r, BLANCO)
    if abre > .12:
        p.save()
        if abre < .98:
            c = QPainterPath()
            c.addEllipse(QPointF(x, y + r * .86 * (1 - abre)), r * .86, r * .86 * abre)
            p.setClipPath(c)
        m = math.hypot(mx, my)
        if m > 1:
            mx, my = mx / m, my / m
        circ(p, x + mx * r * .36, y + my * r * .36, r * .54, TINTA)
        circ(p, x + mx * r * .36 - r * .17, y + my * r * .36 - r * .2, r * .16, BLANCO)
        p.restore()
    else:
        c = QPainterPath(QPointF(x - r * .5, y))
        c.quadTo(x, y + r * .42, x + r * .5, y)
        p.setPen(lapiz(TINTA, r * .2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(c)


@lru_cache(None)
def rueda(r, n):
    c = QPainterPath()
    c.addEllipse(QPointF(0, 0), r * .80, r * .80)
    for i in range(n):
        c = c.united(QTransform().rotate(i * 360 / n).map(rr(-r * .15, -r, r * .30, r * .5, r * .07)))
    h = QPainterPath()
    h.addEllipse(QPointF(0, 0), r * .30, r * .30)
    return c.subtracted(h)


def engranaje(p, x, y, r, g, col, n=9):
    en_sitio(p, x, y, g)
    rell(p, rueda(r, n), col)
    p.restore()


@lru_cache(None)
def _hechuras():
    """Las siluetas de la máquina que no cambian."""
    tolva = QPainterPath(QPointF(-172, -412))
    for x, y in ((172, -412), (88, -270), (-88, -270)):
        tolva.lineTo(x, y)
    tolva.closeSubpath()
    lado = QPainterPath(QPointF(60, -412))
    for x, y in ((172, -412), (88, -270), (30, -270)):
        lado.lineTo(x, y)
    lado.closeSubpath()
    cuerpo = rr(-290, -290, 580, 590, 118)
    canto = QPainterPath()
    canto.addRect(212, -300, 90, 620)
    canto.addRect(-300, 262, 620, 60)
    return tolva, lado, cuerpo, cuerpo.intersected(canto.simplified())


# ---------------------------------------------------------------- la máquina
def _parpadea(t):
    """0 cuando toca cerrar los ojos (cada tres segundos y pico, a veces dos veces)."""
    u = t % 6.9
    return 0.0 if u < .11 or 3.2 < u < 3.31 or 3.45 < u < 3.55 else 1.0


def _mirada(e):
    """A dónde miran los ojos: a lo que esté pasando; con el ratón encima, al ratón."""
    t, k = O.t, e['k']
    s = t - O.T.get(k, t)
    x, y = -.9, .1 + .25 * math.sin(t * .9)
    if e['modo'] == 'error':
        x, y = -.75, .62
    elif e['clic'] < .72 or (k == 0 and any(-.05 < t - c < .30 for c, _ in O.cae)):
        x, y = 0.0, -1.0
    elif k == 0:
        x, y = (0.0, .9) if any(.30 <= t - c < .60 for c, _ in O.cae) else (math.sin(t * 1.1), .15)
    elif k == 2 and O.letras:
        cayendo = any(-.34 < t - x < .02 for x in O.letras[1])
        x, y = (.5 * math.sin(t * 9), -1.0) if cayendo else (0.0, .95)
    elif k == 3:
        x, y = (.1, -1.0) if s < .25 or (O.sig - t) < .40 else (.1, .9)
    elif k == 4:
        x, y = -.75 - .25 * math.cos(t * 5), -.55 + .4 * math.sin(t * 22)
    elif k == 5:
        x, y = mez(-1, -.45, tr(s % 2.0, 0, .9)), .75
    if e['encima'] > .02:
        W = O.W
        mx, my = _al_lienzo(MX, SUELO - 670, W)
        rx, ry = W / 2 + e['raton'][0] * 1080, 540 - e['raton'][1] * 1080
        dx, dy = (rx - mx) / 260, (ry - my) / 260
        m = max(1.0, math.hypot(dx, dy))
        x, y = mez(x, dx / m, e['encima']), mez(y, dy / m, e['encima'])
    return x, y


def _aplaste(e):
    """Cuánto se comprime (alto, ancho) y cuánta ansia lleva antes de reventar."""
    t, sy = O.t, 1.0
    for c, _ in O.cae:
        sy -= .13 * temb(t - c - .30, 3.0, 7)
    for g in O.sellos:
        sy -= (.22 if g - O.T.get(3, 0) < .5 else .13) * temb(t - g, 3.0, 6.5)
    if O.letras:
        for x in O.letras[1]:
            sy -= .05 * temb(t - x, 4.5, 12)
        if O.letras[2]:
            sy += .08 * temb(t - O.letras[2], 4.0, 9)
    for b, _ in O.bolas:
        sy += .07 * temb(t - b, 4.5, 12)
    if e['modo'] == 'error':
        r = e['error']
        sy += .05 * math.sin(r * 70) * math.exp(-r * 6) - .10 * muelle(r - .15, 1.6, 5)
        return sy, 1 + (1 - sy) * .5, 0.0
    if e['k'] == 1:
        sy += .028 * math.sin(t * 40) * e['voz']
    sy += .012 * math.sin(t * 11)
    a = sua(tr(t, O.fin - .02, O.fin + BUM - .02)) if O.fin is not None else 0.0
    sy -= .20 * a
    return sy, 1 + (1 - sy) * .62, a


def viaje(c, W):
    """Por dónde va el botón mientras se convierte en la ventana de la máquina: (x, y, 0..1) en el lienzo."""
    m = sua(tr(c, .12, .33))
    x0, y0, _ = _boton(W)
    x1, y1 = _al_lienzo(MX, SUELO - 370, W)
    return mez(x0, x1, m), mez(y0 + 30, y1, m) - 110 * math.sin(math.pi * m), m


def _bandeja(p, e):
    """Los huecos donde encajan las letras o, después del sello, el subtítulo ya con estilo."""
    t = O.t
    if O.pilula and t >= O.pilula[0]:
        t0, pal, (fon, tin, canto) = O.pilula
        q = t - t0 - .10
        en_sitio(p, 0, 208, -5 + 5 * temb(q, 3, 6), 1 + .22 * temb(q, 3.4, 7))
        redondo(p, -268, -65, 536, 156, 52, canto)
        redondo(p, -268, -78, 536, 156, 52, fon)
        c, w, h = letra(pal, 150)
        k = min(1.0, 450 / w, 118 / h)
        rell(p, en(c.translated(-w / 2, -h / 2), 0, 0, k), tin)
        p.restore()
        return
    redondo(p, -250, 142, 500, 136, 40, TINTA)
    tz, tie, fuera = O.letras if O.letras else (('',) * 4, None, None)
    if O.letras and t < tie[0] - .16 and O.letras_antes:
        tz, tie, fuera = O.letras_antes
    n = len(tz)
    junto = n == 1 and len(tz[0]) > 1                            # (una palabra que no se parte: una sola ficha ancha)
    lado = 107 if not junto else 440
    paso = min(115, 460 / n)
    lado = min(lado, paso - 8) if not junto else lado
    alto = 107 if junto or lado > 74 else 90
    x0 = -paso * (n - 1) / 2
    for i in range(n):
        redondo(p, x0 + i * paso - lado / 2, 210 - alto / 2, lado, alto, min(26, lado * .25), '30396A')
    if not tie:
        return
    for i, s in enumerate(tz):
        q = t - tie[i]
        if q <= -.30:
            continue
        x, y, gi, est, k = x0 + i * paso, 0.0, 0.0, 1.0, 1.0
        if q < 0:
            y, gi, est = mez(-1000, 0, ent(1 + q / .30)), (1 - lim(1 + q / .30)) * (55 if i % 2 else -70), 1.16
        else:
            y, est = -26 * abs(temb(q, 3.2, 11)), 1 - .20 * temb(q, 5, 13)
        if fuera and t > fuera - .04 * (n - 1 - i):              # se las traga y deja sitio a la siguiente palabra
            k = 1 - sua((t - fuera + .04 * (n - 1 - i)) / .16)
            y += 30 * (1 - k)
        if k > .02:
            en_sitio(p, x, 209 + y, gi, k * (2 - est if q < 0 else 1 + (1 - est) * .8), k * est)
            losa(p, s, lado - 2, alto - 2, *FICHAS_LETRA[i % 4])
            p.restore()


def maquina(p, e, W):
    t, c = O.t, e['clic']
    nace = muelle(c - .14, 2.4, 7.5)
    bum = t - O.fin - BUM if O.fin is not None else -9
    if nace <= 0 or bum > .5:
        return
    sy, sx, ansia = _aplaste(e)
    err = e['modo'] == 'error'
    s, _, _ = _medidas(W)
    x, y = _al_lienzo(MX, SUELO, W)
    p.save()
    p.translate(x + math.sin(t * 95) * ansia * 7, y + (-500 * bum + 5200 * bum * bum if bum > 0 else 0))
    p.scale(s, s)
    if err:
        p.rotate(-3.5 * muelle(e['error'] - .10, 1.5, 5) + 2.5 * math.sin(e['error'] * 60) * math.exp(-e['error'] * 7))
    p.scale(sx, sy)
    p.translate(0, -370)
    if c < .33:
        vx, vy, _ = viaje(c, W)
        x1, y1 = _al_lienzo(MX, SUELO - 370, W)
        p.translate((vx - x1) / s, (vy - y1) / s)
    p.scale(nace, nace)
    for x in (-170, 170):                                        # patas
        redondo(p, x - 44, 280, 88, 84, 22, TINTA)
        circ(p, x, 344, 27, '39426F')
        circ(p, x, 344, 10, MANGO)
    tolva, lado, cuerpo, canto = _hechuras()
    if err:                                                      # la boca se le queda ladeada
        p.save()
        p.translate(0, -270)
        p.rotate(7 * muelle(e['error'] - .2, 1.8, 5))
        p.translate(0, 270)
    rell(p, tolva, MANGO)
    rell(p, lado, 'EBAF22')
    redondo(p, -192, -434, 384, 44, 22, TINTA)
    if err:
        p.restore()
    v = 1.0
    if e['k'] == 1 and not err:
        v += .30 * e['voz'] + .10 * temb(t - O.T.get(1, t), 3, 6)
    for col, abajo in ((CIAN, False), ('04B4C6', True)):         # la bocina
        b = QPainterPath(QPointF(-250, 0 if abajo else -44))
        if abajo:
            b.lineTo(-392, 0)
        else:
            b.cubicTo(-320, -46, -340, -80 * v, -392, -112 * v)
        b.lineTo(-392, 112 * v)
        b.cubicTo(-340, 80 * v, -320, 46, -250, 44)
        b.closeSubpath()
        rell(p, b, col)
    redondo(p, -412, -122 * v, 34, 244 * v, 17, TINTA)
    engranaje(p, 292, 30, 92, O.giro, MANGO)
    engranaje(p, 300, 158, 58, -O.giro * 1.5 + 18, CIAN)
    rell(p, cuerpo, BLANCO)
    rell(p, canto, SOMBRA)
    mx, my = _mirada(e)
    abre = _parpadea(t)
    if any(-.03 < t - g < .26 for g in O.sellos):
        abre = 0.0
    if err:
        abre = min(abre, mez(1, .46, sua(e['error'] / .5)))
    for x in (-206, 206):
        ojo(p, x, -300, 66 * (1 + .22 * ansia) * muelle(c - .40, 2.8, 7), mx, my, abre)
    circ(p, 0, 12, 214, 'C9CFE8')                                # la ventana: era el botón
    circ(p, 0, 0, 214, NARANJA)
    circ(p, 0, 0, 178 * lim(muelle(c - .32, 2.4, 8), 0, 1.08), TINTA)
    ab = min(1.0, muelle(c - .76, 2.4, 7.5))
    if ab > 0:
        habla = e['voz'] if e['k'] == 1 and not err else 0.0
        if O.imagen is not None:
            p.save()
            z = QPainterPath()
            z.addEllipse(QPointF(0, 0), 178 * ab, 178 * ab)
            p.setClipPath(z)
            lado = int(400 * s * O.px)
            im = recorte(lado, lado, .37 if O.imagen.height() > O.imagen.width() else .42)
            k = 1.0 + .03 * math.sin(t * 2) + .05 * habla + .2 * (1 - ab)
            p.drawImage(QRectF(-200 * k, -200 * k, 400 * k, 400 * k), im)
            p.restore()
        else:
            circ(p, 0, 0, 178 * ab, BLANCO)
            en_sitio(p, 0, -30, 0, ab)
            logo(p, 1.95, t, habla)
            p.restore()
        if err:
            circ(p, 0, 0, 179, C(TINTA, .55 * sua(e['error'] / .5)))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(lapiz(C(BLANCO, .55) if O.imagen is not None or ab <= 0 else C(SOMBRA), 15))
    p.drawArc(QRectF(-152, -152, 304, 304), 118 * 16, 42 * 16)
    p.drawArc(QRectF(-152, -152, 304, 304), 104 * 16, 5 * 16)
    _bandeja(p, e)
    if err:                                                      # tres bocanadas de humo y ya
        for i in range(5):
            q = (e['error'] - .12 - i * .20) / 1.3
            if 0 < q < 1:
                circ(p, 30 * math.sin(i * 2.4) + 60 * q * math.sin(i * 1.7), -450 - 210 * sal(q), 60 * math.sin(math.pi * q ** .6), C('8089B4', .9))
    p.restore()


def sello_en(p, W):
    """El sello baja, toma impulso, golpea y se va. Los tiempos, contados desde el golpe."""
    t = O.t
    golpes = O.sellos + ([O.sig] if O.e['modo'] == 'trabaja' and O.e['k'] == 3 and O.sig < 9e8 else [])
    if O.fin is not None or O.error is not None:
        golpes = O.sellos
    for g in golpes:
        q = t - g
        if not -.36 < q < .44:
            continue
        y1 = SUELO - 95.0
        est = 1.0
        if q < -.12:
            y = mez(-160, 330, muelle(q + .36, 1.9, 9))
        elif q < -.055:
            y = mez(330, 250, sua(tr(q, -.12, -.055)))
        elif q < 0:
            y, est = mez(250, y1, ent(tr(q, -.055, 0))), 1.18
        elif q < .11:
            y, est = y1 + 22 * temb(q, 5, 16), 1 - .24 * temb(q, 4, 13)
        else:
            y, est = mez(y1, -160, tr(q, .11, .44) ** 2.2), 1 - .24 * temb(q, 4, 13)
        s = _medidas(W)[0]
        X, Y = _al_lienzo(MX, y, W)
        en_sitio(p, X, Y, 4 * math.sin(t * 9) if q < -.12 else 0, s * (1 + (1 - est) * .6), s * est)
        sello(p)
        p.restore()


# ---------------------------------------------------------------- la cinta con los bloques que va dejando
BLOQ = ((AZUL, 'v'), (MORADO, 'o'), (CIAN, 'a'), (MANGO, 's'), (NARANJA, 'b'), (LILA, 'c'))
BW, BH = 150, 84


def cinta(p, e, W):
    t, c = O.t, e['clic']
    a = muelle(c - .26, 2.2, 8)
    bum = t - O.fin - BUM if O.fin is not None else -9
    if a <= 0 or bum > .6:
        return
    s, cx, sy = _medidas(W)
    x0, x1 = 989 - cx / s, 989 + (W - cx) / s                    # los bordes de la ventana, en medidas del taller
    p.save()
    p.translate(cx, sy)
    p.scale(s, s)
    p.translate(-989, -SUELO)
    y = SUELO + (1 - a) * 420 + (2600 * bum * bum if bum > 0 else 0)
    abajo = SUELO + (1080 - sy) / s
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(C(NOCHE, .20))
    p.drawRect(QRectF(x0, y + 60, x1 - x0, max(0, abajo - y - 60 + 40)))
    p.setBrush(C(NOCHE))
    p.drawRect(QRectF(x0 - 10, y, x1 - x0 + 20, 66))
    i0 = int(x0 // 390)
    for i in range(i0, int(x1 // 390) + 1):
        p.drawRect(QRectF(150 + i * 390, y + 60, 60, abajo - y))
    p.setBrush(C('2C3566'))
    fino = e['calidad'] > LIGERO
    x = x0 - O.corre
    while x < x1 and fino:
        p.drawRoundedRect(QRectF(x, y, 34, 11), 5, 5)
        x += 68
    an = -O.corre / 68 * math.pi
    ux, uy = 14 * math.cos(an), 14 * math.sin(an)
    x = x0 // 122 * 122 + 30
    while x < x1 + 30:
        circ(p, x, y + 42, 25, '39426F')
        raya(p, x - ux, y + 42 - uy, x + ux, y + 42 + uy, 7, NOCHE)
        x += 122 if fino else 244
    # el cabezal recorre lo colocado mientras se coloca de verdad
    final = NX + 6 * (BW + 9)
    cab, ks = None, 0.0
    if 5 in O.T and bum < 0:
        q = t - O.T[5]
        vuelta = (q - .06) % 2.0 if O.fin is None and O.error is None else 9
        cab, ks = NX + (final - NX) * sua(tr(vuelta, 0, .85)), muelle(q, 3, 8)
    for k, (col, ic) in enumerate(BLOQ):
        t0 = O.T.get(k + 1) if k < 5 else (O.T[5] + .23 if 5 in O.T else None)
        if t0 is None:
            continue
        q = t - t0
        if q <= 0:
            continue
        fx = NX + k * (BW + 9)
        x = mez(MX - 270, fx, 1 - (1 - lim(q / .30)) ** 1.6) + 16 * temb(q - .30, 4, 11)
        yy = y - BH - 3
        if cab is not None and q > .3:
            paso = (t - O.T[5] - .06) % 2.0 - .85 * _cuando((fx + BW / 2 - NX) / (final - NX))
            yy -= 80 * abs(temb(paso, 1.9, 6)) if O.error is None else 0
        for g in O.sellos:
            yy -= 60 * (1 if g - O.T.get(3, 0) < .5 else .4) * abs(temb(t - g - .02, 2, 6))
        if bum > 0:
            yy += -1500 * bum + 2300 * bum * bum
        redondo(p, x, yy, BW, BH, 24, BLANCO)
        redondo(p, x + 6, yy + 6, BW - 12, BH - 12, 18, col)
        cc = BLANCO if col not in CLAROS else TINTA
        p.save()
        p.translate(x + BW / 2, yy + BH / 2)
        if ic == 'v':
            rell(p, triangulo(26).translated(-3, 0), cc)
        elif ic == 'o':
            onda(p, 74, 50, t if O.error is None else 1.0, 1, [cc], 5, 9)
        elif ic == 'a':
            z, w, h = letra('Aa', 48)
            rell(p, z.translated(-w / 2, -h / 2), cc)
        elif ic == 's':
            redondo(p, -42, -19, 84, 38, 13, cc)
            redondo(p, -24, -5, 48, 10, 5, col)
        elif ic == 'b':
            for i in range(3):
                circ(p, -30 + i * 30, 10 - 18 * abs(math.sin((t if O.error is None else 1.0) * 7 + i)), 11, cc)
        else:
            p.setPen(lapiz(cc, 12))
            p.drawPolyline([QPointF(-20, 1), QPointF(-5, 16), QPointF(22, -15)])
        p.restore()
    if cab is not None and ks > 0:
        redondo(p, cab - 5, y - BH - 44 * ks, 10, BH + 44 * ks, 5, TINTA)
        rell(p, en(triangulo(28), cab, y - BH - 44, ks, g=90), TINTA)
    p.restore()


@lru_cache(64)
def _cuando(f):
    """En qué momento (0..1) pasa por la fracción f algo que se mueve con sua()."""
    a, b = 0.0, 1.0
    for _ in range(18):
        m = (a + b) / 2
        a, b = (m, b) if sua(m) < f else (a, m)
    return a


# ---------------------------------------------------------------- lo que vuela
def bolitas(p, e, W):
    """Los sonidos: salen de la tolva, botan en cada cifra y se van."""
    if not O.bolas:
        return
    t = O.t
    txt = str(e['pct'])
    anchos = [renglon(ch, PXN)[1] for ch in txt]
    enc = min(1.0, 855 / (sum(anchos) + len(txt) * PXN * .022))
    x, xs = NX, []
    for w in anchos:
        xs.append(x + w * enc / 2)
        x += (w + PXN * .022) * enc
    pts = [(MX, SUELO - 780)] + [(x, NY - PXN * .705 * enc - 34) for x in reversed(xs)] + [(-260, 380)]
    tie = [0.0] + [.26 + .24 * i for i in range(len(xs))]
    tie.append(tie[-1] + .34)
    s, cx, sy = _medidas(W)
    p.save()
    p.translate(cx, sy)
    p.scale(s, s)
    p.translate(-989, -SUELO)
    for t0, col in O.bolas:
        q = t - t0
        for m in range(1, len(pts) - 1):
            estallido(p, pts[m][0], pts[m][1] + 20, q - tie[m], 50, 118, 9, col, 11, .26, .5)
        if not 0 < q < tie[-1]:
            continue
        j = max(i for i in range(len(tie) - 1) if q >= tie[i])
        k = (q - tie[j]) / (tie[j + 1] - tie[j])
        (x0, y0), (x1, y1) = pts[j], pts[j + 1]
        alt = (120, 170, 190, 190, 190)[j]
        for est in range(5 if e['calidad'] > LIGERO else 1, -1, -1):          # estela corta, plana
            kk = k - est * .035
            if kk < 0:
                continue
            x, y = mez(x0, x1, kk), mez(y0, y1, kk) - 4 * alt * kk * (1 - kk)
            circ(p, x, y, 36 * (1 - est * .12), C(col, 1 if est == 0 else .20))
        circ(p, x - 11, y - 12, 8, C(BLANCO, .85))
    p.restore()


def fichas_a_la_tolva(p, W):
    """El vídeo cae en la tolva; mientras se trae el timeline, van cayendo más clips."""
    s = _medidas(W)[0]
    for t0, i in O.cae:
        k = (O.t - t0) / .30
        if 0 < k < 1:
            X, Y = _al_lienzo(MX, mez(-330, SUELO - 520, k ** 1.7), W)
            en_sitio(p, X, Y, 14 * (1 - k) * (1 if i % 2 else -1), .80 * s)
            if i < 0 and O.imagen is not None:
                ficha(p, 258, 348, O.t, cy=.4)
            else:
                clip(p, max(0, i))
            p.restore()


# ---------------------------------------------------------------- la espera
CORO = (('ficha', -1, .42, 338, -9, 1.22), ('letra', 1, .42, 268, 10, 1.12), ('onda', 1, .50, 664, -7, 1.14), ('bola', -1, .10, 838, 0, 1.0), ('sello', -1, .60, 768, 14, 1.10), ('tri', 1, .14, 842, 16, 1.0))


def _sitio(W, lado, f, y, cerca):
    """Un sitio a los lados: f va del borde del protagonista (0) al de la ventana (1)."""
    hueco = W / 2 - cerca
    return W / 2 + lado * (cerca + hueco * f), y, lim(hueco / 610, .55, 1.0)


def pieza(p, cual, e, x, y, g, a, sombra):
    t = O.t
    en_sitio(p, x, y, g, a)
    if sombra:
        som = C('9A6A00', .20)
        if cual == 'ficha':
            redondo(p, -141, -166, 282, 372, 44, som)
        elif cual == 'letra':
            redondo(p, -112, -78, 224, 224, 54, som)
        elif cual == 'onda':
            redondo(p, -160, -82, 320, 200, 54, som)
    if cual == 'ficha':
        if O.imagen is None:
            p.scale(1.15, 1.25)
            clip(p, 0)
        else:
            ficha(p, 258, 348, t, cy=.4)
            redondo(p, -104, 104, 208, 14, 7, C(BLANCO, .45))
            redondo(p, -104, 104, 14 + 194 * ((t * .12) % 1), 14, 7, NARANJA)
    elif cual == 'letra':
        losa(p, 'Aa', 224, 224, AZUL, BLANCO, '1A429F')
    elif cual == 'onda':
        redondo(p, -160, -100, 320, 200, 54, BLANCO)
        onda(p, 214, 124, t, e['voz'], [TINTA, TINTA, NARANJA, TINTA], 9, 14)
    elif cual == 'hecho':                                        # la palomita, en su medalla
        circ(p, 0, 14, 124, '1A429F')
        circ(p, 0, 0, 124, AZUL)
        k = lim(muelle(t - O.fin - BUM - .75, 2.2, 8))
        if k > 0:
            a_, b_, c_ = QPointF(-54, 4), QPointF(-15, 43), QPointF(58, -38)
            p.setPen(lapiz(BLANCO, 32))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPolyline([a_, b_, b_ + (c_ - b_) * k])
    elif cual == 'bola':
        circ(p, 0, 0, 58, MORADO)
        circ(p, -18, -20, 12, LILA)
    elif cual == 'sello':
        p.scale(.58, .58)
        p.translate(0, 190)
        sello(p)
    else:
        rell(p, triangulo(66).translated(0, 10), '04A3B3')
        rell(p, triangulo(66), CIAN)
    p.restore()


def coro(p, e, W):
    """Los que esperan alrededor del botón: luego saldrán en la máquina."""
    t, q = O.t, e['clic']
    if q > .7:
        return
    bx, by, _ = _boton(W)
    for i, (cual, lado, f, y, g, a) in enumerate(CORO):
        x, y, ks = _sitio(W, lado, f, y, 330)
        fase = (t - i * .13) * 3.9
        brinco = -34 * max(0, math.sin(fase * 2)) ** 3 * (1 if int(fase / math.pi) % 3 == i % 3 else .12) * (1 + .5 * e['encima'])
        y, g = y + brinco + 5 * math.sin(t * 2 + i), g + 2.4 * math.sin(t * 2.3 + i * 1.9)
        if q > 0:                                                # el golpe los manda por los aires
            if cual == 'ficha':
                k = tr(q, 0, .38)
                if k >= 1:
                    continue
                x, y, g = mez(x, _al_lienzo(MX, 0, W)[0] - 280, k), y - 1500 * k * (1.15 - .35 * k), g + 60 * k
            else:
                an = math.atan2(y - by, x - bx)
                x, y, g = x + 2500 * q * math.cos(an), y + 2300 * q * math.sin(an) - 500 * q, g + 380 * q * lado
        pieza(p, cual, e, x, y, g, a * ks, q < 0)


def boton(p, e, W):
    t, q = O.t, e['clic']
    if q > .33:
        return
    enc = e['encima']
    late = .5 + .5 * math.sin(t * 2 * math.pi / 1.6)
    alto = 52 + 9 * late * (1 - enc) + 26 * enc                  # cuánto sale el botón; con el ratón encima, se asoma
    if q > 0:
        alto = mez(alto, 6, sua(q / .05))
        if q > .06:
            alto += 70 * (1 - math.exp(-9 * (q - .06))) * (1 + .8 * temb(q - .06, 3.2, 6))
    s = _medidas(W)[0]
    _, _, R = _boton(W)
    x, y, m = viaje(max(q, 0), W)
    r = mez(R, 214 * s, m)
    if enc > .01 and q < .12:                                    # y alguien se asoma detrás: los ojos de la máquina siguen al ratón
        sube = sua(enc) * (1 - sua(q / .12) if q > 0 else 1)
        rx, ry = W / 2 + e['raton'][0] * 1080, 540 - e['raton'][1] * 1080
        for lado in (-1, 1):
            ox, oy = x + lado * 116, y - r + 30 - 138 * sube
            dx, dy = (rx - ox) / 170, (ry - oy) / 170
            ojo(p, ox, oy, 58, dx, dy, _parpadea(t))
    ap = 1 + .10 * temb(q, 3.5, 7) if q > 0 else 1 + .010 * late + .02 * enc
    if q < .2:                                                   # la base
        circ(p, x, y + 46, r + 56, C('9A6A00', .20) if q < .1 else C('7A1C04', .25))
        circ(p, x, y + 14, r + 47, SOMBRA)
        circ(p, x, y, r + 47, BLANCO)
        circ(p, x, y, r + 13, 'C5CCE8')
    else:
        circ(p, x, y, r + 36 * (1 - ent(tr(q, .20, .33))), BLANCO)
    f = alto * (1 - m)
    circ(p, x, y, r * ap, LADRILLO)
    p.drawRect(QRectF(x - r * ap, y - f, 2 * r * ap, f))
    circ(p, x, y - f, r * ap, 'F0532B' if q < 0 else NARANJA)
    p.setBrush(Qt.BrushStyle.NoBrush)
    rb = r * ap * .87
    p.setPen(lapiz(C('FFA58C', 1 - m), 15))
    p.drawArc(QRectF(x - rb, y - f - rb, 2 * rb, 2 * rb), 112 * 16, 40 * 16)
    p.drawArc(QRectF(x - rb, y - f - rb, 2 * rb, 2 * rb), 101 * 16, 4 * 16)
    k = .9 * ap * (1 - ent(tr(q, .10, .32)))
    if k > 0:
        rell(p, en(palabra_go(258), x, y - f + 8, k), C(LADRILLO, .9))
        rell(p, en(palabra_go(258), x, y - f, k), BLANCO)
    if q > 0:
        estallido(p, W / 2, y + 18, q, 345, 590, 18, BLANCO, 24, .36)


# ---------------------------------------------------------------- el final
CORO_FIN = (('letra', 1, .54, 286, 11, 1.12), ('hecho', -1, .52, 292, -8, 1.0), ('onda', 1, .66, 628, -8, 1.02), ('sello', -1, .66, 640, -13, 1.05), ('bola', -1, .12, 196, 0, .8), ('tri', 1, .10, 178, -12, .8))
_r = random.Random(8)
CONF = tuple((_r.uniform(-math.pi, math.pi), _r.uniform(420, 1330), _r.choice((AZUL, NARANJA, MORADO, CIAN, BLANCO, TINTA, NARANJA, AZUL)), _r.choice('ocrtl'), _r.uniform(1.0, 1.9),
              _r.uniform(-300, 300), _r.uniform(0, 360), _r.uniform(3, 8)) for _ in range(66))


def confeti(p, e, W, delante):
    """Sale con la explosión y cae: a los cinco segundos ya no queda."""
    q = O.t - O.fin - BUM - .10
    if not 0 < q < 5.5:
        return
    fx, fy, _ = _final(W)
    mx, _ = _al_lienzo(MX, 0, W)
    ex = 1 - math.exp(-4.2 * q)
    cae = 62 * q + 95 * max(0, q - 1.2) ** 2
    for i in range(0, len(CONF), 1 if e['calidad'] > LIGERO else 2):
        a, v, col, cual, s, w, g0, fl = CONF[i]
        if (i % 5 == 0) != delante:
            continue
        x = mx + (fx - mx) * min(1, q * 5) + v * 1.18 * math.cos(a) * ex * W / 1920
        y = fy + v * .74 * math.sin(a) * ex - 130 * ex + cae + 10 * math.sin(q * 2 + i)
        if y > 1130 or (delante and abs(x - fx) < 470):
            continue
        k = s * lim(q * 9)
        en_sitio(p, x, y, g0 + w * ex + 14 * math.sin(q * 1.6 + i), k, k * (abs(math.cos(q * fl * math.exp(-q * .9) + i)) * .75 + .25))
        if cual == 'o':
            circ(p, 0, 0, 17, col)
        elif cual == 'c':
            redondo(p, -17, -17, 34, 34, 9, col)
        elif cual == 'r':
            redondo(p, -26, -9, 52, 18, 9, col)
        elif cual == 't':
            rell(p, triangulo(23), col)
        else:
            p.setPen(lapiz(col, 11))
            p.drawPolyline([QPointF(-34, 0), QPointF(-22, -12), QPointF(-10, 6), QPointF(4, -8), QPointF(16, 10), QPointF(34, -4)])
        p.restore()


def rotulo(p, palabras, q, maximo):
    """Las palabras del usuario, saltando de una en una: la última, en grande y en su pastilla."""
    *antes, fuerte = palabras
    if antes:
        anchos = [renglon(s, 148)[1] for s in antes]
        total = sum(anchos) + 44 * (len(antes) - 1)
        k = min(1.0, maximo / total)
        x = -total / 2
        for i, (s, w) in enumerate(zip(antes, anchos)):
            c, _, ar, ab = renglon(s, 148)
            t0 = .40 + .13 * i
            a = muelle(q - t0, 2.7, 7) * k
            if a > 0:
                X, Y = (x + w / 2) * k, 128 - 70 * abs(temb(q - t0, 1.6, 6))
                borde = contorno(s, 148, 26)
                for d in (11, 0):
                    rell(p, en(borde.translated(-w / 2, 0), X, Y + d, a), TINTA)
                rell(p, en(c.translated(-w / 2, 0), X, Y + 11, a), TINTA)
                rell(p, en(c.translated(-w / 2, 0), X, Y, a), BLANCO)
            x += w + 44
    t0 = .45 + .13 * len(antes)
    a = muelle(q - t0, 2.5, 6)
    if a <= 0:
        return
    c, w, h = letra(fuerte, 250)
    k = min(1.0, (maximo - 124) / w, 205 / h)
    w, h = w * k, h * k
    en_sitio(p, 0, 300, 6 * temb(q - t0, 2.4, 5), a)
    ancho = max(w + 124, 330)
    redondo(p, -ancho / 2, -120, ancho, 282, 84, LADRILLO)
    redondo(p, -ancho / 2, -140, ancho, 282, 84, NARANJA)
    rell(p, en(c, -w / 2, -h / 2 + 1, k), BLANCO)
    p.restore()


def final(p, e, W):
    t = O.t
    q = t - O.fin - BUM
    if q <= 0:
        return
    confeti(p, e, W, False)
    FX, FY, KF = _final(W)
    for i, (cual, lado, f, y, g, a) in enumerate(CORO_FIN):
        z = q - .16 - i * .055
        if z > 0:                                                # los de la espera vuelven a su sitio, ahora con el vídeo en medio
            x, y, ks = _sitio(W, lado, f, y, 215)
            m = muelle(z, 1.7, 5.2)
            brinco = -26 * max(0, math.sin((t - i * .16) * 3.4)) ** 5 * tr(q, 1.2, 1.6)
            pieza(p, cual, e, mez(FX, x, m), mez(FY, y, m) + brinco + 4 * math.sin(t * 2 + i), g + 2 * math.sin(t * 2.1 + i * 1.9) + (1 - m) * 160 * lado, a * ks * min(1, z * 7), True)
    k = muelle(q + .02, 1.9, 5.6)
    z = sua(tr(q, .02, .40))
    mx, my = _al_lienzo(MX, SUELO - 370, W)
    w, h = 452, 804
    en_sitio(p, mez(mx, FX, z), mez(my, FY, z) - 190 * math.sin(math.pi * z) + 3 * math.sin(t * 1.9), mez(24, -4, k) + .5 * math.sin(t * 1.4), k * KF)
    o = muelle(q - 1.0, 2.2, 7)
    if o > 0:                                                    # la máquina se asoma a ver cómo quedó (y mira al ratón si pasa por encima)
        rx, ry = (e['raton'][0] * 1080) / 300, (110 - e['raton'][1] * 1080 + 180) / 300
        m = max(1.0, math.hypot(rx, ry))
        en_ = e['encima']
        for sx in (-1, 1):
            ojo(p, sx * 92, -h / 2 + 60 - 96 * o, 66, mez(.12 + .5 * math.sin(t * .7) * tr(q, 2, 3), rx / m, en_), mez(.95, ry / m, en_), _parpadea(t))
    ficha(p, w, h, t, 14, 46, 1.03 + .02 * math.sin(t * 1.3), .5, .22, KF)
    ps = [x.strip() for x in e['palabras'] if x.strip()][:4] or ['Listo']
    rotulo(p, ps, q, min(1050, (W - 110) / KF))
    p.restore()
    estallido(p, FX - 10, FY + 300 * KF, q - .47 - .13 * (len(ps) - 1), 420, 600, 18, TINTA, 18, .34)
    confeti(p, e, W, True)


# ---------------------------------------------------------------- el cuadro
def gotas(p, W):
    """Las que se adelantan a cada mancha."""
    for t0, clave in O.manchas:
        q = O.t - t0
        if 0 < q < .5:
            cx, cy = _centro_mancha(clave, W)
            lejos = max(math.hypot(cx - x, cy - y) for x in (0, W) for y in (0, 1080)) * 1.30
            r = lejos * (1 - (1 - lim(q / VUELO)) ** 2.3)
            f, _, _, orla, _ = CAPAS[clave]
            rnd = random.Random(str(clave))
            for i in range(11):
                a, d = rnd.uniform(0, 2 * math.pi), r * rnd.uniform(1.12, 1.42) + 30
                circ(p, cx + d * math.cos(a), cy + d * math.sin(a), rnd.uniform(13, 42) * (1 - q / .5), orla if i % 3 else f)


def pintar(p, W, H, e):
    O.al_dia(e)
    O.W, O.px = W, p.transform().m11()                           # (px: cuántos píxeles de verdad mide cada unidad del lienzo)
    if e['calidad'] <= LIGERO:
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
    sx, sy = _sacudida(e)
    if abs(sy) > .2:
        p.translate(sx, sy)
    if e['modo'] == 'reposo':
        coro(p, e, W)
        boton(p, e, W)
        return
    if O.manchas and e['calidad'] > LIGERO:
        gotas(p, W)
    cinta(p, e, W)
    if e['clic'] < .7:
        coro(p, e, W)
    fichas_a_la_tolva(p, W)
    maquina(p, e, W)
    boton(p, e, W)
    sello_en(p, W)
    s = _medidas(W)[0]
    for g in O.sellos:
        x, y = _al_lienzo(MX, SUELO - 150, W)
        estallido(p, x, y, O.t - g, 330 * s, 560 * s, 20, MANGO, 24 * s, .36)
    for c, _ in O.cae:
        x, y = _al_lienzo(MX, SUELO - 720, W)
        estallido(p, x, y, O.t - c - .30, 210 * s, 330 * s, 12, BLANCO, 16 * s, .30)
    bolitas(p, e, W)
    if O.fin is not None:
        final(p, e, W)
