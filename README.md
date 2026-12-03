# Padronizador Automático de Chamados (Service Desk) — P0

Aplicação em linha de comando (CLI) desenvolvida em Python que converte relatos informais de problemas técnicos em chamados estruturados de Service Desk utilizando a API do Google Gemini.

## Requisitos de Ambiente e Bibliotecas

* **Python:** `3.15` (compatível com Python `3.11+`)
* **Principais Bibliotecas (`requirements.txt`):**
  * `google-genai`: cliente oficial para comunicação com os modelos Gemini.
  * `python-dotenv`: carregamento seguro de variáveis de ambiente a partir do arquivo `.env`.
  * `unittest` e `logging` (nativas do Python): execução de testes simulados e registros técnicos seguros.

## Arquitetura do Código (`src/main.py`)

O fluxo está dividido em 6 responsabilidades isoladas:
1. `carregar_configuracao()`: lê e valida credenciais e parâmetros de geração no `.env`.
2. `capturar_entrada()`: captura o relato pelo terminal e bloqueia entradas vazias.
3. `preparar_solicitacao()`: estrutura o prompt técnico de Service Desk.
4. `chamar_modelo()`: comunica-se com a API Gemini aplicando limites de tokens, temperatura, instrução de sistema, *timeout* e *fallback* entre modelos.
5. `tratar_resposta()`: limpa formatações residuais e valida a presença dos campos obrigatórios.
6. `apresentar_resultado()`: exibe o chamado formatado ao usuário.

## Instalação e Configuração

1. Clone o repositório e acesse a pasta do projeto:
   ```bash
   git clone [https://github.com/GustavoMillerOS/P0.git](https://github.com/GustavoMillerOS/P0.git)
   cd P0
   ```

2. Crie e ative o ambiente virtual:
   ```bash
   python -m venv .venv
   # Windows (PowerShell):
   .venv\Scripts\Activate.ps1
   # Linux/macOS:
   source .venv/bin/activate
   ```

3. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

4. Configure o arquivo `.env` a partir do `.env.example`:
   * `GEMINI_API_KEY`: sua chave real da API do Google Gemini (obrigatória).
   * `GEMINI_TIMEOUT_SEGUNDOS`: tempo máximo de espera pela resposta em segundos (padrão: `30`).
   * `GEMINI_TEMPERATURE`: controle de criatividade da geração entre `0.0` e `2.0` (padrão: `0.2`).
   * `GEMINI_MAX_OUTPUT_TOKENS`: limite máximo de tokens da resposta gerada (padrão: `512`).
   * `GEMINI_SYSTEM_INSTRUCTION`: comportamento base do assistente de Service Desk.

## Execução e Logs

```bash
python src/main.py
```

Durante a execução, registros técnicos (`INFO`, `WARNING`, `ERROR`) são exibidos via módulo `logging` contendo apenas métricas operacionais (modelo acionado, tempo de resposta, fallbacks e falhas), sem expor chaves de API ou conteúdo sensível do usuário.

### Exemplo de Entrada e Saída

**Entrada:**
```text
Descreva o problema relatado pelo usuário:
> minha impressora nao quer imprimir nada desde cedo e fica piscando uma luz laranja
```

**Saída:**
```text
-------------------------------------------------------
- Título do Chamado: Falha de Impressão e Alerta de Hardware na Impressora
- Serviço/Equipamento Afetado: Hardware (Impressora local/de rede)
- Resumo Padronizado: O usuário relata inoperância na impressão acompanhada de LED laranja piscando no equipamento, indicando possível atolamento de papel, falta de suprimentos (toner/tinta) ou erro interno de hardware.
- Prioridade Sugerida: Média - Impacta a emissão de documentos físicos do usuário, mas não paralisa os demais sistemas corporativos.
-------------------------------------------------------
```

## Testes (Reais vs. Simulados)

* **Testes Simulados (`tests/test_padronizador.py`):** executados sem chamada real à API utilizando `unittest.mock`, validando credencial ausente, credencial inválida (`400/401`), parâmetros externos (tokens, temperatura, instrução de sistema), indisponibilidade do LLM (`503`), *timeout*, entrada vazia e resposta fora do padrão.
  ```bash
  python -m unittest discover -s tests -v
  ```
* **Testes Reais:** realizados via execução direta (`python src/main.py`) com chave válida no `.env`.

## Validação em Ambiente Limpo

A reprodutibilidade da entrega foi validada em um ambiente virtual zerado (`.venv_validacao`) seguindo exclusivamente as etapas de instalação e configuração deste README. Todas as dependências foram instaladas sem conflitos via `requirements.txt`, os 9 testes automatizados passaram integralmente e a execução ponta a ponta gerou o chamado padronizado conforme esperado.