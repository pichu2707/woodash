"""
certifi override para Android/Serious Python.

En Android, importlib.resources no puede localizar cacert.pem dentro del APK.
Este módulo reemplaza certifi.where() devolviendo la ruta al cacert.pem
bundleado en services/cacert.pem, que sí está disponible en el filesystem
después de que serious_python extrae el app.zip.
"""

import os as _os


def where() -> str:
    """Devuelve la ruta al cacert.pem bundleado."""
    _dir = _os.path.dirname(_os.path.abspath(__file__))
    # __file__ está en <appdir>/certifi/__init__.py
    # cacert.pem está en <appdir>/services/cacert.pem
    _cert = _os.path.join(_os.path.dirname(_dir), "services", "cacert.pem")
    if _os.path.exists(_cert):
        return _cert
    # Fallback: intentar certifi real del sistema
    try:
        import importlib.resources as _ir
        return str(_ir.files("certifi").joinpath("cacert.pem"))
    except Exception:
        return _cert


def contents() -> bytes:
    with open(where(), "rb") as f:
        return f.read()
