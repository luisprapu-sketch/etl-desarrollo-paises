"""Convierte el XLSX de accidentes de Madrid a un CSV de texto.

Todas las celdas se escriben como texto, sin interpretar tipos, para que la
capa bronze reciba los datos "tal cual llegan". Las únicas conversiones son
de formato: fechas a AAAA-MM-DD y horas a HH:MM:SS.

Uso:
    python src/xlsx_a_csv.py <entrada.xlsx> <salida.csv>
"""
import csv
import sys
from datetime import date, datetime, time

import openpyxl


def _a_texto(valor):
    """Devuelve el valor de una celda como texto; vacío si no hay dato."""
    if valor is None:
        return ""
    if isinstance(valor, datetime):
        return valor.date().isoformat() if valor.time() == time(0, 0) else valor.isoformat(sep=" ")
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, time):
        return valor.strftime("%H:%M:%S")
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor)


def xlsx_a_csv(ruta_xlsx, ruta_csv, hoja=0):
    """Convierte una hoja del XLSX a CSV UTF-8. Devuelve el nº de filas de datos."""
    libro = openpyxl.load_workbook(ruta_xlsx, read_only=True, data_only=True)
    ws = libro.worksheets[hoja]
    filas = 0
    with open(ruta_csv, "w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        for i, fila in enumerate(ws.iter_rows(values_only=True)):
            escritor.writerow([_a_texto(v) for v in fila])
            if i > 0:
                filas += 1
    libro.close()
    return filas


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Uso: python xlsx_a_csv.py <entrada.xlsx> <salida.csv>")
    n = xlsx_a_csv(sys.argv[1], sys.argv[2])
    print(f"CSV generado: {sys.argv[2]} ({n} filas de datos)")
