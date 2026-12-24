"""Cria um formulário local vazio ou analisa seu preenchimento."""
import argparse
from datetime import datetime, date
import json
from pathlib import Path
from zoneinfo import ZoneInfo
from backend.src.coleta_acessibilidade import criar_modelo_coleta, avaliar_coleta
from backend.src.coleta_do_trajeto import criar_coleta_do_trajeto
from backend.src.relatorio_coleta import gerar_relatorio_coleta


def main():
    parser = argparse.ArgumentParser(description='Coleta de evidências pendentes, sem aprovação automática.')
    origem = parser.add_mutually_exclusive_group()
    origem.add_argument('--trajeto', type=Path, help='Exportação do aplicativo para preparar rascunhos por etapa.')
    origem.add_argument('--validar', type=Path, help='Arquivo JSON preenchido para triagem somente de leitura.')
    origem.add_argument('--relatorio', type=Path, help='Coleta JSON existente para gerar fichas HTML de leitura e impressão.')
    parser.add_argument('--data', type=date.fromisoformat, help='Data da triagem AAAA-MM-DD. Padrão: hoje em São Paulo.')
    args = parser.parse_args()
    agora = datetime.now(ZoneInfo('America/Sao_Paulo'))
    try:
        entrada = args.trajeto or args.validar or args.relatorio
        if entrada and entrada.stat().st_size > 10_000_000:
            raise ValueError('Arquivo maior que o limite de 10 MB.')
        if args.validar:
            documento = json.loads(args.validar.read_text(encoding='utf-8-sig'))
            print(json.dumps(avaliar_coleta(documento, args.data or agora.date()), ensure_ascii=False, indent=2))
        else:
            if args.relatorio:
                modelo = json.loads(args.relatorio.read_text(encoding='utf-8-sig'))
            else:
                modelo = criar_coleta_do_trajeto(json.loads(args.trajeto.read_text(encoding='utf-8-sig'))) if args.trajeto else criar_modelo_coleta()
            html = gerar_relatorio_coleta(modelo, args.data or agora.date())
            pasta = Path.home() / 'Downloads' / 'rotaviva_coleta'
            pasta.mkdir(parents=True, exist_ok=True)
            caminho = pasta / ('coleta_' + agora.strftime('%Y%m%d_%H%M%S_%f') + '.json')
            if not args.relatorio:
                with caminho.open('x', encoding='utf-8') as arquivo:
                    json.dump(modelo, arquivo, ensure_ascii=False, indent=2)
                    arquivo.write('\n')
                print('Formulário de coleta salvo em:', caminho)
            with caminho.with_suffix('.html').open('x', encoding='utf-8') as arquivo:
                arquivo.write(html)
            print('Fichas para abrir no navegador:', caminho.with_suffix('.html'))
            print('HTML somente para leitura e impressão; edite as evidências no JSON, não nesta página.')
            if args.trajeto:
                print('Rascunhos preparados:', len(modelo['registros']))
                for pendencia in modelo['pendencias_planejamento']:
                    print('PENDENTE:', pendencia)
            print('Preencha somente informações observadas/documentadas. Não invente datas ou condições.')
            print('Cadastro pendente: não autoriza recomendar rotas acessíveis.')
            print('Para conferir o preenchimento:')
            print('python preparar_coleta_acessibilidade.py --validar "' + str(args.relatorio or caminho) + '"')
    except (OSError, ValueError) as erro:
        parser.exit(2, f'Não foi possível processar a coleta: {erro}\n')


if __name__ == '__main__':
    main()
