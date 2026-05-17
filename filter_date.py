"""
Módulo del componente reutilizable de selección de rango de fechas.

Contiene `DateRangePicker`, un control de Flet que encapsula dos
`ft.DatePicker` nativos (inicio y fin) junto con sus campos de texto
de solo lectura y un botón de confirmación.

El componente notifica al padre del rango seleccionado a través de un
callback `on_change(start_date: str, end_date: str)`, siguiendo el
patrón de componentes controlados.

Migrado de `ft.UserControl` (eliminado en Flet 0.70) a `ft.Column`,
que es el patrón recomendado en Flet 1.0 para componentes reutilizables
que no necesitan ser un tipo de control completamente nuevo.
"""

import flet as ft
import datetime


class DateRangePicker(ft.Column):
    """
    Componente de selección de rango de fechas reutilizable.

    Hereda de `ft.Column` (patrón recomendado en Flet 1.0 en sustitución
    del eliminado `ft.UserControl`). El componente es en sí mismo la columna
    que contiene sus controles; no hay un método `build()` separado.

    Presenta dos campos de texto de solo lectura que, al pulsarse,
    abren el selector de fecha nativo del sistema. Una vez seleccionadas
    ambas fechas, el botón "Confirmar Rango" invoca el callback
    `on_change` con las fechas en formato ``YYYY-MM-DD``.

    Los `DatePicker` se registran en `page.overlay` al montarse el
    componente (`did_mount`) para que el diálogo nativo pueda mostrarse
    sobre el contenido de la página.

    Attributes:
        _page: Instancia de `ft.Page` para acceder al overlay.
        _on_change_cb: Callable opcional con firma ``(start: str, end: str) -> None``.
                       Se invoca cuando el usuario confirma el rango.
        first_date: Fecha mínima seleccionable (por defecto 2000-01-01).
        last_date: Fecha máxima seleccionable (por defecto 2100-12-31).
        start_date: Fecha de inicio seleccionada en formato ``YYYY-MM-DD``,
                    o `None` si aún no se ha seleccionado.
        end_date: Fecha de fin seleccionada en formato ``YYYY-MM-DD``,
                  o `None` si aún no se ha seleccionado.
    """

    def __init__(self, page: ft.Page, on_change=None) -> None:
        """
        Inicializa el componente de rango de fechas.

        Crea los dos `ft.DatePicker` internos, los campos de texto y el
        botón, y los pasa directamente como `controls` al `super().__init__`
        de `ft.Column`. Este es el patrón correcto en Flet 1.0: construir
        los controles hijos en `__init__` en lugar de en `build()`.

        Los `DatePicker` no se añaden al overlay aquí; eso ocurre en
        `did_mount` cuando la página ya está disponible.

        Args:
            page: Instancia de `ft.Page`. Necesaria para añadir los
                  `DatePicker` al overlay en `did_mount`.
            on_change: Callable opcional que se invoca al confirmar el rango.
                       Firma esperada: ``(start_date: str, end_date: str) -> None``
                       donde ambas fechas están en formato ``YYYY-MM-DD``.
        """
        self._page = page
        self._on_change_cb = on_change

        self.first_date = datetime.date(2000, 1, 1)
        self.last_date = datetime.date(2100, 12, 31)

        self.start_date = None
        self.end_date = None

        self.start_date_picker = ft.DatePicker(
            first_date=self.first_date,
            last_date=self.last_date,
            help_text="Selecciona la fecha de inicio",
            confirm_text="Seleccionar",
            cancel_text="Cancelar",
            on_change=self.update_start_date,
        )

        self.end_date_picker = ft.DatePicker(
            first_date=self.first_date,
            last_date=self.last_date,
            help_text="Selecciona la fecha de fin",
            confirm_text="Seleccionar",
            cancel_text="Cancelar",
            on_change=self.update_end_date,
        )

        self.start_date_field = ft.TextField(
            hint_text="Fecha de inicio",
            read_only=True,
            border_radius=ft.BorderRadius.all(15),
            content_padding=ft.Padding(horizontal=20, vertical=15),
            on_click=self.open_start_date_picker,
        )

        self.end_date_field = ft.TextField(
            hint_text="Fecha de fin",
            read_only=True,
            border_radius=ft.BorderRadius.all(15),
            content_padding=ft.Padding(horizontal=20, vertical=15),
            on_click=self.open_end_date_picker,
        )

        self.confirm_button = ft.ElevatedButton(
            "Confirmar Rango",
            on_click=self.confirm_range,
            style=ft.ButtonStyle(
                color={ft.ControlState.DEFAULT: "white"},
                bgcolor={ft.ControlState.DEFAULT: "blue"},
            ),
        )

        super().__init__(
            controls=[
                self.start_date_field,
                self.end_date_field,
                self.confirm_button,
            ],
            spacing=10,
        )

    def did_mount(self) -> None:
        """
        Hook de ciclo de vida que se ejecuta al añadir el componente a la página.

        Registra ambos `DatePicker` en `page.overlay`. Esto es necesario porque
        Flet requiere que los diálogos y pickers estén en el overlay de la página
        para poder superponerse al resto del contenido.         Se hace aquí y no en
        `__init__` para garantizar que `page` ya está completamente inicializada.
        """
        self._page.overlay.extend([self.start_date_picker, self.end_date_picker])
        self._page.update()

    def open_start_date_picker(self, e: ft.ControlEvent) -> None:
        """
        Abre el selector de fecha de inicio.

        Llama a `pick_date()` en el `DatePicker` de inicio, lo que lanza
        el diálogo nativo del sistema sobre la vista actual.

        Args:
            e: Evento de click del campo de texto. No se usa directamente.
        """
        self.start_date_picker.pick_date()
        self._page.update()

    def open_end_date_picker(self, e: ft.ControlEvent) -> None:
        """
        Abre el selector de fecha de fin.

        Llama a `pick_date()` en el `DatePicker` de fin, lo que lanza
        el diálogo nativo del sistema sobre la vista actual.

        Args:
            e: Evento de click del campo de texto. No se usa directamente.
        """
        self.end_date_picker.pick_date()
        self._page.update()

    def update_start_date(self, e: ft.ControlEvent) -> None:
        """
        Manejador del evento `on_change` del `DatePicker` de inicio.

        Cuando el usuario selecciona una fecha en el diálogo nativo,
        formatea el valor seleccionado a ``YYYY-MM-DD``, lo almacena en
        `self.start_date` y lo muestra en el campo de texto de solo lectura.

        Args:
            e: Evento emitido por `ft.DatePicker` al seleccionar una fecha.
               El valor seleccionado está disponible en `self.start_date_picker.value`.
        """
        if self.start_date_picker.value:
            self.start_date = self.start_date_picker.value.strftime("%Y-%m-%d")
            self.start_date_field.value = self.start_date
            self.update()

    def update_end_date(self, e: ft.ControlEvent) -> None:
        """
        Manejador del evento `on_change` del `DatePicker` de fin.

        Cuando el usuario selecciona una fecha en el diálogo nativo,
        formatea el valor seleccionado a ``YYYY-MM-DD``, lo almacena en
        `self.end_date` y lo muestra en el campo de texto de solo lectura.

        Args:
            e: Evento emitido por `ft.DatePicker` al seleccionar una fecha.
               El valor seleccionado está disponible en `self.end_date_picker.value`.
        """
        if self.end_date_picker.value:
            self.end_date = self.end_date_picker.value.strftime("%Y-%m-%d")
            self.end_date_field.value = self.end_date
            self.update()

    def confirm_range(self, e: ft.ControlEvent) -> None:
        """
        Manejador del botón "Confirmar Rango".

        Verifica que ambas fechas (inicio y fin) han sido seleccionadas.
        Si es así, invoca el callback `on_change` con las dos fechas en
        formato ``YYYY-MM-DD``.

        Si alguna fecha falta, no hace nada (el botón queda silencioso).
        En una versión futura debería mostrar un error al usuario.

        Args:
            e: Evento de click del botón. No se usa directamente.
        """
        if self.start_date and self.end_date:
            if self._on_change_cb:
                self._on_change_cb(self.start_date, self.end_date)
                print(f"Range confirmed: {self.start_date} to {self.end_date}")
