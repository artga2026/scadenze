"""Scadenze: vencimientos de boletas sin cuenta.

Lee un CSV local de boletas, ordena por vencimiento, calcula dias
restantes o de atraso, aplica un semaforo y exporta .ics.
Solo biblioteca estandar. Nunca inventa datos: una fila invalida se
reporta como error con su numero de linea y no entra en los totales.
"""
import csv
import hashlib
import io
import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

# Nombres de columna aceptados (ES/EN/IT), ya normalizados sin acentos.
COLUMNAS = {
    "nombre": {"nombre", "name", "nome", "boleta", "bill", "concepto"},
    "monto": {"monto", "importe", "amount", "importo", "precio", "total"},
    "vencimiento": {"vencimiento", "scadenza", "due", "due_date", "fecha", "data"},
    "pagada": {"pagada", "pagado", "paid", "pagata", "pagato"},
}
VERDADERO = {"si", "yes", "true", "1", "x", "pagada", "pagado", "paid", "pagata", "pagato"}
FALSO = {"", "no", "false", "0", "pendiente", "pending"}


def _normalizar(texto):
    texto = unicodedata.normalize("NFKD", (texto or "").strip().lower())
    return "".join(c for c in texto if not unicodedata.combining(c))


def parse_monto(texto):
    """Monto europeo o simple -> Decimal. Ej: '242,54', '1.234,56', '29.99'."""
    s = (texto or "").strip().replace("€", "").replace("$", "").strip()
    s = s.replace(" ", "").replace("\u00a0", "")
    if not s:
        raise ValueError("monto vacio")
    if "," in s and "." in s:
        # El ultimo separador es el decimal; el otro es de miles.
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")  # 1.234 = mil doscientos treinta y cuatro
    try:
        monto = Decimal(s)
    except InvalidOperation:
        raise ValueError("monto no valido: %r" % texto)
    if monto < 0:
        raise ValueError("monto negativo: %r" % texto)
    return monto


