"""Lectura de correo del proveedor (IMAP) + resumen con Claude.

100% manual: solo se dispara cuando el usuario presiona el botón en el dashboard.
- Lee los últimos correos del proveedor vía imaplib (sin OAuth).
- Se los pasa a Claude (claude-sonnet-4-6) junto con los pedidos abiertos.
- Devuelve un resumen por pedido abierto. NO se guarda en la base de datos.

Credenciales en variables de entorno (.env):
  ANTHROPIC_API_KEY, MAIL_HOST, MAIL_USER, MAIL_PASS, MAIL_PROVEEDOR
"""

import os
import imaplib
import email
from datetime import date, timedelta
from email.header import decode_header

from config import MODELO_CLAUDE
from logic import pedidos

# Cuántos correos recientes del proveedor leer y de cuántos días atrás.
MAX_CORREOS = 20
DIAS_ATRAS = 60
# Límite de caracteres por cuerpo de correo (para no inflar el prompt).
MAX_CHARS_CUERPO = 2000


def _faltan_variables():
    """Devuelve la lista de variables de entorno requeridas que faltan."""
    requeridas = ["ANTHROPIC_API_KEY", "MAIL_HOST", "MAIL_USER",
                  "MAIL_PASS", "MAIL_PROVEEDOR"]
    return [v for v in requeridas if not os.environ.get(v)]


def _decodificar_cabecera(valor):
    """Decodifica una cabecera de correo (asunto, remitente) a texto legible."""
    if not valor:
        return ""
    partes = []
    for texto, charset in decode_header(valor):
        if isinstance(texto, bytes):
            partes.append(texto.decode(charset or "utf-8", errors="replace"))
        else:
            partes.append(texto)
    return "".join(partes)


def _extraer_cuerpo(msg):
    """Extrae el texto plano de un mensaje de correo (recorre multipart)."""
    if msg.is_multipart():
        for parte in msg.walk():
            if parte.get_content_type() == "text/plain" and \
               "attachment" not in str(parte.get("Content-Disposition", "")):
                carga = parte.get_payload(decode=True)
                if carga:
                    charset = parte.get_content_charset() or "utf-8"
                    return carga.decode(charset, errors="replace")
        return ""
    carga = msg.get_payload(decode=True)
    if carga:
        charset = msg.get_content_charset() or "utf-8"
        return carga.decode(charset, errors="replace")
    return ""


def _leer_correos():
    """Se conecta por IMAP y devuelve los correos recientes del proveedor.

    Cada correo es un dict: {fecha, asunto, cuerpo}. Lanza RuntimeError con un
    mensaje en español si falla la conexión o el login.
    """
    host = os.environ["MAIL_HOST"]
    usuario = os.environ["MAIL_USER"]
    clave = os.environ["MAIL_PASS"]
    proveedor = os.environ["MAIL_PROVEEDOR"]

    try:
        imap = imaplib.IMAP4_SSL(host)
    except Exception as e:
        raise RuntimeError(f"No se pudo conectar al servidor de correo: {e}")

    try:
        try:
            imap.login(usuario, clave)
        except imaplib.IMAP4.error:
            raise RuntimeError(
                "Login de correo fallido. Revisá MAIL_USER y MAIL_PASS "
                "(en Gmail usá una 'app password', no tu clave normal)."
            )

        imap.select("INBOX")

        # Buscar correos del proveedor de los últimos DIAS_ATRAS días.
        desde = (date.today() - timedelta(days=DIAS_ATRAS)).strftime("%d-%b-%Y")
        estado, datos = imap.search(
            None, "FROM", f'"{proveedor}"', "SINCE", desde
        )
        if estado != "OK":
            return []

        ids = datos[0].split()
        ids = ids[-MAX_CORREOS:]  # los más recientes

        correos = []
        for num in reversed(ids):  # del más nuevo al más viejo
            estado, datos_msg = imap.fetch(num, "(RFC822)")
            if estado != "OK" or not datos_msg or not datos_msg[0]:
                continue
            msg = email.message_from_bytes(datos_msg[0][1])
            cuerpo = _extraer_cuerpo(msg).strip()
            correos.append({
                "fecha": _decodificar_cabecera(msg.get("Date")),
                "asunto": _decodificar_cabecera(msg.get("Subject")),
                "cuerpo": cuerpo[:MAX_CHARS_CUERPO],
            })
        return correos
    finally:
        try:
            imap.logout()
        except Exception:
            pass


