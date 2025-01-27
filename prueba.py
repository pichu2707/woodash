import os
import flet as ft
from filter_date import DatePickerField



# Función principal
def main(page: ft.Page):
    page.title = "Revisión de Ventas Diarias - WooCommerce"

    page.add(DatePickerField)

# Ejecutar la aplicación
ft.app(target=main)

