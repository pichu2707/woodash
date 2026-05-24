"""Parchea build/flutter/lib/python.dart para Android.

Fixes aplicados:
1. liblog.so — usa ANDROID_NATIVE_LIBRARY_DIR para el path completo.
   Sin esto, _setupLogcatForwarding falla silenciosamente y serious_python
   termina sin ejecutar PyRun_SimpleString ni main.py.
2. callback_socket — añade retry loop con timeout para la conexion TCP.
   El outSocketServer de Dart puede no estar listo cuando Python arranca.
3. certifi.where() — envuelto en su propio try/except porque crashea en
   Android (serious_python + importlib.resources no encuentra cacert.pem).
   Si falla, main.py se encarga de SSL con services/cacert.pem.
4. ssl._create_default_https_context — usa SSL_CERT_FILE de env en vez
   de llamar a certifi.where() otra vez.
"""

import sys
from pathlib import Path


OLD_LIBLOG = '    liblog = cdll.LoadLibrary("liblog.so")'

NEW_LIBLOG = (
    '    _native_lib_dir = os.getenv("ANDROID_NATIVE_LIBRARY_DIR", "")\n'
    '    _liblog_path = (_native_lib_dir + "/liblog.so") if _native_lib_dir else "liblog.so"\n'
    '    try:\n'
    '        liblog = cdll.LoadLibrary(_liblog_path)\n'
    '    except Exception:\n'
    '        liblog = cdll.LoadLibrary("liblog.so")'
)

OLD_IMPORT = 'import logging,sys'
NEW_IMPORT = 'import logging,sys,os'

OLD_ELOG_MARKER = 'out_file = open("{outLogFilename}", "w+", buffering=1)'

NEW_ELOG = (
    '# Emergency log via Android logcat (WD_BOOT tag)\n'
    'def _elog(msg):\n'
    '    try:\n'
    '        from ctypes import cdll, c_int, c_char_p\n'
    '        _nd = os.getenv("ANDROID_NATIVE_LIBRARY_DIR", "")\n'
    '        _ll = cdll.LoadLibrary(_nd + "/liblog.so" if _nd else "liblog.so")\n'
    '        _ll.__android_log_write.argtypes = [c_int, c_char_p, c_char_p]\n'
    '        _ll.__android_log_write.restype = c_int\n'
    '        _ll.__android_log_write(4, b"WD_BOOT", str(msg).encode("utf-8", "replace"))\n'
    '    except Exception:\n'
    '        pass\n'
    '\n'
    '_elog("wrapper START")\n'
    '_elog("callback=" + str(os.getenv("FLET_PYTHON_CALLBACK_SOCKET_ADDR")))\n'
    '\n'
    'try:\n'
    '    out_file = open("{outLogFilename}" or "/data/local/tmp/woodash.log", "w+", buffering=1)\n'
    '    _elog("out_file ok: " + ("{outLogFilename}" or "fallback"))\n'
    'except Exception as _e:\n'
    '    _elog("out_file FAILED: " + str(_e))\n'
    '    try:\n'
    '        out_file = open("/data/local/tmp/woodash.log", "w+", buffering=1)\n'
    '    except Exception:\n'
    '        import io\n'
    '        out_file = io.StringIO()'
)

OLD_CERTIFI = (
    '    import certifi\n'
    '    \n'
    '    os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()\n'
    '    os.environ["SSL_CERT_FILE"] = certifi.where()\n'
    '\n'
    '    if os.getenv("FLET_PLATFORM") == "android":\n'
    '        import ssl\n'
    '\n'
    '        def create_default_context(\n'
    '            purpose=ssl.Purpose.SERVER_AUTH, *, cafile=None, capath=None, cadata=None\n'
    '        ):\n'
    '            return ssl.create_default_context(\n'
    '                purpose=purpose, cafile=certifi.where(), capath=capath, cadata=cadata\n'
    '            )\n'
    '\n'
    '        ssl._create_default_https_context = create_default_context'
)

NEW_CERTIFI = (
    '    # certifi SSL setup — envuelto en try/except porque certifi.where()\n'
    '    # crashea en Android (serious_python + importlib.resources).\n'
    '    # Si falla, main.py se encarga con services/cacert.pem.\n'
    '    try:\n'
    '        import certifi\n'
    '        _cacert = certifi.where()\n'
    '        os.environ["REQUESTS_CA_BUNDLE"] = _cacert\n'
    '        os.environ["SSL_CERT_FILE"] = _cacert\n'
    '    except Exception:\n'
    '        pass\n'
    '\n'
    '    if os.getenv("FLET_PLATFORM") == "android":\n'
    '        import ssl\n'
    '\n'
    '        _ca = os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE")\n'
    '        if _ca:\n'
    '            def create_default_context(\n'
    '                purpose=ssl.Purpose.SERVER_AUTH, *, cafile=None, capath=None, cadata=None\n'
    '            ):\n'
    '                return ssl.create_default_context(\n'
    '                    purpose=purpose, cafile=_ca, capath=capath, cadata=cadata\n'
    '                )\n'
    '            ssl._create_default_https_context = create_default_context'
)

