# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/sonido_estilos_8_9.py — la banda de sonido de los dos vídeos de muestra (Estilo 8 «hora dorada», Estilo 9 «galería blanca»), hecha con
# mesa_sonido.py: qué suena, en qué segundo y con qué instrumento. Sirve para volver a sacarla y de ejemplo para otra. Los segundos son los de planos8.ts y planos9.ts.
"""   $PY 1_codigo/herramientas_dev/sonido_estilos_8_9.py <8|9> --video <vídeo original> --salida <mezcla.wav> [--piezas <carpeta para Voz, Musica, Ambiente y Efectos>]"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import mesa_sonido as S
from mesa_sonido import *  # noqa: F403

CORTES = [(1.04, 3.6, 0), (4.58, 8.74, 0), (9.04, 13.6, 0), (13.76, 15.78, .9), (15.94, 20.64, 0), (20.82, 23.3, 0)]
D = 22.9


def al(s):
    t = 0
    for de, a, p in CORTES:
        if s <= a:
            return t + max(0, s - de)
        t += a - de + p
    return t


def estilo9(m, fx, bib, rng):
    F='21_ESTILOS/ESTILO_9/ESTILO_9 - '
    # música: cuatro acordes tendidos y notas de fieltro; se abre donde nadie habla (el viaducto)
    for t,d,n,g in [(0,5.2,(45,57,61,64),.085),(4.4,4.0,(42,54,57,61),.08),(7.2,4.8,(38,54,57,62),.085),(11.1,4.6,(40,56,59,64),.12),(14.7,2.9,(42,54,57,61),.08),(16.7,3.0,(38,54,57,62),.09),(18.8,4.1,(45,57,61,64),.11)]: m.pon('musica',colchon(n,d,g),t)
    for t,n in [(0.0,69),(.0,57),(.88,76),(1.75,73),(2.6,71),(3.42,73),(4.3,69),(5.74,66),(6.2,73),(7.45,62),(8.1,69),(8.9,74),(9.66,66),(10.8,73),(11.3,64),(12.05,52),(12.08,71),(12.6,76),(13.32,80),(13.6,83),(13.9,85),(14.25,88),(14.95,66),(15.7,69),(16.35,73),(16.98,62),(17.3,74),(17.8,78),(18.95,69),(19.45,76),(20.45,73),(21.1,81),(22.0,45),(22.02,57),(22.05,64),(22.1,69)]: m.pon('musica',fieltro(n,.17 if n>50 else .2,2.6,rng.uniform(-.3,.3)),t)
    N=m.grupo; m.pon('ambiente',aire(D,.0035,90,1100),0)
    # barridos de luz
    for i,(t,a) in enumerate(((2.56,-1),(7.4,1),(11.28,-1),(16.92,1),(22.0,-1)),1): N(f'Barrido de luz {i}'); fx(soplo(1.0,.5,350,5200,.20,-.7*a,.7*a),t,.5); bib(F+'paso %s.flac'%'ABC'[i%3],t,.16,.05)
    # 1 · nicho
    N('Nicho asienta'); fx(losa(45,.30),0.0); N('Letras del libro'); [fx(loza((81,83,85,88,90,93)[i%6],.065,-.5+i*.09),.72+i*.055) for i in range(12)]
    N('Hojas del libro'); [bib('16_PAPEL_PAGINA/PAPEL_PAGINA - Pagina %d.wav'%(i+1),t,.16,.04) for i,t in enumerate((.35,.85,1.35))]
    N('Conocimiento'); fx(modal(nota(81),CUENCO,2.2,.12,0,.12),al(1.92)); N('Taller'); bib(F+'clave A.flac',al(3.2),.14)
    # 2 · nombre
    N('Isabel'); fx(modal(nota(73),CUENCO,2.4,.15,-.2,.16),al(5.44)-.05); N('Cartela de porcelana'); fx(loza(79,.20,.35),al(5.44)+.50); fx(losa(52,.16,.3),al(5.44)+.50)
    # 3 · brote
    N('Engranaje'); fx(losa(48,.22),5.72); [fx(loza(90,.045,.35),5.75+i*.115) for i in range(11)]
    N('Brota la planta'); [fx(modal(nota((74,76,78,81,83,85,88)[i]),PORC,1.0,.2,-.4+i*.13,.10),5.95+i*.10) for i in range(7)]; N('Ambiental'); fx(modal(nota(66),CUENCO,2.4,.1,0,.14),al(8.16))
    # 4 · libros que caen con peso
    for i,t in enumerate((.54,.8,1.06,1.32,1.58)): N(f'Libro {i+1}'); fx(losa(50+i*2,.30-.02*i,.35),7.4+t); fx(loza(76+i*2,.13,.35),7.4+t)
    N('Aplicar'); bib(F+'acento A.flac',al(10.4),.14)
    # 5 · el torno gira y la vasija canta
    N('Torno'); n=int(1.75*SR); t=np.arange(n)/SR; r=filtra(rng.normal(0,1,(n,1)),60,420)[:,0]; r=r*(.6+.4*np.sin(2*np.pi*np.cumsum(5.2-2*t/1.75)/SR))*np.minimum(1,t/.25)*np.minimum(1,(1.75-t)/.35); fx(pan(r/np.abs(r).max()*.16),9.6)
    N('Vasija'); f=np.interp(t,[0,1.1,1.75],[nota(57),nota(69),nota(69)]); y=np.sin(2*np.pi*np.cumsum(f)/SR+.8*np.sin(2*np.pi*5*t)*.2)*np.minimum(1,t/.8)*np.minimum(1,(1.75-t)/.5); fx(pan(y*.055),9.62); fx(modal(nota(69),CUENCO,2.4,.2,0,.18),al(13.12))
    # 6 · EL VIADUCTO
    g=al(14.56)
    for i,(dt,q) in enumerate(((.30,43),(.50,45),(.70,40))): N(f'Tramo del puente {i+1}'); fx(losa(q,.62-.04*i,-.45),g+dt); fx(losa(q+5,.5-.04*i,.45),g+dt+.02); fx(loza(69+i*3,.10),g+dt)
    N('Puentes'); fx(soplo(1.5,.62,120,2200,.24,0,0),g+.2,.9); fx(modal(nota(52),CUENCO,3.2,.05,0,.22),g+.72); fx(modal(nota(76),CUENCO,3.0,.06,.2,.12),g+.74)
    N('Letras que cruzan'); [fx(loza(84+(i*5)%9,.045+.02*(i%2),-.7+1.4*((i*7)%10)/10),12.45+i*.135) for i in range(18)]
    # 7 · balanza
    N('Gente en la balanza'); [(fx(loza(81-i*2,.20,-.45),14.9+t),fx(losa(55,.10,-.45),14.9+t)) for i,t in enumerate((.74,.83,.92))]
    N('Arbol en la balanza'); fx(losa(50,.24,.45),al(18.08)); fx(loza(74,.20,.45),al(18.08)); N('La balanza se nivela'); fx(modal(nota(69),CUENCO,2.6,.05,0,.15),al(18.08)+.35)
    # 8 · ondas
    g=al(19.04); N('Ondas'); [fx(modal(nota((50,57,62,66,69,74,78)[i]),CUENCO,1.8,.03,(-1)**i*.12*i,.13-.008*i),g-.1+i*.085) for i in range(7)]
    # 9 · columnas · 10 · tomos
    N('Columnas'); [fx(losa(47+(i*3)%8,.13,-.7+i*.14),18.95+.25+i*.055) for i in range(11)]; N('Data'); fx(modal(nota(74),CUENCO,2.,.1,0,.13),al(21.36))
    N('Tomos que se ordenan'); [fx(loza(77+(i*4)%11,.06,-.6+1.2*rng.random()),20.42+.02+i*.026) for i in range(22)]
    N('El ultimo tomo'); fx(losa(48,.45),al(22.4)+.60); fx(loza(81,.20),al(22.4)+.60); fx(modal(nota(69),CUENCO,2.6,.08,0,.18),al(22.4)+.62); N('Cierre'); bib(F+'cierre A.flac',22.0,.16)


def estilo8(m, fx, bib, rng):
    # música
    for t,d,n,g in [(0,5.4,(38,50,57,62,66),.10),(4.5,3.8,(35,47,54,62,66),.09),(7.6,4.4,(43,50,55,59,62),.09),(11.1,4.4,(38,50,57,62,69),.14),(14.6,3.0,(35,47,54,59,66),.09),(16.7,2.9,(43,50,55,62,67),.10),(18.7,3.9,(38,50,57,62,66),.11)]: m.pon('musica',colchon(n,d,g,1.0,1.5,700),t)
    arp=[(0,62),(.45,66),(.88,69),(1.5,74),(2.1,69),(2.6,66),(3.3,69),(3.42,74),(4.2,73),(4.8,59),(5.35,66),(6.14,71),(6.5,74),(6.8,55),(7.4,62),(8.0,67),(8.45,71),(8.88,74),(9.3,71),(9.7,62),(10.3,69),(10.8,74),(11.3,50),(11.7,57),(12.08,62),(12.4,66),(12.7,69),(13.0,74),(13.3,78),(13.6,81),(13.9,86),(14.5,59),(15.1,66),(15.68,71),(16.34,74),(16.95,55),(17.3,67),(17.75,74),(18.3,79),(18.95,62),(19.44,69),(20.0,66),(20.48,74),(20.9,78),(21.3,81),(22.0,50),(22.05,62)]
    for t,n in arp: m.pon('musica',cuerda(n,.20 if n>52 else .28,2.6,rng.uniform(-.35,.35)),t)
    N=m.grupo; m.pon('ambiente',aire(D,.004,70,700,.0016),0)
    # fugas de luz
    for i,(t,a) in enumerate(((2.56,-1),(6.74,1),(14.5,1),(16.92,-1)),1): N(f'Fuga de luz {i}'); fx(fuga(.24,a),t,.65)
    # 1 · la bombilla
    N('Bombilla cae'); fx(zumbido(.5,.045),0); fx(clic(.14,.4,1500),.22); g=al(1.92); N('Bombilla prende'); fx(clic(.22,.4,1900),g-.02); fx(zumbido(1.5,.05),g); fx(modal(nota(86),CUENCO,1.6,.05,.4,.08),g+.03)
    N('Conocimiento se enciende'); [fx(modal(nota(62+[0,4,7,12][i%4]),LATON,.9,.05,-.5+i*.09,.06),g-.12+i*.028) for i in range(12)]
    # 2 · ficha
    N('Isabel'); fx(madera(.22,150,-.4),al(5.44)); N('Palma'); fx(modal(nota(69),LATON,1.4,.1,-.4,.12),al(5.44)+.4)
    # 3 · campana
    N('Campana de vidrio'); fx(modal(nota(83),CUENCO,2.6,.2,.1,.16),4.8); fx(madera(.24,120),4.78); N('Engranaje lejano'); [fx(clic(.05,-.5,1500+90*(i%2)),4.9+i*.145) for i in range(12)]; N('Ambiental'); fx(modal(nota(78),CUENCO,2.4,.05,0,.13),al(8.16))
    # 4 · engranes
    g=al(10.4); N('Enganchan'); fx(modal(98,LATON,1.2,.9,0,.34),g-.12); N('Los engranajes andan'); [fx(clic(.11 if i%2 else .15,(-1)**i*.35,1250 if i%2 else 1500),g+x) for i,x in enumerate(np.cumsum(np.linspace(.15,.078,15)))]; N('Conocimientos'); fx(modal(nota(67),LATON,1.6,.1,0,.13),al(11.2))
    # 5 · compás
    N('Compas traza'); fx(madera(.16,210,.2),9.68); fx(roce(al(13.12)+.28-9.66,.13),9.68); N('Circulo cerrado'); fx(modal(nota(74),CUENCO,2.4,.05,0,.18),al(13.12)+.28); N('Entra en el circulo'); fx(soplo(.8,.85,120,1800,.16,0,0),11.28,.72)
    # 6 · EL PUENTE
    g=al(14.56); N('Arco del puente'); fx(modal(nota(38),LATON,3.4,.2,0,.42),11.3); fx(losa(38,.40),11.3); N('Tirantes'); [fx(cuerda(62+[0,4,7,9,12,14,16][i%7],.05,.8,-.8+1.6*i/14,.9),11.42+i*.045) for i in range(15)]
    N('Luces en cadena')
    for i in range(31): fx(clic(.055,-.9+1.8*i/30,2300),g-.1+i*.026); fx(modal(nota(74+[0,2,4,7,9,12][i%6]),PORC,.8,.05,-.9+1.8*i/30,.045),g-.1+i*.026)
    N('Puentes'); fx(losa(33,.5),g); fx(soplo(1.8,.6,90,1600,.20,-.3,.3),g+.35,1.0); fx(modal(nota(62),CUENCO,3.6,.03,0,.22),g+.8); fx(modal(nota(81),CUENCO,3.,.03,.2,.10),g+.85)
    N('Segunda ola de luces'); [fx(modal(nota(79+[0,2,4,7,9,12][i%6]),PORC,.7,.03,-.9+1.8*i/24,.028),g+1.1+i*.048) for i in range(24)]; N('Pajaros'); [fx(soplo(.16,.5,900,3800,.035,-.8+i*.16,-.7+i*.16),13.2+i*.135) for i in range(8)]
    # 7 · nivel
    g=al(17.36); N('Nivel sobre la mesa'); fx(madera(.30,110,.3),14.55); N('Burbuja'); n=int(1.1*SR); t=np.arange(n)/SR; f=430+260*t+60*np.sin(2*np.pi*9*t); y=np.sin(2*np.pi*np.cumsum(f)/SR)*(.4+.6*np.maximum(0,np.sin(2*np.pi*9*t))**3)*np.minimum(1,t/.2)*np.minimum(1,(1.1-t)/.3); fx(pan(y*.05,.1),g-1.05)
    N('Justicia en el centro'); fx(madera(.34,130),g); fx(modal(nota(78),CUENCO,2.4,.15,0,.24),g+.02); fx(clic(.12,0,2100),g+.02); N('Y ambiental'); fx(modal(nota(71),LATON,1.4,.05,.3,.10),al(18.08))
    # 8 · abrir
    g=al(19.04); N('Expandir'); fx(soplo(1.5,.42,300,8000,.24,-.2,.2),g-.05,.55); fx(losa(43,.30),g); N('Polvo de oro'); [fx(modal(nota(79+[0,2,5,7,9,12,14][i%7]),PORC,.7,.03,rng.uniform(-.9,.9),.035),g+.05*i*(1+.05*i)) for i in range(16)]
    # 9 · fichero
    N('Cajon corre'); fx(roce(.75,.18,90,700,13),19.30); fx(madera(.42,95),20.08); N('Fichas'); [fx(clic(.06,-.2+.03*i,1900+60*i),19.62+.05*i) for i in range(13)]; [bib('16_PAPEL_PAGINA/PAPEL_PAGINA - Pagina %d.wav'%k,19.7+.18*i,.10,.04) for i,k in enumerate((4,5,6))]; N('Data'); fx(modal(nota(69),CUENCO,2.6,.03,0,.16),al(21.36))
    g=al(22.4); N('Wikipedia se enciende'); [fx(modal(nota(66+[0,3,8,12][i%4]),LATON,1.,.05,-.5+i*.12,.07),g-.12+i*.045) for i in range(9)]; fx(losa(38,.34),g); fx(modal(nota(74),CUENCO,3.,.04,0,.20),g+.25)
    # 10 · se apaga
    N('Ultimo zumbido'); fx(zumbido(.75,.045),22.0); N('Se apaga'); fx(clic(.26,0,1500),22.70); fx(madera(.10,180),22.70)


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('estilo', type=int, choices=(8, 9))
    a.add_argument('--video', required=True)
    a.add_argument('--salida', required=True)
    a.add_argument('--piezas')
    o = a.parse_args()
    S.rng = np.random.default_rng(o.estilo)
    m = Mesa(D)

    def fx(x, t, golpe=0):
        m.pon('fx', x, t, golpe)

    def bib(n, t, g=.5, golpe=0.):
        x = lee(BIB + n)
        fx(x / max(np.abs(x).max(), 1e-6) * g, t, golpe)
    (estilo9 if o.estilo == 9 else estilo8)(m, fx, bib, S.rng)
    mezcla(m, voz_limpia(voz(o.video, CORTES, D)), o.salida, o.piezas)
