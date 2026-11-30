# Padronizador Automático de Chamados (Service Desk) — P0

Aplicação em linha de comando (CLI) desenvolvida em Python que converte relatos informais de problemas técnicos em chamados estruturados de Service Desk utilizando a API do Google Gemini.

## Arquitetura do Código (`src/main.py`)

O fluxo foi dividido em funções com responsabilidades isoladas:
1. `carregar_configuracao()`: lê e valida as variáveis de ambiente (`.env`).
2. `capturar_entrada()`: captura o relato pelo terminal e bloqueia entradas vazias.
3. `preparar_solicitacao()`: estrutura o prompt técnico de Service Desk.
4. `chamar_modelo()`: comunica-se com a API Gemini com suporte a *timeout* e *fallback* entre modelos.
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

4. Configure suas credenciais:
   * Copie o arquivo `.env.example` para `.env`.
   * Insira sua chave real da API do Google Gemini em `GEMINI_API_KEY`.

## Execução

```bash
python src/main.py
```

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

* **Testes Simulados (`tests/test_padronizador.py`):** utilizam `unittest.mock` para simular falhas previsíveis sem depender de instabilidades externas, validando credencial ausente, credencial inválida (`400/401`), indisponibilidade do LLM (`503`), *timeout*, entrada vazia e resposta fora do padrão.
  ```bash
  python -m unittest discover -s tests -v
  ```
* **Testes Reais:** realizados via execução direta (`python src/main.py`) com chave válida no `.env`, validando a comunicação real com os modelos Gemini e o tratamento de credencial inválida ao alterar temporariamente a chave local.