# Nina, agente bancário (fictício)

Agente de IA conversacional que roda no terminal e executa operações bancárias simples (saldo, extrato, depósito e saque) sobre uma conta fictícia. Feito com **AWS Strands Agents** e **OpenAI (`gpt-4o-mini`)**, na imersão "Agentes de IA no Mundo Real" (Café com Código), usando o Kiro.

> **Banco fictício, projeto didático.** Não use com dados ou dinheiro reais.

## A ideia central

**A IA interpreta o pedido; quem autoriza é o código.**

O modelo entende o que a pessoa quer e escolhe uma ferramenta, mas todas as regras que protegem a conta (senhas, limites, validação de valores, confirmação) são verificadas em Python. Um prompt malicioso pode enganar o modelo, mas não consegue ultrapassar uma regra que o modelo não controla. Por isso o agente também não tem ferramenta de transferência, PIX ou pagamento: só faz o que o escopo permite.

## Funcionalidades

- Consultar saldo e extrato (últimas 10 movimentações).
- Depositar e sacar, com confirmação explícita antes de executar.
- Persona "Nina", com respostas curtas e em português.
- Memória da conversa entre execuções (sessão em arquivo).

## Como funciona (arquitetura)

```
Usuário ─► agente.py (terminal)
             │
             ├─ PIN e senha de confirmação (getpass, só em Python)
             │
             └─► Strands Agent ─► OpenAI gpt-4o-mini
                    │
                    └─ tools: saldo · extrato · depositar · sacar
                          │
                          └─ validação, limites e confirmação (código) ─► conta.json + log.txt
```

| Componente | Escolha |
|---|---|
| Modelo | `gpt-4o-mini`, `temperature` 0, resposta de até 300 tokens |
| Contexto | `SlidingWindowConversationManager` (janela de 10 mensagens) |
| Memória | `FileSessionManager`, sessão `nina`, pasta `sessoes/` |
| Execução das tools | `SequentialToolExecutor` (uma por vez, no máximo 3 chamadas) |
| Dados | `conta.json` (conta única, saldo inicial 1000.00) |
| Auditoria | `log.txt` (operações aprovadas, recusadas e com erro) |

## Segurança: o que é aplicado no código

- **PIN de 4 dígitos** ao abrir o programa (3 tentativas; ao errar as 3, o programa encerra).
- **Senha de confirmação** exigida em **cada** operação, inclusive saldo e extrato (3 tentativas por operação).
- As duas senhas são digitadas com `getpass`, comparadas com `hmac.compare_digest` e **nunca vão para a tela, o `log.txt`, o modelo ou `sessoes/`**.
- Valores em `Decimal`: positivos, finitos, no máximo 2 casas decimais.
- **Saque:** até 500.00 por vez e 1000.00 por dia (recalculado a partir do `conta.json`, então não zera ao reiniciar) e nunca acima do saldo.
- **Depósito:** até 5000.00.
- Depósito e saque pedem confirmação `s`, mostrando a operação, o valor e o saldo resultante.
- Controle de custo e abuso: no máximo 3 chamadas de tool e 500 caracteres por mensagem.
- Erros da API tratados com mensagem fixa, sem expor detalhes internos e sem derrubar o programa.
- Segredos em `.env`, fora do Git (`.gitignore`).

## Como rodar

**Requisitos:** Python 3.10 ou superior (testado com 3.13) e uma **chave de API da OpenAI própria**. A API é paga por uso; com o `gpt-4o-mini` e respostas curtas, o custo de uso de demonstração é baixo.

```powershell
# 1. (recomendado) ambiente virtual
python -m venv .venv
.venv\Scripts\activate

# 2. dependências
pip install -r requirements.txt

# 3. configuração
copy .env.example .env
# abra o .env e preencha os valores (veja a tabela abaixo)

# 4. executar
python agente.py
```

Digite `sair` para encerrar.

### Variáveis do `.env`

```
OPENAI_API_KEY=sua-chave
BANK_PIN=1234
NUMBER_ACCOUNT=sua-senha-de-confirmacao
```

Sem aspas e sem espaços nos valores.

| Variável | Para que serve |
|---|---|
| `OPENAI_API_KEY` | Chave da API da OpenAI |
| `BANK_PIN` | Exatamente 4 dígitos. Libera o programa, pedido uma vez ao abrir o chat |
| `NUMBER_ACCOUNT` | Senha de confirmação, exigida em cada operação |

O programa recusa iniciar se `OPENAI_API_KEY` ou `NUMBER_ACCOUNT` estiverem vazias.

**Atenção:** variáveis já definidas no ambiente têm prioridade sobre o `.env` (`load_dotenv` não sobrescreve). Se uma chave antiga estiver fixada na janela do terminal, o programa a usa no lugar da do `.env`. No PowerShell, limpe com `Remove-Item Env:OPENAI_API_KEY`; no cmd, abra uma janela nova.

Os arquivos `conta.json`, `log.txt` e a pasta `sessoes/` são criados na primeira execução e ficam fora do Git.

## Testes

```powershell
python -m pytest -q
```

São **27 testes automatizados** das regras do código. Eles **não usam a API da OpenAI**, então rodam sem chave e sem custo.

## Estrutura

```
agente.py          # agente, tools, guardrails e chat no terminal
test_agente.py     # testes (pytest)
requirements.txt   # strands-agents[openai], python-dotenv, pytest
.env.example       # modelo das variáveis de ambiente
APRESENTACAO.md    # resumo do projeto para a apresentação
```

## Limitações conhecidas

- **Não há bloqueio acumulado de tentativas da senha de confirmação:** o contador reinicia a cada operação. O PIN, por outro lado, encerra o programa após 3 erros.
- Senhas guardadas em variáveis de ambiente em texto simples (sem hash), adequado só para uso local e didático.
- Conta única em arquivo JSON local, sem banco de dados, sem controle de concorrência e sem autenticação real de múltiplos usuários.
- Os testes cobrem as regras do código, mas não há uma suíte automatizada de **injeção de prompt** contra o modelo real.
- O log é um arquivo de texto simples, sem formato estruturado nem métricas.

## Melhorias futuras

Em ordem de prioridade:

1. **Bloqueio acumulado de tentativas** da senha de confirmação (contador por sessão, com travamento temporário), alinhado ao que já existe no PIN.
2. **Guardar senhas como hash com salt** (por exemplo, `bcrypt` ou `scrypt`) em vez de texto simples.
3. **Suíte de testes adversariais**: injeção de prompt, pedidos fora do escopo, valores extremos e tentativas de contornar a confirmação, rodando contra o modelo, com o resultado registrado.
4. **Integração contínua** (GitHub Actions) rodando `pytest` a cada commit.
5. **Persistência mais robusta:** SQLite com transações no lugar do JSON, evitando corrupção e disputa de escrita.
6. **Observabilidade:** logs estruturados (JSON), métricas de tokens e custo por sessão, e um teto de custo por execução (circuit breaker).
7. **Dados sensíveis no log:** mascarar valores e identificadores antes de gravar.
8. **Modelo configurável:** trocar o provedor (por exemplo, outro modelo via Strands) sem alterar as regras de negócio.
9. **Empacotamento:** `Dockerfile`, formatação e análise estática (`ruff`) e tipagem (`mypy`).
10. **Se um dia houver transferência ou PIX:** lista de destinatários autorizados, limites próprios e aprovação humana em cada envio.
