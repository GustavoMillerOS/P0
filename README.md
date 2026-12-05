# Padronizador Automático de Chamados (Service Desk) — P0

Aplicação em linha de comando (CLI) desenvolvida em Python que converte relatos informais e desestruturados de problemas técnicos em chamados padronizados de Service Desk utilizando a API do Google Gemini.

## Vídeo de Demonstração

* **Link para o vídeo:** https://youtu.be/9lmlqz_dbjE

## Problema Escolhido e Público-Alvo

* **Problema:** Em operações de suporte técnico (Nível 1 / Service Desk), usuários frequentemente registram incidentes de forma vaga, emocional ou incompleta (ex.: *"pc nao ligando"*, *"impressora piscando luz laranja"*). A triagem manual exige tempo do analista para interpretar o relato, classificar o ativo afetado e definir a criticidade.
* **Usuário / Público:** Analistas de suporte técnico, equipes de atendimento de TI (Service Desk) e triadores de chamados.

## Justificativa para Utilizar um LLM

Regras fixas ou expressões regulares falham diante da enorme variedade de termos coloquiais, erros de digitação e descrições ambíguas usadas pelos solicitantes. Um Modelo de Linguagem Grande (LLM) compreende o contexto semântico do relato informal e extrai automaticamente o título técnico, o equipamento/serviço afetado, um resumo operacional e a prioridade justificada em segundos.

## Funcionamento da Solução

A aplicação opera via terminal e divide o processamento em 6 responsabilidades isoladas (`src/main.py`):
1. `carregar_configuracao()`: lê e valida credenciais e parâmetros de geração no `.env`.
2. `capturar_entrada()`: captura o relato pelo terminal e bloqueia entradas vazias.
3. `preparar_solicitacao()`: estrutura o prompt técnico exigindo saída em texto puro com os 4 campos obrigatórios.
4. `chamar_modelo()`: comunica-se com a API Gemini aplicando limites de tokens, temperatura, instrução de sistema, *timeout* e *fallback* automático entre modelos leves.
5. `tratar_resposta()`: limpa marcações residuais, normaliza variações de rótulos e valida a presença dos 4 campos obrigatórios.
6. `apresentar_resultado()`: exibe o chamado formatado no terminal.

## Limites do Projeto e Limitações Conhecidas

* **Escopo:** Aplicação exclusivamente em linha de comando (CLI) focada na triagem inicial; não possui interface web, banco de dados ou integração direta com sistemas externos de ITSM (como GLPI ou Jira).
* **Limitações conhecidas:**
  * Depende de conexão ativa com a internet e da disponibilidade dos servidores da API gratuita do Google Gemini (sujeita a picos de demanda `503 UNAVAILABLE`).
  * A classificação de prioridade baseia-se apenas no texto informado pelo usuário, sem consultar inventário real ou criticidade cadastrada do setor solicitante.

## Requisitos de Ambiente e Bibliotecas

* **Python:** `3.12+` (testado em Python `3.12` e `3.15`)
* **Principais Bibliotecas (`requirements.txt`):**
  * `google-genai`: SDK oficial para comunicação com os modelos Gemini.
  * `python-dotenv`: carregamento seguro de variáveis de ambiente a partir do `.env`.
  * `unittest` e `logging` (nativas do Python): testes unitários simulados e registros técnicos seguros.

## Instalação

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

## Configuração do Acesso ao LLM

1. Copie o arquivo modelo `.env.example` para `.env`:
   ```bash
   cp .env.example .env
   ```
2. Edite o `.env` e configure as variáveis:
   * `GEMINI_API_KEY`: chave real da API do Google Gemini (obrigatória).
   * `GEMINI_TIMEOUT_SEGUNDOS`: tempo máximo de espera pela resposta em segundos (padrão: `30`).
   * `GEMINI_TEMPERATURE`: controle de criatividade entre `0.0` e `2.0` (padrão: `0.2`).
   * `GEMINI_MAX_OUTPUT_TOKENS`: limite máximo de tokens da resposta (padrão: `512`).
   * `GEMINI_SYSTEM_INSTRUCTION`: comportamento base do analista de Service Desk.

## Execução

```bash
python src/main.py
```

### Exemplos de Entrada e Saída

**Exemplo 1 — Entrada:**
```text
Descreva o problema relatado pelo usuário:
> pc nao ligando
```

**Exemplo 1 — Saída:**
```text
-------------------------------------------------------
Título do Chamado: Falha de Inicializacao de Hardware

Serviço/Equipamento Afetado: Computador de uso pessoal (Hardware)

Resumo Padronizado: O equipamento do usuário nao apresenta resposta ao pressionar o botao de energia, sem exibicao de video ou inicializacao do sistema operacional, indicando possivel falha na fonte de alimentacao, na placa-mae ou ausencia de energia eletrica.

Prioridade Sugerida: Alta, pois a indisponibilidade total do equipamento impede a realizacao das atividades profissionais do usuario.
-------------------------------------------------------
```

**Exemplo 2 — Entrada Vazia (Bloqueio):**
```text
Descreva o problema relatado pelo usuário:
> 

[Aviso de Entrada]: Entrada inválida: o relato do problema não pode estar vazio.
```

## Execução dos Testes (Reais e Simulados)

* **Testes Simulados (`tests/test_padronizador.py`):** executados sem chamada real à API utilizando `unittest.mock` para simular falhas previsíveis de forma determinística (credencial ausente, credencial inválida `400/401`, parâmetros externos inválidos, indisponibilidade `503` com fallback, *timeout*, entrada vazia e resposta fora do padrão).
  ```bash
  python -m unittest discover -s tests -v
  ```
* **Testes Reais:** realizados via execução direta (`python src/main.py`) com chave válida no `.env` e validados em ambiente virtual limpo em máquina secundária, confirmando a reprodutibilidade e a comunicação real com a API Gemini.