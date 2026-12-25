// =============================================================================================================================
// CineCaptions · By Cinema Productions
// 7_mac/instalador/instalador_mac.swift — Contents/MacOS/instalar de «Instalar CineCaptions.app» (la app del .dmg): la ventana del
// instalador, NATIVA (AppKit + SwiftUI), para que se vea AL INSTANTE al hacer doble clic.
// v5.92 (el usuario: «necesito que funcione el instalador como el de CineSlide»; eligió «sí, en Mac»): copia de CineSlide 9.62
// (CINESLIDE/PROGRAMA/2_CONSTRUIR_INSTALADORES/GITHUB/instalador_mac.swift) con los colores de CineCaptions (azul noche y verde).
// - Si CineCaptions ya está instalado con esta versión o una más nueva, solo lo abre.
// - Si no: la ventana (v6.14: al estilo Plano, con el botón GO; se elige cuánta IA y GO instala), ejecuta Resources/instalar.sh y
//   sigue el avance que escribe en CINECAPTIONS_AVANCE (una línea por evento: PASO / OK / AVISO / DETALLE / FALLO / FIN, tabulador,
//   texto). Al terminar abre CineCaptions de inmediato, se cierra y expulsa el disco. Si falla: el motivo, «Ver registro» y «Cerrar».
//   instalar --demo | --demo-error | --demo-elegir      simula una instalación (para ver el diseño en las pruebas)
//   instalar --empezar     sin elegir: empieza ya, con lo recomendado (las pruebas de GitHub)
//   instalar --plan <GB de memoria> <GB libres> <arm64|x86_64>      escribe los niveles de IA y sale (se compara con modelos_ia.py)
// La app nueva viaja OCULTA en el disco, junto a esta («.CineCaptions.app»: oculta por el punto, sin marcas que se copien) y no dentro:
// así esta app pesa poco y macOS no verifica 1,4 GB antes de abrir la ventana. Si macOS la abre «trasladada» (App Translocation: copia
// aparte, sin lo que tiene al lado), se busca en /Volumes.
// Lo compila 7_mac/Construir_Instalador_Mac.sh con swiftc en la propia Mac (Windows no puede).
// =============================================================================================================================
import AppKit
import CoreText
import SwiftUI

// ---------------------------------------------------------------------------------------------------------------- colores
extension Color {
    init(hex: UInt32, a: Double = 1) {
        self.init(.sRGB, red: Double((hex >> 16) & 0xff) / 255, green: Double((hex >> 8) & 0xff) / 255,
                  blue: Double(hex & 0xff) / 255, opacity: a)
    }
}

let VERDE = Color(hex: 0x24d18f), AGUA = Color(hex: 0x7af0c2), AZUL = Color(hex: 0x4589ff), CIAN = Color(hex: 0x00c8ff)
let TEXTO = Color(hex: 0xe8f1ff), SUAVE = Color(hex: 0x8d9bb5), TENUE = Color(hex: 0x5c6b88)
let ROJO = Color(hex: 0xff6b6b), AMBAR = Color(hex: 0xf5b84b)

// ---------------------------------------------------------------------------------------------------------------- textos
let ES = (Locale.preferredLanguages.first ?? "es").hasPrefix("es")
func T(_ es: String, _ en: String) -> String { ES ? es : en }
let PASOS = [T("CineCaptions en Aplicaciones", "CineCaptions in Applications"), T("Permiso para abrirlo", "Permission to open it"),
             T("Scripts de DaVinci Resolve", "DaVinci Resolve scripts"), T("Tipografías de los estilos", "Style fonts"),
             T("Actualizaciones automáticas", "Automatic updates"), T("App en el Dock", "App in the Dock"),
             T("Motor de voz e IA", "Voice and AI engine")]                // (v5.92: se deja bajando aparte, el primer GO no lo espera)
let NPASOS = 7
// porcentaje al empezar y al terminar cada paso (0 = preparar) y segundos típicos: dentro de un paso la barra avanza sola hacia
// su final sin llegar, así nunca se ve detenida (copiar la app, ~1,4 GB, es lo largo)
let TRAMOS: [(Double, Double)] = [(0, 3), (3, 60), (60, 64), (64, 78), (78, 88), (88, 93), (93, 96), (96, 99)]
let DURACION: [Double] = [1, 9, 1, 3, 4, 2, 1, 1]
let RESTO_S = 5.0                                   // segundos típicos de los pasos 2-6 (medido en Macs de GitHub, 2026-11-16)

let HOME = NSHomeDirectory()

func quitarANSI(_ s: String) -> String {
    let rx = try! NSRegularExpression(pattern: "\u{1B}\\[[0-9;?]*[A-Za-z]")
    return rx.stringByReplacingMatches(in: s, range: NSRange(s.startIndex..., in: s), withTemplate: "")
}

func numeroVersion(_ v: String) -> Int {
    let p = v.split(separator: ".").map { Int($0) ?? 0 }
    return (p.count > 0 ? p[0] : 0) * 1_000_000 + (p.count > 1 ? p[1] : 0) * 1_000 + (p.count > 2 ? p[2] : 0)
}

func versionDe(_ app: String) -> String? {
    guard let d = NSDictionary(contentsOfFile: app + "/Contents/Info.plist") else { return nil }   // (sin caché: Bundle(path:) la guarda)
    return d["CFBundleShortVersionString"] as? String
}

// la CineCaptions instalada MÁS NUEVA (puede haber dos: la de /Applications de otra cuenta o de root y la de este usuario en ~/Applications)
func appInstalada() -> String? {
    var mejor: (ruta: String, v: Int)? = nil
    for ruta in ["/Applications/CineCaptions.app", HOME + "/Applications/CineCaptions.app"]
        where FileManager.default.isExecutableFile(atPath: ruta + "/Contents/MacOS/CineCaptions") {
        let v = numeroVersion(versionDe(ruta) ?? "0")
        if mejor == nil || v > mejor!.v { mejor = (ruta, v) }
    }
    return mejor?.ruta
}

func versionInstalada() -> String? { appInstalada().flatMap(versionDe) }

// las tarjetas del aviso de actualizaciones SON CineCaptions (`--tarea aviso_mac`): con una abierta, abrir CineCaptions solo la traería al
// frente (MEDIDO en el servicio). Se cierran antes de abrirlo
func cerrarTarjetasDelAviso() {
    let p = Process()
    p.executableURL = URL(fileURLWithPath: "/usr/bin/pkill")
    p.arguments = ["-f", "--", "--tarea aviso_mac"]
    p.standardOutput = FileHandle.nullDevice
    p.standardError = FileHandle.nullDevice
    try? p.run()
    p.waitUntilExit()
}

func abrir(_ app: String) {
    cerrarTarjetasDelAviso()
    NSWorkspace.shared.openApplication(at: URL(fileURLWithPath: app), configuration: NSWorkspace.OpenConfiguration()) { _, _ in }
}

