# Relatório de Execução — Projeto P0

## 1. Evolução por Nível

* **Nível Básico (`p0-basico`):** Implementação do fluxo inicial funcional em Python no terminal (`src/main.py`), capturando o relato do usuário, enviando o prompt ao Google Gemini via SDK `google-genai`, carregando a chave de API pelo `.env` e exibindo o chamado padronizado sem asteriscos.
* **Nível Intermediário (`p0-intermediario`):** Refatoração completa separando o código em 6 funções com responsabilidade única (`carregar_configuracao`, `capturar_entrada`, `preparar_solicitacao`, `chamar_modelo`, `tratar_resposta` e `apresentar_resultado`), adição de tratamento controlado para credencial ausente/inválida, *timeout*, indisponibilidade (`503`) e respostas inválidas, além da criação de testes unitários simulados em `tests/test_padronizador.py`.
* **Nível Avançado (`p0-avancado`):** Externalização dos parâmetros de geração do LLM (`GEMINI_TEMPERATURE`, `GEMINI_MAX_OUTPUT_TOKENS`, `GEMINI_SYSTEM_INSTRUCTION`, `GEMINI_TIMEOUT_SEGUNDOS`) no `.env`, inclusão de registros técnicos seguros via módulo `logging` (sem expor chaves ou dados do usuário), ampliação dos testes automatizados e validação da reprodutibilidade em um ambiente virtual limpo.

## 2. Decisões Principais

1. **Uso de Fallback Automático entre Modelos Leves (`flash-lite`)**
   * **Decisão tomada:** Configurar uma lista sequencial de modelos leves (`gemini-3.5-flash-lite`, `gemini-2.5-flash-lite`, `gemini-3.1-flash-lite`, `gemini-3.6-flash`) com alternância automática diante de erros `503`.
   * **Alternativa considerada:** Fixar um único modelo padrão (`gemini-3.8-flash`).
   * **Justificativa:** Modelos principais sofrem picos frequentes de congestionamento no tier gratuito; o fallback garante resiliência e resposta rápida ao usuário final.

2. **Execução Local via CLI com API Gemini em vez de Container Web no Portal Devel**
   * **Decisão tomada:** Manter a aplicação executando localmente em linha de comando (`src/main.py`) integrada à API Gemini.
   * **Alternativa considerada:** Empacotar o projeto em imagem Docker com interface web Gradio para o portal Devel.
   * **Justificativa:** O enunciado oficial do P0 especifica entrada via terminal, execução local e proíbe interfaces web, tornando a CLI em Python a aderência mais fiel aos requisitos.

3. **Saída em Texto Puro com Sanitização Pós-Resposta**
   * **Decisão tomada:** Instruir o modelo explicitamente a responder em texto puro e aplicar limpeza de marcações Markdown (`*` e `**`) na função `tratar_resposta()`.
   * **Alternativa considerada:** Exibir a resposta bruta do LLM diretamente no terminal.
   * **Justificativa:** Terminais padrão não renderizam Markdown, e a limpeza assegura leitura profissional e validação exata dos 4 campos obrigatórios.

4. **Testes Unitários com `unittest.mock`**
   * **Decisão tomada:** Criar uma suíte de 9 testes automatizados simulando falhas de rede, credenciais e formato de resposta sem consumir cota real da API.
   * **Alternativa considerada:** Realizar apenas testes manuais no terminal.
   * **Justificativa:** Permite validar cenários determinísticos (como *timeout* e erro `401/400`) a qualquer momento e em qualquer máquina sem depender da rede.

## 3. Testes e Resultados

