# Aula 1 · Do LLM ao agente

<p class="sub">Resumo da aula 1 de 6 · Rafael Freire · os comandos rodam no repositório da aula (<code>make help</code>)</p>

> **A ideia da aula:** o modelo é uma função. Entra texto, sai texto. Tudo o que você conhece como "a inteligência artificial" é programa em volta dele.

## Experimento 1 · O modelo sem internet

**Chamado da Sandra (segurança):** dá para rodar IA em uma rede isolada?

```
ollama run qwen3.5:4b-q4_K_M --verbose "In two sentences: why would a security team ..."
python3 exp1-next-token/next.py "The firewall blocked the"
```

- Com o Wi-Fi desligado, o ping não sai e o chat da web não carrega. O modelo de 3,3 GB no disco responde, com **0 conexões para fora**.
- A pergunta com a resposta: quase **100 tokens** (30 de entrada).
- O `next.py` mostra a chance de cada próximo pedaço: `connection` 13%, `request` 9%, `traffic` 6%. Depois `to` 32%, `the` 58%... e sai "The firewall blocked the connection to the server."
- Na linha de log `[UFW`, ele aposta em `BLOCK` com 72%. Ninguém escreveu essa regra: ele viu log o bastante no treino.

**Conceitos:** próximo token e chance · temperatura (no uso normal ele sorteia entre os primeiros; por isso a mesma pergunta muda de resposta) · parâmetros (uns 4 bilhões de números) e rede neural · treino uma vez só, com data de corte, como firmware gravado na fábrica · o chat como roteiro `SYSTEM / USER / ASSISTANT` (prompt de sistema) · modelo aberto, LLM × SLM · prompt e token · provável não é verdadeiro.

## Experimento 2 · O tokenizador come o log

**Chamado do Vlad (redes):** 2 GB de log de firewall, e a IA engasgou.

```
make exp2         # count.py e count_a.py
make exp2-log     # gen_log.py 400 e measure_log.py
```

| Amostra | Caracteres | Tokens (modelo local) | Caracteres por token |
|---|---|---|---|
| The firewall blocked the connection. | 36 | 6 | 6,0 |
| Linha de syslog de firewall | 178 | 116 | 1,5 |
| IPv6 `2001:db8:85a3::8a2e:370:7334` | 28 | 26 | 1,1 |
| SHA-256 | 64 | 54 | 1,2 |

- **Contar letras falha:** "quantos 'a' tem neste hash?" Em 5 rodadas: 4, 2, 2, 0, 3. Em 20, acertou 3 (o certo é 3). Ele vê pedaços como `acf` e `eda`, e não letras.
- **A conta do Vlad:** 117 tokens por linha de log. 2 GB ≈ 1,45 bilhão de tokens ≈ 5.531 leituras da janela de 256 mil tokens.

**Conceitos:** token e tokenizador · tudo é contado em token (limite, preço, tempo) · log, IPv6 e hash rendem 4 a 5 vezes menos que texto comum.

## Experimento 3 · O modelo não lembra de você

**Chamado da Débora (desenvolvimento):** passou as regras no começo da conversa, e o assistente esqueceu.

```
sh exp3-history/1-tell.sh     # "My name is Debora ... Reply ok."   -> ok              (30 tokens)
sh exp3-history/2-ask.sh      # "What is my name?"                  -> não sabe        (17 tokens)
sh exp3-history/3-history.sh  # histórico + pergunta                -> Your name is Debora. (46 tokens)
python3 exp3-history/turns.py        # 20 voltas, janela inteira
python3 exp3-history/turns.py 512    # 20 voltas, janela de 512 tokens
```

- Cada chamada é **sem estado**. O chat parece lembrar porque reenvia o histórico: a entrada sobe de 17 para 46 tokens.
- Em 20 perguntas curtas, a entrada vai de **37 para 1.115 tokens**.
- Regra na volta 1: manutenção "Sunday at 03:00". Na volta 20, com a janela inteira: **"Sunday at 03:00"**. Com a janela de 512: o Ollama corta as mensagens mais antigas, a regra sai, e a resposta vira **"Friday, October 25th"**, inventada e dita com segurança.

**Conceitos:** sem estado (como o HTTP, o cookie vai em cada requisição) · histórico · janela de contexto · corte (Ollama) e compactação (ferramentas de agente) · alucinação · memória é arquivo (`AGENTS.md`), colocado no topo do roteiro a cada sessão.

## Experimento 4 · A mesma tarefa em três degraus

**Tarefa:** o certificado TLS do servidor do lab vence nos próximos 30 dias?

```
make exp4-up      # certificado de 12 dias + nginx em 127.0.0.1:8443
make exp4-agent   # regras do agente: só openssl, echo e date
make exp4-check   # o mesmo comando, à mão
```

| Degrau | O que fez | Resultado |
|---|---|---|
| Chat na web | Explicou como conferir com `openssl` | Não tocou no servidor; tokens invisíveis |
| Agente no terminal | Rodou `openssl s_client ... -checkend 2592000` | Vence em 20/12, **12 dias**; notou que é autoassinado; ≈ **150 mil tokens** em 2 idas ao modelo, para uma pergunta de uns 20 |
| Agente que trabalha sozinho | Recusou o `localhost` (roda em outro ambiente), leu o arquivo do certificado | Os mesmos 12 dias; conferência agendada toda segunda |

**A escada:** LLM (o modelo) → harness (o programa em volta: ferramentas, contexto, ciclo) → framework (biblioteca para construir o seu harness) → agente (modelo + ferramentas + instruções + objetivo) → agêntico (grau de autonomia).

**Chamada de ferramenta:** o modelo escreve um pedido ("quero rodar este comando"), o harness roda e devolve a saída como uma fala nova, e o modelo responde na segunda ida. Ciclo do agente: juntar contexto, agir, conferir, repetir.

## Desafio

Fazer o modelo local lembrar **três fatos** montando o histórico, **sem repetir os fatos na pergunta**: o host `portal.loopback.lab`, a porta TLS `8443` e a manutenção no domingo às 03:00. Edite `build_messages()` em `challenge/solution.py` e rode `make check`. O teste confere que o histórico tem mensagens anteriores, que a pergunta final não repete os fatos e que a resposta traz os três.

<!-- QUIZ -->