// la app que trae el disco: junto a esta; si macOS la trasladó, en el disco montado (/Volumes) que trae esta versión
func buscarPaquete(_ version: String) -> (app: String, volumen: String?)? {
    let fm = FileManager.default
    func esApp(_ r: String) -> Bool { fm.isExecutableFile(atPath: r + "/Contents/MacOS/CineCaptions") }
    func volumen(_ r: String) -> String? {
        let c = (r as NSString).pathComponents
        return c.count > 2 && c[1] == "Volumes" ? "/Volumes/" + c[2] : nil
    }
    let alLado = (Bundle.main.bundlePath as NSString).deletingLastPathComponent + "/.CineCaptions.app"
    if esApp(alLado) { return (alLado, volumen(alLado)) }
    let dentro = (Bundle.main.resourcePath ?? "") + "/CineCaptions.app"           // (pruebas: la app dentro del instalador)
    if esApp(dentro) { return (dentro, nil) }
    var otra: String? = nil
    // (solo los discos «CineCaptions …»: mirar dentro de otros —externos, de red— podía pedir permiso o colgar la ventana con uno dormido)
    for v in (try? fm.contentsOfDirectory(atPath: "/Volumes")) ?? [] where v.hasPrefix("CineCaptions") {
        let r = "/Volumes/" + v + "/.CineCaptions.app"
        guard esApp(r) else { continue }
        if versionDe(r) == version { return (r, "/Volumes/" + v) }
        if otra == nil { otra = r }
    }
    if let o = otra { return (o, volumen(o)) }
    return nil
}

// ---------------------------------------------------------------------------------------------------------------- avance
final class Avance: ObservableObject {
    @Published var paso = 0
    @Published var detalles = Array(repeating: [String](), count: NPASOS + 1)
    @Published var avisos = Array(repeating: "", count: NPASOS + 1)
    @Published var vivo = ""
    @Published var estado = "elegir"               // elegir | instalando | listo | error
    @Published var niveles = CineIA.niveles(memoria: CineIA.memoriaGB(), libre: CineIA.libreGB(), apple: CineIA.esApple())
    @Published var nivel = 0                        // «Recomendado», si esta Mac puede con él
    var tNivel = Date.distantPast
    var tEmpieza = Date()
    var appFinal: String? = nil                     // la ruta que instaló instalar.sh (FIN<TAB>versión<TAB>ruta): esa se abre
    @Published var mensaje = ""
    @Published var valor: Double = 0
    @Published var quedan: Double? = nil            // la cuenta atrás que se enseña (segundos), sin saltos; nil = aún sin estimar
    @Published var mbHecho: Double = 0
    @Published var mbTotal: Double = 0
    var tPaso = Date()
    var tEstado = Date()
    var copiado: Double = 0                         // (paso 1) lo copiado de la app, 0-1: el anillo lo sigue («Copiando… X de Y MB»)
    var tCopia0: Date? = nil
    var mb0: Double = 0
    private let rxPaso = try! NSRegularExpression(pattern: "([0-9])\\s*/\\s*[0-9]")
    private let rxMB = try! NSRegularExpression(pattern: "([0-9]+)[^0-9]+([0-9]+) MB")

    func evento(_ bruto: String) {
        guard estado == "instalando" else { return }
        let limpio = quitarANSI(bruto).trimmingCharacters(in: CharacterSet(charactersIn: "\r\n"))
        let partes = limpio.split(separator: "\t", maxSplits: 1, omittingEmptySubsequences: false)
        let tipo = partes.first.map { String($0) } ?? ""
        let texto = partes.count > 1 ? String(partes[1]).trimmingCharacters(in: .whitespaces) : ""
        switch tipo {
        case "PASO":
            var n = 0
            if let m = rxPaso.firstMatch(in: texto, range: NSRange(texto.startIndex..., in: texto)),
               let r = Range(m.range(at: 1), in: texto) { n = Int(texto[r]) ?? 0 }
            if n > paso { paso = n; tPaso = Date(); vivo = "" }
        case "OK":
            if !texto.isEmpty { detalles[paso].append(texto.replacingOccurrences(of: HOME, with: "~")) }
        case "AVISO":
            if !texto.isEmpty { avisos[paso] = texto }
        case "DETALLE":
            if !texto.isEmpty { vivo = texto }
            if paso == 1, let m = rxMB.firstMatch(in: texto, range: NSRange(texto.startIndex..., in: texto)),
               let r1 = Range(m.range(at: 1), in: texto), let r2 = Range(m.range(at: 2), in: texto),
               let hecho = Double(texto[r1]), let total = Double(texto[r2]), total > 0 {
                copiado = min(1, hecho / total)
                if tCopia0 == nil { tCopia0 = Date(); mb0 = hecho }
                mbHecho = hecho; mbTotal = total
            }
        case "FALLO":
            estado = "error"; mensaje = texto.isEmpty ? T("Algo salió mal.", "Something went wrong.") : texto; tEstado = Date()
        case "FIN":
            let campos = texto.split(separator: "\t", omittingEmptySubsequences: false)
            if campos.count > 1, campos[1].hasSuffix(".app") { appFinal = String(campos[1]) }
            estado = "listo"; tEstado = Date()
        default:
            break
        }
    }

    func objetivo() -> Double {
        if estado == "listo" { return 100 }
        let i = min(max(paso, 0), NPASOS)
        let (a, b) = TRAMOS[i]
        let k = Date().timeIntervalSince(tPaso)
        let tiempo = a + (b - a) * min(1, 0.9 * (1 - exp(-k / DURACION[i])))
        return i == 1 && copiado > 0 ? max(tiempo, a + (b - a) * 0.97 * copiado) : tiempo
    }

    // cuánto falta: copiar al ritmo medido (MB/s) + lo que tardan los pasos 3-7 (medido en Macs de GitHub: ~5 s en total)
    func estimacion() -> Double? {
        let resto = RESTO_S
        if paso == 1 {
            guard let t0 = tCopia0, mbTotal > 0 else { return nil }
            let k = Date().timeIntervalSince(t0)
            guard k >= 1, mbHecho > mb0 else { return nil }
            return (mbTotal - mbHecho) / ((mbHecho - mb0) / k) + resto
        }
        if paso >= 2 && paso <= NPASOS {
            let faltan = Double(NPASOS + 1 - paso) / Double(NPASOS - 1)        // (los pasos 2-6 se reparten el resto)
            return max(resto * (faltan - 0.2), resto * faltan - Date().timeIntervalSince(tPaso))
        }
        return nil
    }

