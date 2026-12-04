"""Llamadas a las APIs con timeout, reintentos y control de códigos HTTP.

Lo usan 01a_extraccion_banco_mundial, 01b_extraccion_fmi y 01c_extraccion_idh.
Ninguna de las fuentes necesita clave, así que aquí no hay credenciales.

    from peticiones_http import get_texto
    texto = get_texto(URL, params=PARAMETROS, reintentos=3, timeout=30)

`get_texto` devuelve el cuerpo tal cual, que es lo que hay que guardar en raw/:
el fichero crudo debe ser lo que contestó la API, sin que lo hayamos tocado.

`get_bytes` hace lo mismo pero devuelve los bytes sin decodificar. Se usa para el
CSV del IDH, que no viene en UTF-8: si lo pasáramos a texto cambiaríamos el fichero.

`get_json` devuelve el JSON ya convertido a objeto de Python.
"""
import json
import time

import requests


def get_respuesta(url, params=None, reintentos=3, timeout=30):
    """Hace la petición y devuelve la respuesta si es 200, o lanza RuntimeError.

    Control de códigos:
      - 200       -> se devuelve la respuesta.
      - 429 y 5xx -> el servidor está saturado o caído: se espera y se reintenta.
      - otros 4xx -> la petición está mal hecha (un código de indicador que no existe,
                     por ejemplo); repetirla daría el mismo error, así que falla en el momento.

    La espera entre intentos va creciendo: 2, 4, 8... segundos.
    """
    ultimo_error = None
    for intento in range(1, reintentos + 1):
        try:
            r = requests.get(url, params=params, timeout=timeout)
            if r.status_code == 200:
                return r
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


def get_texto(url, params=None, reintentos=3, timeout=30):
    """Devuelve el cuerpo de la respuesta como texto."""
    return get_respuesta(url, params, reintentos, timeout).text


def get_bytes(url, params=None, reintentos=3, timeout=30):
    """Devuelve el cuerpo de la respuesta tal cual, en bytes."""
    return get_respuesta(url, params, reintentos, timeout).content


def get_json(url, params=None, reintentos=3, timeout=30):
    """Lo mismo que get_texto, pero devolviendo el JSON ya convertido a objeto."""
    return json.loads(get_texto(url, params, reintentos, timeout))
