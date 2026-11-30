"""Casos REALES medidos el 30-Nov-2026, para que `--self-test` no necesite red.

No son inventados: salen de `pypi.org/pypi/frontera-runner/<v>/json`, de
`api.github.com/repos/alexisromtz-lab/frontera-runner/releases/tags/v<v>` y del
`SHA256SUMS.txt` que ese Release adjunta. El primer caso es un defecto real de produccion; el
segundo es su reparacion, y de paso el hallazgo que este instrumento existe para no dejar pasar:
en v0.2.12 la rueda coincide y la sdist NO.
"""

from . import paridad

_RUEDA_011_PYPI = "7ecd2c6ac8c91e3610f994e2becfb3cb5e4001719630ab2a7e0390caa7a7234f"
_RUEDA_011_GH = "e93b0b3183e61d9ad2ae9a5bfbf64179f8422fa4a2920531dec7373d5da5157a"
_SDIST_011_PYPI = "fb3e9257e273da982f0226197b41bc51559cc284c18da360d2b65d99343599ce"
_SDIST_011_GH = "85eaac62b201027edd80be3408dc661c4941d715ff4aab33adbacca1e7fc31b6"

_RUEDA_012 = "cd93c24be02bfa714fd870245617d87af454b22df97fa5dfd5aa358114648006"
_SDIST_012_PYPI = "915d8da3be4e9eba0a09c8a0541be34d08f8f8dc23509751c1ab7426d766efd6"
_SDIST_012_GH = "e5f32ee64f4eb51ce755c4e237944668f6f3547e0d62a63515726cd450eef8f8"

_RUEDA = "frontera_runner-{v}-py3-none-any.whl"
_SDIST = "frontera_runner-{v}.tar.gz"


def caso_0_2_11():
    """Dos compilaciones, mismo contenido, sha256 distinto: el defecto que origino el proyecto."""
    return (
        {_RUEDA.format(v="0.2.11"): _RUEDA_011_PYPI, _SDIST.format(v="0.2.11"): _SDIST_011_PYPI},
        {_RUEDA.format(v="0.2.11"): "sha256:" + _RUEDA_011_GH,
         _SDIST.format(v="0.2.11"): "sha256:" + _SDIST_011_GH},
        {_RUEDA.format(v="0.2.11"): _RUEDA_011_GH, _SDIST.format(v="0.2.11"): _SDIST_011_GH},
        (paridad.DERIVA, 1, 2),
    )


def caso_0_2_12():
    """Reloj fijado: la rueda coincide al bit y la sdist sigue sin coincidir (1 deriva, no 2)."""
    return (
        {_RUEDA.format(v="0.2.12"): _RUEDA_012, _SDIST.format(v="0.2.12"): _SDIST_012_PYPI},
        {_RUEDA.format(v="0.2.12"): "sha256:" + _RUEDA_012,
         _SDIST.format(v="0.2.12"): "sha256:" + _SDIST_012_GH},
        {_RUEDA.format(v="0.2.12"): _RUEDA_012, _SDIST.format(v="0.2.12"): _SDIST_012_GH},
        (paridad.DERIVA, 1, 1),
    )


def caso_limpio():
    """Los dos destinos sirven el mismo archivo: el unico caso que merece verde."""
    sha = "0" * 64
    return ({"paquete-1.0-py3-none-any.whl": sha}, {"paquete-1.0-py3-none-any.whl": sha},
            {"paquete-1.0-py3-none-any.whl": sha}, (paridad.PARIDAD, 0, 0))


def caso_vacio():
    """Ruedas en PyPI, binarios sueltos en GitHub: interseccion vacia == NO_MEDIDO, no verde."""
    return ({"paquete-1.0-py3-none-any.whl": "1" * 64},
            {"paquete-x86_64-unknown-linux-gnu.tar.gz": "2" * 64}, {}, (paridad.NO_MEDIDO, 2, 0))


def caso_manifiesto_corrobora():
    """El manifiesto corrobora al Release y no dice nada de PyPI: es un testigo, no un eco."""
    return ({"paquete-1.0-py3-none-any.whl": "3" * 64},
            {"paquete-1.0-py3-none-any.whl": "4" * 64},
            {"paquete-1.0-py3-none-any.whl": "4" * 64}, (paridad.DERIVA, 1, 1))


CASOS = (
    ("0.2.11 defecto de produccion", caso_0_2_11),
    ("0.2.12 rueda si, sdist no", caso_0_2_12),
    ("limpio", caso_limpio),
    ("interseccion vacia", caso_vacio),
    ("manifiesto que solo corrobora al Release", caso_manifiesto_corrobora),
)
