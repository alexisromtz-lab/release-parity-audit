"""El invariante: lo que no puede pasar es que un verde signifique "no habia nada que comparar"."""

from release_parity_audit import paridad

SHA_A = "a" * 64
SHA_B = "b" * 64
RUEDA = "paquete-1.0-py3-none-any.whl"
SDIST = "paquete-1.0.tar.gz"


def test_una_interseccion_vacia_es_no_medido_y_no_un_verde():
    veredicto = paridad.comparar({RUEDA: SHA_A}, {"binario-x86_64.tar.gz": SHA_B})
    assert (veredicto.codigo, veredicto.rc) == (paridad.NO_MEDIDO, 2)
    assert paridad.SIN_NOMBRE_COMUN in veredicto.notas[0]


def test_el_mismo_nombre_con_dos_sha_es_deriva_y_nombra_el_archivo():
    veredicto = paridad.comparar({RUEDA: SHA_A}, {RUEDA: "sha256:" + SHA_B})
    assert (veredicto.codigo, veredicto.rc) == (paridad.DERIVA, 1)
    assert [c.nombre for c in veredicto.derivas] == [RUEDA]


def test_un_solo_artefacto_distinto_basta_para_rojo_aunque_la_rueda_coincida():
    veredicto = paridad.comparar({RUEDA: SHA_A, SDIST: SHA_B}, {RUEDA: SHA_A, SDIST: SHA_A},
                                 {RUEDA: SHA_A, SDIST: SHA_A})
    assert veredicto.rc == 1
    assert [c.nombre for c in veredicto.derivas] == [SDIST]
    assert veredicto.por_clase()["wheel"]["iguales"] == 1


def test_el_manifiesto_se_mide_contra_el_release_una_vez_y_no_dos():
    veredicto = paridad.comparar({RUEDA: SHA_A}, {RUEDA: SHA_B}, {RUEDA: SHA_B})
    assert veredicto.rc == 1
    assert len(veredicto.derivas) == 1


def test_un_sha_ilegible_se_nombra_y_no_se_cuenta_como_deriva():
    veredicto = paridad.comparar({RUEDA: SHA_A, SDIST: None}, {RUEDA: SHA_A, SDIST: SHA_B},
                                 None)
    assert veredicto.rc == 0
    assert any("ilegible" in nota for nota in veredicto.notas)


def test_la_paridad_exige_al_menos_un_archivo_comparado():
    veredicto = paridad.comparar({RUEDA: SHA_A}, {RUEDA: SHA_A})
    assert veredicto.codigo == paridad.PARIDAD
    assert len(veredicto.comunes) == 1
