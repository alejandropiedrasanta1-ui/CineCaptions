# CineCaptions · By Cinema Productions
# 1_codigo/certificados.py — en qué certificados confían las descargas, y quién se pone en medio cuando uno no vale.
"""
v6.16 (informe #217 de un cliente: «falta el modelo de voz Qwen3-ASR» cada día, con CERTIFICATE_VERIFY_FAILED «self-signed certificate in certificate
chain»). Un antivirus o un filtro de red que analiza el HTTPS firma las webs con SU certificado, que instala en el almacén de Windows. El programa solo
miraba la lista de certifi, donde ese certificado no está: el navegador entraba y CineCaptions no.

    contexto()               el SSLContext de las descargas: el almacén de Windows Y certifi (en la Mac, certifi como siempre)
    es_de_certificado(e)     ¿ese error es de un certificado? (reintentar no lo arregla)
    por_que_falla(sitio)     una frase con quién intercepta «sitio» (el nombre que firma su certificado), o None si la conexión es buena o no hay red

La licencia NO usa esto a propósito (licencia._ssl sigue solo con certifi): con el almacén de Windows, cualquiera podría instalar un certificado suyo y
contestar en lugar de la tienda. Los motores de IA hacen lo mismo en su Python con truststore (motor_qwen/descargas_ia.py, motor_compat/worker.py).
"""
import socket
import ssl
import sys

FRASE = 'la conexión segura con'            # (por aquí empieza lo que da por_que_falla: lo reconocen registro_ayuda y salud)
_FUERA_DE_FECHA = (9, 10)                   # X509_V_ERR_CERT_NOT_YET_VALID, X509_V_ERR_CERT_HAS_EXPIRED
_OTRO_NOMBRE = 62                           # X509_V_ERR_HOSTNAME_MISMATCH


def contexto():
    """None si no se pudo armar (urllib usa entonces el suyo)."""
    try:
        import certifi
        if sys.platform != 'win32':
            return ssl.create_default_context(cafile=certifi.where())
        c = ssl.create_default_context()                    # (sin cafile: carga el almacén de Windows)
        c.load_verify_locations(certifi.where())            # Windows trae sus raíces según las va necesitando: con certifi están todas
        # Python 3.13+ exige además unos campos que los certificados de muchos antivirus y cortafuegos no traen; Windows y los navegadores no los
        # piden. La cadena, la fecha y el nombre del sitio se siguen comprobando igual
        c.verify_flags &= ~ssl.VERIFY_X509_STRICT
        return c
    except Exception:
        return None


def es_de_certificado(e):
    return isinstance(getattr(e, 'reason', None) or e, ssl.SSLCertVerificationError)


def _quien_firma(der):
    """El nombre de quien firma ese certificado (DER), o ''."""
    try:
        c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        c.load_verify_locations(cadata=der)
        datos = {clave: valor for parte in c.get_ca_certs()[0]['issuer'] for clave, valor in parte}
        return str(datos.get('commonName') or datos.get('organizationName') or '').strip()[:80]
    except Exception:
        return ''


def por_que_falla(sitio, puerto=443, espera=8):
    """Abre una conexión con `sitio` (no pide ni manda nada) y dice por qué su certificado no vale. Usa la red: nunca en el hilo de la interfaz."""
    try:
        c = contexto() or ssl.create_default_context()
        with socket.create_connection((sitio, puerto), timeout=espera) as s, c.wrap_socket(s, server_hostname=sitio):
            return None
    except ssl.SSLCertVerificationError as e:
        codigo = e.verify_code
    except (OSError, ValueError):
        return None
    if codigo in _FUERA_DE_FECHA:
        return f'{FRASE} {sitio} no se pudo comprobar: su certificado está fuera de fecha (revisa la fecha y la hora del equipo)'
    if codigo == _OTRO_NOMBRE:
        return f'{FRASE} {sitio} está interceptada: contesta otro servidor'
    nombre = ''
    try:
        c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)         # solo para LEER el certificado que nos dan; por aquí no se baja nada
        c.check_hostname = False
        c.verify_mode = ssl.CERT_NONE
        with socket.create_connection((sitio, puerto), timeout=espera) as s, c.wrap_socket(s, server_hostname=sitio) as t:
            nombre = _quien_firma(t.get_unverified_chain()[-1])
    except (OSError, ValueError, IndexError, AttributeError):
        pass
    return f'{FRASE} {sitio} está interceptada' + (f' por «{nombre}»' if nombre else '')
