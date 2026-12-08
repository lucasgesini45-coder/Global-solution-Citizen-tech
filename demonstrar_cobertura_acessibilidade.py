"""Demonstração local; não acessa provedores nem altera arquivos."""
import argparse
import json
from datetime import date
from pathlib import Path

from backend.src.base_acessibilidade import carregar_base_acessibilidade
from backend.src.cobertura_acessibilidade import diagnosticar_cobertura
from backend.src.rotas.contratos import Rota, Trecho


def main():
    parser = argparse.ArgumentParser(description='Diagnóstico com rota e base SIMULADAS.')
    parser.add_argument('--data', type=date.fromisoformat, default=date(2026, 12, 4),
                        help='Data da simulação AAAA-MM-DD (padrão: 2026-12-04).')
    args = parser.parse_args()
    base = carregar_base_acessibilidade(Path(__file__).resolve().parent / 'backend/data/acessibilidade_simulada.json')
    trechos = [Trecho(tipo='caminhada', inicio_s=i*60, fim_s=(i+1)*60,
                     de=f'Ponto fictício {i}', para=f'Ponto fictício {i+1}',
                     geometria=[(-23.55-i*.001, -46.63), (-23.551-i*.001, -46.63)])
               for i in range(4)]
    associacoes = [(trechos[i], f'TRECHO_SIMULADO_0{i+1}') for i in range(3)]
    rota = Rota(trechos=trechos, saida_s=0, chegada_s=240)
    relatorio = diagnosticar_cobertura(rota, base, associacoes, args.data, permitir_simulada=True)
    print(json.dumps(relatorio, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
