"""Cliente HTTP común para las extracciones por API del Trabajo 1.

Lo usan `01b_extraccion_clima` (Open-Meteo) y `01c_extraccion_festivos` (Nager.Date).
Ninguna de las dos APIs necesita clave, así que aquí no hay credenciales.

Qué resuelve:

* **timeout**: ninguna petición se queda colgada indefinidamente.
* **reintentos con espera creciente**: 1 s, 2 s, 4 s, 8 s... así no castigamos a un
  servidor que ya va mal y damos tiempo a que se recupere.
* **control de códigos de respuesta**:
    - 200        -> se devuelve el contenido.
    - 429        -> hay límite de uso; se espera (respetando `Retry-After` si viene) y se reintenta.
    - 5xx        -> fallo del servidor; se reintenta.
    - otros 4xx  -> es culpa de nuestra petición (parámetro mal escrito, fecha inválida);
                    reintentar no arreglaría nada, así que falla de inmediato.

Autor: Alejandro · Criterio C5 del enunciado.
"""

from __future__ import annotations

import time
from typing import Any

import requests

__all__ = ["ErrorHTTP", "get_texto", "get_json"]

# Valores por defecto. Se pueden sobrescribir en cada llamada.
TIMEOUT_POR_DEFECTO = 30.0
MAX_INTENTOS_POR_DEFECTO = 4
ESPERA_INICIAL_POR_DEFECTO = 1.0
ESPERA_MAXIMA = 60.0

# Códigos que merece la pena reintentar: límite de uso y errores del servidor.
CODIGOS_REINTENTABLES = {429, 500, 502, 503, 504}


class ErrorHTTP(RuntimeError):
    """Error de una llamada a una API tras agotar los reintentos."""

    def __init__(self, mensaje: str, url: str, codigo: int | None = None):
        super().__init__(mensaje)
        self.url = url
        self.codigo = codigo


def _segundos_de_espera(respuesta: requests.Response | None, espera_calculada: float) -> float:
    """Espera a aplicar antes del siguiente intento.

    Si el servidor manda la cabecera `Retry-After` le hacemos caso: él sabe mejor que
    nosotros cuándo volver. Si no, usamos la espera exponencial que traíamos.
    """
    if respuesta is not None:
        cabecera = respuesta.headers.get("Retry-After")
        if cabecera:
            try:
                return min(float(cabecera), ESPERA_MAXIMA)
            except ValueError:
                pass
    return min(espera_calculada, ESPERA_MAXIMA)


def _peticion_con_reintentos(
    url: str,
    params: dict[str, Any] | None = None,
    timeout: float = TIMEOUT_POR_DEFECTO,
    max_intentos: int = MAX_INTENTOS_POR_DEFECTO,
    espera_inicial: float = ESPERA_INICIAL_POR_DEFECTO,
    headers: dict[str, str] | None = None,
    verbose: bool = True,
) -> requests.Response:
    """GET con timeout, reintentos y control de códigos. Devuelve la respuesta 200."""
    if max_intentos < 1:
        raise ValueError("max_intentos debe ser 1 o más")

    espera = espera_inicial
    ultimo_error: str = ""
    ultimo_codigo: int | None = None

    for intento in range(1, max_intentos + 1):
        respuesta = None
        try:
            respuesta = requests.get(url, params=params, timeout=timeout, headers=headers)

            if respuesta.status_code == 200:
                if verbose and intento > 1:
                    print(f"[http] OK en el intento {intento}: {respuesta.url}")
                return respuesta

            ultimo_codigo = respuesta.status_code

            # 4xx que no sea 429: la petición está mal construida. Reintentar no ayuda.
            if 400 <= respuesta.status_code < 500 and respuesta.status_code != 429:
                raise ErrorHTTP(
                    f"La API respondió {respuesta.status_code} y no se reintenta "
                    f"(petición incorrecta). Respuesta: {respuesta.text[:300]}",
                    url=url,
                    codigo=respuesta.status_code,
                )

            if respuesta.status_code not in CODIGOS_REINTENTABLES:
                raise ErrorHTTP(
                    f"Código inesperado {respuesta.status_code}. "
                    f"Respuesta: {respuesta.text[:300]}",
                    url=url,
                    codigo=respuesta.status_code,
                )

            ultimo_error = f"código {respuesta.status_code}"

        except requests.exceptions.Timeout:
            ultimo_error = f"timeout de {timeout} s"
        except requests.exceptions.ConnectionError as exc:
            ultimo_error = f"error de conexión ({type(exc).__name__})"

        # Si era el último intento, no esperamos: salimos a lanzar el error.
        if intento == max_intentos:
            break

        pausa = _segundos_de_espera(respuesta, espera)
        if verbose:
            print(
                f"[http] Intento {intento}/{max_intentos} fallido ({ultimo_error}). "
                f"Reintento en {pausa:.1f} s."
            )
        time.sleep(pausa)
        espera *= 2

    raise ErrorHTTP(
        f"No se pudo completar la petición tras {max_intentos} intentos ({ultimo_error}).",
        url=url,
        codigo=ultimo_codigo,
    )


def get_texto(url: str, params: dict[str, Any] | None = None, **opciones: Any) -> str:
    """Devuelve el cuerpo de la respuesta **tal cual**, como texto.

    Es lo que se guarda en el volumen `raw/`: el fichero crudo debe ser byte por byte
    lo que contestó la API, sin que lo hayamos tocado.
    """
    respuesta = _peticion_con_reintentos(url, params=params, **opciones)
    respuesta.encoding = respuesta.encoding or "utf-8"
    return respuesta.text


def get_json(url: str, params: dict[str, Any] | None = None, **opciones: Any) -> Any:
    """Devuelve la respuesta ya parseada como objeto de Python."""
    respuesta = _peticion_con_reintentos(url, params=params, **opciones)
    try:
        return respuesta.json()
    except ValueError as exc:
        raise ErrorHTTP(
            f"La respuesta no es JSON válido: {respuesta.text[:300]}",
            url=url,
            codigo=respuesta.status_code,
        ) from exc
