import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import URLError

from scripts import smoke_producao as smoke


def resposta(status=200, body=b'{"status":"ok"}'):
    return status, {}, body


class TestSaude(unittest.TestCase):
    def test_disponivel_na_primeira_tentativa(self):
        dormir = Mock()
        with patch.object(smoke, "requisitar", return_value=resposta()) as req:
            resultado = smoke.saude(dormir=dormir)
        self.assertEqual(resultado["tentativas"], 1)
        self.assertEqual(resultado["ocorrencias"], [])
        req.assert_called_once_with("/health", timeout=15)
        dormir.assert_not_called()

    def test_recupera_503_e_timeout_sem_mascarar(self):
        dormir = Mock()
        with patch.object(smoke, "requisitar", side_effect=[resposta(503), TimeoutError(), resposta()]):
            resultado = smoke.saude(dormir=dormir)
        self.assertEqual(resultado["tentativas"], 3)
        self.assertEqual(resultado["ocorrencias"], ["HTTP 503", "TimeoutError"])
        self.assertEqual(dormir.call_count, 2)

    def test_503_persistente_falha_limite(self):
        dormir = Mock()
        with patch.object(smoke, "requisitar", return_value=resposta(503)) as req:
            with self.assertRaisesRegex(RuntimeError, "8 tentativas"):
                smoke.saude(dormir=dormir)
        self.assertEqual(req.call_count, 8)
        self.assertEqual(dormir.call_count, 7)

    def test_http_definitivo_nao_repete(self):
        with patch.object(smoke, "requisitar", return_value=resposta(401)) as req:
            with self.assertRaisesRegex(AssertionError, "401"):
                smoke.saude(dormir=Mock())
        self.assertEqual(req.call_count, 1)

    def test_contrato_invalido_nao_repete(self):
        with patch.object(smoke, "requisitar", return_value=resposta(body=b'{}')) as req:
            with self.assertRaisesRegex(AssertionError, "Contrato"):
                smoke.saude(dormir=Mock())
        self.assertEqual(req.call_count, 1)

    def test_erro_certificado_nao_repete(self):
        import ssl
        with patch.object(smoke, "requisitar", side_effect=URLError(ssl.SSLCertVerificationError("certificado"))) as req:
            with self.assertRaises(URLError):
                smoke.saude(dormir=Mock())
        self.assertEqual(req.call_count, 1)

    def test_health_falha_pula_dependencias_e_preserva_relatorio(self):
        fn = Mock(side_effect=RuntimeError("indisponível"))
        dependente = Mock()
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "relatorio.json"
            self.assertEqual(smoke.main((("health", fn), ("rota_real", dependente)), destino), 1)
            dados = json.loads(destino.read_text())
        self.assertEqual([x["status"] for x in dados], ["FAIL", "SKIP"])
        dependente.assert_not_called()

    def test_falha_posterior_a_saude_nao_mascara(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "relatorio.json"
            self.assertEqual(smoke.main((("health", lambda: {"http":200}), ("rota", Mock(side_effect=RuntimeError("erro"))), ("contrato", lambda: "ok")), destino), 1)
            dados = json.loads(destino.read_text())
        self.assertEqual([x["status"] for x in dados], ["PASS", "FAIL", "PASS"])


if __name__ == "__main__":
    unittest.main()
