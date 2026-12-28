// CineCaptions · By Cinema Productions
// 3_compilar/Instalador_ventana.cs — la ventana del instalador y del desinstalador (WPF sobre el .NET Framework 4 que ya trae Windows, C# 5).
//
// v6.13. El usuario pidió «sin tanto texto que abruma, en vez de texto motion graphics» y luego «hazlo como Cinema Comprobantes»: el dibujo sale del
// instalador de ese otro programa suyo, con los colores del logo de CineCaptions. Se explica con movimiento y casi sin texto.
// v6.14. Al estilo Plano, la apariencia de fábrica: rayos amarillos y el botón GO de protagonista, con ojos y boca:
//   1. ¿Dónde?       un tanque por disco, lleno hasta donde está ocupado; el botón salta al que se señala
//   2. GO            cuánta IA (Ligero, Recomendado o Todo: lo que este equipo puede usar, Instalador_ia.cs), sus GB y su tiempo; pulsar GO instala
//   3. Instalando    el GO se vuelve una mancha que cruza la ventana, y él se come todo lo que cae
//   4. Listo.        el botón saca el video con sus subtítulos
//   ¿Quitar?         dos tanques (tus datos y la IA) que se vacían si se quedan
// Lo que instala, muda y quita está en Instalador.cs: aquí solo se dibuja y se elige. Todo va en un lienzo (sin controles): las zonas que se tocan se
// apuntan al dibujarlas. /cuadros=<carpeta> [/demo=nuevo|mudar|actualizar|error|quitar] [/cada=N] lo dibuja cuadro a cuadro sin abrir la ventana.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Media.Imaging;

static class Inst
{
    public static Opciones Op;
    static bool Suelta { get { return Op != null && Op.DirAnterior != null && Ubicacion.BaseDe(Op.DirAnterior) == null; } }       // instalada como antes de la 6.13, sin carpeta única

    /// Donde ya está instalado (la carpeta única o la del programa), o null.
    public static string Actual
    {
        get
        {
            if (Op == null || Op.DirAnterior == null || !File.Exists(Path.Combine(Op.DirAnterior, "CineCaptions.exe"))) return null;
            return Ubicacion.BaseDe(Op.DirAnterior) ?? Op.DirAnterior;
        }
    }

    /// Lo que se elige → la carpeta donde irá todo.
    public static string Destino(string c)
    {
        if (Op == null) return c.Length <= 3 ? Path.Combine(c, Programa.Nombre) : c;            // (demostración)
        if (Suelta && Ubicacion.Igual(c, Op.DirAnterior)) return Op.DirAnterior;
        string d = Ubicacion.Elegida(c);
        if (c.Length <= 3 && Ubicacion.MismoDisco(c, Sitio.Local) && Ubicacion.Problema(d) != null) return Ubicacion.PorDefecto();      // (equipos donde no dejan escribir en C:\)
        return d;
    }

    /// Por qué no sirve esa carpeta, o null.
    public static string Impedimento(string c)
    {
        if (Suelta && Ubicacion.Igual(c, Op.DirAnterior)) return null;
        string p = Ubicacion.Problema(c);
        if (p != null) return p;
        long libre = Instalacion.LibreEn(c);
        return libre >= 0 && libre < 3L << 30 && !(Actual != null && Ubicacion.Igual(c, Actual)) ? "No cabe: hacen falta al menos 3 GB libres." : null;
    }

    public static void Usar(string c)
    {
        if (Suelta && Ubicacion.Igual(c, Op.DirAnterior)) { Op.Base = null; Op.Elegida = false; Ubicacion.Base = null; Op.Dir = Op.DirAnterior; }      // la de antes, tal como estaba
        else if (Op.Base == null || !Ubicacion.Igual(Op.Base, c)) Op.PonerBase(c);
    }

    public static string Tamano(long b)
    {
        double g = b / 1073741824.0;
        return g >= 1000 ? string.Format("{0:0.0} TB", g / 1024) : g >= 1 ? Math.Floor(g) + " GB" : Math.Floor(b / 1048576.0) + " MB";
    }

    public static void Abrir(string ruta)
    {
        try { Process.Start(new ProcessStartInfo(ruta) { UseShellExecute = true, WorkingDirectory = Directory.Exists(ruta) ? ruta : Path.GetDirectoryName(ruta) }); }
        catch (Exception ex) { Registro.Escribir("No pude abrir " + ruta + ": " + ex.Message); }
    }
}

// Clash Display para lo grande y Poppins para lo chico, incluidas en el .exe. Se dibuja letra por letra para poder juntarlas; lo que no tengan (una carpeta en otro alfabeto) sale en Segoe UI.
class Letra
{
    readonly GlyphTypeface g;
    static readonly GlyphTypeface otra = Sistema();
    readonly double junto;

    public Letra(string recurso, double junto)
    {
        this.junto = junto;
        try { g = new GlyphTypeface(new Uri("pack://application:,,,/" + recurso)); }
        catch { g = otra; }
    }

    static GlyphTypeface Sistema()
    {
        GlyphTypeface t;
        new Typeface(new FontFamily("Segoe UI"), FontStyles.Normal, FontWeights.SemiBold, FontStretches.Normal).TryGetGlyphTypeface(out t);
        return t;
    }

    GlyphTypeface Para(string s)
    {
        foreach (char c in s) if (!g.CharacterToGlyphMap.ContainsKey(c)) return otra;
        return g;
    }

    public double Ancho(string s, double px)
    {
        GlyphTypeface f = Para(s);
        double w = 0;
        foreach (char c in s) { ushort i; f.CharacterToGlyphMap.TryGetValue(c, out i); w += (f.AdvanceWidths[i] + junto) * px; }
        return w;
    }

    public GlyphRun Corrida(string s, double px, double x, double baseY)
    {
        if (s.Length == 0) return null;
        GlyphTypeface f = Para(s);
        var ind = new ushort[s.Length];
        var av = new double[s.Length];
        for (int k = 0; k < s.Length; k++)
        {
            ushort i;
            f.CharacterToGlyphMap.TryGetValue(s[k], out i);
            ind[k] = i;
            av[k] = (f.AdvanceWidths[i] + junto) * px;
        }
#pragma warning disable 618
        return new GlyphRun(f, 0, false, px, ind, new Point(x, baseY), av, null, null, null, null, null, null);
#pragma warning restore 618
    }

    public string Recortar(string s, double px, double ancho)
    {
        if (Ancho(s, px) <= ancho) return s;
        // una ruta se corta en medio: importa el disco y la última carpeta
        for (int quita = 1; quita < s.Length - 4; quita++)
        {
            int a = Math.Max(3, (s.Length - quita) / 3);
            string r = s.Substring(0, a) + "…" + s.Substring(a + quita);
            if (Ancho(r, px) <= ancho) return r;
        }
        return s;
    }
}

class Disco
{
    public string Raiz, Nombre;
    public long Libre, Total;
    public string No;                          // por qué no se puede (no cabe)
}

class Palabra
{
    public string T;
    public bool Dato, Espacio;
    public double X, Y, W;
}

class Zona { public string Id; public Rect R; public Action Al; }

enum Escena { Discos, Carpeta, Instalando, Listo, Error, Quitar }

// Algo que va cayendo dentro de la carpeta
class Caida { public double T0, X, Giro; public int Tipo, N; }

static class Extra
{
    // Girar, agrandar y poner en su sitio, de una vez
    public static Matrix Girado(this Matrix m, double grados, double k, double x, double y)
    {
        m.Rotate(grados); m.Scale(k, k); m.Translate(x, y);
        return m;
    }
}

// ---------------------------------------------------------------------------------------------------------- lo que se ve
class Lienzo : FrameworkElement
{
    public const double W = 1080, H = 640, M = 56;
    // los cuatro colores del logo, algo más hondos para que el blanco se lea encima
    static readonly Color AZUL = C(0x2257D6), NARANJA = C(0xE4441D), MORADO = C(0x7E27BD), AGUA = C(0x0A8798), MANGO = C(0xFFC93D), TINTA = C(0x1B2140), GRIS = C(0xB9BED6);
    static readonly Color RAYO = C(0xFFD45F), CAPA = C(0xF0522B), ROJO = C(0xDB3A12), LADRILLO = C(0xAE2C0E), CIAN = C(0x05D6E6);        // el estilo Plano
    static readonly Color[] COLORES = { AZUL, NARANJA, MORADO, AGUA };

    readonly Letra clash = new Letra("clash.ttf", -0.026), cifras = new Letra("clash.ttf", 0.004), semi = new Letra("poppins-semibold.ttf", -0.004), media = new Letra("poppins-medium.ttf", 0);
    readonly ImageSource icono = Imagen("icono.png"), retrato = Imagen("retrato.jpg");

    // ---- lo que sabe
    public List<Disco> Discos = new List<Disco>();
    public string Actual;                      // carpeta donde ya está instalado, o null
    public Func<string, string> Impedimento = delegate { return null; };
    public Func<string, string> ElegirCarpeta = delegate { return null; };
    public Action<string> Instalar = delegate { };
    public List<PlanIA.Nivel> Niveles = new List<PlanIA.Nivel>();                       // lo que este equipo puede usar, en esa carpeta
    public Func<string, List<PlanIA.Nivel>> PlanDe = delegate { return null; };
    public string NivelDeAntes;                                // el que se guardó al instalar (null: es de antes de la 6.14)
    int cuanta; bool tocado; double gbVisto;                    // el elegido, si lo eligió la persona, y los GB que se ven (cuentan hasta el suyo)
    public Action Cerrar = delegate { }, Minimizar = delegate { };
    public Action AbrirPrograma = delegate { }, AbrirCarpeta = delegate { }, Omitir = delegate { }, Detalles = delegate { };
    public Action<bool, bool> Quitar = delegate { };          // (datos, IA): lo que se borra al desinstalar
    public bool Desinstala, Solo;              // Solo: actualizando desde el programa (se abre él y se cierra esto)
    public string TamDatos = "", TamIA = "";
    readonly bool[] borra = { true, true }; readonly double[] nivel = { 0, 0 };
    public bool Quieto;                        // Windows tiene las animaciones apagadas

    public Escena Esc = Escena.Discos;
    public string Carpeta;
    string impide;
    double t, te;                              // reloj y momento en que empezó la escena
    int color;                                 // el de la columna elegida
    Rect origen;                               // de dónde sale el telón
    double telon = -1; bool telonCierra;       // momento en que empezó a abrirse o cerrarse (-1: no hay)
    public double Avance;                      // 0 a 100, ya suavizado
    double meta; bool acabo, puedeOmitir;
    string mensaje = "", dice = "", medida = "";
    readonly List<string> avisos = new List<string>();
    readonly Queue<string[]> cola = new Queue<string[]>();
    double despierto = 3, tDibujo;
    double ix = W - 150, iy = 96, ivx, ivy, cae = -1;          // el ícono: dónde está, a qué velocidad y cuándo se soltó
    int encimaDe = -1;                                         // la columna que se señala
    readonly List<Caida> lluvia = new List<Caida>();
    double ultima, golpe = -9; int caidas;

    // ---- mouse y teclado
    public readonly List<Zona> Zonas = new List<Zona>();
    readonly Dictionary<string, double> encima = new Dictionary<string, double>();
    Point raton = new Point(-1, -1);
    string foco; bool conTeclado;
    public Point? Flecha;                      // el puntero que se dibuja en la demostración
    public double Pulsado;

    static Color C(uint hex) { return Color.FromRgb((byte)(hex >> 16), (byte)(hex >> 8), (byte)hex); }
    static Brush B(Color c, double alfa = 1) { var b = new SolidColorBrush(Color.FromArgb((byte)(Math.Max(0, Math.Min(1, alfa)) * 255), c.R, c.G, c.B)); b.Freeze(); return b; }
    static double Lim(double x) { return x < 0 ? 0 : (x > 1 ? 1 : x); }
    static double Sal(double x) { x = 1 - Lim(x); return 1 - x * x * x * x; }
    static double Vai(double x) { x = Lim(x); return x < 0.5 ? 8 * x * x * x * x : 1 - Math.Pow(-2 * x + 2, 4) / 2; }
    static double Mez(double a, double b, double u) { return a + (b - a) * u; }
    static Rect Mez(Rect a, Rect b, double u) { return new Rect(Mez(a.X, b.X, u), Mez(a.Y, b.Y, u), Mez(a.Width, b.Width, u), Mez(a.Height, b.Height, u)); }

