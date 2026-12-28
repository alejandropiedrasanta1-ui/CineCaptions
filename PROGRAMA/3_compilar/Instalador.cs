// CineCaptions · By Cinema Productions
// 3_compilar/Instalador.cs — el instalador y desinstalador (C#, .NET Framework 4): pasos, banner, registro.
// Instalar_CineCaptions.exe
// ---------------------------------------------------------------------------
// Instalador con pasos a la vista. El programa compilado (PyInstaller) va PEGADO al final de este .exe como un .zip,
// seguido de 16 bytes: posicion del zip (Int64) + firma "CINECAP1". El mismo .exe SIN el zip es el desinstalador
// (<instalacion>\Desinstalar.exe /desinstalar).
//
// Se instala SOLO para el usuario (sin UAC): %LOCALAPPDATA%\Programs\CineCaptions.
// Lo que sabe hacer el programa (scripts de Resolve, tipografias, modelo de voz, autoprueba) se lo pide al .exe recien
// instalado con "--tarea <nombre> <estado.txt>" (tareas_instalador.py): una sola logica, la del programa.
//
// Opciones: /desinstalar  /silencioso  /dir=<carpeta>  /sinmodelo  /sinescritorio  /noabrir
//           /empezar (con ventana, sin esperar al boton)
//           /ia=ligero|recomendado|todo (v6.14: cuánta IA bajar ahora; el resto, al usarla. Sin decirlo, como siempre: todo lo que el equipo puede usar)
//           /sinaccesos (sin accesos directos ni registro)  /sinlimpiar (no toca instalaciones anteriores)
// Se compila con Construir_Instalador.ps1 (csc.exe de .NET Framework 4, que ya viene con Windows).
// ---------------------------------------------------------------------------
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Instalar CineCaptions")]
[assembly: AssemblyProduct("CineCaptions")]
[assembly: AssemblyDescription("Instalador de CineCaptions")]
[assembly: AssemblyCompany("Cinema Productions")]
[assembly: AssemblyCopyright("© 2026 Cinema Productions")]
[assembly: AssemblyVersion("__VERSION_ENSAMBLADO__")]
[assembly: AssemblyFileVersion("__VERSION_ENSAMBLADO__")]

static class Programa
{
    public const string Nombre = "CineCaptions";
    public const string ExePrograma = "CineCaptions.exe";
    public const string ClaveDesinstalar = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\CineCaptions";
    public const string Version = "__VERSION_APP__";

    [STAThread]
    static int Main(string[] args)
    {
        // v5.34: rutas de más de 260 caracteres. Sin estos interruptores .NET Framework rechaza las rutas \\?\ y da PathTooLongException;
        // se fijan ANTES de tocar cualquier ruta (.NET los lee una sola vez).
        try
        {
            AppContext.SetSwitch("Switch.System.IO.UseLegacyPathHandling", false);
            AppContext.SetSwitch("Switch.System.IO.BlockLongPaths", false);
        }
        catch { }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        for (int i = 0; i < args.Length; i++)
            if (args[i].StartsWith("/plan=")) return PlanIA.Prueba(args[i].Substring(6));
            else if (args[i].StartsWith("/cuadros=")) { new System.Windows.Application(); return Demo.Hacer(args[i].Substring(9), Valor(args, "/demo=") ?? "nuevo", int.Parse(Valor(args, "/cada=") ?? "1")); }
        Opciones op = Opciones.Leer(args);
        // Un proceso que arranca con su carpeta de trabajo DENTRO de la carpeta del programa impide renombrarla («está siendo utilizado en otro
        // proceso»). Pasa justo al actualizar desde el propio programa (v5.3.8): CineCaptions.exe corre con esa carpeta de trabajo (así lo dejan los accesos
        // directos) y el instalador que lanza la hereda. Se pasa a la carpeta temporal ANTES de hacer nada; la ruta de /dir se fija a absoluta antes.
        try
        {
            if (!string.IsNullOrEmpty(op.Dir)) op.Dir = Path.GetFullPath(op.Dir);
            Directory.SetCurrentDirectory(Path.GetTempPath());
        }
        catch { }
        Registro.EnTemp = op.Desinstalar;          // el registro del desinstalador NO va a DaVinciSubtitles (se recrearia la carpeta que se acaba de borrar)
        try
        {
            if (op.Desinstalar && !op.YaReubicado && DentroDe(Application.ExecutablePath, op.Dir))
                return ReubicarDesinstalador(op);
            if (!op.Desinstalar && !Paquete.Existe(Application.ExecutablePath))
            {
                MessageBox.Show("Este instalador está incompleto (no trae el programa). Descárgalo de nuevo.", Nombre,
                                MessageBoxButtons.OK, MessageBoxIcon.Error);
                return 2;
            }
            if (!op.Desinstalar)
            {
                string motivo = Compatibilidad(BuildDeWindows(), Environment.Is64BitOperatingSystem, MaquinaNativa());
                if (motivo != null)
                {
                    Registro.Escribir("Equipo no compatible: " + motivo);
                    if (!op.Silencioso)
                        MessageBox.Show(motivo, Nombre, MessageBoxButtons.OK, MessageBoxIcon.Warning);
                    return 3;
                }
            }
            // v6.16 (como el de Tráiler automático): uno a la vez. Dos copias escribirían a la vez en la misma carpeta. Después de reubicar el
            // desinstalador, que se lanza a sí mismo; Windows lo suelta solo aunque el proceso muera a mitad
            bool solo;
            turno = new System.Threading.Mutex(true, @"Local\CineCaptions.Instalador" + (Sitio.EsPrueba ? "." + Sitio.Prueba.GetHashCode() : ""), out solo);
            string espera = !solo ? "CineCaptions ya se está instalando. Espera a que termine." : op.Silencioso || op.Empezar ? null : VideoEnMarcha(op);
            if (espera != null)
            {
                Registro.Escribir("No empiezo: " + espera);
                if (!op.Silencioso) MessageBox.Show(espera, Nombre, MessageBoxButtons.OK, MessageBoxIcon.Information);
                return 4;
            }
            if (op.Silencioso)
            {
                Instalacion ins = new Instalacion(op, null);
                ins.Correr();
                if (op.Desinstalar && op.YaReubicado)
                {
                    if (!ins.HuboError) Registro.Borrar();
                    AutoBorrar();
                }
                return ins.HuboError ? 1 : 0;
            }
            System.Windows.Application wpf = new System.Windows.Application();
            Ventana v = new Ventana(op);              // (Instalador_ventana.cs, WPF)
            wpf.Run(v);
            return v.CodigoSalida;
        }
        catch (Exception ex)
        {
            Registro.Escribir("ERROR inesperado: " + ex);
            if (!op.Silencioso)
                MessageBox.Show("No se pudo continuar:\r\n\r\n" + ex.Message + "\r\n\r\nDetalle en:\r\n" + Registro.Ruta, Nombre,
                                MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }

    // v5.88 (el usuario: «prueba diferentes modelos de Windows»): el programa es x64 con Python 3.15 y Qt 6.12 (Windows 10 u 11). En Windows
    // 7/8, en uno de 32 bits o en Windows 10 en ARM (solo emula x86: los portátiles Snapdragon con Windows 10) se instalaba igual y luego no
    // abría sin decir por qué. Windows 11 en ARM sí: emula x64 (probado en las Windows 11 ARM de GitHub, verificar_windows.yml).
    static string Valor(string[] args, string clave)
    {
        foreach (string a in args) if (a.StartsWith(clave)) return a.Substring(clave.Length);
        return null;
    }

    // INICIO Compatibilidad (simular_equipos.py la compila y la prueba tal cual: no cambiar estas marcas)
    public static string Compatibilidad(int build, bool es64, ushort nativo)
    {
        if (build > 0 && build < 10240)
            return "CineCaptions necesita Windows 10 u 11, y este equipo tiene una versión anterior de Windows.";
        if (!es64)
            return "CineCaptions necesita Windows de 64 bits, y este equipo tiene Windows de 32 bits.";
        if (nativo == 0xAA64 && build > 0 && build < 22000)
            return "Este equipo tiene un procesador ARM con Windows 10, que no puede abrir programas de 64 bits (x64) como CineCaptions. " +
                   "Con Windows 11 sí funciona.";
        return null;
    }
    // FIN Compatibilidad

    public static int BuildDeWindows()
    {
        try
        {
            using (Microsoft.Win32.RegistryKey k = Microsoft.Win32.Registry.LocalMachine.OpenSubKey(@"SOFTWARE\Microsoft\Windows NT\CurrentVersion"))
            {
                int b;
                if (k != null && int.TryParse(Convert.ToString(k.GetValue("CurrentBuildNumber")), out b)) return b;
            }
        }
        catch { }
        return 0;                                   // (sin dato: no se bloquea nada)
    }

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool IsWow64Process2(IntPtr proceso, out ushort maquinaProceso, out ushort maquinaNativa);

    // La arquitectura REAL del equipo (0xAA64 = ARM64, 0x8664 = x64); 0 si no se sabe (Windows anterior a 10 1709: no existe la función).
    public static ushort MaquinaNativa()
    {
        try
        {
            ushort proceso, nativa;
            if (IsWow64Process2(Process.GetCurrentProcess().Handle, out proceso, out nativa)) return nativa;
        }
        catch { }
        return 0;
    }

    public static bool DentroDe(string archivo, string carpeta)
    {
        try
        {
            string a = Path.GetFullPath(archivo).TrimEnd('\\') + "\\";
            string c = Path.GetFullPath(carpeta).TrimEnd('\\') + "\\";
            return a.StartsWith(c, StringComparison.OrdinalIgnoreCase);
        }
        catch { return false; }
    }

    static System.Threading.Mutex turno;              // (en un campo: si no, el recolector lo soltaría a mitad)

    // v6.16: instalar o desinstalar con doble clic cierra el programa, y cortaba un GO a medias. go_en_curso.json lo escribe el programa al empezar
    // y lo borra al terminar; si se quedó de un cierre brusco, el programa no está abierto y no cuenta. Lo que lanza el propio programa (/empezar,
    // /silencioso) ya lo decide él
    static string VideoEnMarcha(Opciones op)
    {
        try
        {
            FileInfo f = new FileInfo(Path.Combine(Sitio.DatosUsuario, "go_en_curso.json"));
            if (!f.Exists || (DateTime.UtcNow - f.LastWriteTimeUtc).TotalHours > 12) return null;
            foreach (Process p in Process.GetProcessesByName(Path.GetFileNameWithoutExtension(ExePrograma)))
            {
                string ruta = Borrado.RutaDe(p);
                if (ruta != null && (DentroDe(ruta, op.DirAnterior ?? op.Dir) || DentroDe(ruta, op.Dir)))
                    return "CineCaptions está haciendo un video. Espera a que termine, o ciérralo.";
            }
        }
        catch { }
        return null;
    }

    // El desinstalador vive DENTRO de la carpeta que va a borrar: se copia a %TEMP% y sigue desde ahi.
    static int ReubicarDesinstalador(Opciones op)
    {
        string copia = Path.Combine(Sitio.Temp, "cinecaptions_desinstalar_" + Guid.NewGuid().ToString("N").Substring(0, 8) + ".exe");
        File.Copy(Application.ExecutablePath, copia, true);
        ProcessStartInfo psi = new ProcessStartInfo(copia, op.ComoArgumentos() + " /reubicado");
        psi.UseShellExecute = false;
        Process.Start(psi);
        return 0;
    }

    // La copia del desinstalador en %TEMP% se borra sola cuando termina (despues de unos segundos, ya cerrado).
    public static void AutoBorrar()
    {
        try
        {
            string yo = Application.ExecutablePath;
            ProcessStartInfo psi = new ProcessStartInfo("cmd.exe", "/c ping 127.0.0.1 -n 4 > nul & del /f /q \"" + yo + "\"");
            psi.CreateNoWindow = true;
            psi.UseShellExecute = false;
            Process.Start(psi);
        }
        catch { }
    }
}

// ---------------------------------------------------------------------------
// Las carpetas y claves de registro que toca el programa, en UN sitio. Con la variable CINECAPTIONS_PRUEBA_RAIZ (solo para probar el instalador)
// todo se redirige a esa carpeta y a la clave Software\CineCaptionsPrueba, sin tocar el equipo de verdad.
static class Sitio
{
    public static string Prueba { get { return Environment.GetEnvironmentVariable("CINECAPTIONS_PRUEBA_RAIZ"); } }
    public static bool EsPrueba { get { return !string.IsNullOrEmpty(Prueba); } }
    public static string Usuario { get { return EsPrueba ? Path.Combine(Prueba, "usuario") : Environment.GetFolderPath(Environment.SpecialFolder.UserProfile); } }
    public static string Local { get { return EsPrueba ? Path.Combine(Usuario, @"AppData\Local") : Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData); } }
    public static string Roaming { get { return EsPrueba ? Path.Combine(Usuario, @"AppData\Roaming") : Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData); } }
    public static string MenuInicio { get { return EsPrueba ? Path.Combine(Roaming, @"Microsoft\Windows\Start Menu\Programs") : Environment.GetFolderPath(Environment.SpecialFolder.Programs); } }
    public static string Escritorio { get { return EsPrueba ? Path.Combine(Usuario, "Desktop") : Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory); } }
    public static string Documentos { get { return EsPrueba ? Path.Combine(Usuario, "Documents") : Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments); } }
    public static string ProgramData { get { return EsPrueba ? Path.Combine(Prueba, "programdata") : Environment.GetEnvironmentVariable("PROGRAMDATA") ?? @"C:\ProgramData"; } }
    public static string Temp
    {
        get
        {
            if (!EsPrueba) return Path.GetTempPath();
            string t = Path.Combine(Prueba, "temp");
            try { Directory.CreateDirectory(t); } catch { }
            return t + "\\";
        }
    }
    public static string DatosUsuario { get { return Path.Combine(Usuario, "DaVinciSubtitles"); } }
    public static string Fuentes { get { return Path.Combine(Local, @"Microsoft\Windows\Fonts"); } }
    public static string CacheModelos
    {
        get
        {
            if (Ubicacion.Base != null) return Ubicacion.Modelos;
            return CacheModelosDeAntes;
        }
    }
    public static string CacheModelosDeAntes
    {
        get
        {
            string hub = EsPrueba ? null : Environment.GetEnvironmentVariable("HF_HUB_CACHE");
            if (string.IsNullOrEmpty(hub))
            {
                string home = EsPrueba ? null : Environment.GetEnvironmentVariable("HF_HOME");
                if (string.IsNullOrEmpty(home)) home = Path.Combine(Usuario, @".cache\huggingface");
                hub = Path.Combine(home, "hub");
            }
            return hub;
        }
    }
    public static RegistryKey RaizRegistro()
    {
        if (EsPrueba) return Registry.CurrentUser.CreateSubKey(@"Software\CineCaptionsPrueba");
        return Registry.CurrentUser;
    }
}

