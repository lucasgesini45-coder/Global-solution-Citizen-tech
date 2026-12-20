"""Busca local do CNES. Cadastro e coordenada não comprovam entrada/acessibilidade."""
from __future__ import annotations

import json
import os
import re
import sqlite3
import unicodedata
from difflib import get_close_matches
from functools import lru_cache
from pathlib import Path

PADRAO = Path(__file__).resolve().parents[1] / 'data' / 'catalogos' / 'cnes_sp.sqlite3'
AVISO = ('Localização cadastrada no CNES; pode estar desatualizada. '
         'Confira o ponto e a entrada antes de sair. Funcionamento atual e acesso sem degraus não verificados.')


def normalizar(texto):
    texto = ''.join(c for c in unicodedata.normalize('NFKD', str(texto or '').lower())
                    if not unicodedata.combining(c))
    texto = re.sub(r'\bhosp\b', 'hospital', texto)
    texto = re.sub(r'^r\.?\s+', 'rua ', texto)
    texto = re.sub(r'\b(?:doutor|doutora|dra)\b', 'dr', texto)
    texto = re.sub(r'\b(?:avenida|avn)\b', 'av', texto)
    return ' '.join(re.findall(r'[a-z0-9]+', texto))


def palavras(texto):
    return [p for p in normalizar(texto).split()
            if p not in {'de','da','do','das','dos','e','em','no','na','sao','paulo','sp','capital'}]


def caminho_catalogo():
    return Path(os.getenv('CITIZEN_CNES_DB', str(PADRAO))).expanduser()


@lru_cache(maxsize=4)
def _vocabulario(caminho, versao):
    with sqlite3.connect(Path(caminho).resolve().as_uri() + '?mode=ro', uri=True) as db:
        return [r[0] for r in db.execute('SELECT termo FROM vocabulario ORDER BY termo')]


def buscar_saude(consulta, numero='', *, caminho=None):
    """Retorna pontos ou endereços sem ponto. Sem rede e sem criar banco ausente."""
    path = Path(caminho) if caminho is not None else caminho_catalogo()
    if not path.is_file():
        return {'resultados': [], 'acessos': [], 'status': 'NAO_INSTALADO'}
    termos = palavras(consulta)
    if not termos or len(consulta.strip()) < 4 or len(termos) > 18:
        return {'resultados': [], 'acessos': [], 'status': 'SEM_CORRESPONDENCIA'}
    try:
        with sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True) as db:
            db.row_factory = sqlite3.Row
            meta = dict(db.execute('SELECT chave, valor FROM metadados'))
            if meta.get('versao') != '1' or meta.get('municipio') != '355030':
                raise ValueError('Catálogo incompatível')
            def pesquisar(tokens):
                # Somente tokens alfanuméricos próprios, nunca expressão FTS do usuário.
                match = ' AND '.join('"'+t+'"'+('*' if len(t) >= 3 else '') for t in tokens)
                return [dict(r) for r in db.execute('''SELECT e.* FROM busca b JOIN estabelecimentos e
                    ON e.rowid=b.rowid WHERE busca MATCH ? LIMIT 200''', (match,))]
            registros = pesquisar(termos)
            semelhante = False
            if not registros and len(termos) >= 2:
                vocab = _vocabulario(str(path), (path.stat().st_mtime_ns, path.stat().st_size))
                for i, termo in enumerate(termos):
                    if len(termo) < 5 or termo in vocab or termo.isdigit():
                        continue
                    for substituto in get_close_matches(termo, vocab, n=2, cutoff=.82):
                        corrigidos = termos[:i]+[substituto]+termos[i+1:]
                        registros.extend({**r, '_termos':corrigidos} for r in pesquisar(corrigidos))
                    if registros:
                        semelhante = True
                        break  # no máximo uma palavra corrigida; usuário sempre escolhe
            if numero:
                registros = [r for r in registros if normalizar(r['numero']) == normalizar(numero)]
            registros.sort(key=lambda r: (
                ' '.join(palavras(r['nome'])) != ' '.join(r.get('_termos',termos)),
                not set(r.get('_termos',termos)).issubset(set(palavras(r['nome']))),
                len(r['nome']), r['nome'], r['cnes']))
            pontos, acessos, vistos = [], [], set()
            for r in registros:
                if r['cnes'] in vistos:
                    continue
                vistos.add(r['cnes'])
                aviso = ('Nome semelhante ao digitado. Confira o estabelecimento. ' if semelhante else '') + AVISO
                aviso += ' Base importada em ' + meta.get('importado_em', '')[:10] + '.'
                endereco = ', '.join(v for v in [r['rua'],r['numero'],r['bairro'],'São Paulo'] if v)
                if r['lat'] is not None and r['lon'] is not None:
                    pontos.append({'nome':r['nome']+', '+endereco, 'nome_estabelecimento':r['nome'],
                        'lat':r['lat'],'lon':r['lon'],'fonte':'CNES / Ministério da Saúde',
                        'cnes':r['cnes'],'logradouro':r['rua'],'numero':r['numero'],
                        'cidade':'São Paulo','bairro':r['bairro'],'aviso_localizacao':aviso,
                        'coordenada_porta_confirmada':False,'correspondencia_aproximada':semelhante})
                else:
                    acessos.append({'id':'cnes_'+r['cnes'],'nome':r['nome'],'endereco':endereco,
                        'fonte':meta.get('fonte_url',''),'aviso':aviso,
                        'detalhe':'Coordenada ausente ou reprovada na triagem. Pesquise o endereço ou marque o ponto no mapa.',
                        'coordenada_porta_confirmada':False})
                if len(pontos)+len(acessos) >= 8:
                    break
            return {'resultados':pontos,'acessos':acessos,'status':'DISPONIVEL',
                    'importado_em':meta.get('importado_em'),'fonte_url':meta.get('fonte_url')}
    except (sqlite3.Error, ValueError, OSError):
        return {'resultados': [], 'acessos': [], 'status': 'INDISPONIVEL'}