OLD_SOCKET = (
    'callback_socket_addr = os.getenv("FLET_PYTHON_CALLBACK_SOCKET_ADDR")\n'
    'if ":" in callback_socket_addr:\n'
    '    addr, port = callback_socket_addr.split(":")\n'
    '    callback_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)\n'
    '    callback_socket.connect((addr, int(port)))\n'
    'else:\n'
    '    callback_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)\n'
    '    callback_socket.connect(callback_socket_addr)'
)

NEW_SOCKET = (
    'callback_socket_addr = os.getenv("FLET_PYTHON_CALLBACK_SOCKET_ADDR")\n'
    'if callback_socket_addr and ":" in callback_socket_addr:\n'
    '    _addr, _port = callback_socket_addr.split(":")\n'
    '    import time as _time\n'
    '    callback_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)\n'
    '    for _retry in range(30):\n'
    '        try:\n'
    '            callback_socket.settimeout(2.0)\n'
    '            callback_socket.connect((_addr, int(_port)))\n'
    '            callback_socket.settimeout(None)\n'
    '            break\n'
    '        except Exception:\n'
    '            _time.sleep(0.5)\n'
    '            callback_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)\n'
    'elif callback_socket_addr:\n'
    '    callback_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)\n'
    '    callback_socket.settimeout(10.0)\n'
    '    callback_socket.connect(callback_socket_addr)\n'
    '    callback_socket.settimeout(None)\n'
    'else:\n'
    '    class _DummySocket:\n'
    '        def sendall(self, d): pass\n'
    '        def close(self): pass\n'
    '    callback_socket = _DummySocket()'
)


def patch_python_dart(path: str) -> bool:
    p = Path(path)
    if not p.exists():
        print(f"ERROR: {path} no existe")
        return False

    original = p.read_text(encoding="utf-8")
    content = original

    # Parche 0: añadir _elog de emergencia antes del out_file
    if OLD_ELOG_MARKER in content and '_elog("wrapper START")' not in content:
        content = content.replace(OLD_ELOG_MARKER, NEW_ELOG, 1)
        print("  [OK] _elog emergencia añadido")
    elif '_elog("wrapper START")' in content:
        print("  [YA] _elog ya presente")
    else:
        print("  [WARN] No se encontro out_file open para insertar _elog")

    # Parche 1: import os en logcatInitScript
    if OLD_IMPORT in content:
        content = content.replace(OLD_IMPORT, NEW_IMPORT, 1)
        print("  [OK] import logging,sys,os")
    elif "import logging,sys,os" in content:
        print("  [YA] import os ya presente")
    else:
        print("  [WARN] No se encontro 'import logging,sys'")

    # Parche 2: liblog path con ANDROID_NATIVE_LIBRARY_DIR
    if OLD_LIBLOG in content:
        content = content.replace(OLD_LIBLOG, NEW_LIBLOG, 1)
        print("  [OK] liblog.so path fix aplicado")
    elif "_native_lib_dir" in content:
        print("  [YA] liblog fix ya presente")
    else:
        print("  [WARN] No se encontro el bloque liblog original")

    # Parche 3: socket connect con retry
    if OLD_SOCKET in content:
        content = content.replace(OLD_SOCKET, NEW_SOCKET, 1)
        print("  [OK] socket retry fix aplicado")
    elif "_retry" in content or "for _retry" in content:
        print("  [YA] socket retry ya presente")
    else:
        print("  [WARN] No se encontro el bloque socket original")

    # Parche 4: certifi.where() envuelto en try/except propio
    # Si crashea en Android, main.py se encarga del SSL.
    if OLD_CERTIFI in content:
        content = content.replace(OLD_CERTIFI, NEW_CERTIFI, 1)
        print("  [OK] certifi try/except fix aplicado")
    elif "certifi SSL setup" in content or "# certifi SSL setup" in content:
        print("  [YA] certifi fix ya presente")
    else:
        print("  [WARN] No se encontro el bloque certifi original")

    if content == original:
        print("python.dart: sin cambios (ya parcheado o formato inesperado)")
        return True

    p.write_text(content, encoding="utf-8")
    print(f"python.dart parcheado: {path}")
    return True


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "build/flutter/lib/python.dart"
    success = patch_python_dart(path)
    sys.exit(0 if success else 1)
