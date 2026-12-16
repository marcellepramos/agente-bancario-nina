# Nina, agente bancário (fictício)

Chat no terminal com AWS Strands Agents e OpenAI (gpt-4o-mini). Conta única em `conta.json` (saldo inicial 1000.00).

## Instalação

```bat
pip install -r requirements.txt
```

## Configuração

Preencha o `.env` na raiz do projeto (ou copie o modelo: `copy .env.example .env`):

```
OPENAI_API_KEY=sua-chave
BANK_PIN=1234
NUMBER_ACCOUNT=sua-senha-de-confirmacao
```

Sem aspas e sem espaços nos valores. O `.env` está no `.gitignore` e não deve ser versionado.

| Variável | Para que serve |
|---|---|
| `OPENAI_API_KEY` | Chave da API da OpenAI |
| `BANK_PIN` | Exatamente 4 dígitos. Libera o programa, pedido uma vez ao abrir o chat, com 3 tentativas |
| `NUMBER_ACCOUNT` | Senha de confirmação, exigida em **cada** operação (saldo, extrato, depósito e saque), com 3 tentativas |

O programa recusa iniciar se `OPENAI_API_KEY` ou `NUMBER_ACCOUNT` estiverem vazias.

Variáveis já definidas no ambiente têm prioridade sobre o `.env`, porque `load_dotenv` não sobrescreve. Se um `set OPENAI_API_KEY=...` antigo estiver na janela do cmd, abra um cmd novo.

## Uso

```bat
python agente.py
```

Digite `sair` para encerrar. Testes: `pytest`.

## Regras aplicadas no código

- PIN de 4 dígitos ao abrir, e senha de confirmação em cada uma das 4 operações. As duas são digitadas com `getpass`, comparadas com `hmac.compare_digest` e nunca vão para a tela, o `log.txt`, o modelo ou `sessoes/`.
- Valores em `Decimal`: positivos, finitos, no máximo 2 casas decimais.
- Saque: máx. 500.00 por vez, 1000.00 por dia (recalculado do `conta.json`, não zera ao reiniciar) e nunca acima do saldo.
- Depósito: máx. 5000.00. Depósito e saque pedem confirmação `s`, mostrando operação, valor e saldo resultante.
- Máx. 3 chamadas de tool e 500 caracteres por mensagem.
- Operações registradas em `log.txt`. Conversa salva em `sessoes/`.
- Erro da API tratado com mensagem fixa, sem expor detalhes internos e sem encerrar o programa.
