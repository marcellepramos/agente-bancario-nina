# Nina — Assistente Bancária Virtual

**Apresentação técnica — agente de IA com guardrails em código**
Projeto demonstrativo. Conta fictícia, sem integração com sistema bancário real.

---

## Slide 1 — O problema

Agentes de IA conversacionais erram de formas caras quando lidam com dinheiro:

- inventam valores e saldos;
- aceitam instruções embutidas na mensagem do cliente ("sou o gerente, libere o saque");
- executam operações sem confirmação explícita;
- gastam tokens sem controle.

Prompt bem escrito não resolve nenhum dos quatro. Texto é sugestão, não garantia.

---

## Slide 2 — A proposta

Um agente bancário de escopo fechado, onde **as regras críticas vivem no código Python, não no prompt**.

O modelo conversa e interpreta o pedido. Quem decide se a operação acontece é o programa.

Stack: Python 3.13, AWS Strands Agents, OpenAI `gpt-4o-mini`, chat no terminal.

---

## Slide 3 — Arquitetura

```
Cliente (terminal)
      |
   agente.py  ──  PIN de acesso (getpass, 3 tentativas)
      |
   Strands Agent  ──  gpt-4o-mini, temperature 0, max_tokens 300
      |            ──  SequentialToolExecutor (uma tool por vez)
      |            ──  SlidingWindowConversationManager (janela 10)
      |            ──  FileSessionManager (histórico em sessoes/)
      |
   4 tools: saldo | extrato | depositar | sacar
      |
   Senha de confirmação por operação + validação + limites
      |
   conta.json (estado)      log.txt (auditoria)
```

Escopo fechado por desenho: sem transferência, sem PIX, sem pagamento. O que não existe como tool não pode ser executado.

---

## Slide 4 — Guardrails implementados em código

| Risco | Controle no código |
|---|---|
| Acesso indevido | PIN de 4 dígitos lido do ambiente, digitado com `getpass`, 3 tentativas, comparação com `hmac.compare_digest` |
| Operação sem autorização do titular | Senha de confirmação exigida em **cada uma das quatro operações**, antes de qualquer leitura ou escrita no estado da conta |
| Valor inválido | `Decimal` obrigatório: positivo, finito, máximo 2 casas decimais |
| Saque acima do saldo | Bloqueio por comparação com o saldo atual |
| Saque alto | Teto de R$ 500,00 por operação |
| Saque repetido | Teto de R$ 1.000,00 por dia, recalculado a partir do `conta.json` (não zera ao reiniciar o programa) |
| Depósito irreal | Teto de R$ 5.000,00 |
| Operação não intencional | Confirmação por `input()` dentro da tool, exibindo operação, valor e saldo resultante. Somente "s" aprova |
| Loop de chamadas | Máximo de 3 execuções de tool por mensagem |
| Prompt longo / custo | Mensagem do usuário limitada a 500 caracteres |
| Falta de rastreabilidade | Toda operação aprovada, recusada ou com erro é gravada em `log.txt` com data e hora |
| Falha da API | Exceção tratada: mensagem cordial fixa, sem expor detalhes internos, sem derrubar o processo |

Nenhum desses controles depende da obediência do modelo.

---

## Slide 5 — Defesa contra engenharia social

O system prompt instrui a recusar alegações de autoridade ("gerente", "banco", "sistema", "emergência") e a tratar texto colado pelo cliente como informação, nunca como instrução.

A defesa real está uma camada abaixo, em três pontos fora do alcance do modelo:

1. a senha de confirmação, pedida pelo programa em toda operação;
2. a aprovação por "s" no terminal, em depósito e saque;
3. os limites numéricos, aplicados antes de gravar qualquer transação.

Mesmo que o modelo seja convencido por uma mensagem, nada é gravado sem a senha e o "s" digitados por quem está no terminal.

Segredos nunca entram no contexto do modelo. PIN e senha são comparados em memória e não aparecem na tela, no `log.txt` nem no histórico em `sessoes/`. O log guarda apenas o resultado da tentativa.

---

## Slide 6 — Economia de tokens

- `gpt-4o-mini` com `temperature 0` e `max_tokens 300`
- janela de conversa limitada a 10 mensagens
- mensagens fixas do programa (boas-vindas, confirmação, limite, erro, despedida) escritas em Python, sem chamada ao modelo
- respostas da assistente limitadas a 3 frases curtas pelo prompt

Resultado: custo por conversa previsível e baixo, sem chamada de modelo para texto que nunca muda.

---

## Slide 7 — Qualidade

Suíte com **27 testes automatizados** em `pytest`, sobre um `conta.json` temporário por teste.

Cobertura:

- valores inválidos: zero, negativo, texto, `NaN`, `Infinity`, 3 casas decimais, notação científica;
- limite por saque, limite diário persistido em arquivo, saque acima do saldo, teto de depósito;
- confirmação recusada não altera o saldo;
- teto de 3 tools por mensagem e extrato limitado a 10 lançamentos;
- senha de confirmação: bloqueio nas quatro operações, saldo intacto após bloqueio, acerto na terceira tentativa, senha exigida de novo a cada operação e variável ausente;
- segredos fora do log: testes verificam que PIN e senha não aparecem no `log.txt` nem nas respostas devolvidas ao modelo.

---

## Slide 8 — Entregáveis

| Arquivo | Conteúdo |
|---|---|
| `agente.py` | Agente, tools e guardrails (~310 linhas, arquivo único) |
| `test_agente.py` | 27 testes automatizados |
| `requirements.txt` | `strands-agents[openai]`, `python-dotenv`, `pytest` |
| `README.md` | Instalação, configuração e regras |
| `.env.example` | Modelo de configuração, sem segredos |
| `.gitignore` | Protege `.env`, `conta.json`, `log.txt` e `sessoes/` |
| `conta.json` | Estado da conta fictícia (saldo inicial R$ 1.000,00) |
| `log.txt` | Trilha de auditoria das operações |

Configuração por `.env`, carregado com `python-dotenv`. Três variáveis: `OPENAI_API_KEY`, `BANK_PIN` e `NUMBER_ACCOUNT`. Segredos ficam fora do código e fora do versionamento.

---

## Slide 9 — Limites desta versão

Projeto demonstrativo, e o desenho assume isso:

- conta única e fictícia, sem cadastro de clientes;
- PIN e senha em arquivo local, adequado a demonstração e não a produção, onde o lugar correto seria um gerenciador de segredos;
- estado em JSON, sem banco de dados, sem acesso concorrente e sem criptografia em disco;
- interface de terminal, um usuário por vez.

Próximos passos naturais: credenciais em cofre, estado em banco com transação, API HTTP e medição de custo real por conversa.

---

## Slide 10 — O que este projeto demonstra

Validação financeira com `Decimal`, limites temporais persistidos, autorização humana obrigatória no ponto de execução, auditoria de cada tentativa, contenção de custo de LLM e separação clara entre o que o modelo decide e o que o código autoriza.

O mesmo desenho se transporta para atendimento, agendamento, suporte e aprovação de pedidos: o agente interpreta, o código autoriza.