    static ImageSource Imagen(string nombre)
    {
        try
        {
            using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream(nombre))
            {
                if (s == null) return null;
                var b = new BitmapImage();
                b.BeginInit(); b.CacheOption = BitmapCacheOption.OnLoad; b.StreamSource = s; b.EndInit(); b.Freeze();
                return b;
            }
        }
        catch { return null; }
    }

    // Una imagen ya encogida al tamaño exacto en pantalla: la tarjeta gráfica, al encogerla en vivo, deja puntitos
    readonly Dictionary<string, ImageSource> hechas = new Dictionary<string, ImageSource>();
    ImageSource A(ImageSource img, double ancho)
    {
        var b = img as BitmapSource;
        if (b == null) return img;
        PresentationSource v = PresentationSource.FromVisual(this);
        double dpi = v != null && v.CompositionTarget != null ? v.CompositionTarget.TransformToDevice.M11 : 1.5;
        double k = Math.Round(ancho * dpi * Math.Max(0.1, ActualWidth) / W) / b.PixelWidth;
        if (k >= 1) return img;
        string clave = img.GetHashCode() + ":" + Math.Round(k, 4);
        ImageSource r;
        if (!hechas.TryGetValue(clave, out r))
        {
            var copia = new CachedBitmap(new TransformedBitmap(b, new ScaleTransform(k, k)), BitmapCreateOptions.None, BitmapCacheOption.OnLoad);
            copia.Freeze();
            hechas[clave] = r = copia;
        }
        return r;
    }

    public Lienzo()
    {
        Focusable = true;
        FocusVisualStyle = null;
        RenderOptions.SetBitmapScalingMode(this, BitmapScalingMode.HighQuality);
        Cursor = Cursors.Arrow;
    }

    // ================= Tiempo =================
    public void Encolar(string tipo, string texto) { lock (cola) cola.Enqueue(new[] { tipo, texto }); }
    void Despertar(double s) { despierto = Math.Max(despierto, t + s); }

    // Devuelve si hay que volver a dibujar
    public bool Mover(double ahora)
    {
        double dt = Math.Min(0.1, Math.Max(0, ahora - t));
        t = ahora;
        lock (cola) while (cola.Count > 0) { string[] e = cola.Dequeue(); Suceso(e[0], e[1]); }
        bool mueve = t < despierto || telon >= 0;
        if (Esc == Escena.Instalando)
        {
            if (acabo) meta = 100;
            // sigue de cerca al avance real, sin saltos: nunca más de 55 puntos por segundo
            Avance += Math.Min(55 * dt, (meta - Avance) * Math.Min(1, dt * 5) + (acabo ? 14 * dt : 0));
            if (Avance > 99.6 && acabo) { Avance = 100; Entrar(Escena.Listo, 4); }
        }
        if (Esc == Escena.Quitar)
            for (int i = 0; i < 2; i++)
            {
                double q = t - te < 0.5 ? 0 : borra[i] ? 1 : 0;
                if (Math.Abs(nivel[i] - q) > 0.002) { nivel[i] += (q - nivel[i]) * Math.Min(1, dt * 6); mueve = true; } else nivel[i] = q;
            }
        if (Esc == Escena.Discos) { MoverIcono(dt); mueve |= encimaDe >= 0 || Math.Abs(ivx) + Math.Abs(ivy) > 1; }
        if (Esc == Escena.Instalando) Llover();
        if (Esc == Escena.Carpeta)
        {
            MoverPiezas(dt);
            double q = Elegido == null ? 0 : Math.Max(1, Math.Round(Elegido.GB));
            if (Math.Abs(gbVisto - q) > 0.01) { gbVisto = Quieto || Math.Abs(gbVisto - q) < 0.2 ? q : gbVisto + (q - gbVisto) * Math.Min(1, dt * 9); mueve = true; }
        }
        if (telon >= 0 && t - telon > Dur(telonCierra ? 0.42 : 0.5))
        {
            telon = -1;
            if (!telonCierra) Entrar(Escena.Carpeta, 2.6);
            cae = -1;
        }
        foreach (Zona z in Zonas)
        {
            double v; encima.TryGetValue(z.Id, out v);
            double q = z.R.Contains(raton) || (conTeclado && foco == z.Id) ? 1 : 0;
            if (Math.Abs(v - q) > 0.004) { encima[z.Id] = v + (q - v) * Math.Min(1, dt * 14); mueve = true; }
            else encima[z.Id] = q;
        }
        // lo que sigue vivo sin que nadie lo toque (la voz, los subtítulos, la lluvia): a 30 por segundo basta
        if (!mueve && !Quieto && t - tDibujo > 0.032) mueve = true;
        if (Quieto && Esc == Escena.Instalando && t - tDibujo > 0.2) mueve = true;
        if (mueve) tDibujo = t;
        return mueve;
    }

    double Dur(double s) { return Quieto ? 0.001 : s; }

    // El ícono salta a la columna que se señala, como con un resorte; en reposo espera donde ya está instalado (o arriba)
    void MoverIcono(double dt)
    {
        encimaDe = -1;
        int casa = -1;
        for (int i = 0; i <= Discos.Count; i++)
        {
            string id = i == Discos.Count ? "otra" : "disco" + i;
            Zona z = Zonas.Find(q => q.Id == id);
            if (z != null && (conTeclado ? foco == id : z.R.Contains(raton))) encimaDe = i;
            if (i < Discos.Count && Aqui(Discos[i])) casa = i;
        }
        int a = encimaDe >= 0 ? encimaDe : casa;
        double X = a >= 0 ? Col(a).Right - Math.Min(74, Col(a).Width / 2) : W - 150, Y = a >= 0 ? CY - 12 : 96;
        if (cae >= 0) return;
        if (Quieto) { ix = X; iy = Y; return; }
        for (int n = 0; n < 4; n++)                            // en pasos cortos: el resorte no se dispara si un cuadro tarda
        {
            double h = dt / 4;
            ivx += ((X - ix) * 190 - ivx * 19) * h; ix += ivx * h;
            ivy += ((Y - iy) * 190 - ivy * 15) * h; iy += ivy * h;
        }
    }

    void Llover()
    {
        const double DURA = 0.62;
        for (int i = lluvia.Count - 1; i >= 0; i--) if (t - lluvia[i].T0 > DURA) { golpe = t; lluvia.RemoveAt(i); }
        if (Quieto || t - te < 0.75 || Avance > 96 || t - ultima < 0.21) return;
        ultima = t;
        int k = caidas++;
        lluvia.Add(new Caida { T0 = t, N = k, X = ((k * 73) % 150) - 75, Giro = ((k * 47) % 60) - 30,
                               Tipo = new[] { 4, 1, 5, 0, 7, 3, 6, 2 }[k % 8] });
    }

    Color Suyo { get { return color == 4 ? Colors.White : COLORES[color]; } }          // el color del disco elegido (blanco: «otra carpeta»)
    void Entrar(Escena e, double despiertaS) { Esc = e; te = t; foco = null; Despertar(despiertaS); }

    void Suceso(string tipo, string texto)
    {
        if (tipo == "PCT") { double v; if (double.TryParse(texto, NumberStyles.Float, CultureInfo.InvariantCulture, out v)) meta = Math.Max(meta, Math.Min(99, v)); }
        else if (tipo == "DICE") { string[] p = texto.Split('\t'); dice = p[0]; medida = p.Length > 1 ? p[1] : ""; }
        else if (tipo == "OMITIR") puedeOmitir = texto == "1";
        else if (tipo == "FIN") acabo = true;
        else if (tipo == "AVISO") avisos.Add(texto);
        else if (tipo == "FALLO") { mensaje = texto; Entrar(Escena.Error, 2.5); }
        else if (tipo == "TAMANOS") { string[] p = texto.Split('\t'); TamDatos = p[0]; TamIA = p[1]; }
        Despertar(0.1);
    }

    // ================= Lo que se puede hacer =================
    void Tocar(int i, string carpeta, Rect desde)
    {
        if (telon >= 0) return;
        Carpeta = Inst.Destino(carpeta);
        impide = Impedimento(Carpeta); Planear();
        color = i % 5;
        origen = desde;
        cae = t;                               // primero el ícono cae dentro del disco; luego el disco se abre
        telon = t + Dur(0.3); telonCierra = false;
        Despertar(1);
    }

    public void Ir(string c)
    {
        Carpeta = Inst.Destino(c);
        impide = Impedimento(Carpeta); Planear();
        origen = Col(0);
        Entrar(Escena.Carpeta, 2.6);
    }

    void OtraCarpeta(Rect desde)
    {
        string c = ElegirCarpeta(Carpeta ?? Actual);
        if (c == null) return;
        if (Esc == Escena.Discos) { Tocar(4, c, desde); return; }
        Carpeta = Inst.Destino(c);
        impide = Impedimento(Carpeta); Planear();
        Entrar(Escena.Carpeta, 2.6);
    }

    void Volver()
    {
        if (telon >= 0) return;
        if (Esc == Escena.Error) { Avance = meta = 0; acabo = false; origen = new Rect(M, 640, W - 2 * M, 1); }
        Entrar(Escena.Discos, 1);
        te = t - 5;                            // las columnas ya están puestas: no vuelven a subir
        telon = t; telonCierra = true; cae = -1;
    }

    Rect boton = new Rect(M, 532, 190, 68);    // el de «Instalar»: de ahí nace la mancha
    public void Empezar()
    {
        if (impide != null) return;
        Avance = meta = 0; acabo = puedeOmitir = false; dice = medida = ""; avisos.Clear();
        lluvia.Clear(); caidas = 0; ultima = t;
        Entrar(Escena.Instalando, 1);
        if (Desinstala) Quitar(borra[0], borra[1]); else Instalar(Carpeta);
    }

    // ================= Dibujo =================
    DrawingContext dc;
    Rect manto; double mantoR; Color mantoTinta;       // el telón o la mancha de este cuadro, y el color del texto encima

    void Texto(Letra l, string s, double px, double x, double y, Brush b)
    {
        GlyphRun r = l.Corrida(s, px, x, y);
        if (r != null) dc.DrawGlyphRun(b, r);
    }

    // Un texto que sube desde su propio renglón (como los de un telón de cine)
    void Sube(Letra l, string s, double px, double x, double y, Brush b, double a)
    {
        if (a <= 0) return;
        if (a >= 1) { Texto(l, s, px, x, y, b); return; }
        double alto = px * 1.3;
        dc.PushClip(new RectangleGeometry(new Rect(x - px, y - px, l.Ancho(s, px) + 2 * px, alto)));
        Texto(l, s, px, x, y + (1 - a) * alto, b);
        dc.Pop();
    }

    void Rec(Color c, double alfa, Rect r, double radio) { if (r.Width > 0 && r.Height > 0) dc.DrawRoundedRectangle(B(c, alfa), null, r, radio, radio); }

    double Encima(string id) { double v; return encima.TryGetValue(id, out v) ? v : 0; }

    void Zona(string id, Rect r, Action al) { if (telon < 0) Zonas.Add(new Zona { Id = id, R = r, Al = al }); }

    void Foco(string id, Rect r, double radio, Color c)
    {
        if (!conTeclado || foco != id) return;
        r.Inflate(5, 5);
        dc.DrawRoundedRectangle(null, new Pen(B(c), 3), r, radio + 5, radio + 5);
    }

    // Un botón de pastilla. principal: mango con borde blanco; si no, blanco translúcido (o tinta translúcida sobre mango)
    Rect Pastilla(string id, string s, double x, double y, double px, bool principal, Color sobre, Action al, double a = 1, bool activo = true)
    {
        double alto = Math.Round(px * 2.5), an = (principal ? clash : semi).Ancho(s, px) + alto * 1.02;
        var r = new Rect(x, y, an, alto);
        double e = activo ? Encima(id) : 0;
        dc.PushOpacity(a);
        dc.PushTransform(new TranslateTransform(0, (1 - a) * 18));
        if (principal && activo)
        {
            Color fondo = sobre == MANGO ? TINTA : MANGO;
            Canto(fondo, new Rect(r.X, r.Y - 3 * e, r.Width, r.Height), r.Height / 2, 7 + 3 * e);
            Texto(clash, s, px, x + (an - clash.Ancho(s, px)) / 2, y + alto / 2 + px * 0.34 - 3 * e, B(sobre == MANGO ? Colors.White : TINTA));
        }
        else
        {
            Rec(sobre == MANGO ? TINTA : Colors.White, (sobre == MANGO ? 0.1 : 0.18) + 0.12 * e, r, alto / 2);
            Letra l = principal ? clash : semi;
            Texto(l, s, px, x + (an - l.Ancho(s, px)) / 2, y + alto / 2 + px * 0.34, B(sobre == MANGO ? TINTA : Colors.White, activo ? 1 : 0.75));
        }
        Foco(id, r, alto / 2, sobre == MANGO ? TINTA : Colors.White);
        dc.Pop(); dc.Pop();
        if (activo && a > 0.5) Zona(id, r, al);
        return r;
    }

    protected override void OnRender(DrawingContext d)
    {
        dc = d;
        Zonas.Clear();
        manto = Rect.Empty;
        dc.PushTransform(new ScaleTransform(ActualWidth / W, ActualHeight / H));
        dc.PushClip(new RectangleGeometry(new Rect(0, 0, W, H)));
        if (Esc == Escena.Discos) PintarDiscos();
        else if (Esc == Escena.Carpeta) PintarCarpeta();
        else if (Esc == Escena.Instalando) PintarInstalando();
        else if (Esc == Escena.Listo) PintarListo();
        else if (Esc == Escena.Quitar) PintarQuitar();
        else PintarError();
        if (telon >= 0 && t >= telon)
        {
            double u = Vai((t - telon) / Dur(telonCierra ? 0.42 : 0.5));
            if (telonCierra) u = 1 - u;
            manto = Mez(origen, new Rect(0, 0, W, H), u); mantoR = Mez(26, 0, u); mantoTinta = Colors.White;
            Rec(Suyo, 1, manto, mantoR);
            if (color == 4) mantoTinta = TINTA;
        }
        Barra();
        if (Flecha != null) PintarFlecha(Flecha.Value);
        dc.Pop(); dc.Pop();
    }

    // Arriba: qué es, y cerrar o minimizar
    void Barra()
    {
        if (icono != null) dc.DrawImage(A(icono, 26), new Rect(M - 2, 21, 26, 26));
        Color fuera = Esc == Escena.Instalando || Esc == Escena.Error ? Colors.White : TINTA;
        if (manto.IsEmpty) BarraDe(fuera);
        else                                                       // la mancha (o el telón) la parte en dos: cada lado, con su color
        {
            var m = new RectangleGeometry(manto, mantoR, mantoR);
            dc.PushClip(new CombinedGeometry(GeometryCombineMode.Exclude, new RectangleGeometry(new Rect(0, 0, W, H)), m)); BarraDe(fuera); dc.Pop();
            dc.PushClip(m); BarraDe(mantoTinta); dc.Pop();
        }
        for (int i = Esc == Escena.Instalando ? 1 : 0; i < 2; i++) Zonas.Add(new Zona { Id = i == 0 ? "cerrar" : "minimizar", R = Boton(i), Al = i == 0 ? Cerrar : Minimizar });
    }

    static Rect Boton(int i) { return new Rect(W - 48 - i * 40, 16, 36, 36); }

    void BarraDe(Color c)
    {
        Texto(semi, "CineCaptions " + Programa.Version, 14.5, M + 33, 39, B(c));
        var pluma = new Pen(B(c), 1.6) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round };
        for (int i = Esc == Escena.Instalando ? 1 : 0; i < 2; i++)              // (a medias no se cierra, pero sí se minimiza)
        {
            Rect r = Boton(i);
            string id = i == 0 ? "cerrar" : "minimizar";
            Rec(c, 0.12 * Encima(id), r, 18);
            double x = r.X + 18, y = r.Y + 18;
            if (i == 0) { dc.DrawLine(pluma, new Point(x - 5, y - 5), new Point(x + 5, y + 5)); dc.DrawLine(pluma, new Point(x + 5, y - 5), new Point(x - 5, y + 5)); }
            else dc.DrawLine(pluma, new Point(x - 5.5, y + 4), new Point(x + 5.5, y + 4));
            Foco(id, r, 18, c);
        }
    }

    // ---- 1. ¿Dónde?
    const double CY = 214, CA = 378;
    Rect Col(int i)
    {
        const double hueco = 10, mas = 150;
        int n = Discos.Count;
        double an = n == 0 ? 0 : (W - 2 * M - mas - hueco * n) / n;
        return new Rect(M + i * (an + hueco), CY, i < n ? an : mas, CA);
    }

    bool Aqui(Disco d) { return Actual != null && string.Equals(Path.GetPathRoot(Actual), d.Raiz, StringComparison.OrdinalIgnoreCase); }

    void PintarDiscos()
    {
        double s = t - te;
        Rayos(W / 2, H + 60, MANGO, RAYO);
        Sube(clash, "¿Dónde?", 92, M - 5, 141, B(TINTA), Sal((s - 0.05) / Dur(0.6)));
        int n = Discos.Count;
        for (int i = 0; i <= n; i++)
        {
            double a = Sal((s - 0.12 - i * 0.07) / Dur(0.75));
            bool otra = i == n;
            string id = otra ? "otra" : "disco" + i;
            Rect c = Col(i);
            double e = Encima(id);
            Disco disco = otra ? null : Discos[i];
            bool aqui = !otra && Aqui(disco), cabe = otra || disco.No == null || aqui;
            double hunde = telon >= 0 && !telonCierra && c == origen ? 10 * Math.Sin(Math.PI * Lim((t - cae - 0.16) / 0.2)) : 0;
            dc.PushTransform(new TranslateTransform(0, (1 - a) * (H - CY + 20) - 7 * e + hunde));
            var g = new Rect(c.X, c.Y, c.Width, c.Height + 7 * e);
            Canto(otra ? Colors.White : cabe ? COLORES[i % 4] : GRIS, g, 26, 9);
            if (otra) Mas(c, e);
            else Tanque(disco, g, i, e, Sal((s - 0.45 - i * 0.07) / Dur(1.1)));
            Foco(id, c, 26, TINTA);
            dc.Pop();
            Rect rr = c; int ii = i;
            if (cabe && a > 0.9) Zona(id, c, otra ? (Action)(() => OtraCarpeta(rr)) : () => Tocar(ii % 4, aqui ? Actual : disco.Raiz, rr));
        }
        // el ícono, que se suelta dentro del disco elegido
        double u = cae >= 0 ? Lim((t - cae) / Dur(0.26)) : 0, entra = Sal((s - 0.3) / Dur(0.5));
        double vuela = Math.Max(-22, Math.Min(22, ivx * 0.022));
        double flota = Quieto ? 0 : Math.Sin(t * 2.2) * 3;
        dc.PushOpacity(entra * (1 - Lim((u - 0.75) / 0.25)));
        Cosa(0, ix, iy + flota * (1 - u) - 26 * Math.Sin(Math.PI * Lim(u * 1.6)) * (1 - u) + u * u * 210, vuela, 0.96 * entra * (1 - 0.35 * u), 0);
        dc.Pop();
    }

    // Un disco: lleno hasta donde está ocupado, con el nivel moviéndose cuando se señala
    void Tanque(Disco k, Rect r, int i, double e, double sube)
    {
        double x = r.X + 22, w = r.Width - 44;
        dc.PushClip(new RectangleGeometry(r, 26, 26));
        double lleno = k.Total > 0 ? 1 - (double)k.Libre / k.Total : 0;
        Olas(r, r.Bottom - r.Height * lleno * sube, (Quieto ? 0 : 2.5 + 6 * e) * (0.4 + 0.6 * sube), i);
        double pl = Math.Min(172, w * 1.12);
        Texto(clash, k.Raiz.Substring(0, 1), pl, x - pl * 0.05, r.Y + 62 + pl * 0.73, B(Colors.White));
        string libre = Inst.Tamano(k.Libre);
        double p = Math.Min(33, 33 * w / Math.Max(w, clash.Ancho(libre, 33)));
        Texto(clash, libre, p, x - 1, r.Y + CA - 28, B(Colors.White));
        dc.Pop();
    }

    void Olas(Rect r, double y, double ola, int i)
    {
        for (int capa = 0; capa < 2; capa++)
        {
            var g = new StreamGeometry();
            using (StreamGeometryContext q = g.Open())
            {
                q.BeginFigure(new Point(r.X, r.Bottom), true, true);
                for (double px = 0; px <= r.Width + 7; px += 8)
                    q.LineTo(new Point(r.X + px, y + capa * 7 + ola * Math.Sin(px / 34 + t * (2.6 + capa) + i * 1.7 + capa * 2)), true, false);
                q.LineTo(new Point(r.Right + 8, r.Bottom), true, false);
            }
            g.Freeze();
            dc.DrawGeometry(B(TINTA, capa == 0 ? 0.14 : 0.18), null, g);
        }
    }

    // «Otra carpeta»: el + gira y se vuelve una carpeta
    void Mas(Rect r, double e)
    {
        double L = 62, cx = r.X + r.Width / 2, cy = r.Y + r.Height / 2;
        double v = Vai(e);
        var p = new Pen(B(TINTA, 1 - v), 11) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round };
        dc.PushTransform(new RotateTransform(90 * v, cx, cy));
        dc.DrawLine(p, new Point(cx - L / 2, cy), new Point(cx + L / 2, cy));
        dc.DrawLine(p, new Point(cx, cy - L / 2), new Point(cx, cy + L / 2));
        dc.Pop();
        if (v > 0.01) { dc.PushOpacity(v); Carpetita(cx, cy + 34, 0.3 * (0.7 + 0.3 * v), e, TINTA); dc.Pop(); }
    }

    // ================= Dibujos =================
    void Carpetita(double cx, double cy, double k, double abre, Color c)
    {
        dc.PushTransform(new MatrixTransform(k, 0, 0, k, cx, cy));
        Rec(c, 0.55, new Rect(-150, -224, 124, 80), 20);
        Rec(c, 0.55, new Rect(-150, -198, 300, 198), 22);
        dc.DrawGeometry(B(c), null, Hoja(300, 300 + 34 * abre, 168 - 40 * abre, 24));
        dc.Pop();
    }

    // Trapecio con esquinas redondas, con el centro de la base en (0, 0)
    static Geometry Hoja(double abajo, double arriba, double alto, double rad)
    {
        var g = new StreamGeometry();
        using (StreamGeometryContext q = g.Open())
        {
            double a = abajo / 2, b = arriba / 2;
            q.BeginFigure(new Point(-a + rad, 0), true, true);
            q.QuadraticBezierTo(new Point(-a, 0), new Point(-a - (b - a) * rad / alto, -rad), true, false);
            q.LineTo(new Point(-b + (b - a) * rad / alto, -alto + rad), true, false);
            q.QuadraticBezierTo(new Point(-b, -alto), new Point(-b + rad, -alto), true, false);
            q.LineTo(new Point(b - rad, -alto), true, false);
            q.QuadraticBezierTo(new Point(b, -alto), new Point(b - (b - a) * rad / alto, -alto + rad), true, false);
            q.LineTo(new Point(a + (b - a) * rad / alto, -rad), true, false);
            q.QuadraticBezierTo(new Point(a, 0), new Point(a - rad, 0), true, false);
        }
        g.Freeze();
        return g;
    }

    // ---- lo del estilo Plano: rayos que giran despacio, bordes con canto y el botón GO
    static Color Oscuro(Color c, double k = 0.26) { return Color.FromRgb((byte)(c.R * (1 - k)), (byte)(c.G * (1 - k)), (byte)(c.B * (1 - k))); }

    void Rayos(double cx, double cy, Color fondo, Color rayo)
    {
        Rec(fondo, 1, new Rect(0, 0, W, H), 0);
        const int N = 16;
        double gira = Quieto ? 0.06 : t * 0.022;
        var g = new StreamGeometry();
        using (StreamGeometryContext q = g.Open())
            for (int i = 0; i < N; i++)
            {
                double a = gira + i * 2 * Math.PI / N, b = a + Math.PI / N;
                q.BeginFigure(new Point(cx, cy), true, true);
                q.LineTo(new Point(cx + 1500 * Math.Cos(a), cy + 1500 * Math.Sin(a)), true, false);
                q.LineTo(new Point(cx + 1500 * Math.Cos(b), cy + 1500 * Math.Sin(b)), true, false);
            }
        g.Freeze();
        dc.DrawGeometry(B(rayo), null, g);
    }

    void Canto(Color c, Rect r, double radio, double alto)
    {
        Rec(Oscuro(c), 1, new Rect(r.X, r.Y + alto, r.Width, r.Height), radio);
        Rec(c, 1, r, radio);
    }

    void Disco_(Color c, double alfa, double x, double y, double r) { dc.DrawEllipse(B(c, alfa), null, new Point(x, y), r, r); }

    static Geometry Media(double r, bool arriba)
    {
        var g = new StreamGeometry();
        using (StreamGeometryContext q = g.Open())
        {
            q.BeginFigure(new Point(-r, 0), true, true);
            q.ArcTo(new Point(r, 0), new Size(r, r), 0, false, arriba ? SweepDirection.Clockwise : SweepDirection.Counterclockwise, true, false);
        }
        g.Freeze();
        return g;
    }

    // «GO»: la O lleva dentro el triángulo de dar al play
    void Go(double cx, double cy, double px, double a)
    {
        double g = clash.Ancho("G", px), an = clash.Ancho("GO", px), x = cx - an / 2, y = cy + px * 0.35;
        dc.PushOpacity(a);
        for (int i = 0; i < 2; i++) Texto(clash, "GO", px, x, y + (i == 0 ? px * 0.05 : 0), B(i == 0 ? LADRILLO : Colors.White));
        double ox = x + g + (an - g) / 2, oy = y - px * 0.35, l = px * 0.15;
        dc.DrawEllipse(Brushes.White, null, new Point(ox, oy), px * 0.2, px * 0.24);
        for (int i = 0; i < 2; i++)
        {
            double yy = oy + (i == 0 ? -px * 0.018 : 0);
            var p = new Pen(B(i == 0 ? LADRILLO : ROJO), px * 0.05) { LineJoin = PenLineJoin.Round };
            var t3 = new StreamGeometry();
            using (StreamGeometryContext q = t3.Open())
            {
                q.BeginFigure(new Point(ox - l * 0.62, yy - l * 0.85), true, true);
                q.LineTo(new Point(ox + l * 0.9, yy), true, true);
                q.LineTo(new Point(ox - l * 0.62, yy + l * 0.85), true, true);
            }
            t3.Freeze();
            dc.DrawGeometry(p.Brush, p, t3);
        }
        dc.Pop();
    }

    // Los ojos: miran al puntero o a lo que cae. animo: 0 normal · 1 triste · 2 no se pudo
    void Ojos(double y, double k, int animo, Point mira)
    {
        if (k <= 0.02) return;
        double parpado = Quieto || animo != 0 ? 0 : Math.Max(0, 1 - Math.Abs(Resto(t / 3.7) - 0.5) * 60);
        for (int i = -1; i <= 1; i += 2)
        {
            double x = 45 * i, r = 31 * k;
            Disco_(TINTA, 0.16, x + 3, y + 6, r);
            Disco_(Colors.White, 1, x, y, r);
            if (animo == 2)
            {
                var p = new Pen(B(TINTA), 7 * k) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round };
                dc.DrawLine(p, new Point(x - 10 * k, y - 10 * k), new Point(x + 10 * k, y + 10 * k));
                dc.DrawLine(p, new Point(x + 10 * k, y - 10 * k), new Point(x - 10 * k, y + 10 * k));
                continue;
            }
            double dx = mira.X - x, dy = mira.Y - y, d = Math.Max(1, Math.Sqrt(dx * dx + dy * dy)), m = Math.Min(13, d * 0.09) * k;
            Disco_(TINTA, 1, x + dx / d * m, y + dy / d * m, 15.5 * k);
            Disco_(Colors.White, 1, x + dx / d * m - 5 * k, y + dy / d * m - 5 * k, 4.4 * k);
            if (parpado > 0 || animo == 1)
            {
                dc.PushClip(new EllipseGeometry(new Point(x, y), r + 0.5, r + 0.5));
                dc.PushTransform(new RotateTransform(animo == 1 ? 20 * i : 0, x, y));
                Rec(CAPA, 1, new Rect(x - 2 * r, y - 2.3 * r, 4 * r, animo == 1 ? 1.75 * r : 1.3 * r + 2 * r * parpado), 0);
                dc.Pop(); dc.Pop();
            }
        }
    }

    // El botón GO, con (cx, cy) en el centro. abre: 0 cerrado, 1 con la boca abierta · hunde: cuánto se aprieta · dentro: lo que cae en la boca · ojos: de 0 a 1
    void ElBoton(double cx, double cy, double k, double abre, double hunde, double aplasta, Action dentro, double ojos, int animo, Point? mira)
    {
        const double R = 132;
        dc.PushTransform(new MatrixTransform(k * (1 + aplasta), 0, 0, k * (1 - aplasta), cx, cy));
        Disco_(TINTA, 0.13, 7, 30, 160);
        Point m = mira ?? new Point(0, -400);
        if (abre <= 0.01) Ojos(-168 + 40 * (1 - Lim(ojos)), ojos, animo, m);            // (asoman por detrás del aro)
        Disco_(C(0xDADFF3), 1, 0, 9, 156);
        Disco_(Colors.White, 1, 0, 0, 156);
        Disco_(C(0xC5CBE8), 1, 0, 4, 139);
        double alto = 30 * (1 - hunde);
        if (abre <= 0.01)
        {
            Disco_(LADRILLO, 1, 0, 14, R);
            Rec(LADRILLO, 1, new Rect(-R, 14 - alto, 2 * R, alto), 0);
            Disco_(CAPA, 1, 0, 14 - alto, R);
            Brillo(14 - alto);
            Go(0, 14 - alto, 122, 1);
        }
        else
        {
            double sube = 62 * abre, baja = 8 * abre;
            Disco_(C(0x0D1128), 1, 0, 6, R - 2);
            Rec(C(0x0D1128), 1, new Rect(-R + 2, -sube, 2 * R - 4, sube + 10), 0);
            // el labio de arriba, con los ojos encima
            dc.PushTransform(new TranslateTransform(0, -sube - 4));
            Ojos(-116, Math.Max(ojos, Lim(abre * 1.6)), animo, new Point(m.X, m.Y + sube));
            Rec(LADRILLO, 1, new Rect(-R, -1, 2 * R, 13), 0);
            dc.DrawGeometry(B(CAPA), null, Media(R, true));
            Brillo(0);
            dc.Pop();
            if (dentro != null) dentro();
            // el de abajo tapa lo que ya se ha comido
            dc.PushTransform(new TranslateTransform(0, baja));
            dc.PushTransform(new TranslateTransform(0, 14));
            dc.DrawGeometry(B(LADRILLO), null, Media(R, false));
            dc.Pop();
            Rec(LADRILLO, 1, new Rect(-R, 0, 2 * R, 14), 0);
            dc.DrawGeometry(B(CAPA), null, Media(R, false));
            Go(0, 56, 74, Lim((abre - 0.25) / 0.4));
            dc.Pop();
        }
        dc.Pop();
    }

    void Brillo(double y)
    {
        var p = new Pen(B(C(0xFFA58C)), 8) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round };
        var g = new StreamGeometry();
        Func<double, Point> en = grados => new Point(112 * Math.Cos(grados * Math.PI / 180), y + 112 * Math.Sin(grados * Math.PI / 180));
        using (StreamGeometryContext q = g.Open())
        {
            q.BeginFigure(en(205), false, false);
            q.ArcTo(en(247), new Size(112, 112), 0, false, SweepDirection.Clockwise, true, false);
            q.BeginFigure(en(256), false, false);
            q.ArcTo(en(261), new Size(112, 112), 0, false, SweepDirection.Clockwise, true, false);
        }
        g.Freeze();
        dc.DrawGeometry(null, p, g);
    }

    // 0 el programa · 1 un estilo de letra · 2 un video con su subtítulo · 3 la voz · 4 a 7 piezas del programa
    void Cosa(int tipo, double x, double y, double giro, double k, int n)
    {
        dc.PushTransform(new MatrixTransform(Matrix.Identity.Girado(giro, k, x, y)));
        Color otro = COLORES[1 + n % 3];                             // (nunca azul: es el fondo mientras se instala)
        if (tipo == 0)
        {
            ElBoton(0, 0, 0.36, 0, 0, 0, null, Lim((Math.Abs(ivx) + Math.Abs(ivy)) / 260), 0, new Point(ivx, ivy + 40));            // (al saltar abre los ojos)
        }
        else if (tipo == 1)
        {
            Rec(otro, 1, new Rect(-44, -56, 88, 112), 16);
            Texto(clash, "Aa", 45, -clash.Ancho("Aa", 45) / 2, 2, B(Colors.White));
            Rec(Colors.White, 0.3, new Rect(-28, 30, 56, 8), 4);
            Rec(MANGO, 1, new Rect(-28, 30, Quieto ? 34 : 56 * Lim(Resto(t * 0.55 + n * 0.3) * 1.35), 8), 4);        // la palabra que se va pintando
        }
        else if (tipo == 2)
        {
            Rec(Colors.White, 1, new Rect(-46, -69, 92, 138), 9);
            if (retrato != null)
            {
                dc.PushClip(new RectangleGeometry(new Rect(-42, -65, 84, 130), 6, 6));
                dc.DrawImage(A(retrato, 84 * LK), new Rect(-42, -65, 84, 130));
                dc.Pop();
            }
            Subtitulo(0, 34, 15, n * 0.4);
        }
        else if (tipo == 3)
        {
            Canto(C(0xFFFFFE), new Rect(-52, -44, 104, 82), 22, 8);
            for (int j = 0; j < 7; j++)
            {
                double h = 7 + 25 * (Quieto ? 0.3 + 0.1 * (j * 3 % 7) : Math.Abs(Math.Sin(t * 4.2 + j * 1.1 + n) * Math.Sin(t * 1.7 + j * 0.6)));
                Rec(j == 3 || j == 5 ? CAPA : TINTA, 1, new Rect(-31 + j * 9.4, -3 - h * 0.86, 5.6, 1.72 * h), 2.8);
            }
        }
        else if (tipo == 8)                                               // un video
        {
            Canto(AZUL, new Rect(-46, -62, 92, 118), 20, 8);
            dc.DrawGeometry(Brushes.White, new Pen(Brushes.White, 6) { LineJoin = PenLineJoin.Round }, Geometry.Parse("M-11,-18 L19,-2 L-11,14 Z"));
        }
        else if (tipo == 9)                                               // un estilo de letra
        {
            Canto(AZUL, new Rect(-48, -48, 96, 92), 24, 8);
            Texto(clash, "Aa", 48, -clash.Ancho("Aa", 48) / 2, 15, B(Colors.White));
        }
        else if (tipo == 10)                                              // entiende lo que dices
        {
            Canto(MORADO, new Rect(-56, -42, 112, 74), 24, 7);
            dc.DrawGeometry(B(Oscuro(MORADO)), null, Geometry.Parse("M-30,36 L-34,60 L-6,37 Z"));
            Rec(Colors.White, 1, new Rect(-36, -22, 72, 9), 4.5);
            Rec(MANGO, 1, new Rect(-36, -4, Quieto ? 46 : 12 + 48 * Lim(Resto(t * 0.45 + n * 0.3) * 1.4), 9), 4.5);
        }
        else if (tipo == 11)                                              // oye mejor: un micrófono
        {
            var p = new Pen(B(TINTA), 8) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round };
            dc.DrawGeometry(null, p, Geometry.Parse("M-26,-8 A26,26 0 0 0 26,-8 M0,20 L0,40 M-18,42 L18,42"));
            Canto(CIAN, new Rect(-16, -52, 32, 54), 16, 5);
        }
        else if (tipo == 12)                                              // ve lo que sale: un ojo
        {
            Canto(Colors.White, new Rect(-52, -40, 104, 74), 37, 7);
            double mx = Quieto ? 0 : 11 * Math.Sin(t * 1.3);
            Disco_(AZUL, 1, mx, -3, 24); Disco_(TINTA, 1, mx, -3, 12); Disco_(Colors.White, 1, mx - 7, -11, 6);
        }
        else if (tipo == 13)                                              // la IA grande: una chispa
        {
            dc.DrawGeometry(B(LADRILLO), null, Geometry.Parse("M0,-44 Q6,0 44,6 Q6,12 0,56 Q-6,12 -44,6 Q-6,0 0,-44 Z"));
            dc.DrawGeometry(B(CAPA), null, Geometry.Parse("M0,-50 Q6,-6 44,0 Q6,6 0,50 Q-6,6 -44,0 Q-6,-6 0,-50 Z"));
        }
        else if (tipo == 4) Canto(otro, new Rect(-24, -24, 48, 46), 13, 5);
        else if (tipo == 5) dc.DrawEllipse(B(Colors.White), null, new Point(0, 0), 23, 23);
        else if (tipo == 6) Rec(TINTA, 1, new Rect(-30, -13, 60, 26), 13);
        else { dc.PushTransform(new RotateTransform(90)); dc.DrawGeometry(B(otro), null, Hoja(56, 14, 46, 6)); dc.Pop(); }
        dc.Pop();
    }

    static double Resto(double x) { return x - Math.Floor(x); }

    // Un subtítulo como los del programa: cada palabra salta en su pastilla, y una de cada dos va en amarillo
    static readonly string[] DICHO = { "Así", "se ven", "tus", "videos" };
    void Subtitulo(double x, double y, double px, double antes)
    {
        double v = Quieto ? 0.5 : (t + antes) / 0.62, f = Resto(v);
        int k = (int)Math.Floor(v) % DICHO.Length;
        double g = Quieto ? 1 : 1 - Math.Exp(-13 * f) * Math.Cos(16 * f), an = clash.Ancho(DICHO[k], px);
        dc.PushTransform(new MatrixTransform(Matrix.Identity.Girado(k % 2 == 1 ? -3 * g : 0, 0.55 + 0.45 * g, x, y)));
        Rec(k % 2 == 1 ? MANGO : TINTA, 1, new Rect(-an / 2 - px * 0.36, -px * 0.72, an + px * 0.72, px * 1.42), px * 0.34);
        Texto(clash, DICHO[k], px, -an / 2, px * 0.35, B(k % 2 == 1 ? TINTA : Colors.White));
        dc.Pop();
    }

    // ---- 2. La frase
    static void Decir(List<Palabra> ps, string s, bool dato)
    {
        // una ruta también se puede partir después de cada «\»
        foreach (string trozo in (dato ? s.Replace("\\", "\\\u0001") : s).Split(' '))
        {
            bool espacio = true;
            foreach (string p in trozo.Split('\u0001'))
            {
                if (p.Length > 0) ps.Add(new Palabra { T = p, Dato = dato, Espacio = espacio });
                espacio = false;
            }
        }
    }

    double Repartir(List<Palabra> ps, Letra l, double px, double ancho, double inter)
    {
        double esp = px * 0.25, x = 0, y = 0;
        foreach (Palabra p in ps)
        {
            p.W = l.Ancho(p.T, px);
            double s = p.Espacio && x > 0 ? esp : 0;
            if (x > 0 && x + s + p.W > ancho) { x = 0; s = 0; y += px * inter; }
            p.X = x + s; p.Y = y;
            x += s + p.W;
        }
        return y + px * inter;
    }

    // Escribe la frase desde (x, y): lo fijo en el color tenue y los datos en blanco, subrayados. Devuelve dónde quedó la ruta
    Rect Frase(List<Palabra> ps, Letra l, double px, double x, double y, Brush fijo, Brush dato, bool raya, double desde, double inter)
    {
        Rect ruta = Rect.Empty;
        for (int i = 0; i < ps.Count; i++)
        {
            Palabra p = ps[i];
            double a = Sal((t - te - desde - i * 0.035) / Dur(0.6));
            double bY = y + p.Y + px;
            Sube(l, p.T, px, x + p.X, bY, p.Dato ? dato : fijo, a);
            if (!p.Dato) continue;
            ruta.Union(new Rect(x + p.X, bY - px, p.W, px * 1.3));
            if (!raya) continue;
            double x0 = x + p.X - (i > 0 && ps[i - 1].Dato && ps[i - 1].Y == p.Y ? px * 0.25 : 0), x1 = x + p.X + p.W;
            if (x0 < x) x0 = x;
            Rec(Colors.White, 1, new Rect(x0, bY + px * 0.13, (x1 - x0) * Vai((a - 0.72) / 0.28), px * 0.062), 0);
        }
        return ruta;
    }

    // Lo que sabe hacer cada nivel, flotando alrededor del botón: (x, y, giro, escala, desde qué nivel, qué es)
    static readonly double[,] PIEZAS = { { 556, 158, -8, 1.02, 0, 8 }, { 1000, 150, 10, 1.0, 0, 9 }, { 1006, 486, -7, 1.0, 0, 3 },
                                         { 540, 480, 7, 1.0, 1, 10 }, { 508, 330, -5, 0.86, 1, 11 }, { 1026, 322, 6, 0.86, 2, 12 }, { 640, 566, 14, 0.8, 2, 13 }, { 905, 580, -12, 0.8, 2, 5 } };
    readonly double[] sale = new double[8], saleV = new double[8];

    void Pieza(int i, double s)
    {
        double k = Quieto ? (sale[i] > 0.5 ? 1 : 0) : sale[i];
        if (k <= 0.01) return;
        double flota = Quieto ? 0 : Math.Sin(t * 1.5 + i * 1.9) * 5;
        double x = PIEZAS[i, 0], y = PIEZAS[i, 1] + flota, lejos = 1 - Math.Min(1, k);
        x = Mez(x, GX, lejos * 0.7); y = Mez(y, GY, lejos * 0.7);                       // (salen de detrás del botón)
        Cosa((int)PIEZAS[i, 5], x, y, PIEZAS[i, 2] + (Quieto ? 0 : 2.5 * Math.Sin(t * 1.1 + i)) + 60 * lejos, PIEZAS[i, 3] * k, i);
    }

    void MoverPiezas(double dt)
    {
        for (int i = 0; i < sale.Length; i++)
        {
            double q = Esc == Escena.Carpeta && impide == null && t - te > 0.25 + i * 0.07 && PIEZAS[i, 4] <= cuanta ? 1 : 0;
            for (int n = 0; n < 4; n++) { double h = dt / 4; saleV[i] += ((q - sale[i]) * 210 - saleV[i] * 17) * h; sale[i] += saleV[i] * h; }
        }
    }

    // ---- 2. GO: cuánta IA, y dónde
    const double GX = 772, GY = 326, GK = 1.14;                 // dónde está el botón aquí…
    const double LX = 812, LY = 392, LK = 1.16;                 // …y mientras se instala

    PlanIA.Nivel Elegido { get { return Niveles.Count == 0 ? null : Niveles[Math.Max(0, Math.Min(cuanta, Niveles.Count - 1))]; } }
    public string NivelElegido { get { return Elegido == null ? null : Elegido.Id; } }

    void Planear()
    {
        Niveles = PlanDe(Carpeta) ?? new List<PlanIA.Nivel>();
        // «Recomendado», salvo que se haya elegido otro; a quien ya lo tenía, lo que eligió (o todo, como hasta la 6.13): actualizar nunca le quita IA
        if (!tocado) cuanta = Actual == null ? 1 : NivelDeAntes == null ? Niveles.Count - 1 : Niveles.FindIndex(n => n.Id == NivelDeAntes);
        if (cuanta < 0) cuanta = Niveles.Count - 1;                            // (el suyo ya no cabe: el mayor que sí)
        cuanta = Math.Max(0, Math.Min(cuanta, Niveles.Count - 1));
    }

    void PintarCarpeta()
    {
        double s = t - te;
        Rayos(GX, GY, MANGO, RAYO);
        if (!Quieto && s < 0.55) Disco_(Suyo, 1, GX, GY, 1060 * (1 - Vai(s / 0.55)));          // el color del disco se recoge dentro del botón
        bool aqui = Actual != null && Ubicacion.Igual(Actual, Carpeta);
        string que = aqui ? "Actualizar" : Actual != null ? "Mudar" : "Instalar";
        double a1 = Sal((s - 0.1) / Dur(0.6)), b = Sal((s - 0.45) / Dur(0.5));
        for (int i = 0; i < sale.Length; i++) Pieza(i, s);
        double llega = Quieto ? 1 : 1 - Math.Exp(-7 * s) * Math.Cos(9 * s);
        double niega = impide != null && !Quieto ? 13 * Math.Exp(-5 * Math.Max(0, s - 0.9)) * Math.Sin(34 * Math.Max(0, s - 0.9)) : 0;
        double e = Encima("instalar"), late = Quieto || impide != null ? 0 : 0.012 * Math.Sin(t * 3.2);
        Point mira = new Point((raton.X - GX) / GK, (raton.Y - GY) / GK);
        ElBoton(GX + niega, GY + (1 - llega) * 420, GK * (1 + late + 0.02 * e), 0, impide != null ? 0.55 : Math.Max(0.35 * e, Pulsado > 0 && e > 0.5 ? Pulsado : 0), 0, null, Lim(e * 1.1), impide != null ? 2 : 0, mira);
        if (conTeclado && foco == "instalar") dc.DrawEllipse(null, new Pen(B(TINTA), 4), new Point(GX, GY), 156 * GK + 9, 156 * GK + 9);
        PlanIA.Nivel n = Elegido;
        double yb = 0;
        if (impide != null)
        {
            var ps = new List<Palabra>();
            Decir(ps, impide, false);
            Sube(clash, "Aquí no", 78, M - 4, 208, B(TINTA), a1);
            Repartir(ps, semi, 21, 390, 1.35);
            Frase(ps, semi, 21, M, 236, B(TINTA), B(TINTA), false, 0.3, 1.35);
        }
        else if (n == null || n.GB < 0.05)
        {
            double px = Math.Min(92, 92 * 400 / clash.Ancho(que, 92));
            Sube(clash, que, px, M - 4, 268, B(TINTA), a1);
            Sube(semi, n == null ? "CineCaptions " + Programa.Version : "La IA ya está: no se baja otra vez", 19, M, 306, B(TINTA, 0.8), b);
        }
        else
        {
            if (Actual != null) Sube(clash, que, 40, M - 2, 114, B(TINTA), a1);
            string num = Math.Round(gbVisto).ToString("0");
            Sube(cifras, num, 168, M - 9, 262, B(TINTA), a1);
            Sube(clash, "GB", 52, M + cifras.Ancho(num, 168) + 6, 262, B(TINTA), a1);
            string tiempo = PlanIA.Tiempo(n.GB);
            Sube(semi, Red.SinInternet ? "Sin internet: la IA se baja después" : tiempo.Length > 0 ? tiempo : que, 20, M, 298, B(TINTA, 0.85), b);
            if (Niveles.Count > 1)
                for (int i = 0; i < Niveles.Count; i++)
                {
                    double a = Sal((s - 0.35 - i * 0.07) / Dur(0.55));
                    string id = "nivel" + i;
                    double sel = i == cuanta ? 1 : 0, ee = Encima(id);
                    var r = new Rect(M, 326 + i * 66 - 3 * ee * (1 - sel), 372, 54);
                    dc.PushOpacity(a);
                    dc.PushTransform(new TranslateTransform((1 - a) * -60, 0));
                    if (sel > 0) Canto(TINTA, r, 18, 6); else Rec(Colors.White, 0.42 + 0.3 * ee, r, 18);
                    Color c = sel > 0 ? Colors.White : TINTA;
                    Disco_(sel > 0 ? CAPA : TINTA, sel > 0 ? 1 : 0.18, r.X + 28, r.Y + 27, 9);
                    Texto(clash, Niveles[i].Nombre, 23, r.X + 50, r.Y + 35, B(c));
                    string gb = Niveles[i].GB < 0.05 ? "ya está" : Math.Max(1, Math.Round(Niveles[i].GB)) + " GB";
                    Texto(semi, gb, 17, r.Right - 20 - semi.Ancho(gb, 17), r.Y + 33, B(c, 0.85));
                    Foco(id, r, 18, TINTA);
                    dc.Pop(); dc.Pop();
                    int ii = i;
                    if (a > 0.6) Zona(id, r, () => { cuanta = ii; tocado = true; Despertar(2); });
                }
        }
        // dónde queda: volver a los discos, y la ruta, que se toca para cambiarla
        yb = 560;
        Redondo("volver", 0, M, yb, 46, Volver, b, true);
        string ruta = semi.Recortar(Carpeta, 17, 318);
        double an = semi.Ancho(ruta, 17);
        Sube(semi, ruta, 17, M + 60, yb + 29, B(TINTA), b);
        Rec(TINTA, 0.3 + 0.7 * Encima("ruta"), new Rect(M + 60, yb + 35, an * b, 2), 1);
        if (b > 0.5) Zona("ruta", new Rect(M + 54, yb, an + 12, 46), () => OtraCarpeta(Rect.Empty));
        Foco("ruta", new Rect(M + 54, yb + 2, an + 12, 42), 10, TINTA);
        if (impide != null) return;
        boton = new Rect(GX - 156 * GK, GY - 156 * GK, 312 * GK, 312 * GK);
        if (llega > 0.6 || s > 0.8) Zona("instalar", boton, Empezar);
    }

    // Un botón redondo con dibujo. 0: volver a los discos · 1: otra carpeta · 2: el registro, con todo lo que pasó
    void Redondo(string id, int dibujo, double x, double y, double d, Action al, double a, bool sobreMango = false)
    {
        Color c = sobreMango ? TINTA : Colors.White;
        double e = Encima(id);
        dc.PushOpacity(a);
        dc.DrawEllipse(B(c, (sobreMango ? 0.1 : 0.18) + 0.13 * e), null, new Point(x + d / 2, y + d / 2), d / 2 + 2 * e, d / 2 + 2 * e);
        if (dibujo == 0)
        {
            var p = new Pen(B(c), 3.4) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round };
            double cx = x + d / 2 - 2 - 3 * e, cy = y + d / 2;
            dc.DrawLine(p, new Point(cx + 4, cy - 9), new Point(cx - 5, cy));
            dc.DrawLine(p, new Point(cx - 5, cy), new Point(cx + 4, cy + 9));
        }
        else if (dibujo == 2)
        {
            for (int i = 0; i < 3; i++) Rec(c, 1, new Rect(x + d * 0.3, y + d * (0.34 + i * 0.145), d * (i == 2 ? 0.24 + 0.16 * e : 0.4), Math.Max(2.4, d * 0.055)), 1.6);
        }
        else
        {
            dc.PushTransform(new MatrixTransform(0.092 * d / 56, 0, 0, 0.092 * d / 56, x + d / 2, y + d / 2 + 10));
            Rec(c, 0.55, new Rect(-150, -224, 124, 80), 26);
            Rec(c, 0.55, new Rect(-150, -198, 300, 198), 30);
            dc.DrawGeometry(B(c), null, Hoja(300, 300 + 60 * e, 150 - 34 * e, 30));
            dc.Pop();
        }
        Foco(id, new Rect(x, y, d, d), d / 2, c);
        dc.Pop();
        if (a > 0.5) Zona(id, new Rect(x, y, d, d), al);
    }

    // ---- 3. Instalando: la mancha cruza la ventana, el número cambia de color al tocarla y el botón se lo come todo
    void PintarInstalando()
    {
        double s = t - te, u = Vai(s / Dur(0.65));
        Rayos(LX, LY, AZUL, C(0x2C63E4));
        Rect m = Mez(boton, new Rect(0, 0, Math.Max(Avance / 100 * W, 12), H), u);
        double radio = Mez(boton.Height / 2, 0, u), entra = Sal((s - 0.35) / Dur(0.6));
        string n = ((int)Math.Floor(Avance)).ToString();
        Sube(cifras, n, 282, M - 15, 416, B(Colors.White), entra);
        manto = m; mantoR = radio; mantoTinta = TINTA;
        dc.PushClip(new RectangleGeometry(m, radio, radio));
        Rayos(LX, LY, MANGO, RAYO);
        Sube(cifras, n, 282, M - 15, 416, B(TINTA), entra);
        dc.Pop();
        // qué hace y cuánto falta, en una línea; cambia de color con la mancha, como el número
        for (int i = 0; i < 2; i++)
        {
            Color c = i == 0 ? Colors.White : TINTA;
            if (i == 1) dc.PushClip(new RectangleGeometry(m, radio, radio));
            Texto(semi, dice, 22, M, 470, B(c, entra));
            Texto(media, medida, 16, M, 498, B(c, 0.8 * entra));
            if (i == 1) dc.Pop();
        }
        Color sobre = Avance / 100 * W > M + 90 ? MANGO : AZUL;
        double xb = M;
        if (puedeOmitir) xb = Pastilla("omitir", "Después", M, 540, 17, false, sobre, () => { puedeOmitir = false; Omitir(); }, entra).Right + 10;
        Redondo("detalles", 2, xb, 540, 42, () => Detalles(), entra, sobre == MANGO);
        // come: la boca se cierra un momento cada vez que le cae algo
        double come = Quieto ? 0 : 0.62 * Math.Exp(-11 * Math.Max(0, t - golpe)), abre = Lim((s - 0.45) / 0.3) * (1 - come) * (acabo ? 1 - Lim((Avance - 94) / 6) : 1);
        Point mira = new Point(0, -400);
        if (lluvia.Count > 0) { Caida c = lluvia[lluvia.Count - 1]; double v = Lim((t - c.T0) / 0.62); mira = new Point(c.X, Mez(-400, 0, v * v)); }
        ElBoton(Mez(Desinstala ? LX : GX, LX, u), Mez(Desinstala ? LY : GY, LY, u), Mez(Desinstala ? LK : GK, LK, u), abre, 1 - Lim(s / 0.4), Rebote(), Llueve, Lim(s * 3), 0, mira);
    }

    double Rebote() { double d = t - golpe; return Quieto || d < 0 ? 0 : 0.03 * Math.Exp(-9 * d) * Math.Cos(22 * d); }

    void Llueve()
    {
        foreach (Caida c in lluvia)
        {
            double u = Lim((t - c.T0) / 0.62);
            double cae01 = Desinstala ? 1 - Sal(u * 0.8) : u * u;                  // (al quitarlo, todo sale volando)
            Cosa(c.Tipo, c.X * (Desinstala ? 0.6 + 1.2 * u : 1 - 0.5 * u), Mez(-LY / LK - 90, 34, cae01), c.Giro * (1 - u) * 3, (c.Tipo < 4 ? 0.8 : 1) * (1 - 0.2 * u), c.N);
        }
    }

    // ---- 4. Listo.
    void PintarListo()
    {
        const double PAUSA = 0.45;                                  // el 100 se queda un momento a la vista
        double s = t - te - PAUSA, asi = Math.Max(0, s);
        Rayos(LX, LY, MANGO, RAYO);
        double g = Quieto ? 1 : 1 - Math.Exp(-5 * asi) * Math.Cos(8.5 * asi);
        double salta = Quieto ? 0 : 0.07 * Math.Exp(-7 * asi) * Math.Sin(20 * asi);
        double cy = LY + 40;
        if (Desinstala) ElBoton(LX, cy, LK, 0, 0.8 * Sal(asi / Dur(0.6)), salta, null, 1 - Lim(asi / Dur(1.4)), 1, null);
        else
        {
            const double an = 196;
            double al = retrato == null ? an * 1.5 : an * retrato.Height / retrato.Width, yv = Mez(150, -150, g);
            // los ojos asoman por encima del video que acaba de sacar
            if (asi > 0)
            {
                dc.PushTransform(new MatrixTransform(LK, 0, 0, LK, LX, cy));
                Ojos(yv - al / 2 - 6, Lim(asi * 3), 0, new Point(-300, 0));
                dc.Pop();
            }
            ElBoton(LX, cy, LK, Lim(asi / 0.15), 0, salta, delegate
            {
                if (asi <= 0 || retrato == null) return;
                dc.PushTransform(new MatrixTransform(Matrix.Identity.Girado(4 * g, 1, 4, yv)));            // el video sale, ya con sus subtítulos
                for (int i = 7; i > 0; i--) Rec(TINTA, 0.026, new Rect(-an / 2 - i * 2, -al / 2 - i * 2 + 7, an + i * 4, al + i * 4), 18 + i * 2);
                Rec(Colors.White, 1, new Rect(-an / 2 - 6, -al / 2 - 6, an + 12, al + 12), 20);
                dc.PushClip(new RectangleGeometry(new Rect(-an / 2, -al / 2, an, al), 15, 15));
                dc.DrawImage(A(retrato, an * LK), new Rect(-an / 2, -al / 2, an, al));
                dc.Pop();
                Subtitulo(0, 40, 39, 0);
                dc.Pop();
            }, 0, 0, new Point(-300, -100));
        }
        if (!Quieto && asi > 0 && asi < 2.4 && !Desinstala)
            for (int i = 0; i < 26; i++)                                    // y saltan las piezas
            {
                double v = 330 + (i * i * 61 + i * 173) % 720, ang = (-90 + ((i * i * 29 + i * 71) % 130 - 65)) * Math.PI / 180;
                double x = LX + Math.Cos(ang) * v * asi * 0.9, y = LY - 60 + Math.Sin(ang) * v * asi + 620 * asi * asi;
                if (y < H + 60) Cosa(4 + i % 4, x, y, (i % 2 == 0 ? 1 : -1) * 260 * asi + i * 31, 0.42 + (i % 3) * 0.1, i);
            }
        if (s < 0.4)
        {
            dc.PushClip(new RectangleGeometry(new Rect(0, 150, 640, 290)));
            Texto(cifras, "100", 282, M - 15, 416 - 320 * Vai(s / Dur(0.4)), B(TINTA));
            dc.Pop();
        }
        Sube(clash, Desinstala ? "Adiós." : "Listo.", 168, M - 10, 262, B(TINTA), Sal((s - 0.28) / Dur(0.7)));
        double b = Sal((s - 1.05) / Dur(0.5));
        // solo si hay algo que saber: el primer aviso (los demás, en el registro)
        if (avisos.Count > 0)
        {
            var ps = new List<Palabra>();
            Decir(ps, avisos[0], false);
            double px = 19;
            while (Repartir(ps, semi, px, 460, 1.4) > 110 && px > 12) px -= 1;
            Frase(ps, semi, px, M, 316, B(TINTA, 0.85), B(TINTA), false, PAUSA + 0.7, 1.4);
        }
        else if (!Desinstala)
        {
            double px = Contador(9, "estilos", 1, M, s - 0.75);
            Contador(13, "idiomas", 2, px, s - 0.95);
        }
        Rect q = Desinstala ? Pastilla("cerrar2", "Cerrar", M, 526, 27, true, MANGO, Cerrar, b)
                            : Pastilla("abrir", Solo && avisos.Count == 0 ? "Abriendo" : "Abrir", M, 526, 27, true, MANGO, () => { AbrirPrograma(); Cerrar(); }, b, !(Solo && avisos.Count == 0));
        double xr = q.Right + 12;
        if (!Desinstala) { Redondo("ver", 1, xr, 532, 56, () => AbrirCarpeta(), b, true); xr += 68; }
        if (avisos.Count > 0) Redondo("detalles", 2, xr, 532, 56, () => Detalles(), b, true);
    }

    // Una ficha que sube contando: los estilos y los idiomas
    double Contador(int total, string que, int tipo, double x, double s)
    {
        double a = Quieto ? 1 : Lim(s / 0.5), g = Quieto ? 1 : s <= 0 ? 0 : 1 - Math.Exp(-7 * s) * Math.Cos(10 * s);
        string n = ((int)Math.Round(total * Sal(s / Dur(1.1)))).ToString();
        double an = Math.Max(semi.Ancho(que, 14) + 36, Math.Max(112, clash.Ancho(total.ToString(), 58) + 44));
        if (a > 0)
        {
            dc.PushOpacity(a);
            dc.PushTransform(new MatrixTransform(Matrix.Identity.Girado(tipo == 1 ? -3 * (1 - g) : 3 * (1 - g), 0.7 + 0.3 * g, x + an / 2, 366 + 40 * (1 - g))));
            Rec(tipo == 1 ? MORADO : Colors.White, 1, new Rect(-an / 2, -56, an, 112), 20);
            Texto(clash, n, 58, -clash.Ancho(n, 58) / 2, 8, B(tipo == 1 ? Colors.White : TINTA));
            Texto(semi, que, 14, -semi.Ancho(que, 14) / 2, 36, B(tipo == 1 ? Colors.White : TINTA));
            dc.Pop(); dc.Pop();
        }
        return x + an + 12;
    }

    // ---- No se pudo
    void PintarError()
    {
        double s = t - te;
        Rayos(LX, LY, AZUL, C(0x2C63E4));
        double queda = Avance / 100 * W * (1 - Vai(s / Dur(0.5)));              // la mancha se devuelve
        if (queda > 1) { manto = new Rect(0, 0, queda, H); mantoR = 0; mantoTinta = TINTA; dc.PushClip(new RectangleGeometry(manto)); Rayos(LX, LY, MANGO, RAYO); dc.Pop(); }
        // lo que tenía en la boca sale volando y la cierra diciendo que no
        double no = Quieto ? 0 : 15 * Math.Exp(-4 * Math.Max(0, s - 0.35)) * Math.Sin(30 * Math.Max(0, s - 0.35));
        ElBoton(LX + no, LY, LK, 1 - Sal((s - 0.15) / Dur(0.45)), 0.5 * Lim((s - 0.5) / 0.3), 0, delegate
        {
            if (Quieto || s > 0.9) return;
            for (int i = 0; i < 4; i++) Cosa(i == 0 ? 10 : i, (i - 1.5) * 60 * (1 + 1.3 * s), -40 - 860 * s, (i < 2 ? -190 : 190) * s, 0.9, i);
        }, 1, s > 0.4 ? 2 : 0, null);
        Sube(clash, "No se", 116, M - 7, 226, B(Colors.White), Sal((s - 0.3) / Dur(0.6)));
        Sube(clash, "pudo.", 116, M - 7, 336, B(Colors.White), Sal((s - 0.38) / Dur(0.6)));
        var ps = new List<Palabra>();
        Decir(ps, mensaje, false);
        double px = 21;
        while (Repartir(ps, semi, px, 510, 1.4) > 118 && px > 12) px -= 1;
        Frase(ps, semi, px, M, 372, B(Colors.White), B(Colors.White), false, 0.55, 1.4);
        double b = Sal((s - 0.8) / Dur(0.5));
        if (Desinstala) { Rect c = Pastilla("cerrar2", "Cerrar", M, 526, 27, true, AZUL, Cerrar, b); Redondo("detalles", 2, c.Right + 12, 532, 56, () => Detalles(), b); return; }
        Rect q = Pastilla("otro", "Otra vez", M, 526, 27, true, AZUL, () => { boton = Centrado("otro"); Empezar(); }, b);
        Redondo("volver", 0, q.Right + 12, 532, 56, Volver, b);
        Redondo("detalles", 2, q.Right + 80, 532, 56, () => Detalles(), b);
    }

    Rect Centrado(string id) { Zona z = Zonas.Find(x => x.Id == id); return z == null ? new Rect(M, 526, 180, 68) : z.R; }

    // ---- Quitar el programa: dos tanques, lo que se borra y lo que se queda. Tocar uno lo vacía o lo llena
    void PintarQuitar()
    {
        double s = t - te;
        Rayos(W / 2, H + 60, MANGO, RAYO);
        Sube(clash, "¿Quitar?", 92, M - 5, 141, B(TINTA), Sal((s - 0.05) / Dur(0.6)));
        string[] que = { "Datos", "IA" }, tam = { TamDatos, TamIA };
        const double an = 316, alto = 306, y0 = 196;
        for (int i = 0; i < 2; i++)
        {
            double a = Sal((s - 0.12 - i * 0.07) / Dur(0.75));
            string id = "borra" + i;
            double e = Encima(id), v = nivel[i];
            var r = new Rect(M + i * (an + 10), y0, an, alto);
            dc.PushTransform(new TranslateTransform(0, (1 - a) * (H - y0 + 20) - 6 * e));
            Canto(GRIS, r, 26, 9);
            dc.PushOpacity(v); Canto(COLORES[1 + i], r, 26, 9); dc.Pop();
            dc.PushClip(new RectangleGeometry(r, 26, 26));
            Olas(r, r.Bottom - r.Height * (0.08 + 0.62 * v), (Quieto ? 0 : 3 + 6 * e) * (0.3 + 0.7 * v), i);
            Texto(clash, que[i], 68, r.X + 24, r.Y + 88, B(Colors.White));
            Texto(clash, borra[i] ? "Se borra" : "Se queda", 28, r.X + 27, r.Bottom - 28, B(Colors.White));
            if (tam[i].Length > 0) Texto(semi, tam[i], 20, r.Right - 26 - semi.Ancho(tam[i], 20), r.Bottom - 28, B(Colors.White, 0.85));
            dc.Pop();
            Foco(id, r, 26, TINTA);
            dc.Pop();
            int ii = i;
            if (a > 0.9) Zona(id, r, () => { borra[ii] = !borra[ii]; Despertar(1.5); });
        }
        double b = Sal((s - 0.5) / Dur(0.5));
        ElBoton(888, 356 + (1 - Sal((s - 0.2) / Dur(0.6))) * 420, 0.86, 0, 0.35 + 0.65 * Encima("instalar"), 0, null, 1, 1, new Point((raton.X - 888) / 0.86, (raton.Y - 356) / 0.86));       // (sabe lo que viene)
        boton = Pastilla("instalar", "Quitar", M, 532, 27, true, MANGO, Empezar, b);
    }

    void PintarFlecha(Point p)
    {
        double e = 1 - 0.14 * Pulsado;
        if (Pulsado > 0) dc.DrawEllipse(B(TINTA, 0.16 * Pulsado), null, p, 26 * Pulsado, 26 * Pulsado);
        dc.PushTransform(new TranslateTransform(p.X, p.Y));
        dc.PushTransform(new ScaleTransform(1.25 * e, 1.25 * e));
        dc.DrawGeometry(Brushes.White, new Pen(B(TINTA), 1.5) { LineJoin = PenLineJoin.Round }, Geometry.Parse("M0,0 L0,19 L4.6,15 L7.6,21.6 L11,20 L8.1,13.7 L14,13.4 Z"));
        dc.Pop(); dc.Pop();
    }

    // ================= Mouse y teclado =================
    public Zona En(Point p) { for (int i = Zonas.Count - 1; i >= 0; i--) if (Zonas[i].R.Contains(p)) return Zonas[i]; return null; }
    public void Raton(Point p) { raton = p; conTeclado = false; Despertar(0.05); }

    Point Punto(MouseEventArgs e) { Point p = e.GetPosition(this); return new Point(p.X * W / ActualWidth, p.Y * H / ActualHeight); }

    protected override void OnMouseMove(MouseEventArgs e)
    {
        Raton(Punto(e));
        Cursor = En(raton) != null ? Cursors.Hand : Cursors.Arrow;
    }

    protected override void OnMouseLeave(MouseEventArgs e) { raton = new Point(-1, -1); Despertar(0.05); }

    Zona apretada;
    protected override void OnMouseLeftButtonDown(MouseButtonEventArgs e)
    {
        Raton(Punto(e));
        apretada = En(raton);
        if (apretada == null) { Window v = Window.GetWindow(this); if (v != null) v.DragMove(); }
        else CaptureMouse();
    }

    protected override void OnMouseLeftButtonUp(MouseButtonEventArgs e)
    {
        ReleaseMouseCapture();
        Zona z = En(Punto(e)), a = apretada;
        apretada = null;
        if (z != null && a != null && z.Id == a.Id) z.Al();
    }

    public void Tecla(Key k, bool atras)
    {
        Despertar(0.1);
        if (k == Key.Escape)
        {
            if ((Esc == Escena.Carpeta || Esc == Escena.Error) && !Desinstala) Volver();
            else if (Esc != Escena.Instalando) Cerrar();
            return;
        }
        if (telon >= 0 || Zonas.Count == 0) return;
        if (k == Key.Left || k == Key.Up) { k = Key.Tab; atras = true; }
        else if (k == Key.Right || k == Key.Down) { k = Key.Tab; atras = false; }
        int i = Zonas.FindIndex(z => z.Id == foco);
        if (k == Key.Tab)
        {
            conTeclado = true;
            i = i < 0 ? (atras ? Zonas.Count - 1 : 0) : (i + (atras ? -1 : 1) + Zonas.Count) % Zonas.Count;
            foco = Zonas[i].Id;
        }
        else if (k == Key.Enter || k == Key.Space)
        {
            Zona z = i >= 0 ? Zonas[i] : Zonas.Find(x => x.Id == "instalar" || x.Id == "abrir" || x.Id == "otro" || x.Id == "cerrar2");
            if (z != null) z.Al();
        }
    }

    public Point Centro(string id) { Zona z = Zonas.Find(x => x.Id == id); return z == null ? new Point(-1, -1) : new Point(z.R.X + z.R.Width * 0.5, z.R.Y + z.R.Height * 0.55); }
}
// ---------------------------------------------------------------------------------------------------------- la ventana
class Ventana : Window
{
    readonly Lienzo l = new Lienzo();
    readonly Stopwatch reloj = Stopwatch.StartNew();
    readonly Opciones op;
    Instalacion ins;
    DateTime inicio;
    bool terminado;
    public int CodigoSalida;

    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int atributo, ref int valor, int tam);

    readonly double grafica = PlanIA.Grafica(), memoria = PlanIA.Memoria();
    readonly List<string> ya;

    public Ventana(Opciones op)
    {
        this.op = op;
        Inst.Op = op;
        ya = op.Desinstalar ? new List<string>() : PlanIA.Ya();
        if (!op.Desinstalar && !op.SinModelo && !op.Empezar && !Sitio.EsPrueba) Red.Medir();
        Title = (op.Desinstalar ? "Desinstalar " : "Instalar ") + Programa.Nombre;
        WindowStyle = WindowStyle.None;
        ResizeMode = ResizeMode.CanMinimize;
        WindowStartupLocation = WindowStartupLocation.CenterScreen;
        Background = Brushes.White;
        UseLayoutRounding = true;
        double k = Math.Min(1.15, Math.Min(SystemParameters.WorkArea.Width * 0.94 / Lienzo.W, SystemParameters.WorkArea.Height * 0.9 / Lienzo.H));
        Width = Lienzo.W * k;
        Height = Lienzo.H * k;
        Content = l;
        try { Icon = BitmapFrame.Create(Assembly.GetExecutingAssembly().GetManifestResourceStream("icono.png"), BitmapCreateOptions.None, BitmapCacheOption.OnLoad); } catch { }
        l.Quieto = !SystemParameters.ClientAreaAnimation;
        l.Discos = LeerDiscos();
        l.Actual = Inst.Actual;
        l.Impedimento = Inst.Impedimento;
        l.ElegirCarpeta = c => Elegir.Carpeta(new WindowInteropHelper(this).Handle, c);
        l.NivelDeAntes = PlanIA.Guardado();
        l.PlanDe = c =>
        {
            if (op.SinModelo) return null;
            long libre = Instalacion.LibreEn(c);
            return PlanIA.Niveles(grafica, memoria, libre < 0 ? -1 : libre / 1e9, ya);
        };
        l.Instalar = c => { Inst.Usar(c); if (op.NivelIA == null || !l.Solo) op.NivelIA = l.NivelElegido; Correr(); };
        l.Quitar = (datos, ia) => { op.BorrarDatos = datos; op.BorrarModelos = ia; Correr(); };
        l.Omitir = () => { if (ins != null) ins.OmitirDescarga(); };
        l.Detalles = () => Inst.Abrir(Registro.Ruta);
        l.AbrirPrograma = () => Inst.Abrir(ins.ExeInstalado);
        l.AbrirCarpeta = () => Inst.Abrir(op.Base ?? op.Dir);
        l.Cerrar = Close;
        l.Minimizar = () => WindowState = WindowState.Minimized;
        if (op.Desinstalar) { l.Desinstala = true; l.Esc = Escena.Quitar; Medir(); }
        else if (op.Empezar) { l.Solo = true; l.Carpeta = op.Base ?? op.Dir; }
        else if (op.Elegida) l.Ir(op.Base);
        CompositionTarget.Rendering += delegate { if (WindowState != WindowState.Minimized && l.Mover(reloj.Elapsed.TotalSeconds)) l.InvalidateVisual(); };
        PreviewKeyDown += (s, e) => { l.Tecla(e.Key, (Keyboard.Modifiers & ModifierKeys.Shift) != 0); e.Handled = e.Key != Key.System; };
        Loaded += delegate { l.Focus(); Activate(); if (op.Empezar && !op.Desinstalar) l.Empezar(); };      // (actualizar desde el programa: arranca sola)
        Closing += (s, e) => { if (ins != null && !terminado) { e.Cancel = true; if (ins.DescargandoModelo) ins.OmitirDescarga(); } };
        Closed += delegate
        {
            if (!op.Desinstalar || !op.YaReubicado) return;                  // la copia en %TEMP% se va también si se cancela
            if (terminado && !ins.HuboError) Registro.Borrar();
            Programa.AutoBorrar();
        };
    }

    protected override void OnSourceInitialized(EventArgs e)
    {
        base.OnSourceInitialized(e);
        try { int redondo = 2; DwmSetWindowAttribute(new WindowInteropHelper(this).Handle, 33, ref redondo, 4); } catch { }   // Windows 11
    }

    static List<Disco> LeerDiscos()
    {
        var ds = new List<Disco>();
        foreach (DriveInfo d in DriveInfo.GetDrives())
        {
            try
            {
                if (d.DriveType != DriveType.Fixed || !d.IsReady || d.TotalSize < (20L << 30)) continue;       // (una memoria USB, con el +)
                ds.Add(new Disco { Raiz = d.Name, Nombre = d.VolumeLabel, Libre = d.AvailableFreeSpace, Total = d.TotalSize, No = Ubicacion.EsFat(d) ? "No sirve" : d.AvailableFreeSpace < (3L << 30) ? "No cabe" : null });
            }
            catch { }
        }
        if (ds.Count > 5) ds.RemoveRange(5, ds.Count - 5);       // los demás, en «otra carpeta»
        return ds;
    }

    // Lo que ocupa lo que se puede borrar (en un hilo: son GB y miles de archivos)
    void Medir()
    {
        var h = new Thread(() =>
        {
            long datos = 0, ia = 0;
            try { datos = Tamano(Sitio.DatosUsuario); } catch { }
            try { foreach (string m in Instalacion.RutasDeModelos()) ia += Tamano(m); } catch { }
            l.Encolar("TAMANOS", (datos > 0 ? Inst.Tamano(datos) : "") + "\t" + (ia > 0 ? Inst.Tamano(ia) : ""));
        });
        h.IsBackground = true;
        h.Start();
    }

    static long Tamano(string dir)
    {
        long t = 0;
        if (File.Exists(dir)) return new FileInfo(dir).Length;
        if (!Directory.Exists(dir)) return 0;
        foreach (string f in Directory.GetFiles(dir, "*", SearchOption.AllDirectories)) try { t += new FileInfo(f).Length; } catch { }
        return t;
    }

    void Correr()
    {
        ins = new Instalacion(op, this);
        terminado = false;
        inicio = DateTime.Now;
        var hilo = new Thread(() =>
        {
            Thread.Sleep(700);                                  // (la mancha termina de abrirse)
            ins.Correr();
            try { Dispatcher.BeginInvoke(new Action(Terminado)); } catch { }
        });
        hilo.SetApartmentState(ApartmentState.STA);
        hilo.IsBackground = true;
        hilo.Start();
    }

    void Terminado()
    {
        terminado = true;
        CodigoSalida = ins.HuboError ? 1 : 0;
        if (ins.HuboError)
        {
            l.Encolar("FALLO", ins.Avisos.Count > 0 ? ins.Avisos[ins.Avisos.Count - 1] : ins.Resumen.Length > 0 ? ins.Resumen : "Algo no salió bien. Prueba otra vez.");
            return;
        }
        foreach (string a in ins.Avisos) l.Encolar("AVISO", a);
        l.Encolar("FIN", "");
        if (op.Desinstalar || !op.Empezar || op.NoAbrir || !File.Exists(ins.ExeInstalado)) return;
        Inst.Abrir(ins.ExeInstalado);                           // actualizando desde el programa: se vuelve a abrir él y esto se cierra solo
        if (ins.Avisos.Count > 0) return;
        var t = new System.Windows.Threading.DispatcherTimer { Interval = TimeSpan.FromSeconds(6) };
        t.Tick += delegate { t.Stop(); Close(); };
        t.Start();
    }

    // ---- avisos desde el hilo de la instalación (Encolar vale desde cualquier hilo)
    public void PasoCambiado(Paso p)
    {
        if (ins == null) return;
        double total = 0, hecho = 0;
        foreach (Paso x in ins.Pasos)
        {
            total += x.Peso;
            if (x.Estado == EstadoPaso.EnCurso) hecho += x.Peso * Math.Max(0, x.Progreso) / 100.0;
            else if (x.Estado != EstadoPaso.Pendiente) hecho += x.Peso;
        }
        double f = total > 0 ? hecho / total : 0;
        l.Encolar("PCT", (f * 100).ToString("0.00", CultureInfo.InvariantCulture));
        if (p.Estado != EstadoPaso.EnCurso) return;
        // del detalle, solo la medida («3,2 de 9,6 GB») y lo que falta; entero queda en el registro
        Match m = Regex.Match(p.Detalle ?? "", @"\d[\d.,]*\s*(?:(?:de|/)\s*\d[\d.,]*\s*)?(?:GB|MB)\b");
        string medida = m.Success ? m.Value : "", falta = Falta(f);
        l.Encolar("DICE", p.Accion + "\t" + (medida.Length > 0 && falta.Length > 0 ? medida + "  ·  " + falta : medida + falta));
    }

    // «quedan unos 2 min» a partir de lo hecho y el tiempo pasado (solo cuando ya hay base para estimarlo)
    string Falta(double hecho)
    {
        double s = (DateTime.Now - inicio).TotalSeconds;
        if (hecho < 0.04 || hecho >= 0.995 || s < 4) return "";
        double r = s * (1 - hecho) / hecho;
        if (r < 50) return "menos de un minuto";
        int min = (int)Math.Round(r / 60.0);
        return min <= 1 ? "queda un minuto" : "quedan unos " + min + " min";
    }

    public void AgregarLog(string texto) { }                    // (todo está en el registro: botón de las tres líneas)
    public void MostrarOmitir(bool v) { l.Encolar("OMITIR", v ? "1" : "0"); }
}

