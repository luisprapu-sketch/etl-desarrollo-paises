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


def descargar_festivos(anio, pais, ruta_salida, reintentos=3, timeout=15):
    """Llama a Nager.Date y guarda la respuesta en un fichero. Devuelve cuántos festivos hay."""
    url = f"https://date.nager.at/api/v3/PublicHolidays/{anio}/{pais}"

    for intento in range(1, reintentos + 1):
        try:
            r = requests.get(url, timeout=timeout)
        except requests.RequestException as error:
            # Sin conexión, timeout...: se reintenta
            print(f"Intento {intento}/{reintentos} fallido: {error}")
            time.sleep(2 * intento)
            continue

        if r.status_code == 200:
            festivos = r.json()
            with open(ruta_salida, "w", encoding="utf-8") as f:
                json.dump(festivos, f, ensure_ascii=False)
            return len(festivos)

        # Un error 4xx (salvo 429) es culpa de nuestra petición: reintentar no sirve
        if r.status_code < 500 and r.status_code != 429:
            raise RuntimeError(f"HTTP {r.status_code} en {url}")

        # 429 o 5xx: el servidor está ocupado, se reintenta
        print(f"Intento {intento}/{reintentos} fallido: HTTP {r.status_code}")
        time.sleep(2 * intento)

    raise RuntimeError(f"No se pudo descargar {url} tras {reintentos} intentos")


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "festivos":
        sys.exit("Uso: python descargar_apis.py festivos <año> <país>")
    anio = sys.argv[2]
    pais = sys.argv[3]
    salida = f"festivos_{pais}_{anio}.json"
    n = descargar_festivos(anio, pais, salida)
    print(f"{salida}: {n} festivos")
