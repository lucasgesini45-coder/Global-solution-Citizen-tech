"""Testes dos contratos da API de endereços e caminhada."""
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from fastapi import HTTPException
from backend.src.enderecos_api import Coordenadas, RotaRealPedido, sugestoes, rota_real, _buscar_cache, _json_http

class EnderecosTestes(unittest.TestCase):
    def test_busca_apresenta_resultados(self):
        fake=[{"nome":"Rua Maracá, São Paulo","lat":-23.55,"lon":-46.64,"fonte":"OpenStreetMap/Photon"}]
        with patch("backend.src.enderecos_api._buscar_cache",return_value=fake):
            resposta=sugestoes("Rua Maraca 270")
        self.assertEqual(resposta["resultados"][0]["nome"],fake[0]["nome"])

    def test_consultas_sucessivas_nao_recebem_429(self):
        fake = [{"nome": "FIAP Aclimacao, Sao Paulo", "lat": -23.57,
                 "lon": -46.63, "fonte": "OpenStreetMap/Photon"}]
        with patch("backend.src.enderecos_api._buscar_cache", return_value=fake):
            self.assertEqual(len(sugestoes("FIAP Aclimacao")["resultados"]), 1)
            self.assertEqual(len(sugestoes("FIAP Aclimacao SP")["resultados"]), 1)

    def test_resultados_photon_filtram_area_e_repeticoes(self):
        valido = {"properties": {"name": "FIAP Aclimacao", "city": "Sao Paulo"},
                  "geometry": {"coordinates": [-46.63, -23.57]}}
        fora = {"properties": {"name": "Fora da regiao"},
                "geometry": {"coordinates": [-43.2, -22.9]}}
        _buscar_cache.cache_clear()
        with patch("backend.src.enderecos_api._json_http",
                   return_value={"features": [valido, valido, fora]}):
            resultados = _buscar_cache("teste coordenadas bairro")
        self.assertEqual(len(resultados), 1)
        self.assertEqual(resultados[0]["nome"], "FIAP Aclimacao, Sao Paulo")
        _buscar_cache.cache_clear()

    def test_cache_expira_sem_reutilizar_endereco_antigo(self):
        from backend.src import enderecos_api as api
        _buscar_cache.cache_clear()
        self.addCleanup(_buscar_cache.cache_clear)
        agora = [1000.0]
        primeiro = [{"nome":"Terminal A","lat":-23.55,"lon":-46.63}]
        segundo = [{"nome":"Terminal B","lat":-23.56,"lon":-46.64}]
        with patch.object(api.time,"monotonic",side_effect=lambda: agora[0]), patch.object(api,"_consultar_photon",side_effect=[primeiro,segundo]) as consulta:
            self.assertEqual(_buscar_cache("terminal"),primeiro)
            agora[0] += api.CACHE_TTL_SEGUNDOS - 1
            self.assertEqual(_buscar_cache("terminal"),primeiro)
            self.assertEqual(consulta.call_count,1)
            agora[0] += 1
            self.assertEqual(_buscar_cache("terminal"),segundo)
            self.assertEqual(consulta.call_count,2)

    def test_cache_vazio_expira_e_falhas_nao_sao_armazenadas(self):
        from backend.src import enderecos_api as api
        _buscar_cache.cache_clear()
        self.addCleanup(_buscar_cache.cache_clear)
        agora=[1000.0]
        resultado=[{"nome":"Terminal encontrado"}]
        with patch.object(api.time,"monotonic",side_effect=lambda: agora[0]), patch.object(api,"_consultar_photon",side_effect=[[],HTTPException(status_code=503),resultado]) as consulta:
            self.assertEqual(_buscar_cache("terminal"),[])
            self.assertEqual(_buscar_cache("terminal"),[])
            agora[0] += api.CACHE_VAZIO_TTL_SEGUNDOS
            with self.assertRaises(HTTPException):
                _buscar_cache("terminal")
            self.assertEqual(_buscar_cache("terminal"),resultado)
            self.assertEqual(consulta.call_count,3)

    def test_cache_limitado_e_remocao_de_expirados(self):
        from backend.src import enderecos_api as api
        _buscar_cache.cache_clear()
        self.addCleanup(_buscar_cache.cache_clear)
        agora=[1000.0]
        with patch.object(api.time,"monotonic",side_effect=lambda: agora[0]), patch.object(api,"CACHE_MAX_ENTRADAS",2), patch.object(api,"_consultar_photon",return_value=[{"nome":"Ponto"}]) as consulta:
            for q in ("consulta A","consulta B","consulta C"):
                _buscar_cache(q)
            self.assertEqual(list(api._cache_enderecos),["consulta B","consulta C"])
            _buscar_cache("consulta B")
            _buscar_cache("consulta A")
            self.assertEqual(list(api._cache_enderecos),["consulta B","consulta A"])
            self.assertEqual(consulta.call_count,4)
            agora[0] += api.CACHE_TTL_SEGUNDOS
            _buscar_cache("consulta D")
            self.assertEqual(list(api._cache_enderecos),["consulta D"])

    def test_limite_http_e_tipo_json_invalidos(self):
        import io
        for bruto, limite, mensagem in [(b'{"dados":123}',5,"limite"),(b'[]',20,"inválidos")]:
            with self.subTest(bruto=bruto), patch("backend.src.enderecos_api.urlopen",return_value=io.BytesIO(bruto)):
                with self.assertRaises(HTTPException) as e:
                    _json_http("https://photon.komoot.io/api",max_bytes=limite)
                self.assertEqual(e.exception.status_code,503)
                self.assertIn(mensagem,e.exception.detail)
        with patch("backend.src.enderecos_api.urlopen",return_value=io.BytesIO(b'{}')):
            self.assertEqual(_json_http("https://photon.komoot.io/api",max_bytes=2),{})

    def test_photon_limite_mostra_erro_especifico(self):
        erro = HTTPError("https://photon.komoot.io/api", 429, "rate limit", None, None)
        with patch("backend.src.enderecos_api.urlopen", side_effect=erro), patch("backend.src.enderecos_api.time.sleep"):
            with self.assertRaises(HTTPException) as e:
                _json_http("https://photon.komoot.io/api?q=teste")
        self.assertEqual(e.exception.status_code, 503)
        self.assertIn("limite", e.exception.detail)

    def test_photon_http_400_exibe_causa_sem_confundir_com_conexao(self):
        erro = HTTPError("https://photon.komoot.io/api", 400, "bad request", None, None)
        with patch("backend.src.enderecos_api.urlopen", side_effect=erro):
            with self.assertRaises(HTTPException) as e:
                _json_http("https://photon.komoot.io/api?q=teste")
        self.assertIn("HTTP 400", e.exception.detail)
        self.assertIn("rejeitou a busca", e.exception.detail)

    def test_photon_falha_conexao_mostra_diagnostico(self):
        with patch("backend.src.enderecos_api.urlopen", side_effect=URLError("sem rede")), patch("backend.src.enderecos_api.time.sleep"):
            with self.assertRaises(HTTPException) as e:
                _json_http("https://photon.komoot.io/api?q=teste")
        self.assertIn("conectar ao Photon", e.exception.detail)

    def test_diagnostico_conexao_nao_registra_consulta(self):
        import socket
        import ssl
        for causa, tipo in [(socket.gaierror(-2, "endereco privado"), "dns"),
                            (ssl.SSLError("endereco privado"), "tls"),
                            (TimeoutError("endereco privado"), "timeout")]:
            with self.subTest(tipo=tipo), patch("backend.src.enderecos_api.urlopen", side_effect=URLError(causa)), patch("backend.src.enderecos_api.time.sleep"):
                with self.assertLogs("backend.src.enderecos_api", level="WARNING") as registros:
                    with self.assertRaises(HTTPException):
                        _json_http("https://photon.komoot.io/api?q=endereco-privado")
                self.assertEqual(len(registros.output), 2)
                self.assertIn(tipo, registros.output[-1])
                mensagens = " ".join(r.getMessage() for r in registros.records)
                self.assertNotIn("endereco privado", mensagens)
                self.assertNotIn("endereco-privado", mensagens)
                self.assertNotIn("https://", mensagens)

    def test_photon_reconecta_apos_falha_transitoria(self):
        import io
        with patch("backend.src.enderecos_api.urlopen", side_effect=[URLError(TimeoutError()), io.BytesIO(b'{"features":[]}')]) as http, patch("backend.src.enderecos_api.time.sleep"):
            self.assertEqual(_json_http("https://photon.komoot.io/api?q=teste"), {"features":[]})
            self.assertEqual(http.call_count, 2)

    def test_fallback_catalogo_publico_preserva_fonte_e_nao_inventa_endereco(self):
        from backend.src import enderecos_api as api
        _buscar_cache.cache_clear()
        self.addCleanup(_buscar_cache.cache_clear)
        with patch.object(api, "PHOTON_FALLBACK_URL", ""), patch.object(api, "_consultar_photon", side_effect=HTTPException(status_code=503, detail="off")):
            r = sugestoes("Terminal Santo Amaro, São Paulo")
            self.assertEqual(r["modo"], "catalogo_local")
            self.assertEqual(r["resultados"][0]["fonte"], "OpenStreetMap/Photon")
            self.assertEqual(r["resultados"][0]["data_consulta"], "2026-12-07")
            for q in ("Terminal Santo Amaro 123", "Terminal Santo Amaro, Rio de Janeiro", "Rua desconhecida 123"):
                with self.assertRaises(HTTPException):
                    sugestoes(q)

    def test_fallback_photon_configurado_em_falha_transitoria(self):
        from backend.src import enderecos_api as api
        _buscar_cache.cache_clear()
        self.addCleanup(_buscar_cache.cache_clear)
        erro = HTTPException(status_code=503, detail="timeout")
        erro.__cause__ = URLError(TimeoutError())
        fake = [{"nome": "Rua encontrada", "lat": -23.55, "lon": -46.64,
                 "fonte": "OpenStreetMap/Photon", "modo": "photon_alternativo"}]
        with patch.object(api, "PHOTON_FALLBACK_URL", "https://geocodificador.example/api"), patch.object(api, "_consultar_photon", side_effect=[erro, fake]) as busca:
            self.assertEqual(sugestoes("Rua encontrada")["modo"], "photon_alternativo")
            self.assertEqual(busca.call_args.args, ("Rua encontrada", "https://geocodificador.example/api"))

    def test_nao_contorna_limite_do_provedor(self):
        from backend.src import enderecos_api as api
        _buscar_cache.cache_clear()
        self.addCleanup(_buscar_cache.cache_clear)
        erro = HTTPException(status_code=503, detail="limite")
        erro.__cause__ = HTTPError("https://photon.komoot.io/api", 429, "limite", None, None)
        with patch.object(api, "PHOTON_FALLBACK_URL", "https://geocodificador.example/api"), patch.object(api, "_consultar_photon", side_effect=erro) as busca:
            with self.assertRaises(HTTPException):
                sugestoes("Rua desconhecida 123")
            self.assertEqual(busca.call_count, 1)

    def test_busca_photon_nao_envia_idioma_incompativel(self):
        _buscar_cache.cache_clear()
        mock_resposta = {"features": [
            {"properties": {"name": "Avenida Paulista", "city": "São Paulo"},
             "geometry": {"coordinates": [-46.65, -23.56]}}
        ]}
        with patch("backend.src.enderecos_api._json_http", return_value=mock_resposta) as request:
            resposta = _buscar_cache("Avenida Paulista")
        url = request.call_args.args[0]
        self.assertIn("q=Avenida+Paulista", url)
        self.assertNotIn("lang=", url)
        self.assertNotIn("lat=", url)
        self.assertNotIn("lon=", url)
        self.assertEqual(len(resposta), 1)
        _buscar_cache.cache_clear()

    def test_modal_ferrovia_consulta_provedor_real(self):
        resposta = {"tipo": "rota_real", "modal": "ferroviario", "trechos": []}
        with patch("backend.src.transitous_api.consultar_transitous", return_value=resposta) as provedor:
            rota = rota_real(RotaRealPedido(origem=Coordenadas(lat=-23.55,lon=-46.63),
              destino=Coordenadas(lat=-23.56,lon=-46.64),modal="ferroviario"))
        self.assertEqual(rota["modal"], "ferroviario")
        self.assertEqual(provedor.call_args.args[2], "ferroviario")

    def test_falha_transitous_sem_chave_ors_nao_finge_rota(self):
        with patch.dict("os.environ",{},clear=True), patch(
            "backend.src.transitous_api.consultar_transitous",
            side_effect=HTTPException(status_code=503, detail="Transitous indisponível")
        ):
            with self.assertRaises(HTTPException) as e:
                rota_real(RotaRealPedido(origem=Coordenadas(lat=-23.55,lon=-46.63),
                  destino=Coordenadas(lat=-23.56,lon=-46.64),modal="ape"))
        self.assertEqual(e.exception.status_code,503)

    def test_transitous_decodifica_geometria_sem_reta_inventada(self):
        from backend.src.transitous_api import decodificar_polilinha, consultar_transitous
        geom = {"points": "vww|k@fj__xAhk@io@", "precision": 6, "length": 2}
        pontos = decodificar_polilinha(geom)
        self.assertEqual(len(pontos), 2)
        self.assertAlmostEqual(pontos[0][0], -23.556492)
        self.assertAlmostEqual(pontos[0][1], -46.661812)
        dados = {"itineraries": [
            {"duration": 1200, "legs": [
                {"mode": "WALK", "duration": 120, "legGeometry": {},
                 "from": {"name": "Casa"}, "to": {"name": "Parada"}},
                {"mode": "BUS", "displayName": "875A-10", "duration": 1080,
                 "from": {"name": "Parada"}, "to": {"name": "Destino"},
                 "legGeometry": geom}
            ]}
        ]}
        with patch("backend.src.transitous_api._json_http", return_value=dados) as http:
            rota = consultar_transitous(Coordenadas(lat=-23.556492,lon=-46.661812),
                         Coordenadas(lat=-23.557201,lon=-46.661039),"onibus")
        self.assertEqual(rota["trechos"][0]["linha"], "875A-10")
        self.assertEqual(rota["trechos"][0]["modal"], "BUS")
        self.assertEqual(rota["trajeto"], [])
        self.assertEqual(rota["trechos"][0]["trajeto"], pontos)
        self.assertFalse(rota["geometria_completa"])
        self.assertEqual(len(rota["etapas"]), 2)
        self.assertFalse(rota["etapas"][0]["geometria_disponivel"])
        self.assertIsNone(rota["tarifa_centavos"])
        self.assertIn("transitModes=BUS", http.call_args.args[0])
        self.assertIn("maxDirectTime=0", http.call_args.args[0])
        self.assertNotIn("directModes=", http.call_args.args[0])

    def test_gps_tenta_busca_ampliada_quando_nao_acha_linha(self):
        from backend.src.transitous_api import consultar_transitous
        geom = {"points": "vww|k@fj__xAhk@io@", "precision": 6}
        dados = {"itineraries": [{"duration": 900, "legs": [
            {"mode": "SUBWAY", "duration": 900, "displayName": "Linha 2",
             "from": {"name": "Estação A"}, "to": {"name": "Estação B"},
             "legGeometry": geom}
        ]}]}
        with patch("backend.src.transitous_api._json_http",
                   side_effect=[{"itineraries": []}, dados]) as http:
            rota = consultar_transitous(Coordenadas(lat=-23.55, lon=-46.63),
                        Coordenadas(lat=-23.56, lon=-46.64), "ferroviario")
        self.assertEqual(http.call_count, 2)
        self.assertIn("radius=1000", http.call_args.args[0])
        self.assertIn("maxPreTransitTime=1800", http.call_args.args[0])
        self.assertIn("maxPostTransitTime=1800", http.call_args.args[0])
        self.assertTrue(rota["busca_ampliada"])
        self.assertIn("Busca ampliada", rota["aviso"])
        self.assertEqual(rota["trechos"][0]["modal"], "SUBWAY")

    def test_gps_sem_transporte_retorna_404_sem_inventar_linha(self):
        from backend.src.transitous_api import consultar_transitous
        with patch("backend.src.transitous_api._json_http",
                   return_value={"itineraries": []}) as http:
            with self.assertRaises(HTTPException) as e:
                consultar_transitous(Coordenadas(lat=-23.55, lon=-46.63),
                                    Coordenadas(lat=-23.56, lon=-46.64), "onibus")
        self.assertEqual(http.call_count, 2)
        self.assertEqual(e.exception.status_code, 404)

    def test_cores_oficiais_varginha_esmeralda_e_caminhada(self):
        from backend.src.transitous_api import identificar_linha, CORES_LINHAS
        linha, cor = identificar_linha({"mode": "SUBURBAN", "displayName": "METRÔ L9",
                                         "routeColor": "55AAAA"})
        self.assertEqual(linha, "Linha 9 – Esmeralda")
        self.assertEqual(cor, CORES_LINHAS[9][1])
        self.assertNotEqual(cor, "#5F6D7E")
        self.assertEqual(identificar_linha({"mode": "WALK", "routeColor": "008A72"}), (None, None))
        self.assertEqual(identificar_linha({"mode": "SUBWAY", "routeShortName": "L2"}), ("Linha 2 – Verde", CORES_LINHAS[2][1]))

    def test_onibus_prioriza_codigo_de_linha_para_embarque(self):
        from backend.src.transitous_api import identificar_linha
        nome, cor = identificar_linha({
            "mode": "BUS", "routeShortName": "875A-10",
            "displayName": "Ponto inicial - Terminal", "routeColor": "2468AC"
        })
        self.assertEqual(nome, "875A-10")
        self.assertEqual(cor, "#2468AC")

    def test_prioriza_alternativa_com_menos_caminhada(self):
        from backend.src.transitous_api import consultar_transitous
        geom = {"points": "vww|k@fj__xAhk@io@", "precision": 6}
        def viagem(tempo, caminhada):
            return {"duration": tempo * 60, "legs": [
                {"mode": "WALK", "distance": caminhada, "legGeometry": geom},
                {"mode": "SUBURBAN", "duration": 1200, "displayName": "METRO L9",
                 "legGeometry": geom, "from":{"name":"Varginha"}, "to":{"name":"Pinheiros"}}
            ]}
        with patch("backend.src.transitous_api._json_http", return_value={
            "itineraries": [viagem(55, 4000), viagem(65, 500)]
        }):
            rota = consultar_transitous(Coordenadas(lat=-23.55, lon=-46.63),
                         Coordenadas(lat=-23.56, lon=-46.64), "ferroviario")
        self.assertEqual(rota["tempo_min"], 65)
        self.assertEqual(rota["caminhada_m"], 500)
        self.assertFalse(rota["caminhada_longa"])
        self.assertEqual(rota["trechos"][1]["cor_linha"], "#008A72")

    def test_modo_ferroviario_nao_aceita_itinerario_so_onibus(self):
        from backend.src.transitous_api import consultar_transitous
        dados = {"itineraries":[{"duration":600,"legs":[
            {"mode":"BUS", "legGeometry":{"points":"vww|k@fj__xAhk@io@","precision":6}}
        ]}]}
        with patch("backend.src.transitous_api._json_http",return_value=dados):
            with self.assertRaises(HTTPException) as e:
                consultar_transitous(Coordenadas(lat=-23.55,lon=-46.63),
                                     Coordenadas(lat=-23.56,lon=-46.64),"ferroviario")
        self.assertEqual(e.exception.status_code,404)

    def test_caminhada_geojson(self):
        dados={"features":[{"geometry":{"coordinates":[[-46.63,-23.55],[-46.64,-23.56]]},
               "properties":{"summary":{"duration":900,"distance":1280}}}]}
        with patch.dict("os.environ",{"ORS_API_KEY":"chave-teste"}), patch("backend.src.transitous_api.consultar_transitous",side_effect=HTTPException(status_code=503,detail="off")), patch("backend.src.enderecos_api._json_http",return_value=dados):
            rota=rota_real(RotaRealPedido(origem=Coordenadas(lat=-23.55,lon=-46.63),
                 destino=Coordenadas(lat=-23.56,lon=-46.64),modal="ape"))
        self.assertEqual(rota["tempo_min"],15)
        self.assertEqual(rota["tarifa_centavos"],0)
        self.assertEqual(rota["seguranca"]["status"],"nao_verificada")
        self.assertEqual(rota["trajeto"][0],[-23.55,-46.63])

