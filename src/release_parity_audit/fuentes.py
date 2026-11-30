"""Las dos unicas fuentes: el indice de PyPI y la API de Releases de GitHub.

Todo es GET de solo lectura. No se descarga ni un byte de rueda: PyPI publica el sha256 en
``urls[].digests.sha256`` y GitHub lo publica en ``assets[].digest``. El manifiesto
``SHA256SUMS*`` si se descarga, porque es texto de cientos de bytes, no un binario.
"""

from __future__ import annotations

import urllib.error
import urllib.request

AGENTE = "release-parity-audit/0.1.0 (+https://github.com/alexisromtz-lab/release-parity-audit)"
ACEPTAR_JSON = "application/json"
ACEPTAR_GITHUB = "application/vnd.github+json"
ACEPTAR_CRUDO = "application/octet-stream"


class FalloDeRed(Exception):
    """Un lado no se pudo leer. Nunca significa "distinto": significa NO_MEDIDO."""

    def __init__(self, url, estado, detalle=""):
        self.url = url
        self.estado = estado
        self.detalle = detalle
        Exception.__init__(self, "%s -> %s %s" % (url, estado, detalle))


def traer(url, token=None, timeout=20, aceptar=ACEPTAR_JSON):
    cabeceras = {"User-Agent": AGENTE, "Accept": aceptar}
    if token and "api.github.com" in url:
        cabeceras["Authorization"] = "Bearer %s" % token
        cabeceras["X-GitHub-Api-Version"] = "2022-11-28"
    peticion = urllib.request.Request(url, headers=cabeceras)
    try:
        with urllib.request.urlopen(peticion, timeout=timeout) as respuesta:
            return respuesta.read()
    except urllib.error.HTTPError as exc:
        raise FalloDeRed(url, exc.code, exc.reason or "") from None
    except urllib.error.URLError as exc:
        raise FalloDeRed(url, "RED", str(exc.reason)) from None
    except OSError as exc:
        raise FalloDeRed(url, "RED", str(exc)) from None
