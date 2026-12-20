"""Importação reproduzível, em fluxo, do ZIP JSON oficial do CNES para SQLite."""
from __future__ import annotations
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import io
import json
import math
import os
from pathlib import Path
import sqlite3
import tempfile
from urllib.request import Request, urlopen
import zipfile
from shapely.geometry import Point, shape
from .catalogo_saude import PADRAO, normalizar, palavras

FONTE = 'https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/CNES/cnes_estabelecimentos_json.zip'
LIMITE = Path(__file__).resolve().parents[1] / 'data/limites/municipio_3550308.geojson'


def ler_array(arquivo):
    """Lê array JSON sem carregar centenas de MB na memória. Rejeita truncamento."""
    decoder = json.JSONDecoder()
    buffer = ''
    fim = False
    def preencher():
        nonlocal buffer, fim
        parte = arquivo.read(65536)
        fim = not parte
        buffer += parte
        if len(buffer) > 4_000_000:
            raise ValueError('Registro JSON excede limite')
    def espacos():
        nonlocal buffer
        buffer = buffer.lstrip()
        while not buffer and not fim:
            preencher()
            buffer = buffer.lstrip()
    preencher(); espacos()
    if not buffer.startswith('['):
        raise ValueError('Esperado array JSON do CNES')
    buffer = buffer[1:]; espacos()
    if buffer.startswith(']'):
        buffer = buffer[1:]; espacos()
        if buffer: raise ValueError('Conteúdo depois do array')
        return
    while True:
        espacos()
        while True:
            try:
                objeto, posicao = decoder.raw_decode(buffer)
                break
            except json.JSONDecodeError as exc:
                if fim: raise ValueError('JSON inválido ou incompleto') from exc
                preencher()
        if not isinstance(objeto, dict):
            raise ValueError('Registro CNES deve ser objeto')
        yield objeto
        buffer = buffer[posicao:]; espacos()
        if buffer.startswith(']'):
            buffer = buffer[1:]; espacos()
            if buffer: raise ValueError('Conteúdo depois do array')
            return
        if not buffer.startswith(','):
            raise ValueError('Separador JSON ausente')
        buffer = buffer[1:]


def baixar(destino):
    req = Request(FONTE, headers={'User-Agent':'RotaVivaFIAP/0.3'})
    with urlopen(req, timeout=60) as resposta, open(destino,'wb') as saida:
        total = 0
        while bloco := resposta.read(1024*1024):
            total += len(bloco)
            if total > 200_000_000: raise ValueError('Download excede 200 MB')
            saida.write(bloco)
            if total // (8*1024*1024) != (total-len(bloco)) // (8*1024*1024):
                print(f'Baixados {total // (1024*1024)} MB...',flush=True)
        return resposta.headers.get('Last-Modified','')


