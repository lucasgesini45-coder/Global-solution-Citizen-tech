"""Navegação compartilhada pelos E2E web do Citizen Tech."""
import re
from playwright.sync_api import expect


def abrir_planejador(page, base):
    # O servidor estático da CI não reescreve URLs do Expo Router.
    # Entrar pela landing page também exercita a navegação real do usuário.
    resposta = page.goto(base.rstrip("/") + "/", wait_until="domcontentloaded", timeout=60000)
    assert resposta is not None and resposta.ok, (
        f"Página inicial indisponível: HTTP {resposta.status if resposta else 'sem resposta'}"
    )
    acessar = page.get_by_role("button", name="Acessar projeto")
    expect(acessar).to_be_visible(timeout=30000)
    acessar.click()
    expect(page).to_have_url(re.compile(r"/projeto/?(?:[?#].*)?$"), timeout=30000)
    buscar = page.get_by_role("button", name="Encontrar trajeto")
    expect(buscar).to_be_visible(timeout=30000)
    expect(page.get_by_label("ORIGEM", exact=True)).to_be_visible()
    expect(page.get_by_label("DESTINO", exact=True)).to_be_visible()
    return buscar
