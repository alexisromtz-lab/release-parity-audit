"""El cableado contra las APIs, ejercitado con JSON con la forma real y cero red."""

import json

from release_parity_audit import fuentes, medicion, paridad

SHA_PYPI = "a" * 64
SHA_GH = "b" * 64


def _pypi(version="1.0", sha=SHA_PYPI, urls=None):
    return json.dumps(
        {
            "info": {"version": version,
                     "project_urls": urls if urls is not None
                     else {"Repository": "https://github.com/demo/demo"}},
            "urls": [{"filename": "demo-%s-py3-none-any.whl" % version, "packagetype": "bdist_wheel",
                      "digests": {"sha256": sha}}],
        }
    ).encode()


def _gh(tag="v1.0", sha=SHA_GH, nombre="demo-1.0-py3-none-any.whl"):
    return json.dumps(
        {
            "tag_name": tag,
            "assets": [{"name": nombre, "digest": "sha256:" + sha,
                        "browser_download_url": "https://example.invalid/" + nombre}],
        }
    ).encode()


def _traer(respuestas):
    def traer(url, token=None, timeout=20, aceptar=None):
        for fragmento, cuerpo in respuestas.items():
            if fragmento in url:
                if isinstance(cuerpo, Exception):
                    raise cuerpo
                return cuerpo
        raise AssertionError("URL no prevista: %s" % url)

    return traer


def test_medir_resuelve_el_repo_desde_los_metadatos_y_mide():
    medida = medicion.medir("demo", traer=_traer({"pypi.org": _pypi(), "api.github.com": _gh()}))
    assert medida.repo == "demo/demo"
    assert (medida.veredicto.codigo, medida.veredicto.rc) == (paridad.DERIVA, 1)


def test_sin_repositorio_declarado_es_no_medido_con_motivo():
    medida = medicion.medir("demo", traer=_traer({"pypi.org": _pypi(urls={})}))
    assert medida.veredicto.rc == 2
    assert paridad.SIN_REPO in medida.veredicto.notas[0]


def test_una_version_de_pypi_sin_release_que_la_sirva_es_version_desincronizada():
    traer = _traer({
        "pypi.org": _pypi(version="2.0"),
        "releases/tags/": fuentes.FalloDeRed("u", 404, "Not Found"),
        "releases?per_page": b"[]",
        "releases/latest": json.dumps({"tag_name": "v1.9"}).encode(),
    })
    medida = medicion.medir("demo", traer=traer)
    assert medida.veredicto.rc == 2
    assert paridad.VERSION_DESINCRONIZADA in medida.veredicto.notas[0]


def test_leer_manifiesto_acepta_el_asterisco_del_modo_binario():
    assert medicion.leer_manifiesto("%s  *x.whl\nbasura\n" % SHA_PYPI) == {"x.whl": SHA_PYPI}

def test_un_tag_sin_prefijo_v_se_encuentra_igual():
    """astral-sh etiqueta `0.17.6`, no `v0.17.6`: la convencion de tag no es la version."""
    traer = _traer({
        "pypi.org": _pypi(version="1.0"),
        "releases/tags/v1.0": fuentes.FalloDeRed("u", 404, "Not Found"),
        "releases/tags/1.0": _gh(tag="1.0", sha=SHA_PYPI),
    })
    medida = medicion.medir("demo", traer=traer)
    assert medida.tag == "1.0"
    assert medida.veredicto.codigo == paridad.PARIDAD


def test_un_tag_con_prefijo_del_proyecto_se_resuelve_por_lista():
    """sqlalchemy etiqueta `rel_2_1_9`, que no es `v2.1.9` ni `2.1.9`."""
    traer = _traer({
        "pypi.org": _pypi(version="2.1.9"),
        "releases/tags/": fuentes.FalloDeRed("u", 404, "Not Found"),
        "releases?per_page": json.dumps([
            {"tag_name": "rel_2_1_8", "assets": []},
            {"tag_name": "rel_2_1_9", "assets": [
                {"name": "demo-2.1.9-py3-none-any.whl", "digest": "sha256:" + SHA_PYPI}]},
        ]).encode(),
    })
    medida = medicion.medir("demo", traer=traer)
    assert medida.tag == "rel_2_1_9"
    assert medida.veredicto.codigo == paridad.PARIDAD


def test_una_url_de_sponsors_no_es_un_repositorio():
    """Media PyPI pone `github.com/sponsors/<persona>` en `project_urls`; no es el proyecto."""
    urls = {"Sponsor": "https://github.com/sponsors/hynek",
            "Repository": "https://github.com/pytest-dev/pluggy"}
    assert medicion.repo_de(urls) == "pytest-dev/pluggy"
    assert medicion.repo_de({"Sponsor": "https://github.com/sponsors/hynek"}) is None


def test_misma_version_ignora_el_relleno_de_ceros():
    assert medicion._misma_version(medicion._version_de_tag("v26.4"), medicion._version_de_tag("26.4.0"))
    assert not medicion._misma_version(medicion._version_de_tag("rel_2_1_8"), medicion._version_de_tag("2.1.9"))
