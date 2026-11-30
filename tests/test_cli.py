"""La puerta: el codigo de salida es el contrato, y 2 no puede confundirse con argumentos."""

import json

from release_parity_audit import cli, medicion, paridad


def test_self_test_offline_verde():
    assert cli.main(["--self-test"]) == 0


def test_sin_paquetes_es_rc_de_argumentos():
    assert cli.main([]) == 20


def test_en_un_lote_el_rojo_manda_sobre_lo_no_medido(monkeypatch, tmp_path):
    medidas = {
        "roto": medicion.Medida("roto", "1.0", "x/roto", "v1.0",
                                paridad.comparar({"a.whl": "a" * 64}, {"a.whl": "b" * 64})),
        "ciego": medicion.Medida("ciego", "1.0", None, None,
                                 paridad.Veredicto(paridad.NO_MEDIDO, 2, [], ["SIN_REPO: x"])),
    }
    monkeypatch.setattr(medicion, "medir", lambda paquete, **resto: medidas[paquete])
    lote = tmp_path / "lote.txt"
    lote.write_text("roto\nciego\n", encoding="utf-8")
    recibo = tmp_path / "recibo.md"
    assert cli.main(["--lote", str(lote), "--recibo-md", str(recibo)]) == 1
    tabla = recibo.read_text(encoding="utf-8")
    assert "| roto | 1.0 | x/roto | DERIVA_SPLIT_BUILD |" in tabla
    assert "| ciego | 1.0 | — | NO_MEDIDO |" in tabla


def test_json_publica_el_desglose_por_clase(monkeypatch, capsys):
    monkeypatch.setattr(
        medicion,
        "medir",
        lambda paquete, **resto: medicion.Medida(
            "demo", "1.0", "d/demo", "v1.0",
            paridad.comparar({"a.whl": "a" * 64, "a.tar.gz": "a" * 64},
                             {"a.whl": "a" * 64, "a.tar.gz": "b" * 64}),
        ),
    )
    assert cli.main(["demo", "--json"]) == 1
    datos = json.loads(capsys.readouterr().out)
    assert datos["por_clase"]["wheel"]["iguales"] == 1
    assert datos["por_clase"]["sdist"]["derivas"] == 1
