# WooDash

![Versión](https://img.shields.io/badge/versión-0.4.1-blue)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Flet](https://img.shields.io/badge/flet-0.85.1-purple)
![Estado](https://img.shields.io/badge/estado-en%20desarrollo-yellow)
![Plataforma](https://img.shields.io/badge/plataforma-Android%20%7C%20iOS%20%7C%20Web-green)

App móvil de analítica en tiempo real para tiendas **WooCommerce**.  
Conéctate a tu ecommerce de WordPress y consulta datos de productos y ventas desde cualquier dispositivo, tomando decisiones más rápidas con información siempre actualizada.

---

## Características

- 🔐 Conexión segura con la API REST de WooCommerce (Consumer Key + Secret)
- 📋 Tabla de productos con filtros por fecha, precio y categoría padre
- 📊 Análisis visual de distribución de precios, tipos y evolución diaria
- 📱 Compilable para Android, iOS y Web con [Flet](https://flet.dev)

---

## Requisitos previos

- Python 3.12+
- [uv](https://github.com/astral-sh/uv) como gestor de dependencias
- Una tienda WordPress con el plugin WooCommerce activo
- Credenciales de la API REST de WooCommerce (ver [Configuración](#configuración))

---

## Instalación

```bash
# 1. Clona el repositorio
git clone <url-del-repo>
cd woodash

# 2. Instala las dependencias con uv
uv sync

# 3. Copia el archivo de variables de entorno
cp .env.example .env

# 4. Rellena .env con tus credenciales (ver sección Configuración)
```

---

## Configuración

Las credenciales de WooCommerce se configuran en el archivo `.env`:

```env
WC_URL=https://tu-tienda.com
WC_CONSUMER_KEY=ck_xxxxxxxxxxxxxxxxxxxx
WC_CONSUMER_SECRET=cs_xxxxxxxxxxxxxxxxxxxx
```

### Cómo obtener las credenciales

1. Accede al panel de WordPress → **WooCommerce → Ajustes → Avanzado → API REST**
2. Haz clic en **Añadir clave**
3. Pon una descripción (ej. `WooDash`), elige el usuario y establece el permiso en **Lectura**
4. Haz clic en **Generar clave de API**
5. Copia la **Consumer Key** y el **Consumer Secret** — el Secret no vuelve a mostrarse

---

## Uso

```bash
# Ejecutar en el navegador (modo desarrollo)
uv run python main.py

# Compilar para Android
uv run flet build apk

# Compilar para iOS
uv run flet build ipa
```

---

## Estructura del proyecto

```
woodash/
├── main.py                  # Entrypoint — configura rutas y arranca la app
├── pages/
│   ├── login_page.py        # Vista / — formulario de credenciales WooCommerce
│   ├── data_page.py         # Vista /data — tabla de productos con filtros
│   └── analytics_page.py    # Vista /analytics — gráficos de análisis
├── filter_date.py           # Componente reutilizable de rango de fechas
├── scripts/
│   └── version.py           # Lee y expone la versión desde pyproject.toml
├── .env.example             # Plantilla de variables de entorno
├── pyproject.toml           # Dependencias, versión y configuración de herramientas
└── ROADMAP.md               # Hoja de ruta técnica del proyecto
```

---

## Versionado

Este proyecto sigue [Conventional Commits](https://www.conventionalcommits.org/es/) y [Semantic Versioning](https://semver.org/lang/es/).

| Tipo de commit | Ejemplo | Efecto en versión |
|---|---|---|
| `fix:` | `fix: corregir crash en login` | `0.1.0` → `0.1.1` (PATCH) |
| `feat:` | `feat: añadir dashboard de ventas` | `0.1.0` → `0.2.0` (MINOR) |
| `feat!:` | `feat!: cambiar autenticación` | `0.1.0` → `1.0.0` (MAJOR) |
| `docs:` `chore:` `style:` `refactor:` `test:` | — | Sin cambio |

### Comandos

```bash
# Asistente interactivo para escribir el commit correctamente
uv run cz commit

# Calcular y aplicar la nueva versión según los commits desde el último tag
uv run cz bump

# Generar o actualizar CHANGELOG.md
uv run cz changelog
```

> El hook `commit-msg` rechaza automáticamente los commits que no sigan el formato.

---

## Historial de versiones

Consulta el [CHANGELOG.md](./CHANGELOG.md) para ver el detalle de cada versión.

---

## Hoja de ruta

Consulta el [ROADMAP.md](./ROADMAP.md) para ver las fases planificadas y el estado actual del proyecto.

---

## Licencia

Uso privado. Sin licencia pública por el momento.
