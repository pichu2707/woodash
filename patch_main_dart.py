"""Parchea build/flutter/lib/main.dart para usar TCP en Android.

SELinux bloquea Unix Domain Sockets en Android, pero Flet genera
main.dart usando UDS por defecto. Este script cambia las dos condiciones
para que Android use TCP igual que Windows.
"""

import re
import sys
from pathlib import Path


def patch_main_dart(path: str) -> bool:
    p = Path(path)
    if not p.exists():
        print(f"ERROR: {path} no existe")
        return False

    original = p.read_text(encoding="utf-8")
    content = original

    # --- Parche 1: Page URL (4 espacios de indentación) ---
    old_block1 = (
        '    if (defaultTargetPlatform == TargetPlatform.windows) {\n'
        '      // use TCP on Windows\n'
        '      var tcpPort = await getUnusedPort();\n'
        '      pageUrl = "tcp://localhost:$tcpPort";\n'
        '      environmentVariables.putIfAbsent("FLET_SERVER_PORT", () => tcpPort.toString());\n'
        '    } else {\n'
        '      // use UDS on other platforms\n'
        '      pageUrl = "flet_$pid.sock";\n'
        '      environmentVariables.putIfAbsent("FLET_SERVER_UDS_PATH", () => pageUrl);\n'
        '    }'
    )
    new_block1 = (
        '    if (defaultTargetPlatform == TargetPlatform.windows ||\n'
        '        defaultTargetPlatform == TargetPlatform.android) {\n'
        '      // use TCP on Windows and Android (UDS blocked by SELinux on Android)\n'
        '      var tcpPort = await getUnusedPort();\n'
        '      pageUrl = "tcp://localhost:$tcpPort";\n'
        '      environmentVariables.putIfAbsent("FLET_SERVER_PORT", () => tcpPort.toString());\n'
        '    } else {\n'
        '      // use UDS on iOS/macOS/Linux\n'
        '      pageUrl = "flet_$pid.sock";\n'
        '      environmentVariables.putIfAbsent("FLET_SERVER_UDS_PATH", () => pageUrl);\n'
        '    }'
    )
    content = content.replace(old_block1, new_block1)

    # --- Parche 2: Python output socket (sin indentación extra) ---
    old_block2 = (
        '  if (defaultTargetPlatform == TargetPlatform.windows) {\n'
        '    var tcpAddr = "127.0.0.1";\n'
        '    outSocketServer = await ServerSocket.bind(tcpAddr, 0);\n'
        '    debugPrint(\n'
        "        'Python output TCP Server is listening on port ${outSocketServer.port}');\n"
        '    socketAddr = "$tcpAddr:${outSocketServer.port}";\n'
        '  } else {\n'
        '    socketAddr = "stdout_$pid.sock";\n'
        '    if (await File(socketAddr).exists()) {\n'
        '      await File(socketAddr).delete();\n'
        '    }\n'
        '    outSocketServer = await ServerSocket.bind(\n'
        '        InternetAddress(socketAddr, type: InternetAddressType.unix), 0);\n'
        "    debugPrint('Python output Socket Server is listening on $socketAddr');\n"
        '  }'
    )
    new_block2 = (
        '  if (defaultTargetPlatform == TargetPlatform.windows ||\n'
        '      defaultTargetPlatform == TargetPlatform.android) {\n'
        '    var tcpAddr = "127.0.0.1";\n'
        '    outSocketServer = await ServerSocket.bind(tcpAddr, 0);\n'
        '    debugPrint(\n'
        "        'Python output TCP Server is listening on port ${outSocketServer.port}');\n"
        '    socketAddr = "$tcpAddr:${outSocketServer.port}";\n'
        '  } else {\n'
        '    socketAddr = "stdout_$pid.sock";\n'
        '    if (await File(socketAddr).exists()) {\n'
        '      await File(socketAddr).delete();\n'
        '    }\n'
        '    outSocketServer = await ServerSocket.bind(\n'
        '        InternetAddress(socketAddr, type: InternetAddressType.unix), 0);\n'
        "    debugPrint('Python output Socket Server is listening on $socketAddr');\n"
        '  }'
    )
    content = content.replace(old_block2, new_block2)

    already_patched = "defaultTargetPlatform == TargetPlatform.android)" in content

    if content == original:
        if already_patched:
            print(f"main.dart ya está parcheado: {path}")
            return True
        print("WARNING: No se encontraron los bloques originales para parchear")
        print("  main.dart no tiene el formato esperado (ni original ni parcheado)")
        return False

    p.write_text(content, encoding="utf-8")
    print(f"main.dart parcheado correctamente: {path}")

    # Verificar que los cambios se aplicaron
    final = p.read_text(encoding="utf-8")
    count = final.count("defaultTargetPlatform == TargetPlatform.android)")
    if count == 2:
        print(f"  ✓ Verificado: {count} condiciones TCP para Android encontradas")
        return True
    else:
        print(f"  ⚠ Verificación parcial: {count} condiciones TCP encontradas (esperado 2)")
        return False


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "build/flutter/lib/main.dart"
    success = patch_main_dart(path)
    sys.exit(0 if success else 1)
