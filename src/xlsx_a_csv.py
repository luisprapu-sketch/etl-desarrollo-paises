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


def celda_a_texto(valor):
    """Devuelve el valor de una celda como texto (vacío si no hay dato)."""
    # Celda vacía
    if valor is None:
        return ""

    # Fecha con hora (OJO: datetime va antes que date, porque es un caso particular de date)
    if isinstance(valor, datetime):
        if valor.hour == 0 and valor.minute == 0 and valor.second == 0:
            return valor.strftime("%Y-%m-%d")
        return valor.strftime("%Y-%m-%d %H:%M:%S")

    # Solo fecha
    if isinstance(valor, date):
        return valor.strftime("%Y-%m-%d")

    # Solo hora
    if isinstance(valor, time):
        return valor.strftime("%H:%M:%S")

    # Números: 5.0 se escribe como 5
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))

    # Cualquier otra cosa (texto, enteros...)
    return str(valor)


def xlsx_a_csv(ruta_xlsx, ruta_csv, hoja=0):
    """Convierte una hoja del XLSX a CSV UTF-8. Devuelve el nº de filas de datos."""
    libro = openpyxl.load_workbook(ruta_xlsx, read_only=True, data_only=True)
    hoja_excel = libro.worksheets[hoja]

    filas_escritas = 0
    with open(ruta_csv, "w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f)
        for fila in hoja_excel.iter_rows(values_only=True):
            textos = []
            for celda in fila:
                textos.append(celda_a_texto(celda))
            escritor.writerow(textos)
            filas_escritas = filas_escritas + 1
    libro.close()

    # La primera fila es la cabecera: no cuenta como dato
    return filas_escritas - 1


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Uso: python xlsx_a_csv.py <entrada.xlsx> <salida.csv>")
    n = xlsx_a_csv(sys.argv[1], sys.argv[2])
    print(f"CSV generado: {sys.argv[2]} ({n} filas de datos)")
