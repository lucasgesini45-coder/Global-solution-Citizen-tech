import unittest
from dataclasses import replace

from backend.src.associacao_acessibilidade import (
    criar_identificador,
)
from backend.src.rotas.contratos import Trecho


class TestesAssociacaoAcessibilidade(unittest.TestCase):
    def setUp(self):
        self.caminhada = Trecho(
            tipo="caminhada",
            inicio_s=0,
            fim_s=120,
            de="A",
            para="B",
            geometria=[
                (-23.5500, -46.6300),
                (-23.5510, -46.6300),
            ],
        )

        self.transporte = Trecho(
            tipo="transporte",
            inicio_s=120,
            fim_s=720,
            de="Parada A",
            para="Parada B",
            modal="onibus",
            operador="OPERADOR_SIMULADO",
            linha_id="L1",
            viagem_id="V1",
            parada_de="PA",
            parada_para="PB",
        )

    def test_copia_equivalente_encontra_registro(self):
        identificar = criar_identificador([
            (self.caminhada, "REGISTRO_01")
        ])

        copia = replace(
            self.caminhada,
            geometria=list(self.caminhada.geometria),
        )

        self.assertEqual(
            identificar(copia),
            "REGISTRO_01",
        )

    def test_caminho_diferente_nao_reutiliza_registro(self):
        identificar = criar_identificador([
            (self.caminhada, "REGISTRO_01")
        ])

        alternativa = replace(
            self.caminhada,
            geometria=[
                (-23.5500, -46.6300),
                (-23.5505, -46.6310),
                (-23.5510, -46.6300),
            ],
        )

        self.assertIsNone(identificar(alternativa))

    def test_sentido_inverso_nao_reutiliza_registro(self):
        identificar = criar_identificador([
            (self.caminhada, "REGISTRO_01")
        ])

        inverso = replace(
            self.caminhada,
            de="B",
            para="A",
            geometria=list(reversed(self.caminhada.geometria)),
        )

        self.assertIsNone(identificar(inverso))

    def test_caminhada_sem_geometria_nao_e_identificada(self):
        identificar = criar_identificador([
            (self.caminhada, "REGISTRO_01")
        ])

        incompleta = replace(self.caminhada, geometria=[])

        self.assertIsNone(identificar(incompleta))

    def test_outra_viagem_nao_reutiliza_registro(self):
        identificar = criar_identificador([
            (self.transporte, "REGISTRO_02")
        ])

        outra = replace(self.transporte, viagem_id="V2")

        self.assertIsNone(identificar(outra))

    def test_outra_parada_nao_reutiliza_registro(self):
        identificar = criar_identificador([
            (self.transporte, "REGISTRO_02")
        ])

        outro_embarque = replace(
            self.transporte,
            parada_de="PC",
        )

        self.assertIsNone(identificar(outro_embarque))

    def test_associacao_repetida_bloqueada(self):
        with self.assertRaises(ValueError):
            criar_identificador([
                (self.caminhada, "REGISTRO_01"),
                (self.caminhada, "REGISTRO_02"),
            ])

    def test_nao_cadastra_caminhada_sem_geometria(self):
        incompleta = replace(self.caminhada, geometria=[])

        with self.assertRaises(ValueError):
            criar_identificador([
                (incompleta, "REGISTRO_01")
            ])

    def test_espera_em_outra_parada(self):
        espera = Trecho(
            tipo="espera",
            inicio_s=0,
            fim_s=60,
            de="Parada A",
            para="Parada A",
            parada_de="PA",
        )

        identificar = criar_identificador([
            (espera, "REGISTRO_03")
        ])

        self.assertEqual(
            identificar(espera),
            "REGISTRO_03",
        )

        outra = replace(espera, parada_de="PB")
        self.assertIsNone(identificar(outra))


if __name__ == "__main__":
    unittest.main(verbosity=2)