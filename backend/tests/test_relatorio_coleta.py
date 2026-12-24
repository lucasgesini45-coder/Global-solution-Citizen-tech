from copy import deepcopy
from datetime import date
from html.parser import HTMLParser
import json
from pathlib import Path
import sys

import pytest

from backend.src.coleta_acessibilidade import criar_modelo_coleta
from backend.src.coleta_do_trajeto import criar_coleta_do_trajeto
from backend.src.relatorio_coleta import gerar_relatorio_coleta
from backend.tests.test_coleta_acessibilidade import documento_completo
from backend.tests.test_coleta_do_trajeto import exportacao
from preparar_coleta_acessibilidade import main


class Pagina(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def test_todas_fichas_pendentes_contexto_preservado_sem_alterar_coleta():
    coleta = criar_coleta_do_trajeto(exportacao())
    antes = deepcopy(coleta)
    html = gerar_relatorio_coleta(coleta, date(2026, 12, 23))
    assert coleta == antes
    pagina = Pagina(html)
    assert len([tag for tag, _ in pagina.tags if tag == 'article']) == 4
    assert 'Total de registros: 4' in html
    assert 'Preenchimento pendente: 4' in html
    assert 'Uso operacional não autorizado' in html
    assert 'PROVEDOR SIMULADO' in html
    assert 'Etapas sem geometria na exportação</dt><dd>0</dd>' in html
    assert 'não identificadores estáveis' in html
    assert 'O que foi efetivamente observado</dt><dd>Não informado' in html
    assert '2026-12-23' in html
    assert 'EMBARQUE' in html and 'DESEMBARQUE' in html


@pytest.mark.parametrize('dia,texto', [
    (date(2026, 11, 30), 'Data de observação futura'),
    (date(2026, 12, 4), 'Pendente de revisão humana'),
    (date(2026, 12, 5), 'Informação vencida'),
])
def test_nao_promove_registro_completo_a_aprovado(dia, texto):
    html = gerar_relatorio_coleta(documento_completo(), dia)
    assert texto in html
    assert 'Ainda sem aprovação operacional' in html
    assert 'Uso operacional não autorizado' in html


def test_mostra_conflito_e_ambas_evidencias():
    doc = documento_completo()
    outro = deepcopy(doc['registros'][0])
    outro.update(id_evidencia='E2', condicao='COM_DEGRAUS')
    doc['registros'].append(outro)
    html = gerar_relatorio_coleta(doc, date(2026, 12, 4))
    assert 'Conflito entre fontes: 2' in html
    assert '<dd>E1</dd>' in html and '<dd>E2</dd>' in html


def test_coleta_vazia_nao_e_cobertura():
    doc = criar_modelo_coleta()
    doc['registros'] = []
    assert 'Coleta vazia: não representa cobertura' in gerar_relatorio_coleta(doc, date(2026, 12, 23))


def test_conteudo_externo_e_escapado_sem_scripts_links_ou_rede():
    doc = criar_coleta_do_trajeto(exportacao())
    ataque = '<script>alert(1)</script><img src="https://exemplo.invalid/x" onerror="alert(1)">'
    doc['registros'][0]['descricao_local'] = ataque
    doc['registros'][0]['observacoes'] = ataque
    doc['registros'][0]['referencia_fonte'] = 'javascript:alert(1)'
    doc['pendencias_planejamento'] = [ataque]
    doc['contexto_trajeto']['fonte_planejamento'] = ataque
    html = gerar_relatorio_coleta(doc, date(2026, 12, 23))
    pagina = Pagina(html)
    assert '&lt;script&gt;' in html
    assert not any(t in ('script', 'img', 'iframe', 'form', 'input') for t, _ in pagina.tags)
    assert all(a['href'].startswith('#ficha-') for _, a in pagina.tags if 'href' in a)
    assert 'default-src &#x27;none&#x27;' not in html  # CSP é markup fixo, não dado externo.
    assert "default-src 'none'" in html


@pytest.mark.parametrize('campo,valor', [('contexto_trajeto', []), ('limitacoes', 'texto'), ('pendencias_planejamento', [None])])
def test_contexto_invalido_rejeitado(campo, valor):
    doc = criar_modelo_coleta()
    doc[campo] = valor
    with pytest.raises(ValueError):
        gerar_relatorio_coleta(doc, date(2026, 12, 23))


def test_cli_relatorio_preserva_original_e_nao_sobrescreve(tmp_path, monkeypatch, capsys):
    entrada = tmp_path / 'coleta com espaços.json'
    entrada.write_text(json.dumps(criar_modelo_coleta()), encoding='utf-8')
    original = entrada.read_bytes()
    monkeypatch.setattr(Path, 'home', lambda: tmp_path)
    monkeypatch.setattr(sys, 'argv', ['coleta', '--relatorio', str(entrada), '--data', '2026-12-23'])
    main()
    main()
    pasta = tmp_path / 'Downloads/rotaviva_coleta'
    assert len(list(pasta.glob('*.html'))) == 2
    assert not list(pasta.glob('*.json'))
    assert entrada.read_bytes() == original
    assert '2026-12-23' in next(pasta.glob('*.html')).read_text(encoding='utf-8')
    assert str(entrada) in capsys.readouterr().out


def test_cli_criacao_gera_par_json_html(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, 'home', lambda: tmp_path)
    monkeypatch.setattr(sys, 'argv', ['coleta'])
    main()
    pasta = tmp_path / 'Downloads/rotaviva_coleta'
    json_path = next(pasta.glob('*.json'))
    assert json_path.with_suffix('.html').exists()


def test_cli_invalido_nao_gera_relatorio(tmp_path, monkeypatch):
    entrada = tmp_path / 'errado.json'
    entrada.write_text('{}')
    monkeypatch.setattr(Path, 'home', lambda: tmp_path)
    monkeypatch.setattr(sys, 'argv', ['coleta', '--relatorio', str(entrada)])
    with pytest.raises(SystemExit) as erro:
        main()
    assert erro.value.code == 2
    assert not (tmp_path / 'Downloads').exists()


def test_relatorio_selecao_e_acesso_nao_sao_evidencia_nem_html_executavel():
    doc = criar_coleta_do_trajeto(exportacao())
    doc['contexto_trajeto']['selecao_usuario'] = {
        'origem': {'nome': '<script>Porta A</script>', 'fonte': 'Fonte fictícia',
                   'acesso_documentado': {'nome': 'Acesso fictício', 'aviso': 'Porta não confirmada'}},
        'destino': None}
    html = gerar_relatorio_coleta(doc, date(2026,12,23))
    assert '&lt;script&gt;Porta A&lt;/script&gt;' in html
    assert 'Porta não confirmada' in html
    assert '<dt>Destino</dt><dd>Não informado</dd>' in html
    assert 'Não confirma a porta exata' in html
    assert 'Preenchimento pendente: 4' in html
    assert not any(t == 'script' for t, _ in Pagina(html).tags)
