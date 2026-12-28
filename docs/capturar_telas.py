"""
Tira as capturas de tela do app para o README (usado pelo workflow de avaliação).

Precisa do app rodando em http://localhost:8501 e do Playwright com o Chromium:
    pip install playwright && python -m playwright install chromium
    python docs/capturar_telas.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "http://localhost:8501"
PASTA = Path(__file__).parent / "capturas"
PERGUNTA = "Quanto o IPCA acumula no ano até o último mês divulgado?"


def main() -> None:
    PASTA.mkdir(exist_ok=True)
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        pagina = navegador.new_page(viewport={"width": 1440, "height": 1300}, locale="pt-BR")
        pagina.goto(URL, wait_until="networkidle")
        pagina.get_by_text("Cenário atual (hoje)").first.wait_for(timeout=180_000)
        pagina.wait_for_timeout(4000)
        pagina.screenshot(path=str(PASTA / "01-cenario-atual.png"))
        print("ok 01-cenario-atual.png")

        pagina.get_by_role("tab", name="🔮 Cenário projetado").click()
        pagina.wait_for_timeout(3000)
        pagina.screenshot(path=str(PASTA / "02-cenario-projetado.png"))
        print("ok 02-cenario-projetado.png")

        caixa = pagina.locator('[data-testid="stChatInputTextArea"]')
        caixa.fill(PERGUNTA)
        caixa.press("Enter")
        pagina.get_by_text("Fontes consultadas").first.wait_for(timeout=600_000)
        pagina.wait_for_timeout(2000)
        pagina.get_by_text("Fontes consultadas").first.click()
        pagina.wait_for_timeout(1500)
        pagina.locator('[data-testid="stChatMessage"]').first.scroll_into_view_if_needed()
        pagina.screenshot(path=str(PASTA / "03-chat-com-fontes.png"))
        print("ok 03-chat-com-fontes.png")
        navegador.close()


if __name__ == "__main__":
    sys.exit(main())
