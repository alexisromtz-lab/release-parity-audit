"""La puerta: un comando, un veredicto, un codigo de salida que no se puede confundir.

    0  PARIDAD_VERIFICADA   todos los nombres comunes coinciden al bit
    1  DERIVA_SPLIT_BUILD   al menos un nombre comun difiere entre los dos destinos
    2  NO_MEDIDO            no se pudo medir, y el motivo se nombra; nunca se degrada a 0
   20  argumentos invalidos (un 2 aqui se confundiria con NO_MEDIDO)

En un lote, 1 manda sobre 2: un defecto medido no se tapa con lo que no se pudo medir.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import __version__, fixtures, medicion, paridad

RC_OK = 0
RC_DERIVA = 1
RC_NO_MEDIDO = 2
RC_ARGUMENTOS = 20


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        sys.stderr.write("argumentos invalidos: %s\n" % message)
        raise SystemExit(RC_ARGUMENTOS)


def _leer_lote(ruta):
    pedidos = []
    with open(ruta, "r", encoding="utf-8") as mango:
        for linea in mango:
            linea = linea.split("#", 1)[0].strip()
            if not linea:
                continue
            partes = linea.replace(",", " ").split()
            pedidos.append((partes[0], partes[1] if len(partes) > 1 else None))
    return pedidos


def _separar_version(texto):
    if "==" in texto:
        paquete, _, version = texto.partition("==")
        return paquete.strip(), version.strip() or None
    return texto.strip(), None


def _humano(medida):
    veredicto = medida.veredicto
    linea = "%s  %s %s" % (veredicto.codigo, medida.paquete, medida.version or "?")
    if medida.repo:
        linea += "  (%s %s)" % (medida.repo, medida.tag or "sin tag")
    salida = [linea]
    for clase, cuenta in sorted(veredicto.por_clase().items()):
        if cuenta["medidos"]:
            salida.append("  %-11s %d/%d iguales" % (clase, cuenta["iguales"], cuenta["medidos"]))
        else:
            salida.append("  %-11s %d deriva(s) de manifiesto" % (clase, cuenta["derivas"]))
    for comparacion in veredicto.derivas:
        salida.append("  DIFIERE %s [%s]" % (comparacion.nombre, comparacion.clase))
        if comparacion.sha_pypi:
            salida.append("          pypi %s" % comparacion.sha_pypi)
        if comparacion.sha_gh:
            salida.append("          gh   %s" % comparacion.sha_gh)
    for nota in veredicto.notas:
        salida.append("  nota: %s" % nota)
    return "\n".join(salida)


def _recibo_md(medidas):
    lineas = [
        "| paquete | version | repositorio | veredicto | rueda | sdist | derivas |",
        "|---|---|---|---|---|---|---|",
    ]
    for medida in medidas:
        clases = medida.veredicto.por_clase()

        def _c(etiqueta):
            cuenta = clases.get(etiqueta)
            if not cuenta:
                return "—"
            return "%d/%d" % (cuenta["iguales"], cuenta["medidos"])

        lineas.append(
            "| %s | %s | %s | %s | %s | %s | %d |"
            % (
                medida.paquete,
                medida.version or "—",
                medida.repo or "—",
                medida.veredicto.codigo,
                _c("wheel"),
                _c("sdist"),
                len(medida.veredicto.derivas),
            )
        )
    return "\n".join(lineas) + "\n"


def _rc_del_lote(medidas):
    codigos = [m.veredicto.rc for m in medidas]
    if RC_DERIVA in codigos:
        return RC_DERIVA
    if RC_NO_MEDIDO in codigos:
        return RC_NO_MEDIDO
    return RC_OK


def _self_test():
    fallos = []
    for nombre, constructor in fixtures.CASOS:
        pypi, gh, manifiesto, esperado = constructor()
        veredicto = paridad.comparar(pypi, gh, manifiesto)
        obtenido = (veredicto.codigo, veredicto.rc, len(veredicto.derivas))
        if obtenido != esperado:
            fallos.append("%s: %s, esperaba %s" % (nombre, obtenido, esperado))

    # El cableado de red, sin red: dos JSON con la forma real de cada API.
    sha_pypi, sha_gh = "a" * 64, "b" * 64
    respuestas = {
        "pypi": json.dumps(
            {
                "info": {
                    "version": "1.0",
                    "project_urls": {"Repository": "https://github.com/demo/demo"},
                },
                "urls": [{"filename": "demo-1.0-py3-none-any.whl", "packagetype": "bdist_wheel",
                          "digests": {"sha256": sha_pypi}}],
            }
        ).encode(),
        "gh": json.dumps(
            {
                "tag_name": "v1.0",
                "assets": [
                    {"name": "demo-1.0-py3-none-any.whl", "digest": "sha256:" + sha_gh,
                     "browser_download_url": "https://example.invalid/demo-1.0-py3-none-any.whl"},
                ],
            }
        ).encode(),
    }

    def traer_falso(url, token=None, timeout=0, aceptar=None):
        return respuestas["gh"] if "api.github.com" in url else respuestas["pypi"]

    medida = medicion.medir("demo", traer=traer_falso)
    if (medida.veredicto.codigo, medida.veredicto.rc) != (paridad.DERIVA, RC_DERIVA):
        fallos.append("cableado: %s" % medida.veredicto.codigo)

    if fallos:
        for fallo in fallos:
            sys.stderr.write("SELF-TEST ROJO: %s\n" % fallo)
        return RC_DERIVA
    print("SELF-TEST VERDE: %d casos reales + 1 de cableado, 0 redes tocadas" % len(fixtures.CASOS))
    return RC_OK


def main(argv=None):
    parser = _Parser(
        prog="release-parity-audit",
        description="Compara el sha256 del mismo archivo entre PyPI y el GitHub Release del tag.",
    )
    parser.add_argument("paquetes", nargs="*", metavar="PAQUETE[==VERSION]",
                        help="uno o mas paquetes; la version es opcional (por defecto, la de PyPI)")
    parser.add_argument("--lote", metavar="ARCHIVO",
                        help="un paquete por linea: 'paquete[==version] [owner/repo]'")
    parser.add_argument("--repo", metavar="OWNER/REPO",
                        help="repositorio a consultar cuando los metadatos no lo declaran")
    parser.add_argument("--sin-manifiesto", action="store_true",
                        help="no descarga SHA256SUMS*; el veredicto se apoya solo en los activos")
    parser.add_argument("--timeout", type=int, default=20, help="segundos por peticion (20)")
    parser.add_argument("--json", action="store_true", help="veredicto en JSON, para otra herramienta")
    parser.add_argument("--recibo-md", metavar="RUTA", help="escribe la tabla Markdown en RUTA")
    parser.add_argument("--self-test", action="store_true", help="casos reales medidos, sin red")
    parser.add_argument("--version", action="version", version="release-parity-audit %s" % __version__)
    args = parser.parse_args(argv)

    if args.self_test:
        return _self_test()

    pedidos = [_separar_version(p) for p in args.paquetes]
    if args.lote:
        try:
            pedidos.extend(_leer_lote(args.lote))
        except OSError as exc:
            sys.stderr.write("argumentos invalidos: no se pudo leer %s: %s\n" % (args.lote, exc))
            return RC_ARGUMENTOS
    if not pedidos:
        # Se devuelve 20 en vez de dejar que argparse llame a `error`: `error` levanta SystemExit y
        # un llamador que importe `main` no puede distinguir un uso invalido de un veredicto.
        sys.stderr.write("argumentos invalidos: sin paquetes; nombra uno, usa --lote o --self-test\n")
        return RC_ARGUMENTOS

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    medidas = []
    for paquete, version in pedidos:
        if not paquete:
            continue
        medida = medicion.medir(paquete, version=version, repo=args.repo, token=token,
                                con_manifiesto=not args.sin_manifiesto, timeout=args.timeout)
        medidas.append(medida)
        if not args.json:
            print(_humano(medida))

    if args.json:
        datos = [m.como_dict() for m in medidas]
        print(json.dumps(datos[0] if len(datos) == 1 else datos, indent=2, ensure_ascii=False))
    if args.recibo_md:
        with open(args.recibo_md, "w", encoding="utf-8") as mango:
            mango.write(_recibo_md(medidas))
    return _rc_del_lote(medidas)


if __name__ == "__main__":
    raise SystemExit(main())
