import flet as ft
import datetime

class DatePickerField(ft.Column):
    def __init__(self, page, first_date=None, last_date=None, on_change=None):
        super().__init__()
        self.page = page
        self.spacing=5
        self.alignment = ft.MainAxisAlignment.START

        self.name = "Selecciona la fecha de análisis"
        self.value = None
        self.first_date = first_date or datetime.datetime(year=2020, month=1, day=1)
        self.last_date = last_date or datetime.datetime.now()
        self.on_change = on_change

        self.text_label = ft.Text(
            self.name,
            color="#717171",
            size=18,
            weight=ft.FontWeight.BOLD,
        )

        self.text_field = ft.TextField(
            hint_text="Selecciona la fecha",
            read_only=True,
            border_radius=ft.border_radius.all(15),
            content_padding=ft.padding.symmetric(horizontal=20, vertical=15),
            bgcolor="#F11F11",
            border_color="#E0E0E0",
            border_width=0.5,
            on_click=self.open_date_picker,
        )

        self.controls = [
            self.text_label,
            self.text_field,
        ]
    

    
    def open_date_picker(self, e):
        date_picker = ft.DatePicker(
            first_date=self.first_date,
            last_date=self.last_date,
            help_text="Selecciona la fecha de análisis",
            confirm_text="Seleccionar",
            cancel_text="Cancelar",
            on_change=self.update_date_field,
        )
        self.page.overlay.append(date_picker)
        date_picker.open = True
        self.page.update()

    def update_date_field(self, e):
        if e.control.value:
            self.value = e.control.value.strftime("%Y-%m-%d")
            self.text_field.value = self.value
            self.update()
            if self.on_change:
                self.on_change(self.value)

    def set_limit(self, first_date, last_date):
        if first_date:
            self.first_date = first_date
        if last_date:
            self.last_date = last_date

# def main(page: ft.Page):
#     page.title="Calendario"
#     app = DatePickerField(page)

#     page.add(app)

# ft.app(target=main)