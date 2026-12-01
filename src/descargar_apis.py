"""Descarga local de las APIs, por si Databricks no tiene salida a Internet.

Genera el JSON de festivos en tu ordenador; después súbelo al volumen:
    /Volumes/workspace/accidentes_madrid/raw/festivos/festivos_ES_2024.json

Uso:
    python src/descargar_apis.py festivos 2024 ES
"""
import json
import sys
import time

import requests

URL_FESTIVOS = "https://date.nager.at/api/v3/PublicHolidays/{anio}/{pais}"


def descargar_festivos(anio, pais, ruta_salida, reintentos=3, timeout=15):
    url = URL_FESTIVOS.format(anio=anio, pais=pais)
    for intento in range(1, reintentos + 1):
        try:
            r = requests.get(url, timeout=timeout)
            if r.status_code == 200:
                datos = r.json()
                with open(ruta_salida, "w", encoding="utf-8") as f:
                    json.dump(datos, f, ensure_ascii=False)
                return len(datos)
            if r.status_code < 500 and r.status_code != 429:
                raise RuntimeError(f"HTTP {r.status_code} en {url}")
        except requests.RequestException as e:
            print(f"Intento {intento} fallido: {e}")
        time.sleep(2 ** intento)
    raise RuntimeError(f"No se pudo descargar {url} tras {reintentos} intentos")


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "festivos":
        sys.exit("Uso: python descargar_apis.py festivos <año> <país>")
    anio, pais = sys.argv[2], sys.argv[3]
    salida = f"festivos_{pais}_{anio}.json"
    n = descargar_festivos(anio, pais, salida)
    print(f"{salida}: {n} festivos")
