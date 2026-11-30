"""El invariante, escrito como ecuacion y no como prosa.

Un release publica un conjunto de artefactos ``A`` y cada lado publica su propia funcion
``h: A -> {0,1}^256`` (el sha256 del archivo). La paridad NO es ``h_gh == h_pypi``: son funciones
de dominios distintos, y esa igualdad se cumple siempre que ambos lados esten vacios. La paridad
es, sobre la interseccion por NOMBRE de archivo:

    paridad  <=>  |A_pypi n A_gh| >= 1  y  para todo a en la interseccion: h_pypi(a) = h_gh(a)

El primer termino no es decorativo. Sin el, dos conjuntos vacios cumplen la igualdad y el veredicto
saldria verde por vacuidad — el defecto que el corpus llama "un cero de indice no es estado del
objeto". Por eso un paquete que publica ruedas en PyPI y binarios sueltos en GitHub no da verde:
da NO_MEDIDO, y el motivo dice por que.

El manifiesto ``SHA256SUMS*`` es un TERCER testigo y se compara aparte, contra el activo del
Release y contra PyPI. Un manifiesto que coincide consigo mismo no acredita nada sobre el indice:
se midio un caso real en el que manifiesto y Release coincidian al bit y PyPI servia otro archivo.
"""

from __future__ import annotations

import re

_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_PREFIJO = re.compile(r"^sha256:", re.IGNORECASE)

PARIDAD = "PARIDAD_VERIFICADA"
DERIVA = "DERIVA_SPLIT_BUILD"
NO_MEDIDO = "NO_MEDIDO"

# Motivos de NO_MEDIDO. Un motivo ausente se degrada a NO_MEDIDO, nunca a verde.
SIN_NOMBRE_COMUN = "SIN_NOMBRE_COMUN"
SIN_ARTEFACTO_EN_GH = "SIN_ARTEFACTO_EN_GH"
SIN_GITHUB_RELEASE = "SIN_GITHUB_RELEASE"
SIN_PYPI = "SIN_PYPI"
VERSION_DESINCRONIZADA = "VERSION_DESINCRONIZADA"
SIN_REPO = "SIN_REPO"
LIMITE_API = "LIMITE_API"


def normalizar(valor):
    """Devuelve el sha256 en 64 hex minusculas, o None si el valor no es uno.

    Acepta el prefijo ``sha256:`` que usa la API de GitHub y el hex pelado de PyPI y de
    ``sha256sum``. Un valor ilegible NO se convierte en "distinto": se descarta y se nombra,
    porque un rojo tiene que significar diferencia medida.
    """
    if not isinstance(valor, str):
        return None
    limpio = _PREFIJO.sub("", valor.strip()).lower()
    return limpio if _HEX64.match(limpio) else None


def clase(nombre):
    """Etiqueta el artefacto para poder publicar el desglose sin prosa adjetiva."""
    bajo = nombre.lower()
    if bajo.endswith(".whl"):
        return "wheel"
    if bajo.endswith(".tar.gz"):
        return "sdist"
    if bajo.endswith(".zip"):
        return "otro"
    if "sha256sum" in bajo or bajo.endswith((".sha256", ".sum")):
        return "manifiesto"
    return "otro"


class Comparacion(object):
    __slots__ = ("nombre", "sha_pypi", "sha_gh", "clase", "origen")

    def __init__(self, nombre, sha_pypi, sha_gh, clase_, origen="activo"):
        self.nombre = nombre
        self.sha_pypi = sha_pypi
        self.sha_gh = sha_gh
        self.clase = clase_
        self.origen = origen

    @property
    def igual(self):
        return self.sha_pypi is not None and self.sha_pypi == self.sha_gh

    def como_dict(self):
        return {
            "nombre": self.nombre,
            "clase": self.clase,
            "origen": self.origen,
            "sha_pypi": self.sha_pypi,
            "sha_gh": self.sha_gh,
            "igual": self.igual,
        }


