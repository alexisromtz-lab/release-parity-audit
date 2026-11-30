"""Orquesta las dos fuentes y devuelve una medida; la aritmetica vive en ``paridad``.

Separar red de aritmetica es lo que hace testeable el instrumento sin red: los tests inyectan un
``traer`` falso y ejercitan el parser de verdad, no una copia del parser.
"""

from __future__ import annotations

import json
import re

from . import fuentes, paridad

API = "https://api.github.com"
URL_PYPI_VERSION = "https://pypi.org/pypi/{p}/{v}/json"
URL_PYPI_ULTIMA = "https://pypi.org/pypi/{p}/json"
URL_RELEASE_TAG = API + "/repos/{r}/releases/tags/{t}"
URL_ULTIMO_RELEASE = API + "/repos/{r}/releases/latest"
URL_RELEASES = API + "/repos/{r}/releases?per_page=100"

_REPO_GH = re.compile(r"https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", re.I)
_LINEA_SUMA = re.compile(r"^([0-9a-fA-F]{64})\s+\*?(.+?)\s*$")
_NUMEROS = re.compile(r"\d+(?:\.\d+)*")

# Primer segmento de una URL de github.com que NO es un repositorio. `project_urls` de media
# PyPI apunta a `github.com/sponsors/<persona>`; sin esta lista, la resolucion devuelve
# `sponsors/hynek` y el paquete se declara SIN_GITHUB_RELEASE: un falso rojo que mide la URL
# equivocada, no el proyecto.
_RESERVADOS = frozenset([
    "sponsors", "orgs", "users", "apps", "features", "topics", "about", "pricing", "login",
    "collections", "events", "readme", "site", "security", "contact", "support", "codespaces",
    "discussions", "explore", "trending", "new", "organizations", "account", "notifications",
    "marketplace", "settings", "search", "enterprise", "customer-stories", "solutions",
    "github", "team", "join", "mobile", "git-guides", "open-source",
])


def _version_de_tag(tag):
    """Normaliza un tag a una tupla de enteros; `rel_2_1_9`, `v2.1.9` y `2.1.9` son el mismo.

    Los proyectos no comparten convencion de tag: astral-sh no usa `v`, sqlalchemy usa `rel_2_1_9`,
    y una comparacion de cadenas convierte esa diferencia de estilo en 18 falsos NO_MEDIDO.
    """
    if not isinstance(tag, str):
        return None
    texto = tag.strip().lower().replace("_", ".").replace("-", ".")
    encontrado = _NUMEROS.search(texto)
    if not encontrado:
        return None
    return tuple(int(x) for x in encontrado.group(0).split("."))


def _misma_version(a, b):
    """`26.4` y `26.4.0` son la misma version; el relleno de ceros no distingue nada."""
    if a is None or b is None:
        return False
    largo = max(len(a), len(b))
    return a + (0,) * (largo - len(a)) == b + (0,) * (largo - len(b))


class FalloDeRelease(Exception):
    """El lado de GitHub no existe, esta desincronizado o no se pudo leer."""

    def __init__(self, motivo, detalle=""):
        self.motivo = motivo
        self.detalle = detalle
        Exception.__init__(self, "%s: %s" % (motivo, detalle))


def repo_de(urls_del_proyecto, home_page=None):
    """Resuelve ``owner/repo`` desde los metadatos del proyecto, sin adivinar por el nombre."""
    candidatos = []
    if isinstance(urls_del_proyecto, dict):
        candidatos.extend(urls_del_proyecto.values())
    elif isinstance(urls_del_proyecto, list):
        candidatos.extend(urls_del_proyecto)
    if home_page:
        candidatos.append(home_page)
    for url in candidatos:
        if not isinstance(url, str):
            continue
        encontrado = _REPO_GH.match(url.strip())
        if not encontrado:
            continue
        if encontrado.group(1).lower() in _RESERVADOS:
            continue
        return "%s/%s" % (encontrado.group(1), encontrado.group(2).removesuffix(".git"))
    return None