// ---------------------------------------------------------------------------
// v6.13 (el usuario: «que el instalador seleccione dónde se va a instalar todo, sin excepción: que no salga nada de esa carpeta o disco»):
// UNA carpeta para todo. <Base>\Programa, \Motores (los Python de la voz y la IA), \Modelos (hasta 25 GB), \Datos (proyectos, licencia, ajustes),
// \Videos y \Temp, con la marca cinecaptions_base.json (1_codigo/ubicacion.py la lee). ~\DaVinciSubtitles y %LOCALAPPDATA%\CineCaptions quedan como
// ENLACES (junctions, 0 bytes) a Datos y Motores: los scripts de Resolve y Tráiler automático los siguen encontrando donde siempre.
// Fuera solo queda lo que Windows y Resolve leen únicamente en su sitio: el acceso directo, la entrada de «Aplicaciones», los scripts del menú de
// Resolve y las tipografías (unos MB). Una instalación de las de antes (sin marca) se actualiza donde está hasta que se elija una carpeta.
static class Ubicacion
{
    public const string Marca = "cinecaptions_base.json";
    public static string Base;                        // null = instalación de las de antes

    public static string Programa_ { get { return Path.Combine(Base, "Programa"); } }
    public static string Motores { get { return Path.Combine(Base, "Motores"); } }
    public static string Modelos { get { return Path.Combine(Base, "Modelos"); } }
    public static string Datos { get { return Path.Combine(Base, "Datos"); } }
    public static string Temp { get { return Path.Combine(Base, "Temp"); } }
    public static string EnlaceMotores { get { return Path.Combine(Sitio.Local, "CineCaptions"); } }

    /// La carpeta elegida a la que pertenece ese programa, o null.
    public static string BaseDe(string dirPrograma)
    {
        try
        {
            string padre = Path.GetDirectoryName(Path.GetFullPath(dirPrograma).TrimEnd('\\'));
            return padre != null && File.Exists(Path.Combine(padre, Marca)) ? padre : null;
        }
        catch { return null; }
    }

    public static string PorDefecto() { return Path.Combine(Sitio.Local, @"Programs\" + Programa.Nombre); }

    /// Lo que elige la persona → la carpeta base. Un disco entero o una carpeta con otras cosas: una subcarpeta propia, para no mezclar.
    public static string Elegida(string carpeta)
    {
        string c = Path.GetFullPath(carpeta);
        if (c.Length > 3) c = c.TrimEnd('\\');
        if (File.Exists(Path.Combine(c, Marca))) return c;
        if (BaseDe(c) != null) return BaseDe(c);                          // eligió <Base>\Programa
        if (c.Length <= 3) return Path.Combine(c, Programa.Nombre);
        try { if (Directory.Exists(c) && Directory.GetFileSystemEntries(c).Length > 0) return Path.Combine(c, Programa.Nombre); } catch { }
        return c;
    }

    /// null si esa carpeta sirve; si no, por qué no (para la persona).
    public static string Problema(string b)
    {
        try
        {
            string raiz = Path.GetPathRoot(b);
            if (raiz.StartsWith(@"\\")) return "Una carpeta de red no sirve: elige un disco de este equipo.";
            DriveInfo d = new DriveInfo(raiz);
            if (d.DriveType == DriveType.Network) return "Una unidad de red no sirve: elige un disco de este equipo.";
            if (d.DriveType == DriveType.CDRom || !d.IsReady) return "Ese disco no está listo o no se puede escribir en él. Elige otro.";
            foreach (string mala in new string[] { Sitio.DatosUsuario, EnlaceMotores, Environment.GetEnvironmentVariable("SystemRoot") ?? @"C:\Windows",
                                                   Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles) })
                if (!string.IsNullOrEmpty(mala) && (Igual(b, mala) || Programa.DentroDe(b, mala)))
                    return "Esa carpeta es del sistema o de los datos de CineCaptions. Elige otra (por ejemplo " + raiz + "CineCaptions).";
            if (!File.Exists(Path.Combine(b, Marca)))        // v6.16: donde nunca iría bien. Donde ya está instalado no se mira: actualizar no puede fallar por esto
            {
                if (EsFat(d)) return "Ese disco (" + d.DriveFormat + ") no admite archivos de más de 4 GB. Elige otro.";
                foreach (string v in new string[] { "OneDrive", "OneDriveConsumer", "OneDriveCommercial" })
                {
                    string nube = Environment.GetEnvironmentVariable(v);
                    if (!string.IsNullOrEmpty(nube) && Programa.DentroDe(b, nube)) return "Esa carpeta se sube a OneDrive. Elige una que no.";
                }
                if (EsEnlace(b)) return "Esa carpeta es un enlace o se sube a la nube. Elige otra.";
                if (b.Length > 90) return "Esa ruta es demasiado larga. Elige una más corta (por ejemplo " + raiz + "CineCaptions).";
            }
            bool creada = !Directory.Exists(b);
            Directory.CreateDirectory(b);
            string prueba = Path.Combine(b, ".prueba_" + Guid.NewGuid().ToString("N").Substring(0, 6));
            File.WriteAllText(prueba, "x");
            File.Delete(prueba);
            if (creada) { try { Directory.Delete(b); } catch { } }
            return null;
        }
        catch (Exception ex) { return "No puedo escribir en esa carpeta (" + ex.Message.TrimEnd('.') + "). Elige otra."; }
    }

    /// FAT32 (y FAT): los modelos de IA son archivos de más de 4 GB y no caben. exFAT sí vale.
    public static bool EsFat(DriveInfo d) { try { return d.DriveFormat.StartsWith("FAT", StringComparison.OrdinalIgnoreCase); } catch { return false; } }

    static string Norma(string p) { return p.Replace(@"\\?\", "").TrimEnd('\\'); }
    public static bool Igual(string a, string b) { return string.Equals(Norma(a), Norma(b), StringComparison.OrdinalIgnoreCase); }
    public static bool MismoDisco(string a, string b)
    {
        return string.Equals(Path.GetPathRoot(Path.GetFullPath(a)), Path.GetPathRoot(Path.GetFullPath(b)), StringComparison.OrdinalIgnoreCase);
    }

    // ---- enlaces ------------------------------------------------------------------------
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern Microsoft.Win32.SafeHandles.SafeFileHandle CreateFileW(string n, uint acceso, uint comparte, IntPtr seg, uint modo, uint atributos, IntPtr plantilla);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern uint GetFinalPathNameByHandleW(Microsoft.Win32.SafeHandles.SafeFileHandle h, StringBuilder ruta, uint tam, uint flags);

    public static bool EsEnlace(string ruta)
    {
        try { return (File.GetAttributes(ruta) & FileAttributes.ReparsePoint) != 0; } catch { return false; }
    }

    /// Adónde lleva un enlace, o null (no lo es, o su destino ya no existe).
    public static string DestinoDe(string enlace)
    {
        if (!EsEnlace(enlace)) return null;
        using (Microsoft.Win32.SafeHandles.SafeFileHandle h = CreateFileW(enlace, 0, 7, IntPtr.Zero, 3, 0x02000000, IntPtr.Zero))      // OPEN_EXISTING, BACKUP_SEMANTICS
        {
            if (h.IsInvalid) return null;
            StringBuilder sb = new StringBuilder(1024);
            uint n = GetFinalPathNameByHandleW(h, sb, 1024, 0);
            return n > 0 && n < 1024 ? Norma(sb.ToString()) : null;
        }
    }

    /// `enlace` → `destino`, y comprobado escribiendo a través de él. Lanza si no se puede.
    public static void Enlazar(string enlace, string destino)
    {
        if (EsEnlace(enlace))
        {
            string va = DestinoDe(enlace);
            if (va != null && Igual(va, destino)) return;
            Borrado.Arbol(enlace, null);                                  // (un enlace: se quita él, nunca lo que hay al otro lado)
        }
        else if (Directory.Exists(enlace) && Directory.GetFileSystemEntries(enlace).Length == 0) Directory.Delete(enlace);
        if (Borrado.Existe(enlace)) throw new Exception(enlace + " sigue teniendo archivos");
        Directory.CreateDirectory(Path.GetDirectoryName(enlace));
        ProcessStartInfo psi = new ProcessStartInfo("cmd.exe", "/c mklink /J \"" + enlace + "\" \"" + destino + "\"");
        psi.CreateNoWindow = true; psi.UseShellExecute = false; psi.RedirectStandardOutput = true; psi.RedirectStandardError = true;
        using (Process p = Process.Start(psi)) { p.StandardOutput.ReadToEnd(); p.WaitForExit(20000); }
        string prueba = Path.Combine(enlace, ".enlace_" + Guid.NewGuid().ToString("N").Substring(0, 6));
        File.WriteAllText(prueba, "x");
        bool llego = File.Exists(Path.Combine(destino, Path.GetFileName(prueba)));
        File.Delete(prueba);
        if (!llego) throw new Exception("el enlace " + enlace + " no lleva a " + destino);
    }

    // ---- mudanza ------------------------------------------------------------------------
    /// (archivos, bytes) de una carpeta, sin seguir enlaces a carpetas.
    public static void Contar(string dir, ref long archivos, ref long bytes)
    {
        foreach (FileSystemInfo f in new DirectoryInfo(Borrado.Largo(dir)).EnumerateFileSystemInfos())
        {
            if ((f.Attributes & FileAttributes.Directory) != 0)
            {
                if ((f.Attributes & FileAttributes.ReparsePoint) == 0) Contar(f.FullName, ref archivos, ref bytes);
            }
            else { archivos++; if ((f.Attributes & FileAttributes.ReparsePoint) == 0) bytes += ((FileInfo)f).Length; }
        }
    }

    public static long Bytes(string dir)
    {
        long a = 0, b = 0;
        try { if (Directory.Exists(dir)) Contar(DestinoDe(dir) ?? dir, ref a, ref b); } catch { }
        return b;
    }

    /// Lleva `origen` a `destino` y no borra nada hasta comprobar que llegó entero. Si `origen` era un enlace, lleva lo que había al otro lado.
    public static void Mudar(string origen, string destino, Action<string, int> avisa, Action<string> log)
    {
        string real = DestinoDe(origen);
        if (real != null && Igual(real, destino)) return;                  // ya está
        if (EsEnlace(origen))
        {
            Borrado.Arbol(origen, log);
            if (real == null) { Directory.CreateDirectory(destino); return; }
            origen = real;
        }
        // una mudanza que se cortó (se fue la luz): lo apartado vuelve a su sitio y se empieza de nuevo
        string apartado = origen + ".mudando";
        if (!Directory.Exists(origen) && Directory.Exists(apartado)) Directory.Move(apartado, origen);
        if (!Directory.Exists(origen) || Directory.GetFileSystemEntries(origen).Length == 0) { Directory.CreateDirectory(destino); return; }
        if (Directory.Exists(destino))
        {
            if (Directory.GetFileSystemEntries(destino).Length == 0) Directory.Delete(destino);
            else
            {
                // lo que ya hubiera en la carpeta elegida (una instalación anterior) no se mezcla ni se pierde: se aparta
                string aparte = destino + " (antes del " + DateTime.Now.ToString("yyyy-MM-dd HH.mm.ss") + ")";
                Directory.Move(destino, aparte);
                if (log != null) log("Ya había una carpeta " + destino + ": la aparté en " + aparte);
            }
        }
        Directory.CreateDirectory(Path.GetDirectoryName(destino));
        if (log != null) log("Mudando " + origen + " -> " + destino);
        if (MismoDisco(origen, destino)) { Directory.Move(origen, destino); return; }
        // todo o nada: Windows no deja renombrar una carpeta con algo abierto dentro, así que esto falla AQUÍ, sin haber tocado nada. (Copiar y luego
        // borrar dejaba el original a medias si otro programa tenía un archivo del motor abierto)
        if (Directory.Exists(apartado)) Borrado.Arbol(apartado, log);
        Directory.Move(origen, apartado);
        long n0 = 0, b0 = 0, n1 = 0, b1 = 0;
        int codigo = -1;
        try
        {
        Contar(apartado, ref n0, ref b0);
        long libre0 = Instalacion.LibreEn(destino);
        ProcessStartInfo psi = new ProcessStartInfo("robocopy.exe", "\"" + apartado + "\" \"" + destino + "\" /E /SL /SJ /COPY:DAT /DCOPY:DAT /R:3 /W:2 /MT:8 /NFL /NDL /NJH /NJS /NP");
        psi.CreateNoWindow = true; psi.UseShellExecute = false;
        using (Process p = Process.Start(psi))
        {
            while (!p.WaitForExit(700))
            {
                long va = Math.Max(0, Math.Min(b0, libre0 - Instalacion.LibreEn(destino)));
                if (avisa != null) avisa(string.Format("{0:N1} de {1:N1} GB", va / 1073741824.0, b0 / 1073741824.0), b0 > 0 ? (int)(100 * va / b0) : 0);
            }
            codigo = p.ExitCode;
        }
        Contar(destino, ref n1, ref b1);
        if (codigo >= 8 || n1 != n0 || b1 != b0) throw new Exception(string.Format("no se copió entero (robocopy {0}; {1} de {2} archivos)", codigo, n1, n0));
        }
        catch
        {
            Borrado.Arbol(destino, log);                                  // la copia a medias fuera, y el original de vuelta a su sitio
            Directory.Move(apartado, origen);
            throw;
        }
        if (!Borrado.Arbol(apartado, log) && log != null) log("Quedaron restos en " + apartado);
    }

    public static void EscribirMarca()
    {
        foreach (string d in new string[] { Motores, Modelos, Datos, Temp }) Directory.CreateDirectory(d);
        File.WriteAllText(Path.Combine(Base, Marca), "{\"programa\": \"CineCaptions\", \"version\": \"" + Programa.Version + "\"}\r\n", new UTF8Encoding(false));
    }
}

// ---------------------------------------------------------------------------
// Borrado a fondo: rutas largas (PyTorch las tiene), solo lectura, enlaces, procesos que sostienen archivos, y lo que no se pueda borrar ahora
// se deja programado para el proximo inicio de sesion (RunOnce de HKCU, sin administrador).
static class Borrado
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct WIN32_FIND_DATA
    {
        public uint dwFileAttributes;
        public System.Runtime.InteropServices.ComTypes.FILETIME ftCreationTime, ftLastAccessTime, ftLastWriteTime;
        public uint nFileSizeHigh, nFileSizeLow, dwReserved0, dwReserved1;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string cFileName;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 14)] public string cAlternateFileName;
    }
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern IntPtr FindFirstFileW(string nombre, out WIN32_FIND_DATA datos);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool FindNextFileW(IntPtr h, out WIN32_FIND_DATA datos);
    [DllImport("kernel32.dll")] static extern bool FindClose(IntPtr h);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool DeleteFileW(string n);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool RemoveDirectoryW(string n);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool SetFileAttributesW(string n, uint a);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern uint GetFileAttributesW(string n);
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr OpenProcess(uint acceso, bool heredar, int pid);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool QueryFullProcessImageNameW(IntPtr h, int flags, StringBuilder sb, ref int tam);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    [DllImport("user32.dll", SetLastError = true)] static extern IntPtr SendMessageTimeout(IntPtr hWnd, uint msg, IntPtr wParam, IntPtr lParam, uint flags, uint timeout, out IntPtr resultado);

