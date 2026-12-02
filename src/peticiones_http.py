"""Llamadas a las APIs con timeout, reintentos y control de códigos HTTP.

Lo usan 01b_extraccion_clima (Open-Meteo) y 01c_extraccion_festivos (Nager.Date).
Ninguna de las dos APIs necesita clave, así que aquí no hay credenciales.

Hay dos funciones porque las dos fuentes necesitan cosas distintas:

    from peticiones_http import get_texto
    texto = get_texto(URL, params=PARAMETROS, reintentos=3, timeout=15)

`get_texto` devuelve el cuerpo tal cual, que es lo que hay que guardar en raw/:
el fichero crudo debe ser lo que contestó la API, sin que lo hayamos tocado.

    from peticiones_http import get_json
    festivos = get_json(URL)

`get_json` devuelve el JSON ya convertido a objeto de Python. Es el reemplazo
directo del `descargar_json()` que está escrito a mano en el notebook 01c.

El orden de los parámetros es el mismo que el de `descargar_json`, para que al
migrar el 01c no cambie el significado de ninguna llamada.
"""
import json
import time

import requests


def get_texto(url, params=None, reintentos=3, timeout=15):
    """Devuelve el cuerpo de la respuesta como texto, o lanza RuntimeError.

    Control de códigos:
      - 200        -> se devuelve el texto.
      - 429 y 5xx  -> el servidor está saturado o caído: se espera y se reintenta.
      - otros 4xx  -> la petición está mal hecha (una fecha inválida, por ejemplo);
                      repetirla daría el mismo error, así que falla en el momento.

    La espera entre intentos va creciendo: 2, 4, 8... segundos.
    """
    ultimo_error = None
    for intento in range(1, reintentos + 1):
        try:
            r = requests.get(url, params=params, timeout=timeout)
            if r.status_code == 200:
                return r.text
            if r.status_code == 429 or r.status_code >= 500:
                ultimo_error = f"HTTP {r.status_code} (se reintenta)"
            else:  # 4xx: error nuestro, reintentar no sirve
                raise RuntimeError(f"HTTP {r.status_code} en {url}: {r.text[:200]}")
        except requests.RequestException as e:
            ultimo_error = str(e)
        if intento < reintentos:
            print(f"Intento {intento}/{reintentos} fallido: {ultimo_error}")
            time.sleep(2 ** intento)  # backoff: 2, 4, 8 s
    raise RuntimeError(f"No se pudo llamar a {url}: {ultimo_error}")


def get_json(url, params=None, reintentos=3, timeout=15):
    """Lo mismo que get_texto, pero devolviendo el JSON ya convertido a objeto."""
    return json.loads(get_texto(url, params, reintentos, timeout))
