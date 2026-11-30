import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError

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
    """Carrega variáveis de ambiente e valida parâmetros obrigatórios."""
    load_dotenv()

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "sua_chave_aqui":
        raise ErroConfiguracao(
            "Credencial ausente: defina uma GEMINI_API_KEY válida no arquivo .env."
        )

    timeout_str = os.getenv("GEMINI_TIMEOUT_SEGUNDOS", "30").strip()
    try:
        timeout_segundos = int(timeout_str)
        if timeout_segundos <= 0:
            raise ValueError
    except ValueError as exc:
        raise ErroConfiguracao(
            "Configuração inválida: GEMINI_TIMEOUT_SEGUNDOS deve ser um número inteiro positivo."
        ) from exc

    return {
        "api_key": api_key,
        "timeout_ms": timeout_segundos * 1000,
        "modelos": MODELOS_DISPONIVEIS,
    }


# 2. CAPTURA DA ENTRADA
def capturar_entrada() -> str:
    """Lê o relato do usuário pelo terminal e impede o envio de entradas vazias."""
    relato = input("Descreva o problema relatado pelo usuário:\n> ")
    if not relato or not relato.strip():
        raise ValueError("Entrada inválida: o relato do problema não pode estar vazio.")
    return relato.strip()


# 3. PREPARAÇÃO DA SOLICITAÇÃO
def preparar_solicitacao(relato_usuario: str) -> str:
    """Monta o prompt estruturado para padronização do chamado técnico."""
    if not relato_usuario or not relato_usuario.strip():
        raise ValueError("Entrada inválida: o relato do problema não pode estar vazio.")

    return f"""
Atue como um analista de suporte técnico (Service Desk).
Analise o relato informal abaixo e converta-o em um chamado técnico estruturado em TEXTO PURO (sem formatação Markdown, sem asteriscos e sem hashtags) contendo obrigatoriamente estes 4 campos exatos:
- Título do Chamado: (curto e objetivo)
- Serviço/Equipamento Afetado: (sistema, rede, hardware ou software identificado)
- Resumo Padronizado: (descrição técnica clara do problema)
- Prioridade Sugerida: (Baixa, Média ou Alta, acompanhada de uma breve justificativa)

Relato do usuário: "{relato_usuario.strip()}"
""".strip()


# 4. CHAMADA AO MODELO
def chamar_modelo(config: dict, prompt: str, client: genai.Client | None = None) -> str:
    """Envia a solicitação ao Gemini com timeout e fallback entre modelos."""
    if client is None:
        client = genai.Client(
            api_key=config["api_key"],
            http_options=types.HttpOptions(timeout=config["timeout_ms"]),
        )

    ultimo_erro = None
    for modelo in config["modelos"]:
        try:
            response = client.models.generate_content(
                model=modelo,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.2),
            )
            return response.text if response and response.text else ""

        except APIError as erro_api:
            mensagem = str(erro_api)
            ultimo_erro = erro_api

            # Credencial inválida (400 / 401 / 403)
            if any(cod in mensagem for cod in ["400", "401", "403", "API_KEY_INVALID"]):
                raise ErroConfiguracao(
                    "Credencial inválida: a GEMINI_API_KEY foi recusada pelo serviço. Verifique a chave no .env."
                ) from erro_api

            # Indisponibilidade ou modelo fora do ar (503 / 404 / 429)
            if any(cod in mensagem for cod in ["503", "404", "429", "UNAVAILABLE"]):
                print(f"[Aviso] Modelo {modelo} temporariamente indisponível. Tentando alternativa...")
                time.sleep(1)
                continue

            raise ErroServicoLLM(
                "Falha de comunicação com o serviço de IA. Tente novamente em instantes."
            ) from erro_api

        except TimeoutError as erro_timeout:
            raise ErroServicoLLM(
                "Tempo limite excedido (timeout): o modelo demorou mais que o esperado para responder."
            ) from erro_timeout

        except Exception as erro_conexao:
            if "timeout" in str(erro_conexao).lower() or "timed out" in str(erro_conexao).lower():
                raise ErroServicoLLM(
                    "Tempo limite excedido (timeout): o servidor não respondeu dentro do prazo configurado."
                ) from erro_conexao
            raise ErroServicoLLM(
                f"Falha de comunicação de rede ao acessar o LLM: {type(erro_conexao).__name__}."
            ) from erro_conexao

    raise ErroServicoLLM(
        f"Serviço indisponível no momento: todos os modelos estão sobrecarregados ({ultimo_erro})."
    )


# 5. TRATAMENTO DA RESPOSTA
def tratar_resposta(resposta_bruta: str) -> str:
    """Limpa formatações indesejadas e valida se a resposta contém a estrutura esperada."""
    if not resposta_bruta or not resposta_bruta.strip():
        raise ErroRespostaLLM(
            "Resposta inválida: o modelo retornou uma mensagem vazia."
        )

    texto_limpo = resposta_bruta.replace("**", "").replace("*", "").strip()

    campos_faltantes = [campo for campo in CAMPOS_OBRIGATORIOS if campo not in texto_limpo]
    if campos_faltantes:
        raise ErroRespostaLLM(
            f"Resposta em formato inesperado: campos obrigatórios ausentes ({', '.join(campos_faltantes)})."
        )

    return texto_limpo


# 6. APRESENTAÇÃO DO RESULTADO
def apresentar_resultado(chamado_estruturado: str) -> None:
    """Exibe o chamado padronizado formatado no terminal."""
    print("-" * 55)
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
        print("\n[Operação cancelada pelo usuário.]")


if __name__ == "__main__":
    main()