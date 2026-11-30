# Estudio — paridad PyPI ↔ GitHub Release en 27 paquetes populares

**Medido:** 30-Nov-2026 · **Instrumento:** `release-parity-audit` v0.1.0 · **Modo:** sólo metadatos
· **Pre-registro:** [`PREREGISTRO_H_PARIDAD.md`](../../lanzamiento-corpus/oferta-data-supply-chain/PREREGISTRO_H_PARIDAD.md),
escrito antes de la corrida · **Datos crudos:** [`estudio/estudio27.json`](../estudio/estudio27.json)

## Veredicto en una línea

`H1` (deriva ≥ 40 % del estrato) **refutada**: 0 de 9. Pero el estudio, según su propia regla
pre-registrada, es **NO_CONCLUYENTE**, porque el denominador medido (9) cayó por debajo del mínimo
declarado (14). Lo que se refutó de verdad fue la **predicción del denominador**, no la hipótesis.

```
X = 0 derivas          N = 9 nombres comunes          NO_MEDIDO = 18
H1 (>=40%)  refutada con N=9: cota superior 95% = 28.3%
regla pre-registrada: N < 14  =>  NO_CONCLUYENTE
prediccion del denominador registrada: N en [19, 26]   medido: 9   REFUTADA
```

## El resultado interesante no es la deriva: es el denominador

De 27 proyectos populares, sólo **9 publican el mismo nombre de archivo en PyPI y en el Release de
GitHub**. Los otros 18 no fallan la auditoría: no tienen segunda mitad que comparar. Y ahí está el
dato comercial: el canal de doble publicación es una minoría, un tercio del estrato popular.

Entre los 9 que sí publican en los dos lados, la deriva es **cero**. La diferencia con
`frontera-runner` —que sí deriva— no es el lenguaje, ni el tamaño, ni el cuidado: es que
`requests`, `markupsafe` y `sqlalchemy` **construyen una vez y publican dos veces**, mientras
`frontera-runner` corre `python -m build` dos veces en dos jobs distintos. `SOURCE_DATE_EPOCH` hace
que el `.whl` salga igual en ambos; el `.tar.gz` no, porque conserva orden de entradas y metadatos
del árbol.

> La deriva no es una enfermedad del ecosistema. Es el precio de construir dos veces. Un proyecto
> que construye una vez tiene la paridad gratis y no necesita este instrumento.

Eso convierte la oferta: el comprador no es «cualquier proyecto que publique en GitHub», es **el que
tiene dos jobs que compilan**. Ese defecto es visible en un `publicar.yml`/`release.yml` sin ejecutar
nada, y es lo que un lead paga por que alguien le señale.

## La primera corrida midió el instrumento, no el ecosistema

Se declara porque cambió el resultado y ocurrió **antes** del veredicto, con la población intacta:

| corrida | `SIN_GITHUB_RELEASE` | causa medida | arreglo |
|---|---|---|---|
| 1.ª | 18 de 27 | (a) sólo se probaba el tag `v<ver>`; `astral-sh` etiqueta `0.17.6`, `sqlalchemy` `rel_2_1_9`. (b) media PyPI declara `github.com/sponsors/<persona>` y la resolución devolvía `sponsors/hynek` | tres intentos de tag + búsqueda por versión normalizada en la lista de releases; lista de primeros segmentos reservados para `github.com` |

Cuatro pruebas nuevas (`tests/test_medicion.py`) fijan los dos defectos: tag sin `v`, tag con
prefijo de proyecto, URL de sponsors, y relleno de ceros en la comparación de versiones.

Un `SIN_GITHUB_RELEASE: sponsors/hynek` es un **falso rojo**: mide la URL equivocada y lo publica
como propiedad del proyecto. Es el mismo defecto que el corpus llama «el universo de la guarda no es
el del corpus».

## Tabla medida (27 filas)

`wheel` y `sdist` se leen como `iguales/medidos`; `—` significa que ese lado no publica ningún
nombre común.

