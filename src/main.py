import logging
import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError

# Configuração de logs técnicos seguros (sem chaves, tokens ou dados pessoais)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("padronizador_chamados")

MODELOS_DISPONIVEIS = [
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.6-flash",
]

CAMPOS_OBRIGATORIOS = [
    "Título do Chamado:",
    "Serviço/Equipamento Afetado:",
    "Resumo Padronizado:",
    "Prioridade Sugerida:",
]


class ErroConfiguracao(Exception):
    """Erro relacionado à ausência ou invalidez de configurações/credenciais."""


class ErroServicoLLM(Exception):
    """Erro relacionado à comunicação, timeout ou indisponibilidade do LLM."""


class ErroRespostaLLM(Exception):
    """Erro relacionado a resposta vazia ou fora do formato esperado."""


# 1. CARREGAMENTO DA CONFIGURAÇÃO
def carregar_configuracao() -> dict:
    """Carrega variáveis de ambiente e valida parâmetros de acesso e geração."""
    load_dotenv()

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "sua_chave_aqui":
        logger.error("Falha na inicialização: variável GEMINI_API_KEY ausente ou padrão.")
        raise ErroConfiguracao(
            "Credencial ausente: defina uma GEMINI_API_KEY válida no arquivo .env."
        )

    try:
        timeout_segundos = int(os.getenv("GEMINI_TIMEOUT_SEGUNDOS", "30").strip())
        if timeout_segundos <= 0:
            raise ValueError
    except ValueError as exc:
        logger.error("Configuração inválida para GEMINI_TIMEOUT_SEGUNDOS.")
        raise ErroConfiguracao(
            "Configuração inválida: GEMINI_TIMEOUT_SEGUNDOS deve ser um número inteiro positivo."
        ) from exc

    try:
        temperature = float(os.getenv("GEMINI_TEMPERATURE", "0.2").strip())
        if not 0.0 <= temperature <= 2.0:
            raise ValueError
    except ValueError as exc:
        logger.error("Configuração inválida para GEMINI_TEMPERATURE.")
        raise ErroConfiguracao(
            "Configuração inválida: GEMINI_TEMPERATURE deve ser um número entre 0.0 e 2.0."
        ) from exc

    try:
        max_output_tokens = int(os.getenv("GEMINI_MAX_OUTPUT_TOKENS", "512").strip())
        if max_output_tokens <= 0:
            raise ValueError
    except ValueError as exc:
        logger.error("Configuração inválida para GEMINI_MAX_OUTPUT_TOKENS.")
        raise ErroConfiguracao(
            "Configuração inválida: GEMINI_MAX_OUTPUT_TOKENS deve ser um inteiro positivo."
        ) from exc

    system_instruction = os.getenv(
        "GEMINI_SYSTEM_INSTRUCTION",
        "Atue como um analista de suporte técnico (Service Desk) objetivo e padronizado.",
    ).strip()

    logger.info(
        "Configurações carregadas (timeout=%ss, temperature=%s, max_output_tokens=%s).",
        timeout_segundos,
        temperature,
        max_output_tokens,
    )

    return {
        "api_key": api_key,
        "timeout_ms": timeout_segundos * 1000,
        "temperature": temperature,
        "max_output_tokens": max_output_tokens,
        "system_instruction": system_instruction,
        "modelos": MODELOS_DISPONIVEIS,
    }


# 2. CAPTURA DA ENTRADA
def capturar_entrada() -> str:
    """Lê o relato do usuário pelo terminal e impede o envio de entradas vazias."""
    relato = input("Descreva o problema relatado pelo usuário:\n> ")
    if not relato or not relato.strip():
        logger.warning("Tentativa de envio com entrada vazia bloqueada.")
        raise ValueError("Entrada inválida: o relato do problema não pode estar vazio.")
    logger.info("Entrada recebida com sucesso (%d caracteres).", len(relato.strip()))
    return relato.strip()


# 3. PREPARAÇÃO DA SOLICITAÇÃO
def preparar_solicitacao(relato_usuario: str) -> str:
    """Monta o prompt estruturado para padronização do chamado técnico."""
    if not relato_usuario or not relato_usuario.strip():
        raise ValueError("Entrada inválida: o relato do problema não pode estar vazio.")

    return f"""
Analise o relato informal abaixo e converta-o em um chamado técnico estruturado em TEXTO PURO (sem formatação Markdown, sem asteriscos, sem hifens no início e sem hashtags).
Copie EXATAMENTE os 4 rótulos abaixo, preenchendo apenas o conteúdo após os dois pontos:

Título do Chamado: <título curto e objetivo>
Serviço/Equipamento Afetado: <sistema, rede, hardware ou software identificado>
Resumo Padronizado: <descrição técnica clara do problema>
Prioridade Sugerida: <Baixa, Média ou Alta, acompanhada de uma breve justificativa>

Relato do usuário: "{relato_usuario.strip()}"
""".strip()