def leer_manifiesto(texto):
    """``sha256sum`` produce ``<64 hex>  <nombre>``; se acepta el asterisco del modo binario."""
    sumas = {}
    for linea in texto.splitlines():
        encontrado = _LINEA_SUMA.match(linea.strip())
        if encontrado:
            sumas[encontrado.group(2)] = encontrado.group(1).lower()
    return sumas


def pypi(paquete, version=None, traer=None, token=None, timeout=20):
    traer = traer or fuentes.traer
    url = (URL_PYPI_VERSION.format(p=paquete, v=version) if version
           else URL_PYPI_ULTIMA.format(p=paquete))
    try:
        datos = json.loads(traer(url, token=token, timeout=timeout).decode("utf-8"))
    except fuentes.FalloDeRed as exc:
        motivo = paridad.LIMITE_API if exc.estado in (403, 429, "RED") else paridad.SIN_PYPI
        raise FalloDeRelease(motivo, "PyPI: %s" % exc) from None
    except ValueError as exc:
        raise FalloDeRelease(paridad.SIN_PYPI, "PyPI no devolvio JSON: %s" % exc) from None
    info = datos.get("info") or {}
    artefactos = {}
    for entrada in datos.get("urls") or []:
        nombre = entrada.get("filename")
        sha = (entrada.get("digests") or {}).get("sha256")
        if nombre:
            artefactos[nombre] = sha
    return info.get("version") or version, artefactos, info.get("project_urls"), info.get("home_page")


def release(repo, version, traer=None, token=None, timeout=20):
    """Devuelve ``tag, {nombre: sha}, {manifiesto: nombre -> url}`` para la version pedida.

    Tres intentos, del mas barato al mas caro: el tag con `v`, el tag sin `v`, y la lista de
    releases comparando versiones normalizadas. Sin el tercero, proyectos como astral-sh (tags sin
    prefijo) o sqlalchemy (`rel_2_1_9`) salen `SIN_GITHUB_RELEASE` con el Release delante.
    """
    traer = traer or fuentes.traer
    querida = _version_de_tag(version)
    datos = None
    for tag in ("v%s" % version, "%s" % version):
        datos = _pedir_release(repo, tag, traer, token, timeout)
        if datos is not None:
            break
    if datos is None:
        datos = _buscar_por_version(repo, querida, traer, token, timeout)
    if datos is None:
        ultimo = _ultimo_tag(repo, traer, token, timeout)
        if ultimo and not _misma_version(_version_de_tag(ultimo), querida):
            raise FalloDeRelease(
                paridad.VERSION_DESINCRONIZADA,
                "PyPI sirve %s y el ultimo Release es %s en %s" % (version, ultimo, repo),
            )
        raise FalloDeRelease(
            paridad.SIN_GITHUB_RELEASE, "sin Release para %s en %s" % (version, repo)
        )
    artefactos = {}
    manifiestos = {}
    for activo in datos.get("assets") or []:
        nombre = activo.get("name")
        if not nombre:
            continue
        if paridad.clase(nombre) == "manifiesto" or nombre.lower().startswith("sha256sums"):
            manifiestos[nombre] = activo.get("browser_download_url")
        else:
            artefactos[nombre] = activo.get("digest")
    return datos.get("tag_name") or "v%s" % version, artefactos, manifiestos


def _pedir_release(repo, tag, traer, token, timeout):
    """``None`` si el tag no existe; revienta con LIMITE_API si el grifo se cierra."""
    try:
        return json.loads(traer(URL_RELEASE_TAG.format(r=repo, t=tag), token=token, timeout=timeout,
                                aceptar=fuentes.ACEPTAR_GITHUB).decode("utf-8"))
    except fuentes.FalloDeRed as exc:
        if exc.estado in (403, 429, "RED"):
            raise FalloDeRelease(paridad.LIMITE_API, "GitHub: %s" % exc) from None
        return None
    except ValueError:
        return None


