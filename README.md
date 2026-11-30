# release-parity-audit

Un paquete se publica en dos destinos. El nombre del archivo es el mismo y los bytes no tienen por
qué serlo. Este instrumento mide esa igualdad y devuelve un veredicto tipado; no opina sobre
calidad, firma ni procedencia.

```bash
uvx --from git+https://github.com/alexisromtz-lab/release-parity-audit@v0.1.0 \
  release-parity-audit frontera-runner==0.2.12
```

```
DERIVA_SPLIT_BUILD  frontera-runner 0.2.12  (alexisromtz-lab/frontera-runner v0.2.12)
  sdist       0/1 iguales
  wheel       1/1 iguales
  DIFIERE frontera_runner-0.2.12.tar.gz [sdist]
          pypi 915d8da3be4e9eba0a09c8a0541be34d08f8f8dc23509751c1ab7426d766efd6
          gh   e5f32ee64f4eb51ce755c4e237944668f6f3547e0d62a63515726cd450eef8f8
```

## El invariante

Sea `A_p` el conjunto de artefactos que sirve PyPI para una versión, `A_g` el del GitHub Release de
su tag, `h_p(a)` el sha256 del artefacto `a` en cada destino y `N = nombres(A_p) ∩ nombres(A_g)`:

```
PARIDAD_VERIFICADA  ⇔  |N| ≥ 1  ∧  ∀a ∈ N : h_p(a) = h_g(a)
DERIVA_SPLIT_BUILD  ⇔  |N| ≥ 1  ∧  ∃a ∈ N : h_p(a) ≠ h_g(a)
NO_MEDIDO           ⇔  |N| = 0  ∨  falta un destino  ∨  la versión no coincide
```

Las dos primeras ramas exigen `|N| ≥ 1`, y no es adorno. Con `N = ∅` la igualdad `h_p(a) = h_g(a)`
es verdadera para todo `a ∈ N` por vacuidad: dos conjuntos vacíos declaran paridad sin haber mirado
un solo byte. Un cero de índice no es estado del objeto.

`N` se cuenta sobre nombres de archivo normalizados (`-` ≡ `_`), porque la normalización de PyPI
reescribe el nombre del proyecto y no el de dentro del `.whl`.

## Códigos de salida

| RC | veredicto | qué significa |
|---|---|---|
| 0 | `PARIDAD_VERIFICADA` | al menos un nombre común, y todos los comunes coinciden byte a byte |
| 1 | `DERIVA_SPLIT_BUILD` | un nombre común difiere: los dos destinos no sirven lo mismo |
| 2 | `NO_MEDIDO` | no hay nada comparable, o falta una fuente, o el tag no es el de la versión |
| 20 | argumentos | uso inválido; nunca se confunde con un veredicto |

En `--lote`, el RC agregado es el **máximo por gravedad, no por número**: `1` vence a `2`. Un lote
donde una deriva se esconde detrás de un no medido es un lote verde por el camino equivocado.

## Los motivos de `NO_MEDIDO` son parte del resultado

`SIN_PYPI` · `SIN_GITHUB_RELEASE` · `SIN_REPO` · `VERSION_DESINCRONIZADA` · `LIMITE_API` ·
`SIN_NOMBRE_COMUN`. Un proyecto que sólo publica en GitHub no falla esta auditoría: no tiene segunda
mitad que comparar. Decir «pasó» sería mentir; decir «falló» también.

`VERSION_DESINCRONIZADA` merece un párrafo: si no nombras versión, se mide la última que sirve PyPI,
y el resultado se compara con el último Release. Justo después de publicar, el índice puede servir
todavía la versión anterior mientras el Release ya es el nuevo. Eso no es deriva: es desfase de
ventana. Nombra `paquete==version` cuando el paso corre pegado a la publicación.

## De dónde sale cada hash

Sólo metadatos. Ni un byte del paquete se descarga:

- **PyPI** — `https://pypi.org/pypi/<nombre>/<version>/json` publica `digests.sha256` por archivo.
- **GitHub** — cada asset de un release trae `digest: "sha256:…"` en la API.
- **Manifiesto** — `SHA256SUMS.txt`, si existe, se lee como **tercer testigo**, no como eco.

El manifiesto se compara contra el Release y se detiene ahí. Compararlo también contra PyPI contaba
el mismo defecto dos veces: medido sobre `frontera-runner` 0.2.11, publicaba 4 derivas donde hay 2.
Un archivo de sumas que acompaña al Release describe el Release; decir otra cosa es atribuirle un
alcance que no tiene.

