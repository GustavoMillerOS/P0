import os
import sys
import unittest
from unittest.mock import MagicMock, patch
from google.genai.errors import APIError

# Adiciona a pasta src ao caminho de importação
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from main import (
    ErroConfiguracao,
    ErroRespostaLLM,
    ErroServicoLLM,
    carregar_configuracao,
    chamar_modelo,
    preparar_solicitacao,
    tratar_resposta,
)


class TestPadronizadorChamadosSimulado(unittest.TestCase):
    """Testes unitários simulados (mocks) para validar tratamento de erros e regras de negócio."""

    @patch("main.load_dotenv")
    @patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=True)
    def test_credencial_ausente(self, mock_dotenv):
        """Deve falhar de forma controlada quando GEMINI_API_KEY estiver ausente."""
        with self.assertRaises(ErroConfiguracao) as contexto:
            carregar_configuracao()
        self.assertIn("Credencial ausente", str(contexto.exception))

    @patch("main.load_dotenv")
    @patch.dict(
        os.environ,
        {
            "GEMINI_API_KEY": "chave_teste_123",
            "GEMINI_TIMEOUT_SEGUNDOS": "45",
            "GEMINI_TEMPERATURE": "0.5",
            "GEMINI_MAX_OUTPUT_TOKENS": "1024",
            "GEMINI_SYSTEM_INSTRUCTION": "Comportamento customizado",
        },
        clear=True,
    )
    def test_carregamento_parametros_externos(self, mock_dotenv):
        """Deve carregar limites de tokens, temperatura e comportamento do ambiente."""
        cfg = carregar_configuracao()
        self.assertEqual(cfg["timeout_ms"], 45000)
        self.assertEqual(cfg["temperature"], 0.5)
        self.assertEqual(cfg["max_output_tokens"], 1024)
        self.assertEqual(cfg["system_instruction"], "Comportamento customizado")

    @patch("main.load_dotenv")
    @patch.dict(
        os.environ,
        {"GEMINI_API_KEY": "chave_teste_123", "GEMINI_TEMPERATURE": "5.0"},
        clear=True,
    )
    def test_temperatura_invalida(self, mock_dotenv):
        """Deve rejeitar temperatura fora do intervalo permitido (0.0 a 2.0)."""
        with self.assertRaises(ErroConfiguracao):
            carregar_configuracao()

    def test_credencial_invalida_simulada(self):
        """Deve reconhecer erro 400/401 de chave inválida e exibir mensagem compreensível."""
        cliente_falso = MagicMock()
        cliente_falso.models.generate_content.side_effect = APIError(
            400, {"error": {"message": "API_KEY_INVALID"}}
        )
        config = {
            "api_key": "chave_invalida",
            "timeout_ms": 5000,
            "modelos": ["gemini-3.5-flash-lite"],
        }

        with self.assertRaises(ErroConfiguracao) as contexto:
            chamar_modelo(config, "teste", client=cliente_falso)
        self.assertIn("Credencial inválida", str(contexto.exception))

    def test_indisponibilidade_llm_simulada(self):
        """Deve percorrer o fallback e avisar quando todos os modelos retornarem 503."""
        cliente_falso = MagicMock()
        cliente_falso.models.generate_content.side_effect = APIError(
            503, {"error": {"message": "503 UNAVAILABLE"}}
        )
        config = {
            "api_key": "fake",
            "timeout_ms": 5000,
            "modelos": ["modelo-1", "modelo-2"],
        }

        with self.assertRaises(ErroServicoLLM) as contexto:
            chamar_modelo(config, "teste", client=cliente_falso)
        self.assertIn("Serviço indisponível", str(contexto.exception))

    def test_timeout_simulado(self):
        """Deve capturar TimeoutError e retornar mensagem amigável."""
        cliente_falso = MagicMock()
        cliente_falso.models.generate_content.side_effect = TimeoutError("Read timed out")
        config = {
            "api_key": "fake",
            "timeout_ms": 1000,
            "modelos": ["gemini-3.5-flash-lite"],
        }

        with self.assertRaises(ErroServicoLLM) as contexto:
            chamar_modelo(config, "teste", client=cliente_falso)
        self.assertIn("Tempo limite excedido", str(contexto.exception))

    def test_entrada_vazia(self):
        """Deve impedir preparação de solicitação com texto vazio."""
        with self.assertRaises(ValueError):
            preparar_solicitacao("   ")

    def test_resposta_vazia_ou_inesperada(self):
        """Deve rejeitar resposta vazia ou sem os campos obrigatórios do chamado."""
        with self.assertRaises(ErroRespostaLLM):
            tratar_resposta("")

        with self.assertRaises(ErroRespostaLLM):
            tratar_resposta("Olá, tudo bem? Como posso ajudar?")

    def test_tratar_resposta_valida(self):
        """Deve limpar asteriscos e validar resposta estruturada corretamente."""
        bruta = """
        - **Título do Chamado:** Falha de rede
        - **Serviço/Equipamento Afetado:** Rede Wi-Fi
        - **Resumo Padronizado:** Estação sem acesso à internet.
        - **Prioridade Sugerida:** Alta - Usuário sem conexão para sistemas internos.
        """
        resultado = tratar_resposta(bruta)
        self.assertNotIn("*", resultado)
        self.assertIn("Título do Chamado: Falha de rede", resultado)


if __name__ == "__main__":
    unittest.main()