class Veredicto(object):
    __slots__ = ("codigo", "rc", "comparaciones", "notas", "motivo")

    def __init__(self, codigo, rc, comparaciones=None, notas=None, motivo=None):
        self.codigo = codigo
        self.rc = rc
        self.comparaciones = comparaciones or []
        self.notas = notas or []
        # `motivo` es campo y no prefijo de una nota: agregar motivos leyendo texto obliga a
        # parsear prosa, y la primera nota puede ser un aviso en vez de la causa.
        self.motivo = motivo

    @property
    def comunes(self):
        return [c for c in self.comparaciones if c.origen == "activo"]

    @property
    def derivas(self):
        return [c for c in self.comparaciones if not c.igual]

    def por_clase(self):
        """``clase -> {medidos, iguales, derivas}``: el desglose que evita el verde de promedio.

        Un veredicto global puede esconder que la rueda coincide y la sdist no. Publicar el
        desglose no cambia el RC (un solo artefacto distinto ya es RC 1) pero cambia lo que el
        lector puede concluir.
        """
        salida = {}
        for c in self.comparaciones:
            fila = salida.setdefault(c.clase, {"medidos": 0, "iguales": 0, "derivas": 0})
            if c.origen == "activo":
                fila["medidos"] += 1
            if c.igual:
                fila["iguales"] += 1
            else:
                fila["derivas"] += 1
        return salida

    def como_dict(self):
        return {
            "codigo": self.codigo,
            "rc": self.rc,
            "motivo": self.motivo,
            "comparaciones": [c.como_dict() for c in self.comparaciones],
            "por_clase": self.por_clase(),
            "notas": list(self.notas),
        }


def comparar(artefactos_pypi, artefactos_gh, manifiesto=None, notas=None):
    """Aplica la ecuacion de arriba a dos mapas ``nombre -> sha`` y al manifiesto si lo hay."""
    notas = list(notas or [])
    pypi = {}
    for nombre, valor in (artefactos_pypi or {}).items():
        sha = normalizar(valor)
        if sha is None:
            notas.append("pypi: sha ilegible para %s" % nombre)
            continue
        pypi[nombre] = sha
    gh = {}
    for nombre, valor in (artefactos_gh or {}).items():
        sha = normalizar(valor)
        if sha is None:
            notas.append("release: sha ilegible para %s" % nombre)
            continue
        gh[nombre] = sha

    comunes = sorted(set(pypi) & set(gh))
    if not comunes:
        return Veredicto(
            NO_MEDIDO,
            2,
            [],
            notas + [SIN_NOMBRE_COMUN + ": ningun nombre de archivo esta en los dos lados"],
            motivo=SIN_NOMBRE_COMUN,
        )

    filas = [Comparacion(n, pypi[n], gh[n], clase(n)) for n in comunes]
    for nombre in sorted(manifiesto or {}):
        sha = normalizar(manifiesto[nombre])
        if sha is None:
            notas.append("manifiesto: sha ilegible para %s" % nombre)
            continue
        # El manifiesto atestigua UN lado: el Release que lo adjunta. Compararlo tambien contra
        # PyPI cuando ya coincide con el Release contaria el mismo hecho dos veces y convertiria
        # una deriva en dos, inflando el recibo sin anadir informacion.
        if nombre in gh:
            if sha != gh[nombre]:
                filas.append(Comparacion(nombre, None, sha, "manifiesto", origen="manifiesto"))
                notas.append("manifiesto != activo del Release en %s" % nombre)
            else:
                notas.append("manifiesto corrobora el Release en %s; no mide PyPI" % nombre)
        elif nombre in pypi:
            if sha != pypi[nombre]:
                filas.append(Comparacion(nombre, sha, None, "manifiesto", origen="manifiesto"))
                notas.append("manifiesto != PyPI en %s (el Release no sirve ese nombre)" % nombre)
        else:
            notas.append("manifiesto nombra %s, que ningun lado sirve" % nombre)

    derivas = [c for c in filas if not c.igual]
    if derivas:
        return Veredicto(DERIVA, 1, filas, notas)
    return Veredicto(PARIDAD, 0, filas, notas)
