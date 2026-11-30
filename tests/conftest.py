"""Sin instalacion previa: `pytest -q` desde la raiz tiene que medir el arbol, no un wheel viejo."""

import os
import sys

_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SRC = os.path.join(_RAIZ, "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)