    const uint INVALIDO = 0xFFFFFFFF, DIRECTORIO = 0x10, ENLACE = 0x400;

    // \\?\ delante: sin el limite de 260 caracteres
    public static string Largo(string p)
    {
        if (p.StartsWith(@"\\?\")) return p;
        if (p.StartsWith(@"\\")) return @"\\?\UNC\" + p.Substring(2);
        return @"\\?\" + p;
    }

    public static bool Existe(string ruta) { return GetFileAttributesW(Largo(ruta.TrimEnd('\\'))) != INVALIDO; }

    /// Borra un archivo o una carpeta entera. Devuelve true si ya no existe.
    public static bool Arbol(string ruta, Action<string> log)
    {
        string r = Largo(ruta.TrimEnd('\\'));
        uint a = GetFileAttributesW(r);
        if (a == INVALIDO) return true;
        if ((a & DIRECTORIO) == 0) return UnArchivo(r, log);
        if ((a & ENLACE) != 0) return Quitar(r, true, log);              // un enlace/junction: se quita el enlace, nunca su contenido
        for (int vuelta = 0; vuelta < 3; vuelta++)
        {
            Contenido(r, log);
            if (Quitar(r, true, log)) return true;
            Thread.Sleep(500);
        }
        if (GetFileAttributesW(r) == INVALIDO) return true;
        try                                                              // ultimo recurso: el propio Windows
        {
            ProcessStartInfo psi = new ProcessStartInfo("cmd.exe", "/c rd /s /q \"" + r + "\"");
            psi.CreateNoWindow = true; psi.UseShellExecute = false;
            Process p = Process.Start(psi);
            p.WaitForExit(120000);
        }
        catch { }
        return GetFileAttributesW(r) == INVALIDO;
    }

    static void Contenido(string r, Action<string> log)
    {
        List<string> carpetas = new List<string>(), archivos = new List<string>(), enlaces = new List<string>();
        WIN32_FIND_DATA d;
        IntPtr h = FindFirstFileW(r + @"\*", out d);
        if (h == new IntPtr(-1)) return;
        try
        {
            do
            {
                if (d.cFileName == "." || d.cFileName == "..") continue;
                string completa = r + "\\" + d.cFileName;
                if ((d.dwFileAttributes & DIRECTORIO) != 0) { if ((d.dwFileAttributes & ENLACE) != 0) enlaces.Add(completa); else carpetas.Add(completa); }
                else archivos.Add(completa);
            } while (FindNextFileW(h, out d));
        }
        finally { FindClose(h); }
        foreach (string f in archivos) UnArchivo(f, log);
        foreach (string e in enlaces) Quitar(e, true, log);
        foreach (string c in carpetas) { Contenido(c, log); Quitar(c, true, log); }
    }

    static bool UnArchivo(string r, Action<string> log)
    {
        for (int i = 0; i < 4; i++)
        {
            SetFileAttributesW(r, 0x80);                                   // quita solo-lectura / oculto / sistema
            if (DeleteFileW(r)) return true;
            if (GetFileAttributesW(r) == INVALIDO) return true;
            int err = Marshal.GetLastWin32Error();
            if (i == 3 && log != null) log("No pude borrar " + r.Replace(@"\\?\", "") + " (error " + err + ")");
            Thread.Sleep(300);
        }
        return false;
    }

    static bool Quitar(string r, bool dir, Action<string> log)
    {
        for (int i = 0; i < 3; i++)
        {
            SetFileAttributesW(r, 0x80);
            if (RemoveDirectoryW(r) || GetFileAttributesW(r) == INVALIDO) return true;
            Thread.Sleep(250);
        }
        return false;
    }

    // ---- procesos ------------------------------------------------------------------------
    public static string RutaDe(Process p)
    {
        IntPtr h = IntPtr.Zero;
        try
        {
            h = OpenProcess(0x1000, false, p.Id);                         // PROCESS_QUERY_LIMITED_INFORMATION
            if (h == IntPtr.Zero) return null;
            StringBuilder sb = new StringBuilder(1024);
            int tam = sb.Capacity;
            return QueryFullProcessImageNameW(h, 0, sb, ref tam) ? sb.ToString() : null;
        }
        catch { return null; }
        finally { if (h != IntPtr.Zero) CloseHandle(h); }
    }

    /// Cierra todo proceso cuyo ejecutable viva dentro de esas carpetas (el programa, sus motores de voz / IA, lo que sostenga archivos). Devuelve cuantos.
    public static int CerrarEn(List<string> carpetas, Action<string> log, string excepto)
    {
        int n = 0;
        int yo = Process.GetCurrentProcess().Id;
        foreach (Process p in Process.GetProcesses())
        {
            try
            {
                if (p.Id == yo) continue;
                string ruta = RutaDe(p);
                if (ruta == null) continue;
                if (excepto != null && string.Equals(ruta, excepto, StringComparison.OrdinalIgnoreCase)) continue;
                bool nuestro = false;
                foreach (string c in carpetas) if (Programa.DentroDe(ruta, c)) { nuestro = true; break; }
                if (!nuestro) continue;
                if (log != null) log("Cerrando " + p.ProcessName + " (pid " + p.Id + ") de " + Path.GetDirectoryName(ruta));
                try { p.Kill(); p.WaitForExit(6000); n++; } catch (Exception ex) { if (log != null) log("No pude cerrar pid " + p.Id + ": " + ex.Message); }
            }
            catch { }
            finally { try { p.Dispose(); } catch { } }
        }
        return n;
    }

    /// Los programas que siguen abiertos desde esa carpeta, por su nombre (los que ni Kill cierra).
    public static List<string> SiguenEn(string carpeta)
    {
        List<string> l = new List<string>();
        int yo = Process.GetCurrentProcess().Id;
        foreach (Process p in Process.GetProcesses())
        {
            try { string r = p.Id == yo ? null : RutaDe(p); if (r != null && Programa.DentroDe(r, carpeta) && !l.Contains(p.ProcessName)) l.Add(p.ProcessName); }
            catch { }
            finally { try { p.Dispose(); } catch { } }
        }
        return l;
    }

    // ---- lo que no se pudo borrar ahora: al proximo inicio de sesion ----------------------
    public static bool ProgramarBorrado(List<string> rutas, Action<string> log)
    {
        if (rutas.Count == 0) return true;
        try
        {
            StringBuilder sb = new StringBuilder("cmd.exe /c ");
            for (int i = 0; i < rutas.Count; i++)
            {
                string r = rutas[i].TrimEnd('\\');
                if (i > 0) sb.Append(" & ");
                sb.Append("(rd /s /q \"" + r + "\" 2>nul & del /f /q \"" + r + "\" 2>nul)");
            }
            using (RegistryKey k = Sitio.RaizRegistro().CreateSubKey(@"Software\Microsoft\Windows\CurrentVersion\RunOnce"))
                k.SetValue("CineCapsLimpieza", sb.ToString());
            if (log != null) log("Quedaron " + rutas.Count + " elemento/s en uso: se borrarán solos al iniciar sesión de nuevo.");
            return true;
        }
        catch (Exception ex) { if (log != null) log("No pude programar el borrado: " + ex.Message); return false; }
    }

    // ---- registro de Windows: lo que el propio Windows apunta de un .exe ---------------------------
    static readonly string[] ClavesRastros = new string[] {
        @"Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Compatibility Assistant\Store",
        @"Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers",
        @"Software\Classes\Local Settings\Software\Microsoft\Windows\Shell\MuiCache",
        @"Software\Microsoft\Windows\ShellNoRoam\MUICache",
        @"Software\Microsoft\Windows\CurrentVersion\Explorer\FeatureUsage\AppSwitched",
        @"Software\Microsoft\Windows\CurrentVersion\Explorer\FeatureUsage\AppLaunch",
        @"Software\Microsoft\Windows\CurrentVersion\Search\JumplistData",
        @"Software\Microsoft\Windows\CurrentVersion\RunOnce",
        @"Software\Microsoft\Windows\CurrentVersion\Run"
    };

    /// Quita las entradas cuyo nombre o valor apunta a esas carpetas / archivos, y las claves propias de nuestros .exe. Devuelve cuantas.
    public static int LimpiarRastros(List<string> prefijos, Action<string> log)
    {
        int n = 0;
        RegistryKey raiz = Sitio.RaizRegistro();
        foreach (string clave in ClavesRastros)
        {
            try
            {
                using (RegistryKey k = raiz.OpenSubKey(clave, true))
                {
                    if (k == null) continue;
                    foreach (string nombre in k.GetValueNames())
                    {
                        if (nombre == "CineCapsLimpieza") continue;           // la limpieza programada se queda hasta que corra
                        string dato = "";
                        try { object v = k.GetValue(nombre); dato = v == null ? "" : (v is string[] ? string.Join(" ", (string[])v) : v.ToString()); } catch { }
                        bool es = false;
                        foreach (string p in prefijos)
                            if (p.Length > 3 && (nombre.IndexOf(p, StringComparison.OrdinalIgnoreCase) >= 0 || dato.IndexOf(p, StringComparison.OrdinalIgnoreCase) >= 0)) { es = true; break; }
                        if (es) { try { k.DeleteValue(nombre, false); n++; if (log != null) log("Registro: quitado " + clave + "\\" + nombre); } catch { } }
                    }
                }
            }
            catch { }
        }
        foreach (string clave in new string[] { @"Software\Classes\Applications\CineCaptions.exe", @"Software\Classes\Applications\Desinstalar.exe" })
        {
            try
            {
                using (RegistryKey k = raiz.OpenSubKey(clave))
                {
                    if (k == null) continue;
                    object abrir = null;
                    try { using (RegistryKey c = k.OpenSubKey(@"shell\open\command")) { if (c != null) abrir = c.GetValue(""); } } catch { }
                    bool nuestro = abrir == null;                            // sin comando: es solo la marca de «abrir con»
                    if (!nuestro) foreach (string p in prefijos) if (abrir.ToString().IndexOf(p, StringComparison.OrdinalIgnoreCase) >= 0) nuestro = true;
                    if (!nuestro) continue;
                }
                raiz.DeleteSubKeyTree(clave, false); n++;
                if (log != null) log("Registro: quitada la clave " + clave);
            }
            catch { }
        }
        return n;
    }

    public static void AvisarFuentes()
    {
        try { IntPtr r; SendMessageTimeout(new IntPtr(0xFFFF), 0x1D, IntPtr.Zero, IntPtr.Zero, 2, 1500, out r); } catch { }       // WM_FONTCHANGE
    }
}

// ---------------------------------------------------------------------------
class Opciones
{
    public bool Desinstalar, Silencioso, SinModelo, SinEscritorio, NoAbrir, SinAccesos, SinLimpiar, YaReubicado, Empezar;
    public bool BorrarDatos, BorrarModelos;      // al desinstalar: tambien tus datos / licencia y los modelos descargados (/borrardatos /borrarmodelos /todo)
    public string Dir;
    public string Base;                          // v6.13: la carpeta elegida para TODO (Dir = Base\Programa); null = instalacion de las de antes
    public bool Elegida;                         // la persona (o /base) acaba de elegirla
    public string NivelIA;                       // v6.14: ligero, recomendado o todo (PlanIA); null = no se ha dicho
    public string DirAnterior;                   // donde estaba el programa segun el registro

    /// Todo dentro de `b`.
    public void PonerBase(string b)
    {
        Base = b; Elegida = true;
        Ubicacion.Base = b;
        Dir = Ubicacion.Programa_;
    }

    public static Opciones Leer(string[] args)
    {
        Opciones o = new Opciones();
        o.Dir = null;
        string laBase = null;
        foreach (string a0 in args)
        {
            string a = a0.Trim();
            string l = a.ToLowerInvariant().TrimStart('/', '-');
            if (l == "desinstalar" || l == "uninstall") o.Desinstalar = true;
            else if (l == "silencioso" || l == "silent" || l == "s") o.Silencioso = true;
            else if (l == "sinmodelo") o.SinModelo = true;
            else if (l == "sinescritorio") o.SinEscritorio = true;
            else if (l == "noabrir") o.NoAbrir = true;
            else if (l == "sinaccesos") o.SinAccesos = true;
            else if (l == "sinlimpiar") o.SinLimpiar = true;
            else if (l == "reubicado") o.YaReubicado = true;
            else if (l == "empezar") o.Empezar = true;
            else if (l == "borrardatos") o.BorrarDatos = true;
            else if (l == "borrarmodelos") o.BorrarModelos = true;
            else if (l == "todo") { o.BorrarDatos = true; o.BorrarModelos = true; }
            else if (l == "ia=ligero" || l == "ia=recomendado" || l == "ia=todo") o.NivelIA = l.Substring(3);
            else if (l.StartsWith("dir=")) o.Dir = a.Substring(a.IndexOf('=') + 1).Trim().Trim('"');
            else if (l.StartsWith("base=")) laBase = a.Substring(a.IndexOf('=') + 1).Trim().Trim('"');
        }
        string reg = Registro.LeerHKCU(Programa.ClaveDesinstalar, "InstallLocation");
        if (!string.IsNullOrEmpty(reg) && File.Exists(Path.Combine(reg, Programa.ExePrograma))) o.DirAnterior = reg.TrimEnd('\\');
        if (string.IsNullOrEmpty(o.Dir))
        {
            if (o.Desinstalar)
            {
                // Desinstalar.exe vive en la carpeta instalada; si no, la que diga el registro
                string propia = Path.GetDirectoryName(Application.ExecutablePath);
                if (File.Exists(Path.Combine(propia, Programa.ExePrograma))) o.Dir = propia;
                else if (!string.IsNullOrEmpty(reg)) o.Dir = reg;
                else o.Dir = Ubicacion.PorDefecto();
            }
            else if (o.DirAnterior != null) o.Dir = o.DirAnterior;       // v6.13: se actualiza DONDE ESTA (antes, siempre la carpeta por defecto: a quien lo
        }                                                                // tenia en otro disco la actualizacion automatica le ponia otra copia en C:)
        if (!string.IsNullOrEmpty(o.Dir))
        {
            o.Base = Ubicacion.BaseDe(o.Dir);
            Ubicacion.Base = o.Base;
        }
        if (!string.IsNullOrEmpty(laBase)) o.PonerBase(Ubicacion.Elegida(laBase));
        else if (string.IsNullOrEmpty(o.Dir))
        {
            o.PonerBase(Ubicacion.PorDefecto());                         // la primera vez: carpeta unica, y la ventana pregunta cual
            o.Elegida = false;
        }
        return o;
    }

    // v5.34: TODAS las opciones que entiende Leer (antes se perdían /sinmodelo /sinescritorio /noabrir /sinlimpiar al relanzarse)
    public string ComoArgumentos()
    {
        StringBuilder sb = new StringBuilder();
        if (Desinstalar) sb.Append(" /desinstalar");
        if (Silencioso) sb.Append(" /silencioso");
        if (SinModelo) sb.Append(" /sinmodelo");
        if (SinEscritorio) sb.Append(" /sinescritorio");
        if (NoAbrir) sb.Append(" /noabrir");
        if (SinAccesos) sb.Append(" /sinaccesos");
        if (SinLimpiar) sb.Append(" /sinlimpiar");
        if (Empezar) sb.Append(" /empezar");
        if (BorrarDatos) sb.Append(" /borrardatos");
        if (BorrarModelos) sb.Append(" /borrarmodelos");
        if (NivelIA != null) sb.Append(" /ia=" + NivelIA);
        if (Elegida && Base != null) sb.Append(" \"/base=" + Base + "\"");
        else sb.Append(" \"/dir=" + Dir + "\"");
        return sb.ToString().Trim();
    }
}

// ---------------------------------------------------------------------------
static class Registro
{
    static readonly object cerrojo = new object();
    static string ruta;
    public static bool EnTemp;          // al desinstalar: el log va a %TEMP% (y se borra al terminar bien)

    public static string Ruta
    {
        get
        {
            if (ruta == null)
            {
                string d;
                try
                {
                    if (EnTemp || (Ubicacion.Base != null && !Borrado.Existe(Sitio.DatosUsuario))) d = Sitio.Temp;      // (v6.13: sin crear ~\DaVinciSubtitles antes de enlazarla)
                    else
                    {
                        d = Path.Combine(Sitio.DatosUsuario, "instalador");
                        Directory.CreateDirectory(d);
                    }
                }
                catch { d = Path.GetTempPath(); }
                ruta = Path.Combine(d, (EnTemp ? "cinecaptions_desinstalar_" : "instalador_") + DateTime.Now.ToString("yyyyMMdd_HHmmss") + ".log");
            }
            return ruta;
        }
    }

    /// v6.13: con la carpeta de datos ya en su sitio, el registro que empezo en temporales sigue en ella.
    public static void Mudar()
    {
        lock (cerrojo)
        {
            try
            {
                string d = Path.Combine(Sitio.DatosUsuario, "instalador");
                Directory.CreateDirectory(d);
                string nueva = Path.Combine(d, Path.GetFileName(Ruta));
                if (!File.Exists(nueva) && File.Exists(Ruta)) { File.Copy(Ruta, nueva); File.Delete(Ruta); }
                ruta = nueva;
            }
            catch { }
        }
    }

    /// Borra el archivo de registro (cuando todo salio bien y no debe quedar ni el log).
    public static void Borrar()
    {
        lock (cerrojo)
        {
            try { if (ruta != null && File.Exists(ruta)) File.Delete(ruta); } catch { }
        }
    }

    public static void Escribir(string texto)
    {
        lock (cerrojo)
        {
            try { File.AppendAllText(Ruta, DateTime.Now.ToString("HH:mm:ss") + "  " + texto + Environment.NewLine, Encoding.UTF8); }
            catch { }
        }
    }

    public static string LeerHKCU(string clave, string valor)
    {
        try
        {
            using (RegistryKey k = Sitio.RaizRegistro().OpenSubKey(clave))
            {
                if (k == null) return null;
                object v = k.GetValue(valor);
                return v == null ? null : v.ToString();
            }
        }
        catch { return null; }
    }
}

// ---------------------------------------------------------------------------
// El zip pegado al final del .exe
static class Paquete
{
    const string Firma = "CINECAP1";

    sealed class Tramo : Stream
    {
        readonly Stream s; readonly long ini, largo; long pos;
        public Tramo(Stream s, long ini, long largo) { this.s = s; this.ini = ini; this.largo = largo; }
        public override bool CanRead { get { return true; } }
        public override bool CanSeek { get { return true; } }
        public override bool CanWrite { get { return false; } }
        public override long Length { get { return largo; } }
        public override long Position { get { return pos; } set { pos = value; } }
        public override int Read(byte[] b, int o, int n)
        {
            long resto = largo - pos;
            if (resto <= 0) return 0;
            if (n > resto) n = (int)resto;
            s.Position = ini + pos;
            int r = s.Read(b, o, n);
            pos += r;
            return r;
        }
        public override long Seek(long o, SeekOrigin origen)
        {
            if (origen == SeekOrigin.Begin) pos = o; else if (origen == SeekOrigin.Current) pos += o; else pos = largo + o;
            return pos;
        }
        public override void Flush() { }
        public override void SetLength(long v) { throw new NotSupportedException(); }
        public override void Write(byte[] b, int o, int n) { throw new NotSupportedException(); }
    }

    public static bool Existe(string exe)
    {
        try
        {
            using (FileStream fs = new FileStream(exe, FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                if (fs.Length < 16) return false;
                byte[] pie = new byte[16];
                fs.Seek(-16, SeekOrigin.End);
                fs.Read(pie, 0, 16);
                return Encoding.ASCII.GetString(pie, 8, 8) == Firma;
            }
        }
        catch { return false; }
    }

    public static ZipArchive Abrir(FileStream fs)
    {
        byte[] pie = new byte[16];
        fs.Seek(-16, SeekOrigin.End);
        fs.Read(pie, 0, 16);
        if (Encoding.ASCII.GetString(pie, 8, 8) != Firma) throw new Exception("El instalador está incompleto. Descárgalo de nuevo.");
        long ini = BitConverter.ToInt64(pie, 0);
        return new ZipArchive(new Tramo(fs, ini, fs.Length - 16 - ini), ZipArchiveMode.Read);
    }
}

// ---------------------------------------------------------------------------
enum EstadoPaso { Pendiente, EnCurso, Hecho, Aviso, Error, Omitido }

class Paso
{
    public string Titulo;              // en la lista de PASOS (corto)
    public string Accion;              // titulo grande de la derecha mientras corre ("Copiando el programa...")
    public string Detalle = "";
    public EstadoPaso Estado = EstadoPaso.Pendiente;
    public int Progreso = -1;          // 0-100 dentro del paso, -1 = sin dato
    public double Peso = 1;            // cuanto pesa en la barra general
    public Paso(string t, string accion, double peso) { Titulo = t; Accion = accion; Peso = peso; }
}

// ---------------------------------------------------------------------------
// La instalacion / desinstalacion en si. Corre en un hilo; avisa a la ventana por eventos.
class Instalacion
{
    readonly Opciones op;
    readonly Ventana ventana;
    public readonly List<Paso> Pasos = new List<Paso>();
    public bool HuboError, HuboAviso;
    public string Resumen = "";
    public readonly List<string> Avisos = new List<string>();
    volatile Process tareaActual;
    volatile bool omitirModelo;

    Paso pPreparar, pUbicacion, pCopiar, pEquipo, pMotorCompat, pVerificar, pScripts, pFuentes, pModelo, pMotorIA, pAccesos;
    Paso dCerrar, dLicencia, dScripts, dFuentes, dAccesos, dArchivos, dDatos, dRastros;

    public bool DescargarModelo = true, AccesoEscritorio = true;

    public Instalacion(Opciones op, Ventana v)
    {
        this.op = op;
        ventana = v;
        DescargarModelo = !op.SinModelo;
        AccesoEscritorio = !op.SinEscritorio;
        if (op.Desinstalar)
        {
            dCerrar = Nuevo("Cerrar el programa y sus motores", "Cerrando el programa", 1);
            dLicencia = Nuevo("Liberar la licencia de este equipo", "Liberando la licencia", 1);
            dScripts = Nuevo("Scripts del menú de DaVinci Resolve", "Quitando los scripts de Resolve", 1);
            dFuentes = Nuevo("Tipografías de las plantillas", "Quitando tipografías", 1);
            dAccesos = Nuevo("Accesos directos y registro", "Quitando accesos directos", 1);
            dArchivos = Nuevo("Programa y motor de voz e IA", "Borrando el programa", 4);
            dDatos = Nuevo("Tus datos y modelos descargados", "Borrando datos y modelos", 4);
            dRastros = Nuevo("Rastros y comprobación final", "Comprobando que no quede nada", 1);
        }
        else
        {
            pPreparar = Nuevo("Preparar el equipo", "Preparando el equipo", 1);
            if (op.Base != null) pUbicacion = Nuevo("Una sola carpeta para todo", "Preparando tu carpeta", 3);
            pCopiar = Nuevo("Programa CineCaptions", "Copiando el programa", 10);
            pEquipo = Nuevo("Tu equipo", "Poniendo al día tu equipo", 2);
            pMotorCompat = Nuevo("Motor compatible con Whisper y traducción", "Instalando el motor de voz", 8);
            pVerificar = Nuevo("Comprobar que funciona en este equipo", "Comprobando que funciona", 2);
            pScripts = Nuevo("Scripts de DaVinci Resolve", "Conectando con DaVinci Resolve", 1);
            pFuentes = Nuevo("Tipografías de las plantillas", "Instalando tipografías", 1);
            pModelo = Nuevo("Voz de respaldo: Whisper turbo (1,6 GB)", "Descargando la voz", 8);
            pMotorIA = Nuevo("Voz e IA: Qwen3-ASR + Gemma 4 E4B (4-30 GB)", "Instalando la voz y la IA", op.NivelIA == "ligero" ? 1 : op.NivelIA == "todo" ? 34 : 20);
            pAccesos = Nuevo("Accesos directos", "Creando accesos directos", 1);
        }
    }

    Paso Nuevo(string t, string accion, double peso) { Paso p = new Paso(t, accion, peso); Pasos.Add(p); return p; }

    // ---- avisos a la ventana -------------------------------------------------
    // v5.72: «Tu equipo» corre en otro hilo a la vez que el motor: el registro y los avisos van con candado
    readonly object candado = new object();
    void Cambio(Paso p) { if (ventana != null) ventana.PasoCambiado(p); }
    void Log(string texto)
    {
        lock (candado) Registro.Escribir(texto);
        if (ventana != null) ventana.AgregarLog(texto);
    }
    void Empezar(Paso p, string detalle) { p.Estado = EstadoPaso.EnCurso; p.Detalle = detalle; p.Progreso = -1; Log(">> " + p.Titulo); Cambio(p); }
    void Detalle(Paso p, string detalle, int pct) { p.Detalle = detalle; p.Progreso = pct; Cambio(p); }
    void Terminar(Paso p, EstadoPaso e, string detalle)
    {
        if (p.Estado == EstadoPaso.Pendiente) Log(">> " + p.Titulo);
        p.Estado = e; p.Detalle = detalle; p.Progreso = 100;
        lock (candado)
        {
            if (e == EstadoPaso.Error) HuboError = true;
            if (e == EstadoPaso.Aviso) { HuboAviso = true; Avisos.Add(p.Titulo + ": " + detalle); }
            if (e == EstadoPaso.Error) Avisos.Add(p.Titulo + ": " + detalle);
        }
        Log("   " + e + ": " + detalle);
        Cambio(p);
    }

    public string ExeInstalado { get { return Path.Combine(op.Dir, Programa.ExePrograma); } }
    public bool DescargandoModelo { get { return (pMotorCompat != null && pMotorCompat.Estado == EstadoPaso.EnCurso) || (pModelo != null && pModelo.Estado == EstadoPaso.EnCurso) || (pMotorIA != null && pMotorIA.Estado == EstadoPaso.EnCurso); } }

    public void OmitirDescarga()
    {
        omitirModelo = true;
        Process t = tareaActual;
        try { if (t != null && !t.HasExited) t.Kill(); } catch { }
    }

    // ==========================================================================
    public void Correr()
    {
        Log("=== " + (op.Desinstalar ? "Desinstalacion" : "Instalacion") + " de " + Programa.Nombre + " " + Programa.Version + " ===");
        Log("Carpeta: " + op.Dir + " | Windows " + Environment.OSVersion.Version + " (compilacion " + Programa.BuildDeWindows() + ")" +
            (Programa.MaquinaNativa() == 0xAA64 ? " ARM64 (x64 emulado)" : Environment.Is64BitOperatingSystem ? " x64" : " x86"));
        try
        {
            if (op.Desinstalar) Desinstalar(); else Instalar();
        }
        catch (Exception ex)
        {
            HuboError = true;
            Log("ERROR: " + ex);
            foreach (Paso p in Pasos)
                if (p.Estado == EstadoPaso.EnCurso) Terminar(p, EstadoPaso.Error, ex.Message);
            Resumen = ex.Message;
        }
        Log("=== Fin: " + (HuboError ? "con errores" : HuboAviso ? "con avisos" : "OK") + " ===");
    }

    // ==========================================================================
    void Instalar()
    {
        // 1) equipo ---------------------------------------------------------------
        Empezar(pPreparar, "Revisando Windows y el espacio libre");
        if (!Environment.Is64BitOperatingSystem)
            throw new Exception("CineCaptions necesita Windows 10 u 11 de 64 bits.");
        long tamPrograma = 0;
        int relMasLarga = 0;
        using (FileStream fs = new FileStream(Application.ExecutablePath, FileMode.Open, FileAccess.Read, FileShare.Read))
        using (ZipArchive zip = Paquete.Abrir(fs))
            foreach (ZipArchiveEntry e in zip.Entries)
            {
                tamPrograma += e.Length;
                if (e.FullName.StartsWith("programa/")) relMasLarga = Math.Max(relMasLarga, e.FullName.Length - "programa/".Length);
            }
        // v5.34: el instalador copia con rutas largas, pero el programa (Python, Chrome de Remotion) solo abre sus archivos de más de 259
        // caracteres si Windows tiene activadas las rutas largas: si no, se dice ANTES de copiar, con la carpeta más larga que cabe.
        string carpeta = Path.GetFullPath(op.Dir).TrimEnd('\\');
        int rutaMasLarga = carpeta.Length + 1 + relMasLarga;
        if (rutaMasLarga > 259 && !RutasLargasDeWindows())
            throw new Exception(string.Format("La carpeta de instalación es demasiado larga ({0} caracteres): algunos archivos del programa quedarían con rutas de " +
                                              "{1} caracteres y Windows solo admite 259. Elige una carpeta de {2} caracteres como mucho (por ejemplo C:\\CineCaptions).",
                                              carpeta.Length, rutaMasLarga, 259 - 1 - relMasLarga));
        long libre = EspacioLibre(op.Dir);
        long margen = 200L * 1024 * 1024;
        if (libre >= 0 && libre < tamPrograma + margen)
            throw new Exception(string.Format("No hay espacio suficiente en el disco: hacen falta {0:N0} MB y quedan {1:N0} MB libres.",
                                              (tamPrograma + margen) / 1048576, libre / 1048576));
        if (DescargarModelo && ModeloYaDescargado())
        {
            DescargarModelo = false;
            pModelo.Titulo = "Modelo de voz (Whisper)";
        }
        if (DescargarModelo && libre >= 0 && libre < tamPrograma + margen + 1700L * 1048576)
        {
            DescargarModelo = false;
            Avisos.Add("No hay espacio para descargar ahora el modelo de voz (1,5 GB): se descargará la primera vez que transcribas.");
        }
        Detalle(pPreparar, "Cerrando CineCaptions si estaba abierto", -1);
        int cerrados = CerrarPrograma();
        string notas = cerrados > 0 ? "Se cerró el programa que estaba abierto. " : "";
        Terminar(pPreparar, EstadoPaso.Hecho, (notas + string.Format("Windows de 64 bits, {0:N1} GB libres.", libre / 1073741824.0)).Trim());

        // 1b) v6.13: la carpeta elegida: datos, motores y modelos, dentro ------------------
        if (pUbicacion != null) PrepararUbicacion();

        // 2) copiar -----------------------------------------------------------------
        Empezar(pCopiar, "Abriendo el paquete");
        CopiarPrograma(tamPrograma);
        if (op.Base != null) QuitarProgramaAnterior();

        // 2b) v5.72: tu equipo (tareas_instalador._tarea_equipo): la ficha del hardware y lo que le falta para CineCaptions, puesto al
        // día con las ventanas ocultas: Visual C++ y el driver de la GPU por Windows Update (UNA ventana de permiso de Windows, solo si
        // hace falta y nunca en /silencioso) y la GPU de alto rendimiento. EN PARALELO con el motor compatible (pedido: «que instale y en
        // paralelo actualice»); la autoprueba lo espera, porque las DLL del programa necesitan Visual C++.
        Empezar(pEquipo, "Mirando el procesador, la memoria y la tarjeta gráfica");
        string modoEquipo = op.Silencioso ? "silencioso" : "interactivo";
        Thread hiloEquipo = new Thread(delegate()
        {
            try { Tarea(pEquipo, "equipo", 60 * 60, EstadoPaso.Aviso, modoEquipo, false); }
            catch (Exception ex) { Terminar(pEquipo, EstadoPaso.Aviso, ex.Message); }
        });
        hiloEquipo.IsBackground = true;
        hiloEquipo.Start();

        // 3) motor compatible ----------------------------------------------------------
        // Whisper, Argos y ONNX se ejecutan en su Python 3.14 aislado; el programa/UI usan Python 3.15.3.
        Empezar(pMotorCompat, "Preparando Python 3.14 y sus librerías nativas");
        Tarea(pMotorCompat, "motor_compat", 60 * 60, EstadoPaso.Aviso);

        if (hiloEquipo.IsAlive) Detalle(pVerificar, "Esperando a que termine «Tu equipo» (Visual C++ y el driver)", -1);
        hiloEquipo.Join();

        // 4) autoprueba ---------------------------------------------------------------
        Empezar(pVerificar, "Cargando cada parte del programa");
        Tarea(pVerificar, "verificar", 300, EstadoPaso.Error);

        // 4) scripts de Resolve ---------------------------------------------------------
        Empezar(pScripts, "Buscando DaVinci Resolve");
        Tarea(pScripts, "scripts", 180, EstadoPaso.Aviso);

        // 5) tipografias -------------------------------------------------------------
        Empezar(pFuentes, "Revisando las tipografías");
        Tarea(pFuentes, "fuentes", 300, EstadoPaso.Aviso);

        // 6) modelo de voz -------------------------------------------------------------
        if (DescargarModelo && ModeloYaDescargado()) DescargarModelo = false;             // (v6.13: pudo llegar con la mudanza)
        if (!DescargarModelo)
        {
            if (ModeloYaDescargado()) Terminar(pModelo, EstadoPaso.Hecho, "Ya estaba en este equipo");
            else Terminar(pModelo, EstadoPaso.Omitido, "Se descargará la primera vez que transcribas");
        }
        else
        {
            Empezar(pModelo, "Conectando con huggingface.co");
            if (ventana != null) ventana.MostrarOmitir(true);
            Tarea(pModelo, "modelo", 4 * 3600, EstadoPaso.Aviso, op.NivelIA);
            if (ventana != null) ventana.MostrarOmitir(false);
        }

        // 6b) v5.1: el motor de voz e IA (Qwen3-ASR + IA de texto) -----------------------
        // va en su propio Python 3.14 (lo instala el programa: --tarea motor_ia). Si
        // falla o se omite, CineCaptions funciona igual con Whisper.
        if (op.SinModelo)
        {
            Terminar(pMotorIA, EstadoPaso.Omitido, "Omitido: se instala desde Ajustes > General");
        }
        else if (op.NivelIA == "ligero" && !MotorIAYaInstalado())
        {
            // v6.14: la voz buena y la IA de texto se bajan solas la primera vez que se usen (modelos_ia.al_usar); mientras, Whisper
            Empezar(pMotorIA, "Apuntando lo que queda para después");
            Tarea(pMotorIA, "motor_ia", 120, EstadoPaso.Aviso, "ligero");
        }
        else if (MotorIAYaInstalado())
        {
            // v5.2 (pedido: «que revise si las IAs ya están instaladas y no haga ese paso»)
            // v5.5.8: ya instalado, la tarea solo pone al día las librerías que cambiaron en requisitos_motor_qwen.txt
            // (sin torch ni modelos: segundos); si falla, el motor sigue con las que tenía
            // v5.47: y descarga las IA de texto que falten (Gemma 4 E4B 16 GB + Qwen3-1.7B 4 GB en GPUs de 15 GB o más): con 30 min se cortaba
            pMotorIA.Titulo = "Voz e IA: Qwen3-ASR + Gemma 4 E4B";
            omitirModelo = false;
            Empezar(pMotorIA, "Ya estaba instalado: revisando sus librerías y la IA de texto (Gemma 4 E4B)");
            if (ventana != null) ventana.MostrarOmitir(true);
            Tarea(pMotorIA, "motor_ia", 6 * 3600, EstadoPaso.Aviso, op.NivelIA);
            if (ventana != null) ventana.MostrarOmitir(false);
        }
        else
        {
            omitirModelo = false;
            Empezar(pMotorIA, "Preparando el motor (Python 3.14 + PyTorch)");
            if (ventana != null) ventana.MostrarOmitir(true);
            Tarea(pMotorIA, "motor_ia", 6 * 3600, EstadoPaso.Aviso, op.NivelIA);
            if (ventana != null) ventana.MostrarOmitir(false);
        }

        // 7) accesos directos, desinstalador, limpieza ------------------------------------
        Empezar(pAccesos, "Menú Inicio");
        if (op.SinAccesos)
        {
            Terminar(pAccesos, EstadoPaso.Omitido, "Omitido (/sinaccesos)");
        }
        else
        {
            List<string> hechos = new List<string>();
            string exe = ExeInstalado;
            string menu = Sitio.MenuInicio;
            CrearAcceso(Path.Combine(menu, Programa.Nombre + ".lnk"), exe, op.Dir);
            hechos.Add("Menú Inicio");
            BorrarCarpetaSiExiste(Path.Combine(menu, Programa.Nombre));        // la del Setup original (subcarpeta)
            string esc = Path.Combine(Sitio.Escritorio, Programa.Nombre + ".lnk");
            if (AccesoEscritorio) { CrearAcceso(esc, exe, op.Dir); hechos.Add("Escritorio"); }
            else if (File.Exists(esc) && ApuntaAInstalacionVieja(esc)) BorrarArchivo(esc);
            Detalle(pAccesos, "Registrando el desinstalador", -1);
            RegistrarDesinstalador();
            hechos.Add("Agregar o quitar programas");
            Terminar(pAccesos, EstadoPaso.Hecho, string.Join(" · ", hechos.ToArray()));
        }

        Resumen = HuboError
            ? "Se instaló, pero algo no funciona en este equipo. Mira los detalles."
            : "Listo. Ya puedes usar CineCaptions.";
    }

    // ---- 1) ------------------------------------------------------------------------
    static long EspacioLibre(string dir)
    {
        try { return new DriveInfo(Path.GetPathRoot(Path.GetFullPath(dir))).AvailableFreeSpace; }
        catch { return -1; }
    }

    public static long LibreEn(string dir) { return EspacioLibre(dir); }

    // LongPathsEnabled de Windows 10/11 (se lee sin administrador)
    static bool RutasLargasDeWindows()
    {
        try
        {
            using (RegistryKey k = Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Control\FileSystem"))
                return k != null && Convert.ToInt32(k.GetValue("LongPathsEnabled", 0)) == 1;
        }
        catch { return false; }
    }

    public static long TamanoPrograma()
    {
        try
        {
            long total = 0;
            using (FileStream fs = new FileStream(Application.ExecutablePath, FileMode.Open, FileAccess.Read, FileShare.Read))
            using (ZipArchive zip = Paquete.Abrir(fs))
                foreach (ZipArchiveEntry e in zip.Entries) total += e.Length;
            return total;
        }
        catch { return 0; }
    }

    static string GB(long b)
    {
        if (b < 0) return "?";
        return b >= 1073741824L ? string.Format("{0:N1} GB", b / 1073741824.0) : string.Format("{0:N0} MB", b / 1048576.0);
    }

    public static string CarpetaModelo()
    {
        return Path.Combine(Sitio.CacheModelos, "models--mobiuslabsgmbh--faster-whisper-large-v3-turbo");
    }

    // v5.2: el motor Qwen3 ya instalado (listo.json + su Python + los modelos en la cache de Hugging Face):
    // el paso se salta en el acto, sin abrir el programa ni pip.
    public static string CarpetaMotorIA()
    {
        return Path.Combine(Sitio.Local, @"CineCaptions\motor_qwen");
    }

    public static bool TieneSnapshot(string carpetaModelo, long minimo)
    {
        try
        {
            string snaps = Path.Combine(carpetaModelo, "snapshots");
            if (!Directory.Exists(snaps)) return false;
            foreach (string d in Directory.GetDirectories(snaps))
            {
                long total = 0;
                foreach (string a in Directory.GetFiles(d, "*.safetensors")) total += new FileInfo(a).Length;
                if (total >= minimo) return true;
            }
        }
        catch { }
        return false;
    }

    const string VersionMotorIA = "2.0.0";                                  // = motor_voz.VERSION_ENTORNO

    public static bool MotorIAYaInstalado()
    {
        try
        {
            string m = CarpetaMotorIA();
            string listo = Path.Combine(m, "listo.json");
            // v5.5.8: el motor 2.0 (Python 3.14 + Transformers 5 nativo, modelos «-hf»); un 1.x (Python 3.12 + qwen-asr) se reinstala
            if (!File.Exists(listo) || !File.Exists(Path.Combine(m, @"python\python314.dll"))) return false;
            string txt = File.ReadAllText(listo);
            if (txt.IndexOf("\"version\": \"" + VersionMotorIA + "\"") < 0) return false;
            if (txt.IndexOf("\"modelo_texto\"") < 0 || txt.IndexOf("\"modelo_texto\": null") >= 0) return false;
            string hub = Path.GetDirectoryName(CarpetaModelo());
            bool voz = TieneSnapshot(Path.Combine(hub, "models--Qwen--Qwen3-ASR-1.7B-hf"), 1000000000L)
                    || TieneSnapshot(Path.Combine(hub, "models--Qwen--Qwen3-ASR-0.6B-hf"), 400000000L);
            bool alineador = TieneSnapshot(Path.Combine(hub, "models--Qwen--Qwen3-ForcedAligner-0.6B-hf"), 400000000L);
            // v5.46: Gemma 4 E4B (v6.02: Qwen3.5-4B ya no cuenta ni se descarga; los que faltan los baja la tarea motor_ia del programa: motor_voz.completar_ia_texto)
            bool texto = TieneSnapshot(Path.Combine(hub, "models--google--gemma-4-E4B-it"), 15000000000L)
                      || TieneSnapshot(Path.Combine(hub, "models--Qwen--Qwen3-4B-Instruct-2507"), 3000000000L)
                      || TieneSnapshot(Path.Combine(hub, "models--Qwen--Qwen3-1.7B"), 1000000000L);
            return voz && alineador && texto;
        }
        catch { return false; }
    }

    public static bool ModeloYaDescargado()
    {
        try
        {
            string snaps = Path.Combine(CarpetaModelo(), "snapshots");
            if (!Directory.Exists(snaps)) return false;
            foreach (string d in Directory.GetDirectories(snaps))
            {
                FileInfo f = new FileInfo(Path.Combine(d, "model.bin"));
                if (f.Exists && f.Length > 1000000000L && File.Exists(Path.Combine(d, "tokenizer.json"))) return true;
            }
        }
        catch { }
        return false;
    }

    // Cierra el programa si esta abierto: el .exe compilado o la version del .bat (pythonw con la ventana del programa)
    int CerrarPrograma()
    {
        int n = 0;
        List<Process> procesos = new List<Process>();
        // solo los CineCaptions.exe de ESTA instalacion (con la variable de prueba, nunca el programa real del usuario)
        foreach (Process p in Process.GetProcessesByName(Path.GetFileNameWithoutExtension(Programa.ExePrograma)))
        {
            string ruta = Borrado.RutaDe(p);
            if (ruta != null ? Programa.DentroDe(ruta, op.Dir) : !Sitio.EsPrueba) procesos.Add(p);
        }
        if (!Sitio.EsPrueba)
            foreach (string nombre in new string[] { "pythonw", "python" })
                foreach (Process p in Process.GetProcessesByName(nombre))
                {
                    try { if (p.MainWindowTitle == Programa.Nombre) procesos.Add(p); } catch { }
                }
        foreach (Process p in procesos)
        {
            try
            {
                if (p.HasExited) continue;
                Log("Cerrando " + p.ProcessName + " (pid " + p.Id + ")");
                p.CloseMainWindow();
                if (!p.WaitForExit(8000)) { p.Kill(); p.WaitForExit(5000); }
                n++;
            }
            catch (Exception ex) { Log("No pude cerrar pid " + p.Id + ": " + ex.Message); }
        }
        // sus motores y procesos hijos (Python de la voz / IA...) que sigan sosteniendo archivos de la carpeta del programa o del motor
        List<string> carpetas = new List<string>();
        carpetas.Add(op.Dir);
        // v6.13: con /sinmodelo (la actualizacion silenciosa) no se toca esa carpeta: cerrar lo que la usa cortaba a otros programas que comparten el
        // motor y a un pip que lo este poniendo al dia. Los motores de CineCaptions ya salen solos con el (vigilar_padre)
        if (op.Desinstalar || !op.SinModelo || op.Elegida) carpetas.Add(CarpetaMotorIA());
        if (op.Base != null && (op.Desinstalar || !op.SinModelo || op.Elegida)) carpetas.Add(Ubicacion.Motores);     // (Windows da la ruta de verdad, no la del enlace)
        if (op.DirAnterior != null) carpetas.Add(op.DirAnterior);
        n += Borrado.CerrarEn(carpetas, Log, Application.ExecutablePath);
        return n;
    }

    // ---- 2) ------------------------------------------------------------------------
    static bool EsNuestra(string dir)
    {
        if (!Directory.Exists(dir)) return true;
        if (File.Exists(Path.Combine(dir, Programa.ExePrograma)) || File.Exists(Path.Combine(dir, "Desinstalar.exe"))) return true;
        if (File.Exists(Path.Combine(dir, "unins000.exe"))) return true;   // restos del Setup original
        return Directory.GetFileSystemEntries(dir).Length == 0;
    }

    // v5.5.7: abre `destino` para escribirlo; si está ocupado (el antivirus revisa los .exe grandes recién creados, como chrome-headless-shell.exe de
    // 217 MB, o un proceso que acaba de cerrarse aún lo suelta) se reintenta ~25 s, y a mitad se cierra lo que corra desde esa carpeta.
    FileStream AbrirParaEscribir(string destino)
    {
        for (int intento = 1; ; intento++)
        {
            try { return new FileStream(Borrado.Largo(destino), FileMode.Create, FileAccess.Write, FileShare.None); }
            catch (Exception ex)
            {
                if (!(ex is IOException || ex is UnauthorizedAccessException) || intento >= 24) throw;
                if (intento == 1 || intento % 6 == 0)
                    Log("Archivo ocupado (antivirus u otro proceso), reintento " + intento + ": " + Path.GetFileName(destino) + " - " + ex.Message);
                if (intento == 6)
                {
                    try { Borrado.CerrarEn(new List<string> { Path.GetDirectoryName(destino) }, Log, Application.ExecutablePath); } catch { }
                }
                Thread.Sleep(Math.Min(2000, 300 + 150 * intento));
            }
        }
    }

    // v6.13: lo que ya hubiera (datos, motores, modelos) pasa a la carpeta elegida, comprobado antes de borrar nada, y su sitio de siempre queda como enlace
    static readonly string[] CarpetasDeArgos = { @".local\share\argos-translate|traduccion\datos\argos-translate", @".config\argos-translate|traduccion\ajustes\argos-translate",
                                                 @".local\cache\argos-translate|traduccion\temporal\argos-translate" };

    void PrepararUbicacion()
    {
        Empezar(pUbicacion, op.Base);
        string problema = Ubicacion.Problema(op.Base);
        if (problema != null) throw new Exception(problema);
        Action<string, int> avisa = delegate(string t, int pct) { Detalle(pUbicacion, t, pct); };
        // los modelos de la carpeta elegida antes (si cambia de carpeta) o los de la cache comun de Hugging Face
        string basePrevia = op.DirAnterior == null ? null : Ubicacion.BaseDe(op.DirAnterior);
        if (basePrevia != null && Ubicacion.Igual(basePrevia, op.Base)) basePrevia = null;
        string hubViejo = basePrevia != null ? Path.Combine(basePrevia, "Modelos") : Sitio.CacheModelosDeAntes;
        long porMover = 0;
        if (op.Elegida)
        {
            foreach (string o in new string[] { Sitio.DatosUsuario, Ubicacion.EnlaceMotores })
                if (Directory.Exists(o) && !Ubicacion.MismoDisco(Ubicacion.DestinoDe(o) ?? o, op.Base)) porMover += Ubicacion.Bytes(o);
            if (!Ubicacion.MismoDisco(hubViejo, op.Base)) foreach (string m in ModelosDeCineCaptions) porMover += Ubicacion.Bytes(Path.Combine(hubViejo, m));
            long libre = EspacioLibre(op.Base);
            if (libre >= 0 && porMover > 0 && libre < porMover + 2L * 1073741824L)
                throw new Exception(string.Format("En ese disco no caben tus datos y modelos actuales: hacen falta {0:N1} GB y quedan {1:N1} GB libres.",
                                                  (porMover + 2L * 1073741824L) / 1073741824.0, libre / 1073741824.0));
        }
        List<string> quedaron = new List<string>();
        Detalle(pUbicacion, "Tus datos", -1);
        try { Ubicacion.Mudar(Sitio.DatosUsuario, Ubicacion.Datos, avisa, Log); Ubicacion.Enlazar(Sitio.DatosUsuario, Ubicacion.Datos); }
        catch (Exception ex) { Log("Datos: " + ex.Message); quedaron.Add("tus datos"); }
        Registro.Mudar();
        Detalle(pUbicacion, "Motores de voz e IA", -1);
        try { Ubicacion.Mudar(Ubicacion.EnlaceMotores, Ubicacion.Motores, avisa, Log); Ubicacion.Enlazar(Ubicacion.EnlaceMotores, Ubicacion.Motores); }
        catch (Exception ex) { Log("Motores: " + ex.Message); quedaron.Add("los motores de voz e IA"); }
        if (op.Elegida)
        {
            foreach (string m in ModelosDeCineCaptions)
            {
                string origen = Path.Combine(hubViejo, m), destino = Path.Combine(Ubicacion.Modelos, m);
                if (Ubicacion.EsEnlace(origen) || !Directory.Exists(origen) || Directory.Exists(destino)) continue;
                Detalle(pUbicacion, "Modelos de IA", -1);
                try
                {
                    Ubicacion.Mudar(origen, destino, avisa, Log);
                    if (basePrevia == null) Ubicacion.Enlazar(origen, destino);      // (la cache es comun: otro programa que use ese modelo lo sigue encontrando)
                }
                catch (Exception ex) { Log(m + ": " + ex.Message); quedaron.Add("el modelo " + m.Substring(m.LastIndexOf("--") + 2)); }
            }
            foreach (string par in CarpetasDeArgos)
            {
                string origen = basePrevia != null ? Path.Combine(basePrevia, "Modelos", par.Split('|')[1]) : Path.Combine(Sitio.Usuario, par.Split('|')[0]);
                string destino = Path.Combine(Ubicacion.Modelos, par.Split('|')[1]);
                try { if (Directory.Exists(origen) && !Directory.Exists(destino)) Ubicacion.Mudar(origen, destino, avisa, Log); }
                catch (Exception ex) { Log("Traduccion: " + ex.Message); }
            }
            if (basePrevia != null)
                try { if (Directory.Exists(Path.Combine(basePrevia, "Videos"))) Ubicacion.Mudar(Path.Combine(basePrevia, "Videos"), Path.Combine(op.Base, "Videos"), avisa, Log); }
                catch (Exception ex) { Log("Videos: " + ex.Message); }
        }
        Ubicacion.EscribirMarca();
        if (quedaron.Count > 0)
        {
            string aviso = "Siguen en su sitio de antes " + string.Join(", ", quedaron.ToArray()) + ": algún programa los está usando. Ciérralo y vuelve a pasar el instalador con la misma carpeta.";
            Avisos.Add(aviso);
            Terminar(pUbicacion, EstadoPaso.Aviso, aviso);
        }
        else Terminar(pUbicacion, EstadoPaso.Hecho, "Programa, motores, modelos y datos en " + op.Base);
    }

    // el programa que habia en otra carpeta, ya con el nuevo copiado
    void QuitarProgramaAnterior()
    {
        string v = op.DirAnterior;
        if (v == null || Ubicacion.Igual(v, op.Dir) || Programa.DentroDe(op.Dir, v) || !File.Exists(Path.Combine(v, Programa.ExePrograma))) return;
        string basePrevia = Ubicacion.BaseDe(v);
        BorrarCarpetaSiExiste(v);
        foreach (string a in Anteriores(v)) BorrarCarpetaSiExiste(a);
        if (basePrevia != null && !Ubicacion.Igual(basePrevia, op.Base)) QuitarBaseVacia(basePrevia);
    }

    void QuitarBaseVacia(string b)
    {
        try
        {
            BorrarCarpetaSiExiste(Path.Combine(b, "Temp"));
            foreach (string d in new string[] { "Motores", "Modelos", "Datos", "Videos" })
                if (Directory.Exists(Path.Combine(b, d)) && Directory.GetFileSystemEntries(Path.Combine(b, d)).Length == 0) Directory.Delete(Path.Combine(b, d));
            File.Delete(Path.Combine(b, Ubicacion.Marca));
            if (Directory.GetFileSystemEntries(b).Length == 0) Directory.Delete(b);
        }
        catch (Exception ex) { Log("Carpeta anterior " + b + ": " + ex.Message); }
    }

    void CopiarPrograma(long total)
    {
        string dir = Path.GetFullPath(op.Dir).TrimEnd('\\');
        if (!EsNuestra(dir))
            throw new Exception("La carpeta " + dir + " ya tiene otros archivos que no son de CineCaptions. Elige otra carpeta.");
        // v6.15: si la copia apartada de otra vez sigue ocupada, se aparta con otro nombre (antes, la actualización no podía seguir)
        string anterior = dir + ".anterior";
        for (int k = 2; k <= 9 && !BorrarCarpetaSiExiste(anterior); k++) anterior = dir + ".anterior" + k;
        bool habiaAnterior = false;
        if (Directory.Exists(dir) && Directory.GetFileSystemEntries(dir).Length > 0)
        {
            Detalle(pCopiar, "Apartando la versión instalada", -1);
            // el antivirus o un proceso que acaba de cerrarse pueden retener la carpeta unos segundos: se reintenta antes de rendirse
            Exception ultimo = null;
            for (int intento = 1; intento <= 12 && !habiaAnterior; intento++)
            {
                try { Directory.Move(dir, anterior); habiaAnterior = true; }
                catch (Exception ex)
                {
                    ultimo = ex;
                    Log("No pude apartar la versión instalada (intento " + intento + " de 12): " + ex.Message);
                    if (intento == 4 || intento == 8) { try { CerrarPrograma(); } catch { } }
                    Thread.Sleep(1000);
                }
            }
            if (!habiaAnterior)
            {
                // v5.4.51: DaVinci Resolve vigila las carpetas de los medios que importó; si alguno salió de la carpeta del programa (los sonidos de la
                // Edición PRO de versiones anteriores), la retiene mientras esté abierto. Se dice claro qué cerrar.
                bool resolveAbierto = false;
                try { resolveAbierto = System.Diagnostics.Process.GetProcessesByName("Resolve").Length > 0; } catch { }
                if (resolveAbierto)
                    throw new Exception("DaVinci Resolve está usando archivos de la carpeta de CineCaptions (sonidos de una versión anterior). Cierra DaVinci Resolve y pulsa REINTENTAR.\r\n" + (ultimo != null ? ultimo.Message : ""));
                List<string> vivos = Borrado.SiguenEn(dir);                 // v6.15: Windows no los deja cerrar: solo se van al reiniciar
                if (vivos.Count > 0)
                    throw new Exception("Windows no deja cerrar " + string.Join(", ", vivos.ToArray()) + ". Reinicia el equipo y vuelve a abrir este instalador.\r\n" + (ultimo != null ? ultimo.Message : ""));
                throw new Exception("No puedo reemplazar la versión instalada (algún archivo está en uso: cierra CineCaptions y vuelve a intentarlo).\r\n" + (ultimo != null ? ultimo.Message : ""));
            }
        }
        try
        {
            Directory.CreateDirectory(dir);
            long hecho = 0;
            int ultimoPct = -1;
            DateTime ultimo = DateTime.MinValue;
            using (FileStream fs = new FileStream(Application.ExecutablePath, FileMode.Open, FileAccess.Read, FileShare.Read))
            using (ZipArchive zip = Paquete.Abrir(fs))
            {
                foreach (ZipArchiveEntry e in zip.Entries)
                {
                    string rel;
                    if (e.FullName.StartsWith("programa/")) rel = e.FullName.Substring("programa/".Length);
                    else if (e.FullName == "Desinstalar.exe") rel = e.FullName;
                    else continue;
                    if (rel.Length == 0) continue;
                    string destino = Path.GetFullPath(Path.Combine(dir, rel.Replace('/', '\\')));
                    if (!destino.StartsWith(dir + "\\", StringComparison.OrdinalIgnoreCase)) continue;
                    // v5.34: con \\?\ (Borrado.Largo) no hay límite de 260 aunque Windows no tenga activadas las rutas largas
                    if (rel.EndsWith("/")) { Directory.CreateDirectory(Borrado.Largo(destino)); continue; }
                    Directory.CreateDirectory(Borrado.Largo(Path.GetDirectoryName(destino)));
                    using (FileStream b = AbrirParaEscribir(destino))
                    using (Stream a = e.Open())
                    {
                        byte[] buf = new byte[1 << 20];
                        int n;
                        while ((n = a.Read(buf, 0, buf.Length)) > 0)
                        {
                            b.Write(buf, 0, n);
                            hecho += n;
                            int pct = total > 0 ? (int)(100 * hecho / total) : 0;
                            if (pct != ultimoPct && (DateTime.Now - ultimo).TotalMilliseconds > 120)
                            {
                                ultimoPct = pct; ultimo = DateTime.Now;
                                // v5.41 (diseño A): «99 de 1021 MB» arriba y solo el nombre corto del archivo debajo (sin ruta interna ni el código largo)
                                string corto = Regex.Replace(Path.GetFileName(rel.TrimEnd('/')), "-[0-9a-f]{16,}(?=\\.)", "");
                                Detalle(pCopiar, string.Format("{0} de {1} MB\n{2}", hecho / 1048576, total / 1048576, corto), pct);
                            }
                        }
                    }
                    try { File.SetLastWriteTime(Borrado.Largo(destino), e.LastWriteTime.DateTime); } catch { }
                }
            }
            File.WriteAllText(Path.Combine(dir, "version.txt"), Programa.Version, Encoding.ASCII);
            if (!File.Exists(Path.Combine(dir, Programa.ExePrograma))) throw new Exception("El paquete no trae " + Programa.ExePrograma);
        }
        catch
        {
            if (habiaAnterior)
            {
                Log("Fallo la copia: vuelvo a dejar la version anterior");
                BorrarCarpetaSiExiste(dir);
                try { Directory.Move(anterior, dir); } catch (Exception ex) { Log("No pude restaurar: " + ex.Message); }
            }
            throw;
        }
        foreach (string a in Anteriores(dir)) BorrarCarpetaSiExiste(a);
        Terminar(pCopiar, EstadoPaso.Hecho, string.Format("{0:N0} MB en {1}", total / 1048576, dir));
    }

    // ---- tareas del programa instalado ---------------------------------------------------
    // Corre "<exe> --tarea <nombre> <estado.txt> [extra]" y va leyendo el estado. Devuelve true si termino OK.
    // esActual = false: una tarea en paralelo (v5.72, «Tu equipo») no ocupa tareaActual, que es la que «Omitir» corta (las descargas).
    bool Tarea(Paso paso, string nombre, int timeoutSeg, EstadoPaso siFalla, string extra = null, bool esActual = true)
    {
        string exe = ExeInstalado;
        if (Sitio.EsPrueba && (nombre == "fuentes" || nombre == "modelo" || nombre == "motor_ia" || nombre == "motor_compat" || nombre == "equipo"))      // pruebas del instalador: nada que toque el sistema real
        {
            Terminar(paso, EstadoPaso.Omitido, "Omitido en la prueba");
            return true;
        }
        string estado = Path.Combine(Path.GetTempPath(), "cinecaptions_tarea_" + nombre + "_" + Guid.NewGuid().ToString("N").Substring(0, 6) + ".txt");
        string final = null, finalTexto = "";
        try
        {
            ProcessStartInfo psi = new ProcessStartInfo(exe, "--tarea " + nombre + " \"" + estado + "\"" + (extra != null ? " " + extra : ""));
            psi.UseShellExecute = false;
            psi.CreateNoWindow = true;
            psi.WorkingDirectory = op.Dir;
            if (Sitio.EsPrueba) EntornoDePrueba(psi);
            Process p = Process.Start(psi);
            if (esActual) tareaActual = p;
            long leido = 0;
            DateTime inicio = DateTime.Now;
            bool termino = false;
            while (!termino)
            {
                termino = p.WaitForExit(250);
                leido = LeerEstado(estado, leido, paso, ref final, ref finalTexto);
                if (!termino && (DateTime.Now - inicio).TotalSeconds > timeoutSeg)
                {
                    try { p.Kill(); } catch { }
                    finalTexto = "No terminó en " + timeoutSeg / 60 + " minutos";
                    final = "ERROR";
                    break;
                }
            }
            leido = LeerEstado(estado, leido, paso, ref final, ref finalTexto);
            if (esActual) tareaActual = null;
            if (final == null)
            {
                final = "ERROR";
                finalTexto = "El programa se cerró sin responder (código " + (p.HasExited ? p.ExitCode.ToString() : "?") + ")";
            }
        }
        catch (Exception ex)
        {
            final = "ERROR";
            finalTexto = "No pude ejecutar el programa instalado: " + ex.Message;
        }
        finally
        {
            if (esActual) tareaActual = null;
            try { File.Delete(estado); } catch { }
        }
        if (final == "OK") { Terminar(paso, EstadoPaso.Hecho, finalTexto); return true; }
        if (paso == pModelo && omitirModelo)
        {
            Terminar(paso, EstadoPaso.Omitido, "Omitido: se descargará la primera vez que transcribas");
            return false;
        }
        if (paso == pMotorIA && omitirModelo)
        {
            Terminar(paso, EstadoPaso.Omitido, "Omitido: se instala desde Ajustes > General (mientras, Whisper)");
            return false;
        }
        Terminar(paso, siFalla, finalTexto);
        return false;
    }

    // v5.34: en la prueba del instalador el programa toma la carpeta de prueba como su usuario (Path.home, %APPDATA%, %LOCALAPPDATA%,
    // %PROGRAMDATA%): los scripts de Resolve (scripts / quitar_scripts) y lo que deja en ~ caen ahí, no en el equipo de verdad.
    static void EntornoDePrueba(ProcessStartInfo psi)
    {
        psi.EnvironmentVariables["USERPROFILE"] = Sitio.Usuario;
        psi.EnvironmentVariables["APPDATA"] = Sitio.Roaming;
        psi.EnvironmentVariables["LOCALAPPDATA"] = Sitio.Local;
        psi.EnvironmentVariables["PROGRAMDATA"] = Sitio.ProgramData;
        psi.EnvironmentVariables.Remove("HF_HOME");
        psi.EnvironmentVariables.Remove("HF_HUB_CACHE");
    }

    long LeerEstado(string archivo, long desde, Paso paso, ref string final, ref string finalTexto)
    {
        try
        {
            if (!File.Exists(archivo)) return desde;
            using (FileStream fs = new FileStream(archivo, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
            {
                if (fs.Length <= desde) return desde;
                fs.Seek(desde, SeekOrigin.Begin);
                byte[] b = new byte[fs.Length - desde];
                int n = fs.Read(b, 0, b.Length);
                string texto = Encoding.UTF8.GetString(b, 0, n);
                int corte = texto.LastIndexOf('\n');
                if (corte < 0) return desde;                         // linea a medio escribir: la proxima vez
                texto = texto.Substring(0, corte + 1);
                foreach (string l0 in texto.Split('\n'))
                {
                    string l = l0.TrimEnd('\r');
                    if (l.Length == 0) continue;
                    string[] p = l.Split(new char[] { '|' }, 3);
                    if (p[0] == "PROGRESO" && p.Length >= 2)
                    {
                        int pct; int.TryParse(p[1], out pct);
                        Detalle(paso, p.Length > 2 && p[2].Length > 0 ? p[2] : paso.Detalle, pct);
                    }
                    else if (p[0] == "INFO" && p.Length >= 2) Log("   " + l.Substring(5));
                    else if ((p[0] == "OK" || p[0] == "ERROR") && p.Length >= 1)
                    {
                        final = p[0];
                        finalTexto = l.Length > p[0].Length + 1 ? l.Substring(p[0].Length + 1) : "";
                    }
                }
                return desde + Encoding.UTF8.GetByteCount(texto);
            }
        }
        catch { return desde; }
    }

    // ---- 7) ------------------------------------------------------------------------
    [DllImport("shell32.dll")] static extern void SHChangeNotify(int evento, int flags, IntPtr a, IntPtr b);
    // (5.3) Windows guarda el icono de cada acceso directo en una cache: sin esto se seguia viendo el icono ANTERIOR
    void RefrescarIconos()
    {
        try { SHChangeNotify(0x08000000, 0, IntPtr.Zero, IntPtr.Zero); } catch { }      // SHCNE_ASSOCCHANGED
        try
        {
            ProcessStartInfo ie = new ProcessStartInfo(Path.Combine(Environment.SystemDirectory, "ie4uinit.exe"), "-show");
            ie.CreateNoWindow = true; ie.UseShellExecute = false;
            Process.Start(ie);
        }
        catch { }
    }
    void CrearAcceso(string lnk, string destino, string carpeta)
    {
        try
        {
            try { Directory.CreateDirectory(Path.GetDirectoryName(lnk)); } catch { }          // el Menu Inicio / Escritorio pueden no existir aun (perfiles nuevos o redirigidos)
            Type t = Type.GetTypeFromProgID("WScript.Shell");
            object shell = Activator.CreateInstance(t);
            object acceso = t.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { lnk });
            Type ta = acceso.GetType();
            ta.InvokeMember("TargetPath", BindingFlags.SetProperty, null, acceso, new object[] { destino });
            ta.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, acceso, new object[] { carpeta });
            ta.InvokeMember("IconLocation", BindingFlags.SetProperty, null, acceso, new object[] { destino + ",0" });
            ta.InvokeMember("Description", BindingFlags.SetProperty, null, acceso, new object[] { "Subtitulos automaticos para DaVinci Resolve" });
            ta.InvokeMember("Save", BindingFlags.InvokeMethod, null, acceso, null);
            Log("Acceso directo: " + lnk);
            RefrescarIconos();
        }
        catch (Exception ex) { Log("No pude crear " + lnk + ": " + ex.Message); }
    }

    static string LeerDestinoAcceso(string lnk)
    {
        try
        {
            Type t = Type.GetTypeFromProgID("WScript.Shell");
            object shell = Activator.CreateInstance(t);
            object acceso = t.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { lnk });
            return (string)acceso.GetType().InvokeMember("TargetPath", BindingFlags.GetProperty, null, acceso, null);
        }
        catch { return ""; }
    }

    static bool ApuntaAInstalacionVieja(string lnk)
    {
        string d = LeerDestinoAcceso(lnk) ?? "";
        return d.EndsWith(Programa.ExePrograma, StringComparison.OrdinalIgnoreCase);
    }

    void RegistrarDesinstalador()
    {
        try
        {
            using (RegistryKey k = Sitio.RaizRegistro().CreateSubKey(Programa.ClaveDesinstalar))
            {
                string exe = ExeInstalado;
                string des = Path.Combine(op.Dir, "Desinstalar.exe");
                k.SetValue("DisplayName", Programa.Nombre);
                k.SetValue("DisplayVersion", Programa.Version);
                k.SetValue("Publisher", "Cinema Productions");
                k.SetValue("DisplayIcon", exe + ",0");
                k.SetValue("InstallLocation", op.Dir);
                k.SetValue("UninstallString", "\"" + des + "\" /desinstalar");
                k.SetValue("QuietUninstallString", "\"" + des + "\" /desinstalar /silencioso");
                // v5.2: sin enlace personal (una version anterior lo dejo: se borra)
                try { k.DeleteValue("URLInfoAbout", false); } catch { }
                k.SetValue("InstallDate", DateTime.Now.ToString("yyyyMMdd"));
                k.SetValue("NoModify", 1, RegistryValueKind.DWord);
                k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
                k.SetValue("EstimatedSize", (int)(TamanoCarpeta(op.Dir) / 1024), RegistryValueKind.DWord);
            }
        }
        catch (Exception ex) { Log("No pude registrar el desinstalador: " + ex.Message); }
    }

    static long TamanoCarpeta(string dir)
    {
        long t = 0;
        try { foreach (string f in Directory.GetFiles(dir, "*", SearchOption.AllDirectories)) t += new FileInfo(f).Length; } catch { }
        return t;
    }

    // Borra una carpeta entera (rutas largas, solo lectura, enlaces). Devuelve true si ya no existe; si no, la apunta para el proximo inicio de sesion.
    // v6.15: la versión apartada mientras se copia la nueva: «.anterior», o «.anterior2»… si la primera seguía ocupada
    static string[] Anteriores(string dir)
    {
        try { string d = Path.GetFullPath(dir).TrimEnd('\\'); return Directory.GetDirectories(Path.GetDirectoryName(d), Path.GetFileName(d) + ".anterior*"); }
        catch { return new string[0]; }
    }

    bool BorrarCarpetaSiExiste(string dir)
    {
        if (!Borrado.Existe(dir)) return true;
        if (Borrado.Arbol(dir, Log)) { Log("Borrado: " + dir); return true; }
        Log("No pude borrar del todo " + dir + ": se intentará de nuevo al iniciar sesión");
        pendientes.Add(dir);
        return false;
    }
    readonly List<string> pendientes = new List<string>();

    void BorrarArchivo(string f) { try { File.Delete(f); Log("Borrado: " + f); } catch { } }

    // ==========================================================================
    // Las tipografias que el programa trae (las que instalo para tu usuario): la carpeta fonts del programa instalado.
    List<string> CarpetasDeFuentes()
    {
        List<string> l = new List<string>();
        foreach (string c in new string[] { Path.Combine(op.Dir, @"_internal\fonts"), Path.Combine(op.Dir, "fonts") })
            if (Directory.Exists(c)) l.Add(c);
        return l;
    }

    // Los nombres de los scripts que el programa dejo en el menu de Resolve (los de su carpeta resolve_scripts).
    List<string> NombresDeScripts()
    {
        List<string> l = new List<string>();
        foreach (string c in new string[] { Path.Combine(op.Dir, @"_internal\resolve_scripts"), Path.Combine(op.Dir, "resolve_scripts") })
        {
            if (!Directory.Exists(c)) continue;
            try { foreach (string f in Directory.GetFiles(c)) l.Add(Path.GetFileName(f)); } catch { }
        }
        return l;
    }

    // Respaldo de la tarea del programa: barre las carpetas de scripts de Resolve y quita lo nuestro (por nombre conocido o por empezar con «CineCaptions»).
    int QuitarScriptsDeResolve(List<string> nombres)
    {
        int n = 0;
        List<string> raices = new List<string>();
        raices.Add(Path.Combine(Sitio.Roaming, @"Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts"));
        raices.Add(Path.Combine(Sitio.ProgramData, @"Blackmagic Design\DaVinci Resolve\Fusion\Scripts"));
        foreach (string raiz in raices)
            foreach (string sub in new string[] { "Utility", "Edit", "Comp", "Color", "Deliver" })
            {
                string c = Path.Combine(raiz, sub);
                if (!Directory.Exists(c)) continue;
                Log("Scripts de Resolve: reviso " + c);
                try
                {
                    foreach (string f in Directory.GetFiles(c))
                    {
                        string nombre = Path.GetFileName(f);
                        if (nombres.Contains(nombre) || nombre.StartsWith("CineCaptions", StringComparison.OrdinalIgnoreCase))
                        {
                            if (Borrado.Arbol(f, Log)) { Log("Borrado: " + f); n++; }
                        }
                    }
                }
                catch (Exception ex) { Log("No pude revisar " + c + ": " + ex.Message); }
            }
        // v6.15: y los títulos de Efectos › Títulos › CineCaptions, solo los que trae el programa
        string titulos = Path.Combine(Sitio.Roaming, @"Blackmagic Design\DaVinci Resolve\Support\Fusion\Templates\Edit\Titles\CineCaptions");
        string traidos = Path.Combine(op.Dir, @"_internal\motions_resolve\Edit\Titles\CineCaptions");
        try
        {
            if (Directory.Exists(titulos) && Directory.Exists(traidos))
            {
                foreach (string f in Directory.GetFiles(traidos)) { string t = Path.Combine(titulos, Path.GetFileName(f)); if (File.Exists(t) && Borrado.Arbol(t, Log)) n++; }
                if (Directory.GetFileSystemEntries(titulos).Length == 0) Directory.Delete(titulos);
            }
        }
        catch (Exception ex) { Log("Títulos de Resolve: " + ex.Message); }
        return n;
    }

    int QuitarFuentes()
    {
        int n = 0;
        string destino = Sitio.Fuentes;
        if (!Directory.Exists(destino)) return 0;
        List<string> rutasBorradas = new List<string>();
        foreach (string carpeta in CarpetasDeFuentes())
        {
            foreach (string origen in Directory.GetFiles(carpeta))
            {
                try
                {
                    string copia = Path.Combine(destino, Path.GetFileName(origen));
                    // solo la que es IGUAL a la del programa: una tipografia tuya con el mismo nombre pero otra no se toca
                    if (!File.Exists(copia) || new FileInfo(copia).Length != new FileInfo(origen).Length) continue;
                    if (!Sitio.EsPrueba) RemoveFontResourceExW(copia, 0, IntPtr.Zero);
                    if (Borrado.Arbol(copia, Log)) { rutasBorradas.Add(copia); n++; }
                }
                catch (Exception ex) { Log("Tipografía " + Path.GetFileName(origen) + ": " + ex.Message); }
            }
        }
        try
        {
            using (RegistryKey k = Sitio.RaizRegistro().OpenSubKey(@"Software\Microsoft\Windows NT\CurrentVersion\Fonts", true))
            {
                if (k != null)
                    foreach (string nombre in k.GetValueNames())
                    {
                        object v = k.GetValue(nombre);
                        if (v == null) continue;
                        foreach (string r in rutasBorradas)
                            if (string.Equals(v.ToString(), r, StringComparison.OrdinalIgnoreCase)) { k.DeleteValue(nombre, false); break; }
                    }
            }
        }
        catch (Exception ex) { Log("Registro de tipografías: " + ex.Message); }
        if (n > 0 && !Sitio.EsPrueba) Borrado.AvisarFuentes();
        return n;
    }
    [DllImport("gdi32.dll", CharSet = CharSet.Unicode)] static extern int RemoveFontResourceExW(string nombre, uint flags, IntPtr reservado);

    // Libera la activacion de este equipo en la tienda (para poder usar la licencia en otro). Necesita internet; si falla, se avisa y se sigue.
    bool LiberarLicencia()
    {
        if (!File.Exists(ExeInstalado)) return false;
        try
        {
            ProcessStartInfo psi = new ProcessStartInfo(ExeInstalado, "--licencia-liberar");
            psi.UseShellExecute = false; psi.CreateNoWindow = true; psi.RedirectStandardOutput = true;
            psi.WorkingDirectory = op.Dir;
            using (Process p = Process.Start(psi))
            {
                if (!p.WaitForExit(50000)) { try { p.Kill(); } catch { } Log("La liberación de la licencia no respondió"); return false; }
                Log("Licencia: " + p.StandardOutput.ReadToEnd().Trim());
                return p.ExitCode == 0;
            }
        }
        catch (Exception ex) { Log("No pude liberar la licencia: " + ex.Message); return false; }
    }

    static readonly string[] ModelosDeCineCaptions = new string[] {
        "models--mobiuslabsgmbh--faster-whisper-large-v3-turbo", "models--Systran--faster-whisper-large-v3", "models--Systran--faster-whisper-medium",
        "models--Systran--faster-whisper-small", "models--Systran--faster-whisper-base", "models--Systran--faster-whisper-tiny",
        "models--Qwen--Qwen3-ASR-1.7B", "models--Qwen--Qwen3-ASR-0.6B", "models--Qwen--Qwen3-ForcedAligner-0.6B",
        "models--Qwen--Qwen3-ASR-1.7B-hf", "models--Qwen--Qwen3-ASR-0.6B-hf", "models--Qwen--Qwen3-ForcedAligner-0.6B-hf",
        "models--Qwen--Qwen3-4B-Instruct-2507", "models--Qwen--Qwen3-1.7B",
        "models--google--gemma-4-E4B-it", "models--Qwen--Qwen3.5-4B" };                // (Qwen3.5-4B ya no se usa desde la v6.02: sigue aquí para que desinstalar lo borre)

    public static List<string> RutasDeModelos()
    {
        List<string> l = new List<string>();
        string hub = Sitio.CacheModelos;
        foreach (string m in ModelosDeCineCaptions) l.Add(Path.Combine(hub, m));
        l.Add(Path.Combine(Sitio.DatosUsuario, "modelos_ia"));                  // v6.14: E5 y TAPIR
        foreach (string a in new string[] { @".local\share\argos-translate", @".local\cache\argos-translate", @".config\argos-translate" })
            l.Add(Path.Combine(Sitio.Usuario, a));
        return l;
    }

    // ---- la desinstalacion completa --------------------------------------------------------------
    void Desinstalar()
    {
        bool completo = op.BorrarDatos || op.BorrarModelos;
        List<string> prefijosRastro = new List<string>();
        prefijosRastro.Add(op.Dir);
        prefijosRastro.Add(CarpetaMotorIA());
        prefijosRastro.Add(Path.Combine(Sitio.Local, "CineCaptions"));

        // 1) cerrar el programa y todo lo que sostenga sus archivos (motores de voz / IA)
        Empezar(dCerrar, "");
        int n = CerrarPrograma();
        Terminar(dCerrar, EstadoPaso.Hecho, n > 0 ? "Se cerró el programa y sus motores (" + n + " procesos)" : "No estaba abierto");

        // 2) la licencia de este equipo
        Empezar(dLicencia, "");
        if (!op.BorrarDatos) Terminar(dLicencia, EstadoPaso.Omitido, "Tu licencia se conserva (sigue activa en este equipo)");
        else if (Sitio.EsPrueba) Terminar(dLicencia, EstadoPaso.Omitido, "Omitido en la prueba");
        else if (LiberarLicencia()) Terminar(dLicencia, EstadoPaso.Hecho, "Este equipo quedó libre: puedes activarla en otro");
        else Terminar(dLicencia, EstadoPaso.Aviso, "No pude liberarla (¿sin internet?). Libérala desde tu cuenta de la tienda si la vas a usar en otro equipo");

        // 3) scripts de Resolve (la tarea del programa los conoce todos; el barrido propio cubre que el programa ya no abra)
        Empezar(dScripts, "");
        List<string> nombresScripts = NombresDeScripts();
        int barridos = 0;
        try { barridos = QuitarScriptsDeResolve(nombresScripts); } catch (Exception ex) { Log("Scripts: " + ex.Message); }
        if (File.Exists(ExeInstalado)) Tarea(dScripts, "quitar_scripts", 120, EstadoPaso.Aviso);       // en la prueba, redirigida (EntornoDePrueba)
        else Terminar(dScripts, EstadoPaso.Hecho, barridos + " scripts quitados del menú de Resolve");

        // 4) tipografias
        Empezar(dFuentes, "");
        int fuentes = 0;
        try { fuentes = QuitarFuentes(); } catch (Exception ex) { Log("Tipografías: " + ex.Message); }
        Terminar(dFuentes, EstadoPaso.Hecho, fuentes > 0 ? fuentes + " tipografías quitadas" : "No había tipografías del programa");

        // 5) accesos directos y claves del programa
        Empezar(dAccesos, "");
        List<string> quitados = new List<string>();
        foreach (string lnk in new string[] { Path.Combine(Sitio.MenuInicio, Programa.Nombre + ".lnk"), Path.Combine(Sitio.Escritorio, Programa.Nombre + ".lnk") })
            if (File.Exists(lnk) && Programa.DentroDe(LeerDestinoAcceso(lnk), op.Dir)) { BorrarArchivo(lnk); quitados.Add(Path.GetFileName(lnk)); }
        // anclados a la barra de tareas / al menu Inicio
        foreach (string ancla in new string[] { @"Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar", @"Microsoft\Internet Explorer\Quick Launch\User Pinned\StartMenu" })
        {
            string carpeta = Path.Combine(Sitio.Roaming, ancla);
            if (!Directory.Exists(carpeta)) continue;
            try
            {
                foreach (string lnk in Directory.GetFiles(carpeta, "*.lnk"))
                    if (Programa.DentroDe(LeerDestinoAcceso(lnk), op.Dir)) { BorrarArchivo(lnk); quitados.Add("anclado"); }
            }
            catch { }
        }
        string subMenu = Path.Combine(Sitio.MenuInicio, Programa.Nombre);              // la carpeta del Setup original
        if (Directory.Exists(subMenu)) BorrarCarpetaSiExiste(subMenu);
        // v5.87: la tarea programada que instala las versiones nuevas con el programa cerrado (actualizar_fondo.py la crea al abrirse)
        if (!Sitio.EsPrueba)
        {
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo("schtasks.exe", "/Delete /TN \"CineCaptions Actualizaciones\" /F");
                psi.UseShellExecute = false; psi.CreateNoWindow = true; psi.RedirectStandardOutput = true; psi.RedirectStandardError = true;
                using (Process p = Process.Start(psi)) { p.WaitForExit(15000); if (p.ExitCode == 0) quitados.Add("tarea de actualizaciones"); }
            }
            catch (Exception ex) { Log("Tarea de actualizaciones: " + ex.Message); }
        }
        try
        {
            string clave = Programa.ClaveDesinstalar;
            string dir = Registro.LeerHKCU(clave, "InstallLocation");
            if (dir == null || string.Equals(dir.TrimEnd('\\'), op.Dir.TrimEnd('\\'), StringComparison.OrdinalIgnoreCase))
                Sitio.RaizRegistro().DeleteSubKeyTree(clave, false);
        }
        catch { }
        RefrescarIconos();
        Terminar(dAccesos, EstadoPaso.Hecho, quitados.Count > 0 ? "Menú Inicio, Escritorio y Agregar o quitar programas" : "Agregar o quitar programas");

        // 6) el programa, su motor de voz / IA y la carpeta propia en AppData
        Empezar(dArchivos, op.Dir);
        bool ajena = !EsNuestra(op.Dir);
        if (ajena)
        {
            Log("No borro " + op.Dir + ": tiene archivos que no son del programa");
        }
        else
        {
            BorrarCarpetaSiExiste(op.Dir);
            foreach (string a in Anteriores(op.Dir)) BorrarCarpetaSiExiste(a);
        }
        BorrarCarpetaSiExiste(CarpetaMotorIA());
        BorrarCarpetaSiExiste(Path.Combine(Sitio.Local, "CineCaptions"));       // (con carpeta elegida es un enlace: se quita él)
        if (Ubicacion.Base != null)
        {
            BorrarCarpetaSiExiste(Ubicacion.Motores);
            BorrarCarpetaSiExiste(Ubicacion.Temp);
        }
        if (ajena) Terminar(dArchivos, EstadoPaso.Aviso, "No borré " + op.Dir + ": tiene archivos que no son del programa");
        else if (Borrado.Existe(op.Dir)) Terminar(dArchivos, EstadoPaso.Aviso, "Algún archivo estaba en uso: se borra solo al iniciar sesión de nuevo");
        else Terminar(dArchivos, EstadoPaso.Hecho, "Programa, motor de voz e IA y carpeta de AppData borrados");

        // 7) tus datos y los modelos descargados (solo lo que se marco)
        Empezar(dDatos, "");
        List<string> hechosDatos = new List<string>();
        if (op.BorrarDatos)
        {
            BorrarCarpetaSiExiste(Sitio.DatosUsuario);
            if (Ubicacion.Base != null) BorrarCarpetaSiExiste(Ubicacion.Datos);
            BorrarCarpetaSiExiste(Path.Combine(Sitio.Usuario, ".cinecaptions.lock"));
            string copias = Path.Combine(Sitio.Documentos, "CineCaptions");
            if (Directory.Exists(copias)) BorrarCarpetaSiExiste(copias);
            hechosDatos.Add("datos, licencia y ajustes");
        }
        if (op.BorrarModelos)
        {
            foreach (string m in RutasDeModelos()) if (Borrado.Existe(m)) BorrarCarpetaSiExiste(m);
            if (Ubicacion.Base != null)
            {
                BorrarCarpetaSiExiste(Ubicacion.Modelos);
                foreach (string m in ModelosDeCineCaptions)                 // los enlaces que se dejaron en la cache comun: solo los que ya no llevan a nada
                {
                    string e = Path.Combine(Sitio.CacheModelosDeAntes, m);
                    if (Ubicacion.EsEnlace(e) && Ubicacion.DestinoDe(e) == null) BorrarCarpetaSiExiste(e);
                }
            }
            hechosDatos.Add("modelos de voz e idioma");
        }
        if (Ubicacion.Base != null) QuitarBaseVacia(Ubicacion.Base);           // (con Datos, Modelos o Videos dentro, la carpeta se queda)
        // estas carpetas del sistema se quitan solo si quedaron vacias por nuestra causa
        foreach (string vacia in new string[] { Path.Combine(Sitio.Usuario, @".cache\huggingface\hub"), Path.Combine(Sitio.Usuario, @".cache\huggingface"), Path.Combine(Sitio.Usuario, @".local\share"),
                                                Path.Combine(Sitio.Usuario, @".local\cache"), Path.Combine(Sitio.Usuario, ".local") })
        {
            try { if (op.BorrarModelos && Directory.Exists(vacia) && Directory.GetFileSystemEntries(vacia).Length == 0) Directory.Delete(vacia); } catch { }
        }
        if (hechosDatos.Count == 0)
            Terminar(dDatos, EstadoPaso.Omitido, "Se conservan tus datos en " + Sitio.DatosUsuario + " y los modelos descargados");
        else if (op.BorrarDatos && Borrado.Existe(Sitio.DatosUsuario))
            Terminar(dDatos, EstadoPaso.Aviso, "Quedaron archivos en uso en " + Sitio.DatosUsuario + ": se borran solos al iniciar sesión de nuevo");
        else
            Terminar(dDatos, EstadoPaso.Hecho, "Borrado: " + string.Join(" y ", hechosDatos.ToArray()) + (op.BorrarDatos && !op.BorrarModelos ? ". Se conservan los modelos descargados" : "")
                                                 + (!op.BorrarDatos ? ". Se conservan tus datos en " + Sitio.DatosUsuario : ""));

        // 8) rastros y comprobacion final
        Empezar(dRastros, "");
        int claves = 0;
        try { claves = Borrado.LimpiarRastros(prefijosRastro, Log); } catch (Exception ex) { Log("Rastros: " + ex.Message); }
        int temporales = 0;
        try
        {
            foreach (string f in Directory.GetFileSystemEntries(Sitio.Temp, "cinecaptions_*"))
            {
                string nombre = Path.GetFileName(f);
                if (nombre.StartsWith("cinecaptions_desinstalar_", StringComparison.OrdinalIgnoreCase)) continue;       // esta propia copia y su log
                if (Borrado.Arbol(f, null)) temporales++;
            }
        }
        catch { }
        List<string> restos = new List<string>();
        foreach (string p in new string[] { op.Dir, CarpetaMotorIA(), Path.Combine(Sitio.Local, "CineCaptions") })
            if (Borrado.Existe(p)) restos.Add(p);
        restos.AddRange(Anteriores(op.Dir));
        if (op.BorrarDatos && Borrado.Existe(Sitio.DatosUsuario)) restos.Add(Sitio.DatosUsuario);
        if (op.BorrarModelos) foreach (string m in RutasDeModelos()) if (Borrado.Existe(m)) restos.Add(m);
        foreach (string p in pendientes) if (!restos.Contains(p) && Borrado.Existe(p)) restos.Add(p);
        if (restos.Count > 0)
        {
            Borrado.ProgramarBorrado(restos, Log);
            Terminar(dRastros, EstadoPaso.Aviso, restos.Count + " elemento/s en uso se borran solos al iniciar sesión de nuevo (cierra Resolve si lo tenías abierto)");
        }
        else Terminar(dRastros, EstadoPaso.Hecho, claves + " entradas de Windows y " + temporales + " temporales quitados; no queda nada del programa");

        Resumen = HuboError ? "La desinstalación tuvo problemas. Mira los detalles."
                            : (completo ? "CineCaptions se desinstaló por completo." : "CineCaptions se desinstaló.");
    }
}
