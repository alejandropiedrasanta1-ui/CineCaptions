// CineCaptions · By Cinema Productions
// 3_compilar/Instalador_ia.cs — qué IA puede usar de verdad este equipo, cuánto pesa y cuánto tardará en bajar (antes de instalar nada).
//
// v6.14. «Ligero», «Recomendado» y «Todo»: la misma cuenta que 1_codigo/modelos_ia.py (GEMELO: si cambias pesos o reglas en uno, cámbialas en el otro;
// herramientas_dev/probar_instalador_ia.py compara los dos en 200 equipos con /plan=). El nivel elegido se le pasa al programa con --tarea modelo y
// --tarea motor_ia, y lo que queda fuera se baja cuando se usa.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Net;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using Microsoft.Win32;

static class PlanIA
{
    public class Nivel { public string Id, Nombre; public double GB; public List<string> Piezas; }

    // GB que se bajan; en el disco, lo mismo menos lo que llega comprimido
    static readonly Dictionary<string, double> Peso = new Dictionary<string, double> {
        { "motor_aux", 0.2 }, { "whisper", 1.62 }, { "frases", 0.14 }, { "motor_cuda", 2.7 }, { "motor_cpu", 0.45 }, { "voz_1.7B", 4.09 }, { "voz_0.6B", 1.6 }, { "alineador", 1.85 },
        { "gemma4", 16.03 }, { "4B", 8.1 }, { "1.7B", 4.08 } };
    static readonly Dictionary<string, double> Disco = new Dictionary<string, double> { { "motor_aux", 0.6 }, { "motor_cuda", 6.0 }, { "motor_cpu", 1.2 } };
    const double MARGEN = 10.0, MEMORIA_SIN_TARJETA = 12.0, GRANDE = 15.0, MEDIANA = 9.5, CON_RESOLVE = 20.0;
    static readonly string[] IDS = { "ligero", "recomendado", "todo" }, NOMBRES = { "Ligero", "Recomendado", "Todo" };

    static List<List<string>> Listas(double gpu, double ram)
    {
        var ligero = new List<string> { "motor_aux", "whisper", "frases" };
        var r = new List<List<string>> { ligero };
        if (gpu < 3.5 && ram < MEMORIA_SIN_TARJETA) return r;                 // sin tarjeta ni memoria no se podrían usar
        var rec = new List<string>(ligero);
        rec.Add(gpu >= 3.5 ? "motor_cuda" : "motor_cpu");
        if (gpu >= 7.5) rec.Add("voz_1.7B");
        if (gpu < 20.0) rec.Add("voz_0.6B");
        rec.Add("alineador");
        rec.Add("1.7B");
        if (gpu >= CON_RESOLVE) rec.Add("gemma4");
        var todo = new List<string>(rec);
        string grande = gpu >= GRANDE ? "gemma4" : gpu >= MEDIANA ? "4B" : null;
        if (grande != null && !todo.Contains(grande)) todo.Add(grande);
        r.Add(rec); r.Add(todo);
        return r;
    }

    /// Los niveles que aportan algo y caben (`libre` en GB; negativo = no se sabe). `ya`: lo que ya está en el equipo.
    public static List<Nivel> Niveles(double gpu, double ram, double libre, ICollection<string> ya)
    {
        var r = new List<Nivel>();
        List<List<string>> listas = Listas(gpu, ram);
        for (int i = 0; i < listas.Count; i++)
        {
            double gb = 0, disco = 0;
            foreach (string p in listas[i])
            {
                if (ya != null && ya.Contains(p)) continue;
                double d;
                gb += Peso[p]; disco += Disco.TryGetValue(p, out d) ? d : Peso[p];
            }
            if (r.Count > 0 && ((libre >= 0 && disco + MARGEN > libre) || listas[i].Count == r[r.Count - 1].Piezas.Count)) break;
            r.Add(new Nivel { Id = IDS[i], Nombre = NOMBRES[i], GB = Math.Round(gb, 2), Piezas = listas[i] });
        }
        return r;
    }