Si un asset no trae `digest` legible, el manifiesto lo suple y el veredicto lo **declara en `notas`**.
Un hash sustituido sin decir de dónde vino es una cifra sin procedencia.

## Qué **no** dice un verde

- No dice que el `.whl` sea reproducible: dice que los dos destinos sirven el mismo archivo.
- No dice que el archivo sea el que construyó tu commit: eso lo mide una atestación de build.
- No dice que los bytes sean inocuos: eso es un escáner de contenido.
- No compara los archivos de código fuente autogenerados por GitHub (`Source code (zip/tar.gz)`):
  esos no son el sdist y ningún destino promete reproducirlos.

Un verde vale exactamente lo que vale su denominador, y el denominador se imprime.

## Uso

```bash
release-parity-audit <paquete>[==<version>] [--repo OWNER/REPO] [--sin-manifiesto]
release-parity-audit --lote paquetes.txt [--json] [--recibo-md salida.md]
release-parity-audit --self-test        # 5 casos reales + 1 de cableado, sin red
```

`GITHUB_TOKEN` es opcional para un paquete y necesario para un lote: sin él, 60 peticiones por hora.

Como paso de CI, la acción compuesta publica `rc` y `recibo` y falla con el mismo código que el
binario:

```yaml
- uses: alexisromtz-lab/release-parity-audit@v0.1.0
  with:
    paquete: mi-paquete
```

## Instalación

Python ≥ 3.9, cero dependencias. `pip install .`, o `uvx --from git+…@v0.1.0`.

## Estado medido

Casos reales al 30-Nov-2026, medidos con este binario:

| paquete | versión | wheel | sdist | veredicto |
|---|---|---|---|---|
| `frontera-runner` | 0.2.11 | difiere | difiere | DERIVA (2) |
| `frontera-runner` | 0.2.12 | igual | **difiere** | DERIVA (1) |
| `requests` | 2.34.2 | igual | igual | PARIDAD |
| `markupsafe` | 3.0.4 | igual (150) | igual | PARIDAD |
| `numpy` | 2.5.5 | sin nombre común | igual | PARIDAD |

La fila de 0.2.12 es la que justifica el instrumento. `publicar.yml` de ese proyecto corre
`python -m build` dos veces —una para PyPI, otra para el Release— y `SOURCE_DATE_EPOCH` basta para
que el `.whl` coincida (los mtime de los miembros del zip se recortan) pero no para el `.tar.gz`,
que conserva el orden y los metadatos del árbol de trabajo. El lector propio de ese proyecto compara
sólo el wheel, así que la deriva del sdist es invisible para él.

Y el límite que el estudio de 27 paquetes deja claro: de 27 proyectos populares, **9 publican el
mismo nombre de archivo en los dos destinos**; los otros 18 dan `NO_MEDIDO`. `requests`, `markupsafe`
y `sqlalchemy` construyen una vez y publican dos veces, y la paridad les sale gratis. La deriva no
es una enfermedad del ecosistema: es el precio de construir dos veces.

## El instrumento no se da un verde a sí mismo

```bash
$ release-parity-audit release-parity-audit
NO_MEDIDO  release-parity-audit ?
  nota: SIN_PYPI: PyPI: .../release-parity-audit/json -> 404 Not Found
```

Este proyecto se publica sólo en GitHub Releases, así que no tiene segunda mitad que comparar y su
propio veredicto es `NO_MEDIDO`. Sería fácil hacer que se saltara el lado ausente y saliera verde;
sería mentira. Lo que sí está medido de su propio release es que `SHA256SUMS.txt` corrobora sus dos
artefactos (`shasum -a 256 -c` OK) y que la instalación desde el tag arranca:

```bash
uvx --from git+https://github.com/alexisromtz-lab/release-parity-audit@v0.1.0 \
  release-parity-audit --self-test     # SELF-TEST VERDE · RC 0
```

## Límites declarados

- La comparación es de **un archivo en dos destinos**, no de un archivo contra su receta.
- `--repo` acepta un `owner/repo` explícito; si falta, se resuelve desde `project_urls.Repository` y
  falla con `SIN_REPO` en vez de adivinar. Adivinar el repositorio mide otro sujeto.
- Un tag con `/` o prefijo distinto de `v` puede no resolverse: se prefiere `NO_MEDIDO` a un falso
  verde.

MIT.
