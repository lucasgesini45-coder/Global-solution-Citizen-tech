"""Testes não dependem do catálogo que a pessoa importou no computador."""
import pytest


@pytest.fixture(autouse=True)
def isolar_catalogo_cnes(monkeypatch, tmp_path):
    monkeypatch.setenv('CITIZEN_CNES_DB', str(tmp_path / 'catalogo-nao-instalado.sqlite3'))