    func avanzar(_ dt: Double) {
        let obj = objetivo()
        valor += (obj - valor) * min(1, dt * (estado == "listo" ? 5 : 2.4))
        // la cuenta atrás baja al ritmo del reloj y se corrige SIN saltos (memoria del autor: «exacta y sin saltos», como la de GO)
        guard estado == "instalando", let e = estimacion() else { if estado != "instalando" { quedan = nil }; return }
        guard var q = quedan else { quedan = e; return }
        q -= dt
        if e < q { q = max(e, q - dt * 2) } else if e > q + 1 { q += dt * 0.6 }
        quedan = max(0.5, q)
    }
}

// ---------------------------------------------------------------------------------------------------------------- qué IA bajar
// v6.14: «Ligero», «Recomendado» y «Todo»: solo lo que esta Mac puede usar. GEMELO de 1_codigo/modelos_ia.py (niveles, sistema 'mac' y 'mac_intel'): si
// cambias pesos o reglas allí, cámbialos aquí; verificar_mac.yml compara los dos con «instalar --plan <GB de memoria> <GB libres> <arm64|x86_64>».
struct Nivel { let id: String; let nombre: String; let gb: Double }

enum CineIA {
static func niveles(memoria: Double, libre: Double, apple: Bool) -> [Nivel] {
    let ligero = 1.62 + 0.14
    var r = [Nivel(id: "ligero", nombre: T("Ligero", "Light"), gb: ligero)]
    if !apple { return r }                                      // (en los Mac con Intel no hay PyTorch nuevo: Whisper)
    let tarjeta = memoria * (memoria >= 36 ? 0.75 : 2.0 / 3.0)  // lo que la tarjeta de Apple puede usar (motor_voz._memoria_mac)
    var gb = ligero + 0.35 + 1.85 + 4.08, disco = ligero + 1.0 + 1.85 + 4.08
    if tarjeta >= 7.5 { gb += 4.09; disco += 4.09 }
    if tarjeta < 20 { gb += 1.6; disco += 1.6 }
    let gemma = 16.03, conResolve = tarjeta >= 28
    if conResolve { gb += gemma; disco += gemma }
    if disco + 10 > libre { return r }
    r.append(Nivel(id: "recomendado", nombre: T("Recomendado", "Recommended"), gb: gb))
    let extra = conResolve ? 0 : tarjeta >= 20 ? gemma : tarjeta >= 12 ? 8.1 : 0
    if extra > 0 && disco + extra + 10 <= libre { r.append(Nivel(id: "todo", nombre: T("Todo", "Everything"), gb: gb + extra)) }
    return r
}

static func memoriaGB() -> Double { Double(ProcessInfo.processInfo.physicalMemory) / 1_073_741_824 }
static func libreGB() -> Double {
    let v = try? URL(fileURLWithPath: HOME).resourceValues(forKeys: [.volumeAvailableCapacityForImportantUsageKey])
    return Double(v?.volumeAvailableCapacityForImportantUsage ?? 0) / 1e9
}
static func esApple() -> Bool {
    var v: Int32 = 0, n = MemoryLayout<Int32>.size
    return sysctlbyname("hw.optional.arm64", &v, &n, nil, 0) == 0 && v == 1
}
}

// ---------------------------------------------------------------------------------------------------------------- dibujo
// v6.14 (al estilo Plano, la apariencia de fábrica, como el instalador de Windows): rayos amarillos y el botón GO de protagonista, con ojos y boca. Primero
// se elige cuánta IA (con un toque; «Recomendado» ya viene puesto) y GO instala: el botón se come lo que cae mientras la mancha amarilla cruza la ventana.
// (con CoreGraphics y no con Canvas de SwiftUI, que va por Metal: en un Mac Intel de GitHub, sin tarjeta, la app se caía al abrirse)
func tinte(_ hex: UInt32, _ a: CGFloat = 1) -> CGColor {
    CGColor(srgbRed: CGFloat((hex >> 16) & 0xff) / 255, green: CGFloat((hex >> 8) & 0xff) / 255, blue: CGFloat(hex & 0xff) / 255, alpha: a)
}
extension CGColor {
    func opacity(_ a: CGFloat) -> CGColor { copy(alpha: a) ?? self }
}
let BLANCO = tinte(0xffffff)
let MANGO = tinte(0xffc93d), RAYO = tinte(0xffd45f), TINTA = tinte(0x1b2140), PLANO = tinte(0x2257d6), PLANO2 = tinte(0x2c63e4)
let CAPA = tinte(0xf0522b), LADRILLO = tinte(0xae2c0e), MORA = tinte(0x7e27bd), NOCHE = tinte(0x0d1128)
let ANCHO: Double = 780, ALTO: Double = 470
let BX: Double = 566, BY: Double = 246, BK: Double = 0.86         // dónde está el botón y su tamaño (1 = 156 de radio)

/// Clash Display y Poppins van dentro de este instalador; si faltan, la del sistema en su peso más fuerte.
enum Letra {
    static var hayClash = false, hayPoppins = false
    static func cargar(_ recursos: String) {
        func alta(_ n: String) -> Bool { CTFontManagerRegisterFontsForURL(URL(fileURLWithPath: recursos + "/" + n) as CFURL, .process, nil) }
        hayClash = alta("clash.ttf"); hayPoppins = alta("poppins-semibold.ttf")
    }
    static func grande(_ t: CGFloat) -> NSFont { (hayClash ? NSFont(name: "ClashDisplayVariable-Bold", size: t) : nil) ?? .systemFont(ofSize: t, weight: .black) }
    static func chica(_ t: CGFloat) -> NSFont { (hayPoppins ? NSFont(name: "Poppins-SemiBold", size: t) : nil) ?? .systemFont(ofSize: t, weight: .semibold) }
    /// La chica, encogida lo justo si ese texto no entra en `tope` (los avisos largos se metían debajo del botón).
    static func chica(_ t: CGFloat, para s: String, tope: Double) -> NSFont {
        let ancho = Double(NSAttributedString(string: s, attributes: [.font: chica(t)]).size().width)
        return ancho <= tope ? chica(t) : chica(t * CGFloat(tope / ancho))
    }
}

func lim(_ x: Double) -> Double { min(1, max(0, x)) }
func sal(_ x: Double) -> Double { let y = 1 - lim(x); return 1 - y * y * y * y }

struct Pintor {
    let g: CGContext
    let t: Double

    func llena(_ p: CGPath, _ c: CGColor) { g.addPath(p); g.setFillColor(c); g.fillPath() }
    func raya(_ p: CGPath, _ c: CGColor, _ ancho: CGFloat) {
        g.addPath(p); g.setStrokeColor(c); g.setLineWidth(ancho); g.setLineCap(.round); g.setLineJoin(.round); g.strokePath()
    }
    func disco(_ c: CGColor, _ x: Double, _ y: Double, _ r: Double) { g.setFillColor(c); g.fillEllipse(in: CGRect(x: x - r, y: y - r, width: 2 * r, height: 2 * r)) }
    func caja(_ c: CGColor, _ r: CGRect) { g.setFillColor(c); g.fill(r) }
    func rec(_ c: CGColor, _ r: CGRect, _ radio: Double) {
        let q = min(radio, Double(min(r.width, r.height)) / 2)
        llena(CGPath(roundedRect: r, cornerWidth: q, cornerHeight: q, transform: nil), c)
    }
    func canto(_ c: CGColor, _ borde: CGColor, _ r: CGRect, _ radio: Double, _ alto: Double) { rec(borde, r.offsetBy(dx: 0, dy: alto), radio); rec(c, r, radio) }

