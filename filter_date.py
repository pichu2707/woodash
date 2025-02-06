import flet as ft
import datetime

class DateRangePicker(ft.UserControl):
    def __init__(self, page, on_change=None):
        super().__init__()
        self.page = page
        self.on_change = on_change

        # Configurar fechas por defecto
        self.first_date = datetime.date(2000, 1, 1)
        self.last_date = datetime.date(2100, 12, 31)

        # Fechas seleccionadas
        self.start_date = None
        self.end_date = None

        # DatePickers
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

    def build(self):
        # Campos de fecha
        self.start_date_field = ft.TextField(
            hint_text="Fecha de inicio",
            read_only=True,
            border_radius=ft.border_radius.all(15),
            content_padding=ft.padding.symmetric(horizontal=20, vertical=15),
            on_click=self.open_start_date_picker,
        )

        self.end_date_field = ft.TextField(
            hint_text="Fecha de fin",
            read_only=True,
            border_radius=ft.border_radius.all(15),
            content_padding=ft.padding.symmetric(horizontal=20, vertical=15),
            on_click=self.open_end_date_picker,
        )

        # Botón de confirmación
        self.confirm_button = ft.ElevatedButton(
            "Confirmar Rango",
            on_click=self.confirm_range,
            style=ft.ButtonStyle(
                color={
                    ft.MaterialState.DEFAULT: "white",
                },
                bgcolor={
                    ft.MaterialState.DEFAULT: "blue",
                },
            ),
        )

        return ft.Column(
            controls=[
                self.start_date_field,
                self.end_date_field,
                self.confirm_button,
            ],
            spacing=10,
        )

    def did_mount(self):
        self.page.overlay.extend([self.start_date_picker, self.end_date_picker])
        self.page.update()
    
    def open_start_date_picker(self, e):
        self.start_date_picker.pick_date()
        self.page.update()

    def open_end_date_picker(self, e):
        self.end_date_picker.pick_date()
        self.page.update()

    def update_start_date(self, e):
        if self.start_date_picker.value:
            self.start_date = self.start_date_picker.value.strftime("%Y-%m-%d")
            self.start_date_field.value = self.start_date
            self.update()

    def update_end_date(self, e):
        if self.end_date_picker.value:
            self.end_date = self.end_date_picker.value.strftime("%Y-%m-%d")
            self.end_date_field.value = self.end_date
            self.update()

    def confirm_range(self, e):
        if self.start_date and self.end_date:
            if self.on_change:
                self.on_change(self.start_date, self.end_date)
                print(f"Range confirmed: {self.start_date} to {self.end_date}")