| Teste | Entrada ou Situação | Resultado Esperado | Resultado Obtido |
| :--- | :--- | :--- | :--- |
| **Fluxo Real (Sucesso)** | `"pc nao ligando"` com chave válida no `.env` | Chamado estruturado com Título, Equipamento, Resumo e Prioridade em texto puro | Chamado gerado corretamente em ~2s sem marcações Markdown |
| **Entrada Vazia (Falha)** | String vazia `""` ou espaços `"   "` | Bloqueio imediato antes da chamada ao LLM com aviso claro | Exibido `[Aviso de Entrada]: Entrada inválida...` |
| **Credencial Ausente (Simulado)** | `GEMINI_API_KEY=""` no ambiente | Encerramento controlado indicando ausência da chave | `ErroConfiguracao` capturada (`Credencial ausente`) |
| **Credencial Inválida (Simulado)** | API retorna erro `400 API_KEY_INVALID` | Mensagem amigável orientando verificar o `.env` | `ErroConfiguracao` capturada (`Credencial inválida`) |
| **Indisponibilidade 503 (Simulado)** | Todos os modelos retornam `503 UNAVAILABLE` | Tentativa de fallback nos modelos e aviso de indisponibilidade | Fallback acionado e `ErroServicoLLM` exibida |
| **Timeout de Rede (Simulado)** | `TimeoutError` durante chamada ao modelo | Encerramento controlado informando tempo limite excedido | `ErroServicoLLM` capturada (`Tempo limite excedido`) |
| **Resposta Inesperada (Simulado)** | Resposta vazia ou sem os 4 campos obrigatórios | Rejeição da saída antes da exibição ao usuário | `ErroRespostaLLM` capturada com lista de campos ausentes |
| **Ambiente Limpo (Reprodutibilidade)** | Instalação do zero em `.venv_validacao` via `requirements.txt` | Instalação sem conflitos, 9 testes aprovados e CLI funcional | Todos os 9 testes passaram e execução real concluída |

## 4. Falhas e Limitações

* **Indisponibilidade temporária da API (`503 UNAVAILABLE`):** Durante o desenvolvimento inicial, o modelo `gemini-3.8-flash` retornou erro `503` por alta demanda. Identificado pelos logs de erro da SDK, foi tratado listando os modelos disponíveis na conta e implementando fallback automático para variantes `flash-lite`.
* **Exposição acidental de chave no `.env.example`:** Ao preparar o commit do nível básico, a chave foi colada no `.env.example` e bloqueada pelo *GitHub Push Protection*. O problema foi corrigido substituindo o valor por placeholder e reescrevendo o commit com `git commit --amend`.
* **Formatação Markdown residual no terminal:** Nas primeiras execuções, o modelo retornava asteriscos (`**`) que poluíam a leitura no PowerShell. Corrigido ajustando o prompt para texto puro e adicionando sanitização na etapa `tratar_resposta()`.

## 5. Uso de IA no Desenvolvimento

* **Ferramenta utilizada:** Google Gemini (assistente de desenvolvimento).
* **Tarefa delegada:** Apoio na refatoração modular das 6 responsabilidades, estruturação dos testes simulados com `unittest.mock`, diagnóstico de erros da SDK `google-genai` (`503 UNAVAILABLE`) e revisão da documentação técnica.
* **Resultado aproveitado:** Estrutura de exceções customizadas (`ErroConfiguracao`, `ErroServicoLLM`, `ErroRespostaLLM`), mecanismo de fallback entre modelos e casos de teste automatizados.
* **Correções e alterações realizadas:** Ajuste do prompt para eliminar asteriscos no terminal, correção de caminho de importação na pasta `tests/` e adequação dos comandos Git para o ambiente Windows/PowerShell.
* **Forma de verificação:** Execução dos 9 testes automatizados (`python -m unittest discover -s tests -v`), testes manuais no terminal com entradas válidas e inválidas e validação completa em um ambiente virtual limpo (`.venv_validacao`).

## 6. Reflexão Final

* **Principal aprendizado:** A importância de separar responsabilidades e externalizar configurações para transformar um script simples em uma aplicação resiliente, segura e reproduzível por terceiros.
* **Competência mais desenvolvida:** Tratamento estruturado de falhas em integrações com APIs de IA e criação de testes unitários simulados (*mocks*) para cenários de erro sem depender de chamadas reais.
* **Aspecto que ainda precisa ser aprimorado:** Evoluir a saída textual para validação estrita via esquemas estruturados (JSON Schema / Pydantic) e integrar persistência em banco de dados ou API REST para uso direto em sistemas de chamados reais.