    func rayos(_ x: Double, _ y: Double, _ fondo: CGColor, _ rayo: CGColor) {
        caja(fondo, CGRect(x: 0, y: 0, width: ANCHO, height: ALTO))
        let p = CGMutablePath()
        for i in 0..<16 {
            let a = t * 0.022 + Double(i) * .pi / 8, b = a + .pi / 16
            p.move(to: CGPoint(x: x, y: y))
            p.addLine(to: CGPoint(x: x + 1300 * cos(a), y: y + 1300 * sin(a)))
            p.addLine(to: CGPoint(x: x + 1300 * cos(b), y: y + 1300 * sin(b)))
            p.closeSubpath()
        }
        llena(p, rayo)
    }

    /// `ancla`: 0 = (x, y) es el centro del borde izquierdo · 0,5 = el centro · 1 = el derecho
    @discardableResult
    func texto(_ s: String, _ f: NSFont, _ c: CGColor, _ x: Double, _ y: Double, _ ancla: Double = 0) -> Double {
        let a = NSAttributedString(string: s, attributes: [.font: f, .foregroundColor: NSColor(cgColor: c) ?? .white])
        let m = a.size()
        a.draw(at: CGPoint(x: x - Double(m.width) * ancla, y: y - Double(m.height) / 2))
        return Double(m.width)
    }

    /// Lo que se dibuje en `que`, movido, girado y agrandado.
    func movido(_ x: Double, _ y: Double, _ k: Double = 1, _ grados: Double = 0, _ que: (Pintor) -> Void) {
        g.saveGState()
        g.translateBy(x: x, y: y)
        if grados != 0 { g.rotate(by: grados * .pi / 180) }
        g.scaleBy(x: k, y: k)
        que(self)
        g.restoreGState()
    }

    // animo: 0 normal · 2 no se pudo
    func ojos(_ y: Double, _ k: Double, _ animo: Int, _ mira: CGPoint) {
        if k <= 0.02 { return }
        for lado in [-1.0, 1.0] {
            let x = 45 * lado, r = 31 * k
            disco(TINTA.opacity(0.16), x + 3, y + 6, r); disco(BLANCO, x, y, r)
            if animo == 2 {
                let p = CGMutablePath()
                p.move(to: CGPoint(x: x - 10, y: y - 10)); p.addLine(to: CGPoint(x: x + 10, y: y + 10))
                p.move(to: CGPoint(x: x + 10, y: y - 10)); p.addLine(to: CGPoint(x: x - 10, y: y + 10))
                raya(p, TINTA, 7)
                continue
            }
            let dx = Double(mira.x) - x, dy = Double(mira.y) - y, d = max(1, (dx * dx + dy * dy).squareRoot()), m = min(13, d * 0.09) * k
            disco(TINTA, x + dx / d * m, y + dy / d * m, 15.5 * k)
            disco(BLANCO, x + dx / d * m - 5 * k, y + dy / d * m - 5 * k, 4.4 * k)
        }
    }

    func media(_ arriba: Bool) -> CGPath {              // (el eje va hacia abajo: con el ángulo creciendo, de 180° a 360° pasa por arriba)
        let p = CGMutablePath()
        p.addArc(center: .zero, radius: 132, startAngle: arriba ? .pi : 0, endAngle: arriba ? 2 * .pi : .pi, clockwise: false)
        p.closeSubpath()
        return p
    }

    func brillo(_ y: Double) {
        for (a, b) in [(205.0, 247.0), (256.0, 261.0)] {
            let p = CGMutablePath()
            p.addArc(center: CGPoint(x: 0, y: y), radius: 112, startAngle: a * .pi / 180, endAngle: b * .pi / 180, clockwise: false)
            raya(p, tinte(0xffa58c), 8)
        }
    }

    func go(_ y: Double, _ px: Double) {
        texto("GO", Letra.grande(px), LADRILLO, 0, y + px * 0.05, 0.5)
        texto("GO", Letra.grande(px), BLANCO, 0, y, 0.5)
    }

    // El botón GO con el centro en (0, 0). abre: 0 cerrado, 1 con la boca abierta · hunde: cuánto se aprieta · dentro: lo que cae en la boca
    func boton(abre: Double, hunde: Double, ojos cuanto: Double, animo: Int, mira: CGPoint, dentro: ((Pintor) -> Void)? = nil) {
        disco(TINTA.opacity(0.13), 7, 30, 160)
        if abre <= 0.01 { ojos(-168 + 40 * (1 - lim(cuanto)), cuanto, animo, mira) }
        disco(tinte(0xdadff3), 0, 9, 156); disco(BLANCO, 0, 0, 156); disco(tinte(0xc5cbe8), 0, 4, 139)
        let alto = 30 * (1 - hunde)
        if abre <= 0.01 {
            disco(LADRILLO, 0, 14, 132)
            caja(LADRILLO, CGRect(x: -132, y: 14 - alto, width: 264, height: alto))
            disco(CAPA, 0, 14 - alto, 132)
            brillo(14 - alto); go(14 - alto, 118)
            return
        }
        let sube = 62 * abre
        disco(NOCHE, 0, 6, 130)
        caja(NOCHE, CGRect(x: -130, y: -sube, width: 260, height: sube + 10))
        movido(0, -sube - 4) { p in                                      // el labio de arriba, con los ojos encima
            p.ojos(-116, lim(abre * 1.6), animo, CGPoint(x: Double(mira.x), y: Double(mira.y) + sube))
            p.caja(LADRILLO, CGRect(x: -132, y: -1, width: 264, height: 13))
            p.llena(p.media(true), CAPA)
            p.brillo(0)
        }
        dentro?(self)
        movido(0, 8 * abre) { p in                                       // el de abajo tapa lo que ya se ha comido
            p.movido(0, 14) { q in q.llena(q.media(false), LADRILLO) }
            p.caja(LADRILLO, CGRect(x: -132, y: 0, width: 264, height: 14))
            p.llena(p.media(false), CAPA)
            p.go(56, 72)
        }
    }

