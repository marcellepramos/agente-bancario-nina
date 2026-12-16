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
```

Sem aspas nos valores. O `BANK_PIN` precisa ter exatamente 4 dígitos: é a senha que você digita ao abrir o chat, com 3 tentativas. O `.env` está no `.gitignore` e não deve ser versionado.

Variáveis já definidas no ambiente têm prioridade sobre o `.env`, então `set OPENAI_API_KEY=...` no cmd também funciona.

## Uso

```bat
python agente.py
```

Digite `sair` para encerrar. Testes: `pytest`.

## Regras aplicadas no código

- PIN de 4 dígitos (3 tentativas), nunca enviado ao modelo nem ao log.
- Saque: máx. 500.00 por vez, 1000.00 por dia (lido de `conta.json`) e nunca acima do saldo.
- Depósito: máx. 5000.00. Depósito e saque pedem confirmação `s`.
- Máx. 3 chamadas de tool e 500 caracteres por mensagem.
- Operações registradas em `log.txt`. Conversa salva em `sessoes/`.
