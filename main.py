import flet as ft
from pages.login_page import LoginPage
from pages.data_page import DataPage
from pages.analytics_page import AnalyticsPage

def main(page: ft.Page):
    page.title = "WooCommerce Analytics"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    
    
    def route_change(e):
        page.views.clear()
        
        if page.route == "/":
            page.views.append(
                LoginPage(page)
            )
        elif page.route == "/data":
            page.views.append(
                DataPage(page)
            )
        elif page.route == "/analytics":
            page.views.append(
                AnalyticsPage(page)
            )
            
        page.update()

    def view_pop(e):
        page.views.pop()
        top_view = page.views[-1]
        page.go(top_view.route)

    page.on_route_change = route_change
    page.on_view_pop = view_pop
    
    page.go(page.route)

if __name__ == "__main__":
    ft.app(target=main, view=ft.AppView.WEB_BROWSER)