def parse_fecha(texto):
    """Fecha DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY o ISO YYYY-MM-DD -> date."""
    s = (texto or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError("fecha no valida: %r (usa DD/MM/YYYY o YYYY-MM-DD)" % texto)


def parse_ventana(texto):
    """'1-15' -> (1, 15): dias del mes en que se puede pagar."""
    m = re.fullmatch(r"\s*(\d{1,2})\s*-\s*(\d{1,2})\s*", texto or "")
    if not m:
        raise ValueError("ventana no valida: %r (ejemplo: 1-15)" % texto)
    inicio, fin = int(m.group(1)), int(m.group(2))
    if not (1 <= inicio <= fin <= 31):
        raise ValueError("ventana fuera de rango: %r (dias 1 a 31)" % texto)
    return (inicio, fin)


def leer_csv(texto):
    """CSV de boletas -> (boletas, errores). Delimitador ',' o ';'.

    Columnas: nombre, monto, vencimiento y pagada (opcional).
    Con montos europeos (242,54) usa ';' o comillas: "242,54".
    """
    lineas = [l for l in texto.splitlines() if l.strip()]
    if not lineas:
        raise ValueError("CSV vacio: falta la fila de encabezados")
    delimitador = ";" if ";" in lineas[0] else ","
    lector = csv.reader(io.StringIO(texto), delimiter=delimitador)
    filas = [(n, f) for n, f in enumerate(lector, start=1)
             if any(c.strip() for c in f)]
    encabezado = [_normalizar(c) for c in filas[0][1]]
    indice = {}
    for campo, alias in COLUMNAS.items():
        for i, nombre_col in enumerate(encabezado):
            if nombre_col in alias:
                indice[campo] = i
                break
    faltan = [c for c in ("nombre", "monto", "vencimiento") if c not in indice]
    if faltan:
        raise ValueError(
            "faltan columnas obligatorias: %s (encabezado leido: %s)"
            % (", ".join(faltan), ", ".join(encabezado) or "vacio"))

    boletas, errores = [], []
    for numero, fila in filas[1:]:
        def celda(campo):
            i = indice.get(campo)
            return fila[i].strip() if i is not None and i < len(fila) else ""
        try:
            nombre = celda("nombre")
            if not nombre:
                raise ValueError("nombre vacio")
            pagada_txt = _normalizar(celda("pagada"))
            if pagada_txt in VERDADERO:
                pagada = True
            elif pagada_txt in FALSO:
                pagada = False
            else:
                raise ValueError("pagada no valida: %r (usa si/no)" % celda("pagada"))
            boletas.append({
                "nombre": nombre,
                "monto": parse_monto(celda("monto")),
                "vencimiento": parse_fecha(celda("vencimiento")),
                "pagada": pagada,
            })
        except ValueError as e:
            errores.append("linea %d: %s" % (numero, e))
    return boletas, errores


def analizar(boletas, hoy=None, ventana=None, errores=None):
    """Ordena por vencimiento y calcula semaforo, totales y avisos."""
    hoy = hoy or date.today()
    resultado = []
    for b in sorted(boletas, key=lambda x: (x["vencimiento"], x["nombre"])):
        dias = (b["vencimiento"] - hoy).days
        if b["pagada"]:
            estado = "pagada"
        elif dias < 0:
            estado = "vencida"
        elif dias <= 3:
            estado = "vence_pronto"
        else:
            estado = "ok"
        aviso = None
        if ventana and not b["pagada"] and not (ventana[0] <= b["vencimiento"].day <= ventana[1]):
            aviso = ("vence el dia %d, fuera de tu ventana de pago %d-%d"
                     % (b["vencimiento"].day, ventana[0], ventana[1]))
        resultado.append({
            "nombre": b["nombre"],
            "monto": float(b["monto"]),
            "vencimiento": b["vencimiento"].isoformat(),
            "pagada": b["pagada"],
            "dias": dias,
            "estado": estado,
            "aviso_ventana": aviso,
        })
    pendiente = sum(Decimal(str(b["monto"])) for b in resultado if not b["pagada"])
    vencido = sum(Decimal(str(b["monto"])) for b in resultado
                  if b["estado"] == "vencida")
    return {
        "hoy": hoy.isoformat(),
        "ventana": list(ventana) if ventana else None,
        "boletas": resultado,
        "total_pendiente": float(pendiente),
        "total_vencido": float(vencido),
        "vencidas_sin_pagar": sum(1 for b in resultado if b["estado"] == "vencida"),
        "errores": errores or [],
    }


def formato_monto(monto):
    """1234.5 -> '1.234,50' (formato europeo)."""
    s = "%.2f" % float(monto)
    entero, decimales = s.split(".")
    signo = "-" if entero.startswith("-") else ""
    entero = entero.lstrip("-")
    grupos = []
    while len(entero) > 3:
        grupos.insert(0, entero[-3:])
        entero = entero[:-3]
    grupos.insert(0, entero)
    return "%s%s,%s" % (signo, ".".join(grupos), decimales)


ICONOS = {"vencida": "🔴", "vence_pronto": "🟡", "ok": "🟢", "pagada": "✅"}


def _detalle_dias(b):
    if b["estado"] == "pagada":
        return "pagada"
    if b["dias"] < 0:
        return "%d dia(s) de atraso" % abs(b["dias"])
    if b["dias"] == 0:
        return "vence hoy"
    return "en %d dia(s)" % b["dias"]


def render_markdown(resultado):
    lineas = ["# Scadenze — vencimientos al %s" % resultado["hoy"], ""]
    if resultado["ventana"]:
        lineas += ["Ventana de pago: dias %d-%d de cada mes."
                   % tuple(resultado["ventana"]), ""]
    lineas += ["| | Boleta | Monto | Vencimiento | Estado |",
               "|---|---|---:|---|---|"]
    for b in resultado["boletas"]:
        detalle = _detalle_dias(b)
        if b["aviso_ventana"]:
            detalle += " ⚠️ " + b["aviso_ventana"]
        lineas.append("| %s | %s | %s | %s | %s |" % (
            ICONOS[b["estado"]], b["nombre"], formato_monto(b["monto"]),
            b["vencimiento"], detalle))
    lineas += ["",
               "- **Total pendiente:** %s" % formato_monto(resultado["total_pendiente"]),
               "- **Total vencido sin pagar:** %s (%d boleta(s))"
               % (formato_monto(resultado["total_vencido"]),
                  resultado["vencidas_sin_pagar"])]
    if resultado["errores"]:
        lineas += ["", "## Errores (filas no contadas)"]
        lineas += ["- " + e for e in resultado["errores"]]
    return "\n".join(lineas) + "\n"


def _escapar_ics(texto):
    return (texto.replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\n", "\\n"))


def generar_ics(resultado, ahora=None):
    """Un evento por boleta pendiente, con alarma 3 dias antes."""
    ahora = ahora or datetime.utcnow()
    sello = ahora.strftime("%Y%m%dT%H%M%SZ")
    lineas = ["BEGIN:VCALENDAR", "VERSION:2.0",
              "PRODID:-//Scadenze//Vencimientos//ES", "CALSCALE:GREGORIAN"]
    for b in resultado["boletas"]:
        if b["pagada"]:
            continue
        uid = hashlib.sha256(
            ("%s|%s|%s" % (b["nombre"], b["vencimiento"], b["monto"]))
            .encode("utf-8")).hexdigest()[:16]
        fecha = b["vencimiento"].replace("-", "")
        lineas += [
            "BEGIN:VEVENT",
            "UID:%s@scadenze" % uid,
            "DTSTAMP:%s" % sello,
            "DTSTART;VALUE=DATE:%s" % fecha,
            "SUMMARY:%s" % _escapar_ics(
                "Vence %s (%s)" % (b["nombre"], formato_monto(b["monto"]))),
            "DESCRIPTION:%s" % _escapar_ics(
                "Boleta pendiente: %s, monto %s, vencimiento %s."
                % (b["nombre"], formato_monto(b["monto"]), b["vencimiento"])),
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            "TRIGGER:-P3D",
            "DESCRIPTION:%s" % _escapar_ics("En 3 dias vence %s" % b["nombre"]),
            "END:VALARM",
            "END:VEVENT",
        ]
    lineas.append("END:VCALENDAR")
    return "\r\n".join(lineas) + "\r\n"
