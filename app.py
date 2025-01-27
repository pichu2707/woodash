import os

import flet as ft
import json


def main(page: ft.Page):
    # page.bgcolor=ft.colors.BLUE_GREY_800
    page.title = "Revisión de Ventas Diarias - WooCommerce"
    page.scroll = "auto"
    page.padding = "20px"

    title = ft.Text("Revisión de Ventas Diarias", size=30, weight=ft.FontWeight.BOLD)
    page.add(title)

    boton_pruba = ft.ElevatedButton("Prueba")
    page.add(boton_pruba)

    # # Estado inicial
    # hoy = datetime.now()
    # wcapi=iniciar_api(os.getenv("URL"), os.getenv("claveCliente"), os.getenv("claveSecreta"))

    # first_date = (hoy - timedelta(days=7)).strftime("%Y-%m-%dT00:00:00")
    # last_date = hoy.strftime("%Y-%m-%dT23:59:59")

    # tabla=ft.DataTable(
    #     columns=[
    #         ft.DataColumn(ft.Text("ID Pedido")),
    #         ft.DataColumn(ft.Text("date_created")),
    #         ft.DataColumn(ft.Text("total")),
    #         ft.DataColumn(ft.Text("Productos")),

    #     ],
    #     rows=[]
    # )

    # def actualizar_tabla(first_date, last_date):
    #     pedidos=obtener_ventas_por_fecha(wcapi, first_date, last_date)
    #     tabla.rows.clear()
    #     for pedido in pedidos:
    #         for item in pedido.get('line_items', []):
    #             tabla.rows.append(
    #                 ft.DataRow([
    #                     ft.DataCell(ft.Text(str(pedido["id"]))),
    #                     ft.DataCell(ft.Text(pedido["date_created"])),
    #                     ft.DataCell(ft.Text(f"{pedido["total"]} €")),
    #                     ft.DataCell(ft.Text(f"{item['name']}"))

    #                 ]
    #             )
    #         )
    #     page.update()
            
    # #Botón para seleccionar rango de fechas
    # def abrir_calendario(e):
    #     def on_date_change(date_range):
    #         #Actualizar rango de fechas seleccionado
    #         nonlocal first_date, last_date
    #         first_date = date_range[0].strftime("%Y-%m-%dT00:00:00")
    #         last_date = date_range[1].strftime("%Y-%m-%dT23:59:59")
    #         actualizar_tabla(first_date, last_date)    

    #     page.dialog = ft.DateRangePickerDialog(
    #         on_submit=on_date_change,
    #     )
    #     page.dialog.open = True
    #     page.update()

    # calendar = ft.ElevatedButton(
    #     "Seleccionar rango de fechas",
    #     icon=ft.Icons.CALENDAR_MONTH,
    #     on_click=abrir_calendario
    # )

    # #Cargar datos iniciales
    # actualizar_tabla(first_date, last_date)

    # #Agregar elementos a la página
    # page.add(calendar, tabla, boton_pruba)
def main(page: ft.Page):
    app = App(page)
    page.add(app)


# Ejecutar la aplicación
ft.app(target=main) 