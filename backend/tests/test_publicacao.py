from fastapi.testclient import TestClient
from backend.src import publicacao

def test_publicacao_preserva_api_e_serve_frontend(tmp_path, monkeypatch):
    monkeypatch.setattr(publicacao, "DIST", tmp_path)
    (tmp_path / "index.html").write_text("<html>Citizen</html>", encoding="utf-8")
    (tmp_path / "asset.js").write_text("console.log('ok')", encoding="utf-8")
    client=TestClient(publicacao.app)
    assert client.get("/health").json()=={"status":"ok"}
    for url in ("/", "/projeto", "/mobilidade"):
        r=client.get(url)
        assert r.status_code==200 and "Citizen" in r.text
        assert r.headers["cache-control"]=="no-cache"
    assert client.get("/asset.js").status_code==200
    assert client.get("/nao-existe.js").status_code==404
    assert client.get("/openapi.json").status_code==200

def test_publicacao_sem_exportacao_e_sem_acesso_externo(tmp_path, monkeypatch):
    dist=tmp_path / "dist"
    dist.mkdir()
    (tmp_path / "segredo.txt").write_text("privado", encoding="utf-8")
    monkeypatch.setattr(publicacao, "DIST", dist)
    assert TestClient(publicacao.app).get("/").status_code==503
    from fastapi import HTTPException
    import pytest
    with pytest.raises(HTTPException) as exc:
        publicacao.arquivo_estatico("../segredo.txt")
    assert exc.value.status_code==404
