"""Descarga local de las tres fuentes, por si Databricks no tiene salida a Internet.

Guarda los ficheros en la carpeta descargas/ de tu ordenador. Después hay que subirlos
al volumen, cada uno a la carpeta de su fuente:

    /Volumes/workspace/desarrollo_paises/raw/banco_mundial/
    /Volumes/workspace/desarrollo_paises/raw/fmi/
    /Volumes/workspace/desarrollo_paises/raw/idh/

Uso (desde la carpeta raíz del repositorio):
    python src/descargar_apis.py

Los indicadores y los años son los mismos que en notebooks/00_config.
"""
import json
import os

from peticiones_http import get_bytes, get_texto

ANIO_INICIO = 2010
ANIO_FIN = 2023

INDICADORES_BM = [
    "SE.ADT.LITR.ZS", "SE.ADT.1524.LT.ZS", "SE.PRE.ENRR", "SE.PRM.ENRR", "SE.SEC.ENRR",
    "SE.TER.ENRR", "SE.PRM.CMPT.ZS", "SE.XPD.TOTL.GD.ZS", "SI.POV.GINI", "SL.UEM.TOTL.ZS",
]
INDICADORES_FMI = ["NGDPDPC", "LP", "NGDP_RPCH", "PCPIPCH", "GGXWDG_NGDP"]

URL_BANCO_MUNDIAL = "https://api.worldbank.org/v2"
URL_FMI = "https://www.imf.org/external/datamapper/api/v1"
URL_IDH = "https://hdr.undp.org/sites/default/files/2026_HDR/HDR26_Composite_indices_complete_time_series.csv"

CARPETA = "descargas"


def guardar_texto(ruta, texto):
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(texto)


def descargar_banco_mundial():
    """Una llamada para la lista de países y varias páginas por indicador."""
    carpeta = os.path.join(CARPETA, "banco_mundial")
    os.makedirs(carpeta, exist_ok=True)

    texto = get_texto(f"{URL_BANCO_MUNDIAL}/country", params={"format": "json", "per_page": 400})
    guardar_texto(os.path.join(carpeta, "paises.json"), texto)

    for codigo in INDICADORES_BM:
        pagina = 1
        paginas = 1
        while pagina <= paginas:
            params = {
                "format": "json",
                "date": f"{ANIO_INICIO}:{ANIO_FIN}",
                "per_page": 1000,
                "page": pagina,
            }
            texto = get_texto(f"{URL_BANCO_MUNDIAL}/country/all/indicator/{codigo}", params=params)
            guardar_texto(os.path.join(carpeta, f"{codigo}_p{pagina}.json"), texto)
            paginas = json.loads(texto)[0]["pages"]
            print(f"Banco Mundial {codigo}: página {pagina} de {paginas}")
            pagina = pagina + 1


def descargar_fmi():
    """Una llamada por indicador."""
    carpeta = os.path.join(CARPETA, "fmi")
    os.makedirs(carpeta, exist_ok=True)
    for codigo in INDICADORES_FMI:
        texto = get_texto(f"{URL_FMI}/{codigo}")
        guardar_texto(os.path.join(carpeta, f"{codigo}.json"), texto)
        print(f"FMI {codigo}: descargado")


def descargar_idh():
    """El CSV se guarda en bytes, sin tocar su codificación."""
    carpeta = os.path.join(CARPETA, "idh")
    os.makedirs(carpeta, exist_ok=True)
    contenido = get_bytes(URL_IDH, timeout=60)
    ruta = os.path.join(carpeta, URL_IDH.split("/")[-1])
    with open(ruta, "wb") as f:
        f.write(contenido)
    print(f"IDH: {len(contenido)} bytes en {ruta}")


if __name__ == "__main__":
    descargar_banco_mundial()
    descargar_fmi()
    descargar_idh()
    print(f"Listo. Sube el contenido de {CARPETA}/ al volumen raw.")