    // 0 un video · 1 una letra · 2 la voz · 3 entiende lo que dices · 4 ve lo que sale · 5 la IA grande
    func pieza(_ n: Int) {
        switch n {
        case 0:
            canto(PLANO, tinte(0x1941a0), CGRect(x: -44, y: -58, width: 88, height: 112), 20, 8)
            let p = CGMutablePath(); p.move(to: CGPoint(x: -12, y: -20)); p.addLine(to: CGPoint(x: 20, y: -2)); p.addLine(to: CGPoint(x: -12, y: 16)); p.closeSubpath()
            llena(p, BLANCO); raya(p, BLANCO, 6)
        case 1:
            canto(PLANO, tinte(0x1941a0), CGRect(x: -46, y: -46, width: 92, height: 88), 24, 8)
            texto("Aa", Letra.grande(44), BLANCO, 0, -2, 0.5)
        case 2:
            canto(BLANCO, tinte(0xc9cede), CGRect(x: -50, y: -42, width: 100, height: 78), 22, 8)
            for j in 0..<7 {
                let n = Double(j), a: Double = sin(t * 4.2 + n * 1.1), b: Double = sin(t * 1.7 + n * 0.6)
                let h: Double = 7 + 22 * abs(a * b)
                rec(j == 3 || j == 5 ? CAPA : TINTA, CGRect(x: -31 + Double(j) * 9.4, y: -3 - h, width: 5.6, height: 2 * h), 2.8)
            }
        case 3:
            canto(MORA, tinte(0x5d1d8c), CGRect(x: -52, y: -40, width: 104, height: 70), 24, 7)
            rec(BLANCO, CGRect(x: -34, y: -21, width: 68, height: 9), 4.5); rec(MANGO, CGRect(x: -34, y: -3, width: 44, height: 9), 4.5)
        case 4:
            canto(BLANCO, tinte(0xc9cede), CGRect(x: -50, y: -38, width: 100, height: 70), 35, 7)
            let m = 11 * sin(t * 1.3)
            disco(PLANO, m, -3, 23); disco(TINTA, m, -3, 11.5); disco(BLANCO, m - 7, -11, 6)
        default:
            let p = CGMutablePath()
            p.move(to: CGPoint(x: 0, y: -48))
            for (cx, cy, x, y) in [(6.0, -6.0, 42.0, 0.0), (6.0, 6.0, 0.0, 48.0), (-6.0, 6.0, -42.0, 0.0), (-6.0, -6.0, 0.0, -48.0)] {
                p.addQuadCurve(to: CGPoint(x: x, y: y), control: CGPoint(x: cx, y: cy))
            }
            movido(0, 6) { q in q.llena(p, LADRILLO) }
            llena(p, CAPA)
        }
    }
}

// (x, y, giro, tamaño, desde qué nivel, qué es)
let ALREDEDOR: [(Double, Double, Double, Double, Int, Int)] = [(404, 96, -8, 0.78, 0, 0), (722, 92, 10, 0.78, 0, 1), (730, 372, -7, 0.78, 0, 2),
                                                               (396, 384, 7, 0.78, 1, 3), (738, 232, 6, 0.66, 1, 4), (478, 436, 12, 0.6, 2, 5)]

// ---------------------------------------------------------------------------------------------------------------- vista
/// El lienzo: una NSView que se dibuja entera cada vez que se le pide.
final class Lienzo: NSView {
    var pinta: ((Pintor) -> Void)?
    var t = 0.0
    override var isFlipped: Bool { true }
    override func draw(_ sucio: NSRect) {
        guard let g = NSGraphicsContext.current?.cgContext else { return }
        NSBezierPath(roundedRect: bounds, xRadius: 24, yRadius: 24).addClip()       // (las esquinas de la ventana: SwiftUI no siempre recorta una NSView)
        pinta?(Pintor(g: g, t: t))
    }
    override func hitTest(_ p: NSPoint) -> NSView? { nil }                // (lo que se toca son los botones de encima)
}

struct LienzoVivo: NSViewRepresentable {
    let t: Double
    let pinta: (Pintor) -> Void
    func makeNSView(context: Context) -> Lienzo { Lienzo() }
    func updateNSView(_ v: Lienzo, context: Context) { v.pinta = pinta; v.t = t; v.needsDisplay = true }
}

struct VistaInstalador: View {
    @ObservedObject var av: Avance
    let version: String
    let icono: NSImage?
    let empezar: () -> Void
    let verRegistro: () -> Void
    let cerrar: () -> Void
    @State private var encima = false

    var body: some View {
        TimelineView(.animation(minimumInterval: 1.0 / 30.0)) { ctx in
            let t = ctx.date.timeIntervalSinceReferenceDate.truncatingRemainder(dividingBy: 100_000)
            ZStack(alignment: .topLeading) {
                LienzoVivo(t: t, pinta: pintar).frame(width: ANCHO, height: ALTO)
                controles
            }
            .frame(width: ANCHO, height: ALTO)
            .clipShape(RoundedRectangle(cornerRadius: 24, style: .circular))
        }
        .frame(width: ANCHO, height: ALTO)
    }

    // ---- lo que se toca (el dibujo va en el lienzo de debajo)
    @ViewBuilder var controles: some View {
        if av.estado == "elegir" {
            Button(action: empezar) { Color.clear.contentShape(Circle()) }
                .buttonStyle(.plain).frame(width: 312 * BK, height: 312 * BK).offset(x: BX - 156 * BK, y: BY - 156 * BK)
                .onHover { encima = $0 }.keyboardShortcut(.defaultAction).accessibilityLabel(T("Instalar", "Install"))
            if av.niveles.count > 1 {
                ForEach(Array(av.niveles.enumerated()), id: \.offset) { i, n in
                    Button(action: { av.nivel = i; av.tNivel = Date() }) { Color.clear.contentShape(Rectangle()) }
                        .buttonStyle(.plain).frame(width: 300, height: 46).offset(x: 40, y: 236 + Double(i) * 56).accessibilityLabel(n.nombre)
                }
            }
        }
        if av.estado != "instalando" && av.estado != "listo" {
            Button(action: cerrar) { Color.clear.contentShape(Circle()) }.buttonStyle(.plain).frame(width: 34, height: 34).offset(x: ANCHO - 46, y: 12)
                .keyboardShortcut(.cancelAction).accessibilityLabel(T("Cerrar", "Close"))
        }
        if av.estado == "error" {
            Button(action: verRegistro) { Color.clear.contentShape(Capsule()) }.buttonStyle(.plain).frame(width: 190, height: 46).offset(x: 40, y: 390)
                .accessibilityLabel(T("Ver registro", "Show log"))
        }
    }

    func barra(_ p: Pintor, _ c: CGColor) {
        icono?.draw(in: NSRect(x: 38, y: 16, width: 24, height: 24), from: .zero, operation: .sourceOver, fraction: 1, respectFlipped: true, hints: nil)
        p.texto("CineCaptions \(version)", Letra.chica(13), c, 70, 28)
        if av.estado != "instalando" && av.estado != "listo" {
            let q = CGMutablePath()
            q.move(to: CGPoint(x: ANCHO - 34, y: 24)); q.addLine(to: CGPoint(x: ANCHO - 24, y: 34))
            q.move(to: CGPoint(x: ANCHO - 24, y: 24)); q.addLine(to: CGPoint(x: ANCHO - 34, y: 34))
            p.raya(q, c, 1.8)
        }
    }