# 4. CHAMADA AO MODELO
def chamar_modelo(config: dict, prompt: str, client: genai.Client | None = None) -> str:
    """Envia a solicitação ao Gemini aplicando parâmetros externos, timeout e fallback."""
    if client is None:
        client = genai.Client(
            api_key=config["api_key"],
            http_options=types.HttpOptions(timeout=config["timeout_ms"]),
        )

    geracao_config = types.GenerateContentConfig(
        temperature=config.get("temperature", 0.2),
        max_output_tokens=config.get("max_output_tokens", 512),
        system_instruction=config.get(
            "system_instruction",
            "Atue como um analista de suporte técnico (Service Desk).",
        ),
    )

    ultimo_erro = None
    for modelo in config["modelos"]:
        inicio = time.perf_counter()
        try:
            logger.info("Enviando solicitação para o modelo '%s'...", modelo)
            response = client.models.generate_content(
                model=modelo,
                contents=prompt,
                config=geracao_config,
            )
            duracao = time.perf_counter() - inicio
            logger.info("Resposta recebida de '%s' em %.2fs.", modelo, duracao)
            return response.text if response and response.text else ""

        except APIError as erro_api:
            mensagem = str(erro_api)
            ultimo_erro = erro_api

            if any(cod in mensagem for cod in ["400", "401", "403", "API_KEY_INVALID"]):
                logger.error("Falha de autenticação ao consultar o modelo '%s'.", modelo)
                raise ErroConfiguracao(
                    "Credencial inválida: a GEMINI_API_KEY foi recusada pelo serviço. Verifique a chave no .env."
                ) from erro_api

            if any(cod in mensagem for cod in ["503", "404", "429", "UNAVAILABLE"]):
                logger.warning("Modelo '%s' indisponível (%s). Acionando fallback...", modelo, mensagem[:40])
                time.sleep(1)
                continue

            logger.error("Erro inesperado da API no modelo '%s'.", modelo)
            raise ErroServicoLLM(
                "Falha de comunicação com o serviço de IA. Tente novamente em instantes."
            ) from erro_api

        except TimeoutError as erro_timeout:
            logger.error("Timeout atingido ao aguardar resposta do modelo '%s'.", modelo)
            raise ErroServicoLLM(
                "Tempo limite excedido (timeout): o modelo demorou mais que o esperado para responder."
            ) from erro_timeout

        except Exception as erro_conexao:
            if "timeout" in str(erro_conexao).lower() or "timed out" in str(erro_conexao).lower():
                logger.error("Timeout de rede ao consultar '%s'.", modelo)
                raise ErroServicoLLM(
                    "Tempo limite excedido (timeout): o servidor não respondeu dentro do prazo configurado."
                ) from erro_conexao
            logger.error("Falha de rede (%s) ao consultar '%s'.", type(erro_conexao).__name__, modelo)
            raise ErroServicoLLM(
                f"Falha de comunicação de rede ao acessar o LLM: {type(erro_conexao).__name__}."
            ) from erro_conexao

    logger.error("Todos os modelos da lista de fallback falharam.")
    raise ErroServicoLLM(
        f"Serviço indisponível no momento: todos os modelos estão sobrecarregados ({ultimo_erro})."
    )


# 5. TRATAMENTO DA RESPOSTA
def tratar_resposta(resposta_bruta: str) -> str:
    """Limpa formatações indesejadas e valida se a resposta contém a estrutura esperada."""
    if not resposta_bruta or not resposta_bruta.strip():
        logger.error("O modelo retornou uma resposta vazia.")
        raise ErroRespostaLLM(
            "Resposta inválida: o modelo retornou uma mensagem vazia."
        )

    texto_limpo = resposta_bruta.replace("**", "").replace("*", "").strip()

    # Normaliza variações comuns geradas por modelos leves no segundo rótulo
    for variacao in ("Equipamento Afetado:", "Serviço Afetado:", "Servico/Equipamento Afetado:"):
        if variacao in texto_limpo and "Serviço/Equipamento Afetado:" not in texto_limpo:
            texto_limpo = texto_limpo.replace(variacao, "Serviço/Equipamento Afetado:", 1)

    campos_faltantes = [campo for campo in CAMPOS_OBRIGATORIOS if campo not in texto_limpo]
    if campos_faltantes:
        logger.warning("Resposta rejeitada por ausência de campos obrigatórios.")
        raise ErroRespostaLLM(
            f"Resposta em formato inesperado: campos obrigatórios ausentes ({', '.join(campos_faltantes)})."
        )

    logger.info("Resposta validada e estruturada com sucesso.")
    return texto_limpo


# 6. APRESENTAÇÃO DO RESULTADO
def apresentar_resultado(chamado_estruturado: str) -> None:
    """Exibe o chamado padronizado formatado no terminal."""
    print("\n" + "-" * 55)
    print(chamado_estruturado)
    print("-" * 55)


def main() -> None:
    print("=== Padronizador Automático de Chamados (Service Desk) ===\n")
    try:
        config = carregar_configuracao()
        relato = capturar_entrada()
        prompt = preparar_solicitacao(relato)

        print("\nAnalisando e estruturando chamado...\n")
        resposta_bruta = chamar_modelo(config, prompt)
        chamado_final = tratar_resposta(resposta_bruta)
        apresentar_resultado(chamado_final)

    except ValueError as erro_entrada:
        print(f"\n[Aviso de Entrada]: {erro_entrada}")
    except ErroConfiguracao as erro_cfg:
        print(f"\n[Erro de Configuração/Credencial]: {erro_cfg}")
    except ErroServicoLLM as erro_srv:
        print(f"\n[Erro de Serviço/Comunicação]: {erro_srv}")
    except ErroRespostaLLM as erro_resp:
        print(f"\n[Erro no Processamento da Resposta]: {erro_resp}")
    except KeyboardInterrupt:
        logger.info("Execução interrompida pelo usuário.")
        print("\n[Operação cancelada pelo usuário.]")


if __name__ == "__main__":
    main()