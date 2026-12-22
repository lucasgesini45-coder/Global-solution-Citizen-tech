import pytest


@pytest.fixture(autouse=True)
def limpar_caches():
    from backend.src.horarios_api import _CACHE_HORARIOS
    from backend.src.transitous_api import _CACHE_PLANO

    _CACHE_PLANO.limpar()
    _CACHE_HORARIOS.limpar()
    yield
    _CACHE_PLANO.limpar()
    _CACHE_HORARIOS.limpar()


@pytest.fixture
def isolar_relatorios(tmp_path, monkeypatch):
    (tmp_path / "docs").mkdir()
    monkeypatch.setattr("backend.src.transporte.importar_gtfs.RAIZ_REPOSITORIO", tmp_path)