    func pintar(_ p: Pintor) {
        switch av.estado {
        case "elegir": pintarElegir(p)
        case "error": pintarError(p)
        default: pintarInstalando(p)
        }
    }

    func pintarElegir(_ p: Pintor) {
        let s = Date().timeIntervalSince(av.tEstado)
        p.rayos(BX, BY, MANGO, RAYO)
        for (i, a) in ALREDEDOR.enumerated() where a.4 <= av.nivel {
            let desde = a.4 == 0 ? s - 0.25 : min(s - 0.25, Date().timeIntervalSince(av.tNivel))
            // (en cuentas cortas: una sola larga y el compilador de Swift se rinde)
            let j = Double(i), u: Double = max(0, desde - j * 0.05)
            let k: Double = 1 - exp(-7 * u) * cos(9 * u)
            if k <= 0.02 { continue }
            let falta: Double = 1 - min(1, k), flota: Double = 4 * sin(p.t * 1.5 + j * 1.9), gira: Double = a.2 + 2.5 * sin(p.t * 1.1 + j)
            let x: Double = a.0 + (BX - a.0) * falta, y: Double = a.1 + (BY - a.1) * falta + flota
            p.movido(x, y, a.3 * k, gira) { q in q.pieza(a.5) }
        }
        let llega: Double = 1 - exp(-7 * s) * cos(9 * s)
        let late: Double = 1 + 0.012 * sin(p.t * 3.2) + (encima ? 0.02 : 0)
        p.movido(BX, BY + (1 - llega) * 380, BK * late) { q in
            q.boton(abre: 0, hunde: encima ? 0.35 : 0, ojos: encima ? 1 : 0, animo: 0, mira: CGPoint(x: 0, y: 200))
        }
        let n = av.niveles[min(av.nivel, av.niveles.count - 1)]
        let ancho = p.texto("\(Int(max(1, n.gb.rounded())))", Letra.grande(128), TINTA, 34, 128)
        p.texto("GB", Letra.grande(38), TINTA, 42 + ancho, 156)
        p.texto(T("de IA, en segundo plano", "of AI, in the background"), Letra.chica(15), TINTA.opacity(0.85), 42, 206)
        if av.niveles.count > 1 {
            for (i, n) in av.niveles.enumerated() {
                let r = CGRect(x: 40, y: 236 + Double(i) * 56, width: 300, height: 44), si = i == av.nivel
                if si { p.canto(TINTA, tinte(0x12172e), r, 15, 5) } else { p.rec(BLANCO.opacity(0.45), r, 15) }
                p.disco(si ? CAPA : TINTA.opacity(0.18), 62, Double(r.midY), 7.5)
                p.texto(n.nombre, Letra.grande(19), si ? BLANCO : TINTA, 80, Double(r.midY))
                p.texto("\(Int(max(1, n.gb.rounded()))) GB", Letra.chica(14), (si ? BLANCO : TINTA).opacity(0.85), 324, Double(r.midY), 1)
            }
        }
        barra(p, TINTA)
    }

    func pintarInstalando(_ p: Pintor) {
        let listo = av.estado == "listo", s = Date().timeIntervalSince(av.tEstado), v = listo ? 100 : av.valor
        let linea = CGRect(x: 0, y: 0, width: ANCHO * min(1, v / 100), height: ALTO)
        for (fondo, rayo, tinta, dentro) in [(PLANO, PLANO2, BLANCO, false), (MANGO, RAYO, TINTA, true)] {
            let q = p
            q.g.saveGState()
            if dentro { q.g.clip(to: linea) }
            q.rayos(BX, BY, fondo, rayo)
            if listo { q.texto(T("Listo.", "Done."), Letra.grande(104), tinta, 34, 210) } else {
                q.texto("\(Int(v.rounded(.down)))", Letra.grande(178), tinta, 30, 196)
                q.texto(dice, Letra.chica(17, para: dice, tope: 380), tinta, 42, 318)
                q.texto(medida, Letra.chica(14, para: medida, tope: 380), tinta.opacity(0.8), 42, 344)
            }
            barra(q, tinta)
            q.g.restoreGState()
        }
        // lo que cae, uno tras otro; la boca se cierra un momento al tragarlo
        let ciclo = p.t / 0.52, f = ciclo - ciclo.rounded(.down), n = Int(ciclo) % 6, come = exp(-11 * f * 0.52)
        let empieza: Double = lim(Date().timeIntervalSince(av.tEmpieza) * 3)
        let abre: Double = listo ? max(0, 1 - s * 4) : empieza * (1 - 0.6 * come)
        let x = Double((n * 73) % 120) - 60, y = -400 + 434 * f * f
        p.movido(BX, BY + 14, BK) { b in
            b.boton(abre: abre, hunde: 0, ojos: 1, animo: 0, mira: listo ? CGPoint(x: -300, y: 0) : CGPoint(x: x, y: y)) { q in
                if !listo { q.movido(x * (1 - 0.5 * f), y, 0.8 * (1 - 0.2 * f), (1 - f) * 70) { r in r.pieza(n) } }
            }
        }
    }

    var dice: String {
        if av.paso == 0 { return T("Preparando", "Getting ready") }
        return av.paso == 1 ? T("Copiando a Aplicaciones", "Copying to Applications") : PASOS[av.paso - 1]
    }

    var medida: String {
        var r = av.paso == 1 && av.mbTotal > 0 ? "\(Int(av.mbHecho)) \(T("de", "of")) \(Int(av.mbTotal)) MB" : (av.avisos[av.paso].isEmpty ? "" : av.avisos[av.paso])
        if r.isEmpty, let q = av.quedan { r = q < 1.5 ? T("casi listo", "almost done") : T("quedan \(Int(q.rounded(.up))) s", "\(Int(q.rounded(.up))) s left") }
        return r
    }

    func pintarError(_ p: Pintor) {
        let s = Date().timeIntervalSince(av.tEstado)
        p.rayos(BX, BY, PLANO, PLANO2)
        let u: Double = max(0, s - 0.3)
        let no: Double = 13 * exp(-4 * u) * sin(30 * u)
        p.movido(BX + no, BY + 14, BK) { q in q.boton(abre: 0, hunde: 0.5, ojos: 1, animo: 2, mira: .zero) }
        p.texto(T("No se", "Didn't"), Letra.grande(70), BLANCO, 38, 112)
        p.texto(T("pudo.", "work."), Letra.grande(70), BLANCO, 38, 182)
        NSAttributedString(string: av.mensaje, attributes: [.font: Letra.chica(15), .foregroundColor: NSColor.white]).draw(in: NSRect(x: 42, y: 236, width: 300, height: 140))
        p.canto(MANGO, tinte(0xbd952d), CGRect(x: 40, y: 390, width: 190, height: 44), 22, 6)
        p.texto(T("Ver registro", "Show log"), Letra.grande(18), TINTA, 135, 412, 0.5)
        barra(p, BLANCO)
    }
}

