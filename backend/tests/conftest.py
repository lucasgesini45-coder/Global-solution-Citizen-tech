import pytest


@pytest.fixture
def isolar_relatorios(tmp_path, monkeypatch):
    (tmp_path / "docs").mkdir()
    monkeypatch.setattr("backend.src.transporte.importar_gtfs.RAIZ_REPOSITORIO", tmp_path)
