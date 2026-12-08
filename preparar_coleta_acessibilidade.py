"""Cria um formulário local vazio ou analisa seu preenchimento."""
import argparse
from datetime import datetime, date
import json
from pathlib import Path
from zoneinfo import ZoneInfo
from backend.src.coleta_acessibilidade import criar_modelo_coleta, avaliar_coleta


def main():
    parser = argparse.ArgumentParser(description='Coleta de evidências pendentes, sem aprovação automática.')
    parser.add_argument('--validar', type=Path, help='Arquivo JSON preenchido para triagem somente de leitura.')
    parser.add_argument('--data', type=date.fromisoformat, help='Data da triagem AAAA-MM-DD. Padrão: hoje em São Paulo.')
    args = parser.parse_args()
    agora = datetime.now(ZoneInfo('America/Sao_Paulo'))
    try:
        if args.validar:
            documento = json.loads(args.validar.read_text(encoding='utf-8-sig'))
            print(json.dumps(avaliar_coleta(documento, args.data or agora.date()), ensure_ascii=False, indent=2))
        else:
            pasta = Path.home() / 'Downloads' / 'rotaviva_coleta'
            pasta.mkdir(parents=True, exist_ok=True)
            caminho = pasta / ('coleta_' + agora.strftime('%Y%m%d_%H%M%S_%f') + '.json')
            with caminho.open('x', encoding='utf-8') as arquivo:
                json.dump(criar_modelo_coleta(), arquivo, ensure_ascii=False, indent=2)
                arquivo.write('\n')
            print('Formulário vazio salvo em:', caminho)
            print('Preencha somente informações observadas/documentadas. Não invente datas ou condições.')
            print('Cadastro pendente: não autoriza recomendar rotas acessíveis.')
            print('Para conferir o preenchimento:')
            print('python preparar_coleta_acessibilidade.py --validar "' + str(caminho) + '"')
    except (OSError, ValueError) as erro:
        parser.exit(2, f'Não foi possível processar a coleta: {erro}\n')


if __name__ == '__main__':
    main()