// ---------------------------------------------------------------------------------------------------------------- app
/// v6.02: la máscara del vidrio: un rectángulo redondeado que se estira sin deformar las esquinas.
func mascaraRedondeada(_ radio: CGFloat) -> NSImage {
    let lado = radio * 2 + 1
    let img = NSImage(size: NSSize(width: lado, height: lado), flipped: false) { r in
        NSColor.black.setFill()
        NSBezierPath(roundedRect: r, xRadius: radio, yRadius: radio).fill()
        return true
    }
    img.capInsets = NSEdgeInsets(top: radio, left: radio, bottom: radio, right: radio)
    img.resizingMode = .stretch
    return img
}

final class VentanaSinMarco: NSWindow {
    override var canBecomeKey: Bool { true }
    override var canBecomeMain: Bool { true }
}

final class Instalador: NSObject, NSApplicationDelegate {
    let av = Avance()
    var ventana: NSWindow?
    var reloj: Timer?
    var proceso: Process?
    var rutaAvance = ""
    var rutaRegistro = ""
    var pos: UInt64 = 0
    var resto = Data()
    var antes = Date()
    var terminado = false
    var demo: [(Double, String)] = []
    var tDemo = Date()
    let args = CommandLine.arguments
    var esDemo: Bool { args.contains("--demo") || args.contains("--demo-error") || args.contains("--demo-elegir") }
    lazy var recursos = Bundle.main.resourcePath ?? "."
    lazy var version = (Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String) ?? "?"
    lazy var paquete = buscarPaquete(version)

