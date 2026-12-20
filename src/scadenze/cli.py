import argparse
import json
import sys
from pathlib import Path

from .core import (analizar, generar_ics, leer_csv, parse_fecha,
                   parse_ventana, render_markdown)


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="scadenze",
        description="Vencimientos de boletas sin cuenta: CSV local, "
                    "semaforo, ventana de pago y exportacion .ics.")
    p.add_argument("csv", help="CSV con nombre,monto,vencimiento[,pagada] "
                               "(delimitador ',' o ';')")
    p.add_argument("--hoy", help="fecha de referencia DD/MM/YYYY o "
                                 "YYYY-MM-DD (default: hoy)")
    p.add_argument("--ventana", help="ventana de pago, ej. 1-15: avisa si "
                                     "un vencimiento cae fuera")
    p.add_argument("--json", action="store_true", help="salida JSON")
    p.add_argument("--ics", metavar="ARCHIVO",
                   help="exportar .ics con un evento por boleta pendiente "
                        "y alarma 3 dias antes")
    a = p.parse_args(argv)
    try:
        texto = Path(a.csv).read_text(encoding="utf-8-sig")
        boletas, errores = leer_csv(texto)
        hoy = parse_fecha(a.hoy) if a.hoy else None
        ventana = parse_ventana(a.ventana) if a.ventana else None
    except (OSError, ValueError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    resultado = analizar(boletas, hoy=hoy, ventana=ventana, errores=errores)
    if a.ics:
        try:
            Path(a.ics).write_text(generar_ics(resultado),
                                   encoding="utf-8", newline="")
        except OSError as e:
            print("error: no se pudo escribir el .ics: %s" % e, file=sys.stderr)
            return 2
        print("Calendario escrito en %s" % a.ics, file=sys.stderr)
    print(json.dumps(resultado, ensure_ascii=False, indent=2) if a.json
          else render_markdown(resultado), end="" if not a.json else "\n")
    if errores:
        for e in errores:
            print("error: %s" % e, file=sys.stderr)
        return 2
    return 1 if resultado["vencidas_sin_pagar"] else 0


if __name__ == "__main__":
    sys.exit(main())