| paquete | versión | tag | wheel | sdist | veredicto | motivo |
|---|---|---|---|---|---|---|
| `fastapi` | 0.165.0 | `0.165.0` | — | — | NO_MEDIDO | SIN_NOMBRE_COMUN |
| `starlette` | 1.10.0 | `1.10.0` | — | — | NO_MEDIDO | SIN_NOMBRE_COMUN |
| `pydantic` | 2.14.4 | `v2.14.4` | — | — | NO_MEDIDO | SIN_NOMBRE_COMUN |
| `httpx` | 0.29.0 | `0.29.0` | — | — | NO_MEDIDO | SIN_NOMBRE_COMUN |
| `requests` | 2.34.2 | `v2.34.2` | 1/1 | 1/1 | PARIDAD_VERIFICADA | — |
| `attrs` | 26.1.0 | `26.1.0` | — | — | NO_MEDIDO | SIN_NOMBRE_COMUN |
| `click` | 8.5.1 | `8.5.1` | 1/1 | 1/1 | PARIDAD_VERIFICADA | — |
| `rich` | 15.0.0 | `v15.0.0` | — | — | NO_MEDIDO | SIN_NOMBRE_COMUN |
| `tqdm` | 4.70.1 | `v4.70.1` | 1/1 | — | PARIDAD_VERIFICADA | — |
| `black` | 26.10.1 | `26.10.1` | — | — | NO_MEDIDO | SIN_NOMBRE_COMUN |
| `mypy` | 2.4.1 | `—` | — | — | NO_MEDIDO | SIN_GITHUB_RELEASE |
| `pytest` | 9.2.0 | `9.2.0` | 1/1 | 1/1 | PARIDAD_VERIFICADA | — |
| `setuptools` | 84.2.1 | `v84.2.1` | — | — | NO_MEDIDO | SIN_NOMBRE_COMUN |
| `wheel` | 0.48.0 | `0.48.0` | — | — | NO_MEDIDO | SIN_NOMBRE_COMUN |
| `packaging` | 26.4 | `26.4` | — | — | NO_MEDIDO | SIN_NOMBRE_COMUN |
| `pluggy` | 1.7.0 | `—` | — | — | NO_MEDIDO | SIN_GITHUB_RELEASE |
| `jinja2` | 3.1.6 | `3.1.6` | — | — | NO_MEDIDO | SIN_NOMBRE_COMUN |
| `markupsafe` | 3.0.4 | `3.0.4` | 150/150 | 1/1 | PARIDAD_VERIFICADA | — |
| `sqlalchemy` | 2.1.9 | `rel_2_1_9` | 71/71 | 1/1 | PARIDAD_VERIFICADA | — |
| `flask` | 3.1.3 | `3.1.3` | 1/1 | 1/1 | PARIDAD_VERIFICADA | — |
| `boto3` | 1.44.14 | `—` | — | — | NO_MEDIDO | VERSION_DESINCRONIZADA |
| `numpy` | 2.5.5 | `v2.5.5` | — | 1/1 | PARIDAD_VERIFICADA | — |
| `pandas` | 3.1.1 | `v3.1.1` | — | 1/1 | PARIDAD_VERIFICADA | — |
| `scipy` | 1.18.1 | `v1.18.1` | — | — | NO_MEDIDO | SIN_NOMBRE_COMUN |
| `pip` | 26.3 | `—` | — | — | NO_MEDIDO | SIN_GITHUB_RELEASE |
| `ruff` | 0.17.6 | `0.17.6` | — | — | NO_MEDIDO | SIN_NOMBRE_COMUN |
| `uv` | 0.13.10 | `0.13.10` | — | — | NO_MEDIDO | SIN_NOMBRE_COMUN |

## Agregados

| conteo | valor |
|---|---|
| paquetes en la población | 27 |
| con al menos un nombre común (`N`) | 9 |
| `PARIDAD_VERIFICADA` | 9 |
| `DERIVA_SPLIT_BUILD` (`X`) | 0 |
| `NO_MEDIDO` | 18 |
| — motivo `SIN_NOMBRE_COMUN` | 14 |
| — motivo `SIN_GITHUB_RELEASE` | 3 (`mypy`, `pluggy`, `pip`) |
| — motivo `VERSION_DESINCRONIZADA` | 1 (`boto3`) |
| artefactos comparados al bit | 234 (226 wheel · 8 sdist) |

`markupsafe` (150 wheel + 1 sdist) y `sqlalchemy` (71 wheel + 1 sdist) aportan la mayoría de los
artefactos: publican la matriz completa de `cibuildwheel` en ambos destinos y coinciden al bit. Es
la prueba más fuerte del estudio a favor de la paridad cuando se construye una vez.

## Predicción de mecanismo: NO EJERCITADA

El pre-registro fijó que, si hubiera deriva, aparecería al menos 3 veces más en `sdist` que en
`wheel`. Con `X = 0` no hay ninguna deriva que clasificar: la predicción **no se ejercitó**, y
declararla «confirmada» porque el total es cero sería leer un cero de índice como estado del
objeto. Queda pendiente de un estrato donde haya al menos una deriva (por ejemplo, repositorios con
dos jobs de build, que es exactamente donde `frontera-runner` deriva).

## Qué **no** dice este estudio

- No dice que la deriva sea rara en general: dice que es rara **en este estrato**, y que en este
  estrato casi no hay con qué medirla.
- No dice que `ruff` o `uv` tengan paridad: publican binarios con otro nombre en el Release y
  ruedas en PyPI. Salen `SIN_NOMBRE_COMUN`, que es un `NO_MEDIDO`, no un verde.
- No acredita procedencia: los dos lados pueden coincidir y ambos venir de un build contaminado.
  Eso lo mide una atestación, no este instrumento.
- No mide `boto3`: PyPI sirve `1.44.14` y el último Release del repositorio es `0.0.14`. Un
  `VERSION_DESINCRONIZADA` no es una deriva de bytes; es otra pregunta (¿qué tag corresponde a esta
  versión?).

## Reproducir

```bash
git clone https://github.com/alexisromtz-lab/release-parity-audit && cd release-parity-audit
printf '%s\n' fastapi starlette pydantic > /tmp/lote.txt   # o la lista completa de 27
GITHUB_TOKEN=$(gh auth token) PYTHONPATH=src \
  python -m release_parity_audit.cli --lote /tmp/lote.txt --json
```

Sin `GITHUB_TOKEN`, 60 peticiones por hora y el lote se corta en `LIMITE_API` — que es también un
resultado, y por eso el instrumento lo nombra en vez de devolver un cero.