if __name__=="__main__":
    unittest.main()


class PrecisaoEnderecoTestes(unittest.TestCase):
    def test_numero_correspondente_primeiro_sem_vizinho_ou_rua_errada(self):
        from backend.src import enderecos_api as api
        def item(rua, numero=None, lon=-46.64):
            p = {"street": rua, "city": "São Paulo"}
            if numero is not None:
                p["housenumber"] = numero
            return {"properties": p, "geometry": {"coordinates": [lon,-23.55]}}
        features = [item("Rua Maracá"), item("Rua Maracá","271"),
                    item("Rua Outra","270"), item("Rua Maracá","270",-46.641),
                    item("Rua Maracá","270",-46.641)]
        with patch.object(api,"_json_http",return_value={"features":features}), patch.object(api.time,"sleep"):
            resultados = api._consultar_photon("R. Maraca, 270, São Paulo")
        self.assertEqual([p["precisao"] for p in resultados], ["numero_correspondente","referencia_aproximada"])
        self.assertEqual(resultados[0]["numero_encontrado"],"270")
        self.assertIsNone(resultados[1]["numero_encontrado"])
        self.assertNotIn("270",resultados[1]["nome"])

    def test_extracao_numero_nao_confunde_via_numerada_ou_cep(self):
        from backend.src.enderecos_api import _extrair_endereco_numerado as extrair
        for q in ("Rua 7", "Rua 7 de Setembro", "Linha 563", "12345-678", "Avenida Paulista, 01310-100"):
            self.assertIsNone(extrair(q), q)
        self.assertEqual(extrair("Rua 7 de Setembro, 45A, São Paulo"), ("rua 7 de setembro","45a"))
        self.assertEqual(extrair("Av. Paulista 1000"), ("avenida paulista","1000"))
        self.assertEqual(extrair("Rua Maracá nº 270"), ("rua maraca","270"))

    def test_payload_malformado_nao_quebra_api(self):
        from backend.src import enderecos_api as api
        with patch.object(api,"_json_http",return_value={"features":[None,{},{"properties":{},"geometry":{"coordinates":[False,True]}}]}), patch.object(api.time,"sleep"):
            self.assertEqual(api._consultar_photon("Rua Maracá"), [])
        with patch.object(api,"_json_http",return_value={"features":None}), patch.object(api.time,"sleep"):
            with self.assertRaises(HTTPException) as e:
                api._consultar_photon("Rua Maracá")
        self.assertEqual(e.exception.status_code,503)

    def test_catalogo_exato_quando_photon_retorna_vazio(self):
        from backend.src import enderecos_api as api
        _buscar_cache.cache_clear()
        self.addCleanup(_buscar_cache.cache_clear)
        with patch.object(api,"_consultar_photon",return_value=[]):
            self.assertEqual(sugestoes("Terminal Santo Amaro")["modo"],"catalogo_local")
            self.assertEqual(sugestoes("Terminal Santo Amaro 123")["resultados"],[])
