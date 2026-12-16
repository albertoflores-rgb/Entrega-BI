"""Descarga el inventario concentrado DSV usando una sesión Edge persistente."""
from __future__ import annotations

import logging
import os
import time
from pathlib import Path

from playwright.sync_api import BrowserContext, Page, sync_playwright


DSV_PAGE_URL = (
    "https://samsdsv.com/dsv-web/sesiones/comprador/inventarios/"
    "inventariosComprador"
)
DSV_DOWNLOAD_URL = DSV_PAGE_URL + "/descargarPlantillaTodo"
PROFILE_DIR = Path(__file__).resolve().parent / ".dsv_edge_profile"
OUTPUT_NAME = "inventario_dsv_concentrado.csv"


def _is_authenticated(page: Page) -> bool:
    return "samsdsv.com" in page.url and "login" not in page.url.lower()


def _wait_for_login(page: Page) -> None:
    logging.info("Sesión DSV no autenticada; inicia sesión en la ventana de Edge.")
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        page.wait_for_timeout(1000)
        if _is_authenticated(page):
            logging.info("Sesión DSV autenticada.")
            return
    raise TimeoutError("No se completó la autenticación DSV en 180 segundos")


def download(output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / OUTPUT_NAME
    headless = os.getenv("DSV_HEADLESS", "0") == "1"

    with sync_playwright() as playwright:
        context: BrowserContext = playwright.chromium.launch_persistent_context(
            str(PROFILE_DIR),
            channel="msedge",
            headless=headless,
            accept_downloads=True,
            viewport={"width": 1440, "height": 900},
        )
        try:
            page = context.pages[0] if context.pages else context.new_page()
            page.goto(DSV_PAGE_URL, wait_until="domcontentloaded", timeout=60000)
            if not _is_authenticated(page):
                _wait_for_login(page)
                page.goto(DSV_PAGE_URL, wait_until="domcontentloaded", timeout=60000)

            with page.expect_download(timeout=120000) as download_info:
                page.locator(
                    'a[href="/dsv-web/sesiones/comprador/inventarios/'
                    'inventariosComprador/descargarPlantillaTodo"]'
                ).click()
            download = download_info.value
            download.save_as(str(output_path))
            logging.info("DSV descargado: %s (%d bytes)", output_path, output_path.stat().st_size)
            return output_path
        finally:
            context.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    download(Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman\Inventarios\DSV"))