    // ---- el equipo
    /// GB de la tarjeta NVIDIA más grande (0: no hay). Del registro: no abre nada ni pide permiso.
    public static double Grafica()
    {
        double mejor = 0;
        try
        {
            using (RegistryKey c = Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"))
                foreach (string n in c.GetSubKeyNames())
                {
                    if (n.Length != 4) continue;
                    try
                    {
                        using (RegistryKey k = c.OpenSubKey(n))
                        {
                            string de = (k.GetValue("ProviderName") as string ?? "") + " " + (k.GetValue("DriverDesc") as string ?? "");
                            object m = k.GetValue("HardwareInformation.qwMemorySize");
                            if (de.IndexOf("NVIDIA", StringComparison.OrdinalIgnoreCase) >= 0 && m is long) mejor = Math.Max(mejor, (long)m / 1073741824.0);
                        }
                    }
                    catch { }
                }
        }
        catch { }
        return mejor;
    }

    [StructLayout(LayoutKind.Sequential)] struct Estado { public uint Largo, Carga; public ulong Total, Libre, A, B, C, D, E; }
    [DllImport("kernel32.dll")] static extern bool GlobalMemoryStatusEx(ref Estado e);

    public static double Memoria()
    {
        var e = new Estado { Largo = (uint)Marshal.SizeOf(typeof(Estado)) };
        try { return GlobalMemoryStatusEx(ref e) ? e.Total / 1073741824.0 : 0; } catch { return 0; }
    }

    /// Lo que ya está (en la carpeta de siempre o en la de los modelos compartidos): ni se cuenta ni se baja otra vez.
    public static List<string> Ya()
    {
        var r = new List<string>();
        if (File.Exists(Path.Combine(Sitio.Local, @"CineCaptions\motor_compat\listo.json"))) r.Add("motor_aux");
        if (File.Exists(Path.Combine(Instalacion.CarpetaMotorIA(), @"python\Lib\site-packages\torch\version.py"))) { r.Add("motor_cuda"); r.Add("motor_cpu"); }
        if (Instalacion.ModeloYaDescargado()) r.Add("whisper");
        if (File.Exists(Path.Combine(Sitio.DatosUsuario, @"modelos_ia\multilingual-e5-small\model_qint8_avx512_vnni.onnx"))) r.Add("frases");
        string[,] m = { { "voz_1.7B", "models--Qwen--Qwen3-ASR-1.7B-hf", "1000000000" }, { "voz_0.6B", "models--Qwen--Qwen3-ASR-0.6B-hf", "400000000" },
                        { "alineador", "models--Qwen--Qwen3-ForcedAligner-0.6B-hf", "400000000" }, { "gemma4", "models--google--gemma-4-E4B-it", "15000000000" },
                        { "4B", "models--Qwen--Qwen3-4B-Instruct-2507", "3000000000" }, { "1.7B", "models--Qwen--Qwen3-1.7B", "1000000000" } };
        for (int i = 0; i < m.GetLength(0); i++)
            foreach (string hub in new[] { Sitio.CacheModelos, Sitio.CacheModelosDeAntes })
                if (!r.Contains(m[i, 0]) && Instalacion.TieneSnapshot(Path.Combine(hub, m[i, 1]), long.Parse(m[i, 2]))) r.Add(m[i, 0]);
        return r;
    }

    /// El nivel que eligió la última vez (1_codigo/modelos_ia.guardar_nivel), o null.
    public static string Guardado()
    {
        try
        {
            string t = File.ReadAllText(Path.Combine(Sitio.DatosUsuario, "ia_nivel.json"));
            foreach (string id in IDS) if (t.Contains("\"" + id + "\"")) return id;
        }
        catch { }
        return null;
    }

    /// «unos 23 min» con la velocidad medida; vacío si no se pudo medir.
    public static string Tiempo(double gb)
    {
        if (gb < 0.05 || Red.Mbps <= 0) return "";
        double min = gb * 8000 / Red.Mbps / 60 * 1.2;                        // (y lo que se tarda en guardar y comprobar)
        if (min < 1.5) return "un minuto";
        if (min < 90) return "unos " + (min < 10 ? Math.Round(min) : Math.Round(min / 5) * 5) + " min";
        double h = Math.Round(min / 30) / 2;
        return "unas " + h.ToString("0.#", CultureInfo.GetCultureInfo("es-ES")) + " h";
    }

    /// (pruebas) /plan=<archivo>: lee «gpu ram libre pieza,pieza» por línea y escribe los niveles al lado, para compararlos con modelos_ia.py.
    public static int Prueba(string archivo)
    {
        var s = new StringBuilder();
        foreach (string linea in File.ReadAllLines(archivo))
        {
            string[] p = linea.Split(' ');
            Func<int, double> n = i => double.Parse(p[i], CultureInfo.InvariantCulture);
            foreach (Nivel v in Niveles(n(0), n(1), n(2), p.Length > 3 ? p[3].Split(',') : new string[0]))
                s.Append(v.Id + "=" + v.GB.ToString("0.00", CultureInfo.InvariantCulture) + ":" + string.Join("+", v.Piezas.ToArray()) + " ");
            s.Append("\n");
        }
        File.WriteAllText(archivo + ".sale", s.ToString());
        return 0;
    }
}

// La velocidad de verdad: tres segundos bajando un trozo del modelo de voz de donde luego se baja entero. Solo con la ventana abierta
static class Red
{
    static volatile bool medida;
    static double mbps;
    public static double Mbps { get { return medida ? mbps : 0; } set { mbps = value; medida = true; } }
    public static bool SinInternet { get { return medida && mbps <= 0; } }

    public static void Medir()
    {
        var h = new Thread(() =>
        {
            double v = 0;
            try
            {
                ServicePointManager.SecurityProtocol |= (SecurityProtocolType)3072;      // TLS 1.2
                var q = (HttpWebRequest)WebRequest.Create("https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo/resolve/main/model.bin");
                q.AddRange(0, 60000000);
                q.Timeout = q.ReadWriteTimeout = 9000;
                using (WebResponse r = q.GetResponse())
                using (Stream s = r.GetResponseStream())
                {
                    var b = new byte[1 << 16];
                    var reloj = Stopwatch.StartNew();
                    long total = 0, antes = 0;
                    double desde = 0;
                    int n;
                    while (reloj.Elapsed.TotalSeconds < 3.5 && (n = s.Read(b, 0, b.Length)) > 0)
                    {
                        total += n;
                        if (desde == 0 && reloj.Elapsed.TotalSeconds > 0.8) { desde = reloj.Elapsed.TotalSeconds; antes = total; }      // (el arranque no cuenta)
                    }
                    double seg = reloj.Elapsed.TotalSeconds - desde;
                    if (seg > 0.05 && total > antes) v = (total - antes) * 8 / 1e6 / seg;
                    q.Abort();
                }
            }
            catch (Exception ex) { Registro.Escribir("Velocidad de la red: " + ex.Message); }
            Mbps = v;
        });
        h.IsBackground = true;
        h.Start();
    }
}