    func applicationDidFinishLaunching(_ n: Notification) {
        // ya instalado (igual o más nuevo): solo se abre CineCaptions (y se expulsa el disco, que ya no hace falta)
        if !esDemo, let inst = versionInstalada(), let app = appInstalada(), numeroVersion(inst) >= numeroVersion(version) {
            av.estado = "listo"                         // (si no, applicationShouldTerminate no lo deja cerrarse: medido en GitHub)
            abrir(app)
            // sin esperar la confirmación de macOS (con algunas apps tarda o no llega: medido en GitHub)
            DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) { self.expulsarDisco(); NSApp.terminate(nil) }
            return
        }
        let icono = NSImage(contentsOfFile: recursos + "/logo_cinecaptions.png") ?? NSApp.applicationIconImage
        Letra.cargar(recursos)
        av.nivel = min(1, av.niveles.count - 1)
        av.tEstado = Date()
        let vista = VistaInstalador(av: av, version: version, icono: icono,
                                    empezar: { [weak self] in self?.pulsarGo() },
                                    verRegistro: { [weak self] in self?.verRegistro() },
                                    cerrar: { NSApp.terminate(nil) })
        let w = VentanaSinMarco(contentRect: NSRect(x: 0, y: 0, width: ANCHO, height: ALTO), styleMask: [.borderless],
                                backing: .buffered, defer: false)
        w.isOpaque = false
        w.backgroundColor = .clear
        w.hasShadow = true
        w.isMovableByWindowBackground = true
        w.title = T("Instalar CineCaptions", "Install CineCaptions")
        // v6.02: vidrio nativo de macOS (desenfoque de lo que hay detrás), recortado con las mismas esquinas continuas de 24 que la vista
        let vidrio = NSVisualEffectView(frame: NSRect(x: 0, y: 0, width: ANCHO, height: ALTO))
        vidrio.material = .hudWindow
        vidrio.blendingMode = .behindWindow
        vidrio.state = .active
        vidrio.maskImage = mascaraRedondeada(24)
        let host = NSHostingView(rootView: vista)
        host.frame = vidrio.bounds
        host.autoresizingMask = [.width, .height]
        vidrio.addSubview(host)
        w.contentView = vidrio
        w.center()
        w.makeKeyAndOrderFront(nil)
        ventana = w
        ponerMenu()
        NSApp.activate(ignoringOtherApps: true)
        if args.contains("--demo") || args.contains("--demo-error") || args.contains("--empezar") { pulsarGo() }
        antes = Date()
        reloj = Timer.scheduledTimer(withTimeInterval: 1.0 / 30.0, repeats: true) { [weak self] _ in self?.tic() }
    }

    // ⌘Q (menú) se puede siempre: nunca queda nada a medias (instalar.sh, al recibir SIGTERM, borra la copia aún sin renombrar y la
    // instalada sigue como estaba). Antes se cancelaba y, con la ventana sin marco, solo quedaba «Forzar salida» (y no dejaba apagar)
    func applicationShouldTerminate(_ s: NSApplication) -> NSApplication.TerminateReply {
        if let p = proceso, p.isRunning { p.terminate() }
        return .terminateNow
    }

    func ponerMenu() {
        let barra = NSMenu()
        let item = NSMenuItem()
        barra.addItem(item)
        let menu = NSMenu()
        menu.addItem(withTitle: T("Salir de Instalar CineCaptions", "Quit Install CineCaptions"),
                     action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        item.submenu = menu
        NSApp.mainMenu = barra
    }

    func pulsarGo() {
        guard av.estado == "elegir" else { return }
        av.estado = "instalando"
        av.tPaso = Date(); av.tEmpieza = Date()
        if esDemo { empezarDemo() } else { empezar() }
    }

    // ---- la instalación de verdad: instalar.sh
    func empezar() {
        let fm = FileManager.default
        try? fm.createDirectory(atPath: HOME + "/DaVinciSubtitles", withIntermediateDirectories: true)
        rutaRegistro = HOME + "/DaVinciSubtitles/instalacion_mac.log"
        rutaAvance = NSTemporaryDirectory() + "cinecaptions_avance_\(ProcessInfo.processInfo.processIdentifier).txt"
        fm.createFile(atPath: rutaAvance, contents: Data())
        guard let origen = paquete?.app else {
            av.evento("FALLO\t" + T("No encuentro CineCaptions en el disco. Abre otra vez el .dmg que descargaste y haz doble clic en «Instalar CineCaptions».",
                                    "CineCaptions is not on the disk. Open the downloaded .dmg again and double-click «Install CineCaptions»."))
            return
        }
        let p = Process()
        p.executableURL = URL(fileURLWithPath: "/bin/bash")
        p.arguments = [recursos + "/instalar.sh"]
        var env = ProcessInfo.processInfo.environment
        env["CINECAPTIONS_ORIGEN"] = origen
        env["CINECAPTIONS_VERSION"] = version
        env["CINECAPTIONS_AVANCE"] = rutaAvance
        env["CINECAPTIONS_LOG"] = rutaRegistro
        env["CINECAPTIONS_IDIOMA"] = ES ? "es" : "en"
        env["CINECAPTIONS_IA"] = av.niveles[min(av.nivel, av.niveles.count - 1)].id      // (lo hereda la app: instalar_mac.py)
        p.environment = env
        p.standardInput = FileHandle.nullDevice
        p.standardOutput = FileHandle.nullDevice
        p.standardError = FileHandle.nullDevice
        p.terminationHandler = { [weak self] proc in
            let st = proc.terminationStatus
            DispatchQueue.main.async { self?.termino(st) }
        }
        do {
            try p.run()
            proceso = p
        } catch {
            av.evento("FALLO\t" + T("No se pudo empezar la instalación: ", "The installation could not start: ") + error.localizedDescription)
        }
    }

    func leer() {
        guard !rutaAvance.isEmpty, let fh = FileHandle(forReadingAtPath: rutaAvance) else { return }
        defer { try? fh.close() }
        do { try fh.seek(toOffset: pos) } catch { return }
        let datos = fh.readDataToEndOfFile()
        if datos.isEmpty { return }
        pos += UInt64(datos.count)
        resto.append(datos)
        while let i = resto.firstIndex(of: 0x0A) {
            let linea = Data(resto[resto.startIndex..<i])
            resto = Data(resto[resto.index(after: i)...])
            av.evento(String(decoding: linea, as: UTF8.self))
        }
    }

    func termino(_ st: Int32) {
        leer()
        if av.estado == "instalando" {
            if st == 0 {
                av.evento("FIN\t")
            } else {
                av.evento("FALLO\t" + T("El instalador se detuvo antes de terminar (código \(st)). Ábrelo otra vez; si se repite, envíanos el registro.",
                                        "The installer stopped before finishing (code \(st)). Open it again; if it happens again, send us the log."))
            }
        }
    }

    func tic() {
        let ahora = Date()
        let dt = min(0.1, max(0, ahora.timeIntervalSince(antes)))
        antes = ahora
        if esDemo { alimentarDemo() } else { leer() }
        if av.estado != "elegir" { av.avanzar(dt) }
        if av.estado == "listo" && !terminado && !esDemo {
            terminado = true
            abrirCineCaptionsYSalir()
        }
    }

    // ---- al terminar: CineCaptions YA (sin cuenta atrás), el instalador se cierra y el disco se expulsa
    func abrirCineCaptionsYSalir() {
        if let app = av.appFinal ?? appInstalada() {                 // (la que acaba de instalar: podía no ser la de /Applications)
            abrir(app)
        }
        expulsarDisco()
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.6) { NSApp.terminate(nil) }
    }

    // el disco del que vino, cuando este instalador ya se cerró (un proceso aparte que espera; si sigue ocupado, a la fuerza)
    func expulsarDisco() {
        guard let vol = paquete?.volumen ?? buscarPaquete(version)?.volumen, !CommandLine.arguments.contains("--sin-expulsar") else { return }
        let expulsar = Process()
        expulsar.executableURL = URL(fileURLWithPath: "/bin/sh")
        // (MEDIDO en macOS 26: con la ventana del disco abierta en el Finder, el primer intento sale «ocupado»: se insiste y al final a la fuerza)
        expulsar.arguments = ["-c", "sleep 2; for i in 1 2 3 4; do /usr/bin/hdiutil detach \"$1\" -quiet && exit 0; sleep 2; done; " +
                              "/usr/bin/hdiutil detach \"$1\" -force -quiet; exit 0", "expulsar", vol]
        expulsar.standardInput = FileHandle.nullDevice
        expulsar.standardOutput = FileHandle.nullDevice
        expulsar.standardError = FileHandle.nullDevice
        try? expulsar.run()
    }

    func verRegistro() {
        guard !rutaRegistro.isEmpty, let texto = try? String(contentsOfFile: rutaRegistro, encoding: .utf8) else { return }
        let limpio = (rutaRegistro as NSString).deletingPathExtension + "_para_leer.txt"
        try? quitarANSI(texto).write(toFile: limpio, atomically: true, encoding: .utf8)
        let p = Process()
        p.executableURL = URL(fileURLWithPath: "/usr/bin/open")
        p.arguments = ["-e", limpio]
        try? p.run()
    }

    // ---- simulación (--demo / --demo-error)
    func empezarDemo() {
        tDemo = Date()
        demo = [(0.0, "PASO\tPreparando"), (0.4, "PASO\t1/7  App"), (0.6, "DETALLE\t" + T("Copiando… 640 de 1256 MB", "Copying… 640 of 1256 MB")),
                (4.2, "OK\t/Applications/CineCaptions.app"), (4.4, "PASO\t2/7  Permiso"), (4.9, "OK\t" + T("Lista para abrir", "Ready to open")),
                (5.1, "PASO\t3/7  Scripts")]
        if args.contains("--demo-error") {
            demo.append((6.0, "FALLO\t" + T("No se pudieron copiar los scripts de DaVinci Resolve.", "The DaVinci Resolve scripts could not be copied.")))
        } else {
            demo += [(6.0, "OK\t" + T("14 scripts en el menú de Resolve", "14 scripts in the Resolve menu")), (6.2, "PASO\t4/7  Fuentes"),
                     (7.4, "OK\t" + T("21 tipografías", "21 fonts")), (7.6, "PASO\t5/7  Servicio"),
                     (8.4, "OK\t" + T("Cada hora, sin contraseña", "Every hour, no password")), (8.6, "PASO\t6/7  Dock"),
                     (9.2, "OK\t" + T("Fijado en el Dock", "Pinned to the Dock")), (9.4, "PASO\t7/7  Motor"),
                     (9.8, "OK\t" + T("Bajando en segundo plano", "Downloading in the background")), (10.2, "FIN\t\(version)")]
        }
    }

    func alimentarDemo() {
        let k = Date().timeIntervalSince(tDemo)
        while let e = demo.first, e.0 <= k {
            demo.removeFirst()
            av.evento(e.1)
        }
    }
}

@main
struct Principal {
    static func main() {
        let a = CommandLine.arguments
        if let i = a.firstIndex(of: "--plan"), a.count > i + 3, let ram = Double(a[i + 1]), let libre = Double(a[i + 2]) {
            print(CineIA.niveles(memoria: ram, libre: libre, apple: a[i + 3] == "arm64").map { "\($0.id)=" + String(format: "%.2f", $0.gb) }.joined(separator: " "))
            return
        }
        let app = NSApplication.shared
        let delegado = Instalador()
        app.delegate = delegado
        app.setActivationPolicy(.regular)
        app.run()
    }
}