def _pedidos_abiertos():
    """Devuelve los pedidos que aún no están cobrados (los 'abiertos')."""
    return [p for p in pedidos.listar_pedidos() if p["estatus"] != "cobrado"]


def _construir_prompt(abiertos, correos):
    """Arma el texto que se le pasa a Claude."""
    lineas = ["PEDIDOS ABIERTOS:"]
    for p in abiertos:
        cliente = " ".join(filter(None, [p.get("cliente_nombre"),
                                          p.get("cliente_apellido")])) or "sin cliente"
        lineas.append(
            f"- Pedido #{p['id']}: {p['descripcion']} "
            f"(cliente: {cliente}, estatus actual: {p['estatus']})"
        )

    lineas.append("\nCORREOS RECIENTES DEL PROVEEDOR:")
    for i, c in enumerate(correos, 1):
        lineas.append(
            f"\n[Correo {i}] Fecha: {c['fecha']}\nAsunto: {c['asunto']}\n"
            f"{c['cuerpo']}"
        )
    return "\n".join(lineas)


def revisar_correo():
    """Lee el correo del proveedor y devuelve un resumen por pedido abierto.

    Devuelve un dict: {"resumen": str, "correos_leidos": int, "pedidos_abiertos": int}.
    Lanza RuntimeError con un mensaje en español si algo falla.
    """
    faltan = _faltan_variables()
    if faltan:
        raise RuntimeError(
            "Faltan variables de entorno: " + ", ".join(faltan) +
            ". Completá el archivo .env (ver .env.example)."
        )

    abiertos = _pedidos_abiertos()
    if not abiertos:
        return {
            "resumen": "No hay pedidos abiertos, así que no hay nada que revisar.",
            "correos_leidos": 0,
            "pedidos_abiertos": 0,
        }

    correos = _leer_correos()
    if not correos:
        return {
            "resumen": "No se encontraron correos recientes del proveedor.",
            "correos_leidos": 0,
            "pedidos_abiertos": len(abiertos),
        }

    # Import diferido: solo se necesita anthropic cuando se llama a esta función.
    import anthropic

    cliente = anthropic.Anthropic()  # toma ANTHROPIC_API_KEY del entorno

    sistema = (
        "Sos un asistente que ayuda a gestionar pedidos de productos "
        "personalizados. Te paso la lista de pedidos abiertos y los correos "
        "recientes del proveedor. Devolvé, en español y de forma breve, un "
        "resumen del estado de cada pedido abierto según lo que digan los "
        "correos (por ejemplo: muestra enviada, orden confirmada, demora en "
        "shipping, etc.). Si un correo no corresponde a ningún pedido, "
        "mencionalo al final en una sección 'Otros'. Si un pedido no tiene "
        "novedades en los correos, decilo explícitamente. Usá viñetas."
    )

    try:
        respuesta = cliente.messages.create(
            model=MODELO_CLAUDE,
            max_tokens=2048,
            system=sistema,
            messages=[
                {"role": "user", "content": _construir_prompt(abiertos, correos)}
            ],
        )
    except anthropic.AuthenticationError:
        raise RuntimeError("La ANTHROPIC_API_KEY es inválida.")
    except anthropic.APIError as e:
        raise RuntimeError(f"Error al consultar a Claude: {e}")

    resumen = "".join(
        b.text for b in respuesta.content if b.type == "text"
    ).strip()

    return {
        "resumen": resumen,
        "correos_leidos": len(correos),
        "pedidos_abiertos": len(abiertos),
    }