def importar(arquivo, destino=PADRAO, *, ultima_modificacao='', limite=LIMITE):
    destino = Path(destino)
    if destino.resolve() == Path(arquivo).resolve(): raise ValueError('Destino deve ser diferente da fonte')
    with open(limite,encoding='utf-8') as f: geo=json.load(f)
    contorno = shape(geo['features'][0]['geometry'])
    if contorno.is_empty or not contorno.is_valid: raise ValueError('Contorno municipal inválido')
    resumo = Counter()
    digest=hashlib.sha256()
    with open(arquivo,'rb') as f:
        while bloco := f.read(1024*1024): digest.update(bloco)
    destino.parent.mkdir(parents=True,exist_ok=True)
    fd, temporario = tempfile.mkstemp(prefix='.cnes-',suffix='.sqlite3',dir=destino.parent)
    os.close(fd)
    db = None
    try:
        db=sqlite3.connect(temporario)
        db.executescript('''CREATE TABLE metadados(chave TEXT PRIMARY KEY, valor TEXT NOT NULL);
            CREATE TABLE estabelecimentos(cnes TEXT UNIQUE NOT NULL,nome TEXT NOT NULL,
                rua TEXT,numero TEXT,bairro TEXT,lat REAL,lon REAL);
            CREATE VIRTUAL TABLE busca USING fts5(nome, endereco, tokenize='unicode61 remove_diacritics 2');
            CREATE TABLE vocabulario(termo TEXT PRIMARY KEY);''')
        vocab=set()
        with zipfile.ZipFile(arquivo) as z:
            membros=[m for m in z.infolist() if m.filename.lower().endswith('.json') and not m.is_dir()]
            if len(membros)!=1 or membros[0].file_size>1_500_000_000:
                raise ValueError('ZIP deve conter um JSON de até 1,5 GB')
            with z.open(membros[0]) as bruto, io.TextIOWrapper(bruto,encoding='utf-8-sig') as entrada:
                for r in ler_array(entrada):
                    resumo['lidos']+=1
                    for campo in ('CO_IBGE','CO_CNES','NO_FANTASIA','CO_MOTIVO_DESAB'):
                        if campo not in r: raise ValueError('Layout CNES incompatível: '+campo)
                    if str(r['CO_IBGE']).strip() not in ('355030','3550308'):
                        resumo['outros_municipios']+=1; continue
                    # Não traduzir ausência de motivo em confirmação operacional de atividade.
                    if str(r['CO_MOTIVO_DESAB'] or '').strip():
                        resumo['com_motivo_desativacao']+=1; continue
                    codigo=str(r['CO_CNES']).strip()
                    nome=str(r['NO_FANTASIA'] or '').strip()
                    rua=str(r.get('NO_LOGRADOURO') or '').strip()
                    numero=str(r.get('NU_ENDERECO') or '').strip()
                    bairro=str(r.get('NO_BAIRRO') or '').strip()
                    if not codigo.isdigit() or len(codigo)>7 or not nome or not rua:
                        resumo['cadastro_incompleto']+=1; continue
                    lat=lon=None
                    try:
                        a=float(str(r.get('NU_LATITUDE','')).replace(',','.'))
                        b=float(str(r.get('NU_LONGITUDE','')).replace(',','.'))
                        if math.isfinite(a) and math.isfinite(b) and -90<=a<=90 and -180<=b<=180 and contorno.covers(Point(b,a)):
                            lat,lon=a,b
                    except (ValueError,TypeError): pass
                    try:
                        cursor=db.execute('INSERT INTO estabelecimentos VALUES(?,?,?,?,?,?,?)',
                                          (codigo.zfill(7),nome,rua,numero,bairro,lat,lon))
                    except sqlite3.IntegrityError:
                        raise ValueError('CNES duplicado na fonte: '+codigo)
                    db.execute('INSERT INTO busca(rowid,nome,endereco) VALUES(?,?,?)',
                        (cursor.lastrowid,normalizar(nome),normalizar(' '.join([rua,numero,bairro]))))
                    vocab.update(palavras(nome))
                    resumo['importados']+=1
                    resumo['com_coordenada' if lat is not None else 'sem_coordenada_utilizavel']+=1
        if not resumo['importados']: raise ValueError('Nenhum estabelecimento importado; base anterior preservada')
        db.executemany('INSERT INTO vocabulario VALUES(?)',[(p,) for p in sorted(vocab)])
        meta={'versao':'1','municipio':'355030','fonte_url':FONTE,
              'importado_em':datetime.now(timezone.utc).isoformat(),'fonte_last_modified':ultima_modificacao,
              'sha256_zip':digest.hexdigest(),'resumo':json.dumps(dict(resumo)),
              'criterio':'Sem motivo de desativação informado; atividade atual e porta não confirmadas'}
        db.executemany('INSERT INTO metadados VALUES(?,?)',meta.items()); db.commit()
        if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise ValueError('Banco inválido')
        db.close(); db=None
        os.replace(temporario,destino)
        return dict(resumo)
    finally:
        if db is not None: db.close()
        Path(temporario).unlink(missing_ok=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--arquivo',type=Path,help='ZIP JSON já baixado; sem este argumento baixa a fonte oficial')
    parser.add_argument('--destino',type=Path,default=PADRAO)
    args=parser.parse_args()
    try:
        if args.arquivo:
            resumo=importar(args.arquivo,args.destino)
        else:
            with tempfile.TemporaryDirectory(prefix='rotaviva-cnes-') as pasta:
                arquivo=Path(pasta)/'fonte.zip'
                print('Baixando CNES oficial. Aguarde o término; não abra outra importação.',flush=True)
                modificacao=baixar(arquivo)
                print('Importando São Paulo. A base anterior será mantida se houver erro.',flush=True)
                resumo=importar(arquivo,args.destino,ultima_modificacao=modificacao)
        print(json.dumps(resumo,ensure_ascii=False,indent=2))
        print('Catálogo salvo em:',args.destino.resolve())
        print('Coordenadas cadastrais não comprovam entrada nem acessibilidade.')
    except (OSError,ValueError,sqlite3.Error,zipfile.BadZipFile) as exc:
        parser.exit(1,'Importação não concluída: '+str(exc)+'\n')

if __name__=='__main__': main()