// La ventana moderna de Windows para elegir una carpeta (la de WinForms es un árbol diminuto)
static class Elegir
{
    [ComImport, Guid("DC1C5A9C-E88A-4dde-A5A1-60F82A20AEF7")] class Dialogo { }

    [ComImport, Guid("42f85136-db7e-439c-85f1-e4075d135fc8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IFileDialog
    {
        [PreserveSig] int Show(IntPtr padre);
        void SetFileTypes(uint n, IntPtr t);
        void SetFileTypeIndex(uint i);
        void GetFileTypeIndex(out uint i);
        void Advise(IntPtr e, out uint c);
        void Unadvise(uint c);
        void SetOptions(uint o);
        void GetOptions(out uint o);
        void SetDefaultFolder(IShellItem i);
        void SetFolder(IShellItem i);
        void GetFolder(out IShellItem i);
        void GetCurrentSelection(out IShellItem i);
        void SetFileName([MarshalAs(UnmanagedType.LPWStr)] string n);
        void GetFileName([MarshalAs(UnmanagedType.LPWStr)] out string n);
        void SetTitle([MarshalAs(UnmanagedType.LPWStr)] string t);
        void SetOkButtonLabel([MarshalAs(UnmanagedType.LPWStr)] string t);
        void SetFileNameLabel([MarshalAs(UnmanagedType.LPWStr)] string t);
        void GetResult(out IShellItem i);
    }

    [ComImport, Guid("43826d1e-e718-42ee-bc55-a1e261c37bfe"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IShellItem
    {
        void BindToHandler(IntPtr b, ref Guid h, ref Guid r, out IntPtr o);
        void GetParent(out IShellItem i);
        void GetDisplayName(uint tipo, [MarshalAs(UnmanagedType.LPWStr)] out string n);
    }

    [DllImport("shell32.dll", CharSet = CharSet.Unicode, PreserveSig = false)]
    static extern void SHCreateItemFromParsingName(string ruta, IntPtr b, [MarshalAs(UnmanagedType.LPStruct)] Guid r, out IShellItem i);

    public static string Carpeta(IntPtr padre, string empezar)
    {
        try
        {
            var d = (IFileDialog)new Dialogo();
            d.SetOptions(0x20 | 0x40 | 0x8);                    // carpetas, del sistema de archivos, sin cambiar la carpeta actual
            d.SetTitle("¿Dónde se queda CineCaptions?");
            d.SetOkButtonLabel("Usar esta carpeta");
            string c = empezar;
            while (!string.IsNullOrEmpty(c) && !Directory.Exists(c)) c = Path.GetDirectoryName(c);
            if (!string.IsNullOrEmpty(c))
            {
                try { IShellItem i; SHCreateItemFromParsingName(c, IntPtr.Zero, typeof(IShellItem).GUID, out i); d.SetFolder(i); } catch { }
            }
            if (d.Show(padre) != 0) return null;
            IShellItem r; string ruta;
            d.GetResult(out r);
            r.GetDisplayName(0x80058000, out ruta);
            return ruta;
        }
        catch { return null; }
    }
}
// ---------------------------------------------------------------------------------------------------------- demostración
// Dibuja una instalación simulada cuadro por cuadro, sin abrir la ventana ni instalar nada
static class Demo
{
    public static int Hacer(string carpeta, string cual, int cada)
    {
        Directory.CreateDirectory(carpeta);
        const long G = 1L << 30;
        var l = new Lienzo();
        l.Discos.Add(new Disco { Raiz = "C:\\", Nombre = "Disco local", Libre = 352 * G, Total = 953 * G });
        l.Discos.Add(new Disco { Raiz = "D:\\", Nombre = "Trabajos", Libre = 549 * G, Total = 931 * G });
        l.Discos.Add(new Disco { Raiz = "E:\\", Nombre = "Cinema", Libre = 88 * G, Total = 465 * G });
        if (cual == "mudar" || cual == "actualizar") l.Actual = @"D:\CineCaptions";
        if (cual == "quitar") { l.Desinstala = true; l.Esc = Escena.Quitar; l.TamDatos = "84 MB"; l.TamIA = "24 GB"; }
        l.PlanDe = c => PlanIA.Niveles(16, 32, c.StartsWith("E") ? 88 : 500, cual == "actualizar" ? new[] { "motor_aux", "whisper", "motor_cuda", "voz_1.7B", "voz_0.6B", "alineador", "1.7B", "gemma4", "frases" } : null);
        Red.Mbps = 180;
        string elegido = cual == "actualizar" ? "disco1" : "disco2";
        double T = 0, instala = -1;
        l.Instalar = c => instala = T;
        l.Quitar = (a, b) => instala = T;
        l.Measure(new Size(Lienzo.W, Lienzo.H));
        l.Arrange(new Rect(0, 0, Lienzo.W, Lienzo.H));
        // el puntero: (cuándo llega, a qué, si hace clic)
        var guion = new List<Tuple<double, string, bool>> {
            Tuple.Create(2.3, elegido == "disco2" ? "disco0" : "otra", false), Tuple.Create(3.5, elegido, true), Tuple.Create(cual == "nuevo" ? 6.4 : 6.0, cual == "nuevo" ? "nivel2" : "ruta", cual == "nuevo"),
            Tuple.Create(8.8, "instalar", true) };
        if (cual == "quitar") { guion.Clear(); guion.Add(Tuple.Create(2.6, "borra0", true)); guion.Add(Tuple.Create(5.6, "instalar", true)); }
        var pos = new Point(900, 700);
        int hechos = 0;
        double fin = cual == "error" ? 16 : cual == "quitar" ? 17.5 : 20, clic = -9;
        Point de = pos; double tDe = 1.4;
        int dejar = 0;
        for (int f = 0; f / 30.0 < fin; f++)
        {
            T = f / 30.0;
            if (hechos < guion.Count)
            {
                Tuple<double, string, bool> g = guion[hechos];
                Point a = l.Centro(g.Item2);
                double u = Math.Max(0, Math.Min(1, (T - tDe) / Math.Max(0.1, g.Item1 - 0.15 - tDe)));
                u = u * u * (3 - 2 * u);
                if (a.X >= 0) pos = new Point(de.X + (a.X - de.X) * u, de.Y + (a.Y - de.Y) * u);
                l.Raton(pos);
                if (T >= g.Item1)
                {
                    if (g.Item3) { Zona z = l.En(pos); if (z != null) z.Al(); clic = T; }
                    hechos++; de = pos; tDe = Math.Max(T + 0.1, g.Item1 + (g.Item3 ? 1.6 : 0.2));
                }
            }
            else if (T > clic + 0.8) { pos = new Point(pos.X, pos.Y + 14); l.Raton(pos); }
            l.Flecha = pos;
            l.Pulsado = Math.Max(0, 1 - Math.Abs(T - clic) / 0.22);
            if (instala >= 0)
            {
                double s = T - instala;
                double real = Math.Max(0, Math.Min(1, (s - 0.9) / 5.2));
                string[] hace = cual == "quitar" ? new[] { "Cerrando el programa", "Quitando accesos directos", "Borrando el programa" } : new[] { "Copiando el programa", "Conectando con DaVinci Resolve", "Instalando la voz y la IA" };
                l.Encolar("PCT", (real * 100).ToString("0.0", CultureInfo.InvariantCulture));
                l.Encolar("DICE", hace[Math.Min(2, (int)(real * 3))] + "\t" + (real > 0.67 && cual != "quitar" ? "3,2 de 9,6 GB  ·  quedan unos 4 min" : ""));
                l.Encolar("OMITIR", real > 0.67 && cual != "quitar" ? "1" : "0");
                if (cual == "error" && s > 3) { l.Encolar("FALLO", "El disco se desconectó. Conéctalo y prueba otra vez."); instala = -1; }
                if (s > 6.1) l.Encolar("FIN", "");
            }
            l.Mover(T);
            l.InvalidateVisual();
            l.UpdateLayout();
            if (f % cada != 0) continue;
            var bmp = new RenderTargetBitmap(1620, 960, 144, 144, PixelFormats.Pbgra32);
            bmp.Render(l);
            var cod = new JpegBitmapEncoder { QualityLevel = 93 };
            cod.Frames.Add(BitmapFrame.Create(bmp));
            using (var fs = File.Create(Path.Combine(carpeta, f.ToString("0000") + ".jpg"))) cod.Save(fs);
            if (++dejar % 60 == 0) GC.Collect();
        }
        return 0;
    }
}
