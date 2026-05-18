"""
Módulo de versión de WooDash.

Lee la versión actual del proyecto directamente desde `pyproject.toml`,
que es la única fuente de verdad. De esta forma la versión nunca queda
desincronizada entre el código y el gestor de dependencias.

Uso desde cualquier módulo de la app:

    from scripts.version import __version__, version_info
    print(__version__)        # "0.1.0"
    print(version_info())     # "WooDash v0.1.0"

Uso desde la línea de comandos:

    uv run python scripts/version.py
    # WooDash v0.1.0
"""

from __future__ import annotations

import tomllib
from pathlib import Path


def _read_version() -> str:
    """
    Lee la versión del campo ``[project].version`` en ``pyproject.toml``.

    Sube desde el directorio de este script hasta encontrar el
    ``pyproject.toml`` raíz del proyecto. Esto hace que funcione
    independientemente del directorio de trabajo desde el que se importe.

    Returns:
        Cadena de versión en formato semver, p. ej. ``"0.1.0"``.

    Raises:
        FileNotFoundError: Si no se encuentra ``pyproject.toml`` en la
            ruta esperada.
        KeyError: Si ``pyproject.toml`` no tiene el campo
            ``[project].version``.
    """
    pyproject_path = Path(__file__).parent.parent / "pyproject.toml"
    with pyproject_path.open("rb") as f:
        data = tomllib.load(f)
    return data["project"]["version"]


def version_info() -> str:
    """
    Devuelve la cadena de versión formateada para mostrar en la UI o logs.

    Returns:
        Cadena con el nombre de la app y la versión, p. ej. ``"WooDash v0.1.0"``.
    """
    return f"WooDash v{__version__}"


#: Versión actual del proyecto leída desde pyproject.toml.
#: Usada como fuente única de verdad en toda la aplicación.
__version__: str = _read_version()


if __name__ == "__main__":
    print(version_info())
