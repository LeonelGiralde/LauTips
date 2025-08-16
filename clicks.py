import time
import re
from typing import Optional, Callable
from playwright.sync_api import sync_playwright, TimeoutError as PwTimeout

APP_URL = "https://www.turismocity.com.ar/vuelos/resultados-a-florianopolis-FLN?precio=171.58_USD&s=BUE-FLN.28-09-2025.FLN-BUE.03-10-2025"   # <- Cambiá por tu URL

# ===================== Utilidades de selectores =====================

def click_with_wait(page, locator, timeout=10000):
    """Espera a que el elemento sea visible y clickeable, luego hace click."""
    page.locator(locator).wait_for(state="visible", timeout=timeout)
    # Algunas UIs montan overlays; usamos force solo si sabemos que es seguro
    page.locator(locator).click()

def click_by_role(page, role: str, name: str, timeout=10000):
    el = page.get_by_role(role, name=name)
    el.wait_for(state="visible", timeout=timeout)
    el.click()

def click_by_testid(page, testid: str, timeout=10000):
    click_with_wait(page, f"[data-testid='{testid}']", timeout=timeout)

def click_by_text(page, text: str, timeout=10000, exact: bool=False):
    el = page.get_by_text(text, exact=exact)
    el.wait_for(state="visible", timeout=timeout)
    el.click()

def wait_text(page, text: str, timeout=10000, exact: bool=False):
    page.get_by_text(text, exact=exact).wait_for(timeout=timeout)

# ===================== Iframes y Shadow DOM =====================

def click_in_iframe(page, iframe_selector: str, button_text: str, timeout=10000):
    """Hace click en un botón dentro de un iframe por su texto."""
    frame = page.frame_locator(iframe_selector)
    btn = frame.get_by_role("button", name=button_text)
    btn.wait_for(state="visible", timeout=timeout)
    btn.click()

def click_in_shadow(page, host_selector: str, inner_selector: str, timeout=10000):
    """
    Click dentro de Shadow DOM abierto.
    Ej: host_selector='custom-el', inner_selector="button:has-text('Enviar')"
    """
    loc = page.locator(f"{host_selector} >> :light({inner_selector})")
    loc.wait_for(state="visible", timeout=timeout)
    loc.click()

# ===================== Reintentos seguros =====================

def with_retries(fn: Callable, retries: int = 2, delay_sec: float = 1.0):
    """Envuelve una acción con reintentos simples."""
    last_exc = None
    for i in range(retries + 1):
        try:
            return fn()
        except Exception as e:
            last_exc = e
            time.sleep(delay_sec)
    raise last_exc

# ===================== Flujo principal =====================

def run_flow():
    with sync_playwright() as p:
        # En desarrollo conviene ver la ventana; para servidores, headless=True
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(viewport={"width": 1400, "height": 900})
        page = context.new_page()

        try:
            # 1) Ir a la página y esperar carga básica
            page.goto(APP_URL, wait_until="domcontentloaded")

            link = page.locator('.hbox.clickFlightButton a:has-text("Ver oferta")').first
            link.wait_for(state="visible", timeout=8000)
            link.scroll_into_view_if_needed()

            # Esperar un resultado visible (toast, etiqueta, fila nueva, etc.)
            with page.expect_navigation(wait_until="domcontentloaded"):
                link.click()

            # 3) Ejemplo: click dentro de un iframe
            # with_retries(lambda: click_in_iframe(page, "iframe[title='Checkout']", "Pagar"))

            # 4) Ejemplo: click dentro de Shadow DOM abierto
            # with_retries(lambda: click_in_shadow(page, "custom-el", "button:has-text('Enviar')"))

            print("Flujo ejecutado OK ✅")

        except PwTimeout as e:
            page.screenshot(path="timeout_error.png", full_page=True)
            print("⏱️ Timeout esperando un elemento:", e)
            raise
        except Exception as e:
            page.screenshot(path="error.png", full_page=True)
            print("❌ Error inesperado:", e)
            raise
        finally:
            context.close()
            browser.close()

if __name__ == "__main__":
    run_flow()