def _buscar_por_version(repo, querida, traer, token, timeout):
    """Busca en la lista de releases el que normaliza a la version pedida."""
    if querida is None:
        return None
    try:
        lista = json.loads(traer(URL_RELEASES.format(r=repo), token=token, timeout=timeout,
                                 aceptar=fuentes.ACEPTAR_GITHUB).decode("utf-8"))
    except fuentes.FalloDeRed as exc:
        if exc.estado in (403, 429, "RED"):
            raise FalloDeRelease(paridad.LIMITE_API, "GitHub: %s" % exc) from None
        return None
    except ValueError:
        return None
    if not isinstance(lista, list):
        return None
    for datos in lista:
        if _misma_version(_version_de_tag(datos.get("tag_name")), querida):
            return datos
    return None


def _ultimo_tag(repo, traer, token, timeout):
    try:
        datos = json.loads(traer(URL_ULTIMO_RELEASE.format(r=repo), token=token, timeout=timeout,
                                 aceptar=fuentes.ACEPTAR_GITHUB).decode("utf-8"))
    except (fuentes.FalloDeRed, ValueError):
        return None
    return datos.get("tag_name")


class Medida(object):
    __slots__ = ("paquete", "version", "repo", "tag", "veredicto")

    def __init__(self, paquete, version, repo, tag, veredicto):
        self.paquete = paquete
        self.version = version
        self.repo = repo
        self.tag = tag
        self.veredicto = veredicto

    def como_dict(self):
        salida = {
            "paquete": self.paquete,
            "version": self.version,
            "repo": self.repo,
            "tag": self.tag,
        }
        salida.update(self.veredicto.como_dict())
        return salida


def medir(paquete, version=None, repo=None, token=None, con_manifiesto=True, timeout=20, traer=None):
    """Mide un paquete. Cualquier fallo de fuente sale como NO_MEDIDO con su motivo."""
    traer = traer or fuentes.traer
    try:
        version_medida, artefactos_pypi, urls, home = pypi(paquete, version, traer, token, timeout)
    except FalloDeRelease as exc:
        return Medida(paquete, version, repo, None, paridad.Veredicto(
            paridad.NO_MEDIDO, 2, [], ["%s: %s" % (exc.motivo, exc.detalle)], motivo=exc.motivo))
    repo = repo or repo_de(urls, home)
    if not repo:
        return Medida(paquete, version_medida, None, None, paridad.Veredicto(
            paridad.NO_MEDIDO, 2, [],
            ["%s: los metadatos no declaran un repositorio de GitHub" % paridad.SIN_REPO],
            motivo=paridad.SIN_REPO))
    try:
        tag, artefactos_gh, manifiestos = release(repo, version_medida, traer, token, timeout)
    except FalloDeRelease as exc:
        return Medida(paquete, version_medida, repo, None, paridad.Veredicto(
            paridad.NO_MEDIDO, 2, [], ["%s: %s" % (exc.motivo, exc.detalle)], motivo=exc.motivo))
    notas = []
    sumas = {}
    if con_manifiesto and manifiestos:
        nombre, url = sorted(manifiestos.items())[0]
        try:
            sumas = leer_manifiesto(
                traer(url, token=token, timeout=timeout, aceptar=fuentes.ACEPTAR_CRUDO).decode("utf-8")
            )
        except (fuentes.FalloDeRed, UnicodeDecodeError) as exc:
            notas.append("manifiesto %s ilegible: %s" % (nombre, exc))
        for artefacto, sha in sumas.items():
            if artefacto not in artefactos_gh or not paridad.normalizar(artefactos_gh[artefacto]):
                artefactos_gh[artefacto] = sha
                notas.append("release: sha de %s tomado del manifiesto" % artefacto)
    elif con_manifiesto:
        notas.append("el Release no adjunta manifiesto SHA256SUMS*")
    veredicto = paridad.comparar(artefactos_pypi, artefactos_gh, sumas, notas)
    return Medida(paquete, version_medida, repo, tag, veredicto)
