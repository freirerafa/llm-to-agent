![Aula 1 de 6 · Do LLM ao agente](../docs/assets/img/banner-lesson-01-pt.png)

# Aula 1 · Do LLM ao agente

**Português** · [English](README.en.md) · [Español](README.es.md) · [Todas as aulas](../README.md)

Página da aula: **https://freirerafa.github.io/llm-to-agent/pt/**

Vídeo da aula: **https://www.youtube.com/watch?v=mL4p7oDi4EU**

Repositório da aula 1 de 6, gratuita, para quem trabalha com redes, segurança ou desenvolvimento e está começando em inteligência artificial. O vídeo mostra quatro experimentos rodando em um notebook. Aqui você roda os mesmos quatro na sua máquina, faz o desafio e revisa com o quiz.

| | O que acontece | Comando |
|---|---|---|
| Experimento 1 | Um modelo pequeno responde sem internet, e você vê a chance de cada próximo pedaço de texto | `make exp1` |
| Experimento 2 | O tokenizador corta texto comum, log, IPv6 e hash, e o modelo erra ao contar letras | `make exp2` |
| Experimento 3 | O modelo não lembra de você: três chamadas, o histórico e a janela que enche | `make exp3` |
| Experimento 4 | A mesma tarefa (o certificado vence em 30 dias?) no chat, no agente no terminal e no agente que trabalha sozinho | `make exp4-up` |
| Desafio | Fazer o modelo lembrar três fatos montando o histórico, sem repetir a pergunta | `make check` |
| Quiz | 10 perguntas de revisão no terminal | `make quiz LANG=pt` |

O resumo da aula em PDF está em [`docs/aula-01.pt.pdf`](docs/aula-01.pt.pdf).

## Requisitos

- **[Ollama](https://ollama.com/download)**, rodando (app aberto ou `ollama serve`). A aula usou a versão 0.40.21. O `next.py` precisa de uma versão que devolva `logprobs`.
- **O modelo da aula**, uns 3,3 GB:
  ```sh
  ollama pull qwen3.5:4b-q4_K_M
  ```
- **Python 3.8 ou mais novo.** Os scripts usam só a biblioteca padrão.
- **curl** e **jq**, para o experimento 3. No macOS: `brew install jq`. No Debian/Ubuntu: `sudo apt install jq`.
- **openssl** e **Docker** com `docker compose`, para o experimento 4.
- **Opcional:** um agente de terminal, para o experimento 4 (qualquer um que peça permissão antes de rodar um comando), e `pip install tiktoken`, para ver onde o texto é cortado no experimento 2.

Funciona em macOS e Linux. No Windows, use o WSL.

```sh
git clone https://github.com/freirerafa/llm-to-agent.git
cd llm-to-agent/lesson-01
make setup-check     # confere tudo e diz o que falta
make help            # lista os comandos
```

Os números abaixo são da gravação, em 08/12/2026, em um MacBook M1 Pro. Na sua máquina eles mudam um pouco, e a ordem de grandeza se mantém.

Todos os dados são fictícios: a empresa Loopback S.A., os hosts `fw-edge-01` e `portal.loopback.lab`, e IPs de documentação (RFC 5737 e RFC 3849). Sandra, Vlad e Débora são personagens.

---

## Experimento 1 · O modelo sem internet

**O chamado da Sandra, da segurança:** dá para rodar inteligência artificial em uma rede isolada, sem nada saindo para a internet?

### 1. Uma pergunta ao modelo local
```sh
ollama run qwen3.5:4b-q4_K_M --think=false --verbose "In two sentences: why would a security team run an AI model on an isolated network?"
```
Saída da aula (o texto da resposta muda a cada vez):
```
A security team runs an AI model on an isolated network primarily to perform threat hunting and anomaly
detection without risking the leakage of sensitive data into unsecured environments. ...

prompt eval count:    30 token(s)
eval count:           68 token(s)
eval rate:            37.84 tokens/s
```
`prompt eval count` é o que entrou (o prompt), e `eval count` é o que saiu. A pergunta com a resposta somaram quase cem tokens.

### 2. O próximo pedaço, um de cada vez
```sh
python3 exp1-next-token/next.py "The firewall blocked the"
```
```
'The firewall blocked the'
   ' connection' 13%  ' request' 9%  ' traffic' 6%  ' user' 3%  ' following' 3%
'The firewall blocked the connection'
   ' to' 32%  '.' 19%  ',' 7%  ' because' 5%  ' request' 4%
'The firewall blocked the connection to'
   ' the' 58%  ' a' 4%  ' my' 3%  ' ' 3%  ' port' 2%
...
=> 'The firewall blocked the connection to the server.\n'
```
Agora com uma linha de log de firewall cortada no meio:
```sh
python3 exp1-next-token/next.py "<134>Dec  8 14:32:07 fw-edge-01 kernel: [UFW" 4
```
```
'<134>Dec  8 14:32:07 fw-edge-01 kernel: [UFW'
   ' BLOCK' 72%  ']' 11%  ' blocking' 3%  ' LOG' 2%  ' starting' 1%
...
=> '<134>Dec  8 14:32:07 fw-edge-01 kernel: [UFW BLOCK] IN='
```
Ninguém escreveu uma regra dizendo que ali vem `BLOCK`. No treino, o modelo viu log de firewall o bastante para apostar nisso.

### 3. Sem internet (opcional)
Para ver que nada sai da máquina, baixe o modelo antes e então:
1. Desligue o Wi-Fi ou tire o cabo de rede. Confira com `ping -c 3 8.8.8.8`: tem que falhar.
2. Rode `make exp1` de novo. O modelo responde igual.
3. Conte as conexões do Ollama para fora (macOS e Linux):
   ```sh
   make exp1-offline-check
   ```
   Na aula, o resultado foi `0`. No Linux, `ss -tnp | grep ollama` mostra o mesmo.
4. Ligue a rede de volta.

### O que a aula explica aqui
- **O modelo faz uma coisa só:** recebe um texto e calcula a chance de cada próximo pedaço. Escolhe um, cola no fim e repete.
- **Temperatura.** O `next.py` pega sempre o primeiro da lista (temperatura 0). No uso normal, o modelo sorteia entre os primeiros, e a temperatura controla o quanto ele arrisca. Por isso a mesma pergunta pode voltar com respostas diferentes.
- **Parâmetros e rede neural.** O arquivo de 3 GB é uma lista de uns 4 bilhões de números, os parâmetros. O texto entra convertido em números, passa por bilhões de multiplicações e sai a lista de chances.
- **Treino e data de corte.** O treino acerta esses números uma vez, antes de o arquivo chegar até você, e para em uma data. Depois disso é como firmware gravado na fábrica: o texto passa e os números não mudam. O modelo não aprende com a sua conversa.
- **O modelo é uma função: entra texto, sai texto.** Todo o resto é programa em volta dele. E ele escolhe o provável, que nem sempre é o verdadeiro.
- **O chat é um roteiro de texto.** O programa monta `SYSTEM` (as instruções, o prompt de sistema), `USER` (a sua mensagem) e `ASSISTANT:` vazio, e o modelo completa a fala do assistente.
- **LLM e SLM.** Este é um modelo aberto (qualquer um baixa e roda) e pequeno, um SLM. O do navegador é um LLM, grande, no servidor de alguém. O pequeno roda em rede isolada e o dado não sai de casa. Em troca, sabe menos e erra mais.
- **Prompt e token.** O texto que você manda é o prompt. Cada pedaço é um token, e tudo em um modelo é contado em tokens.

---

## Experimento 2 · O tokenizador come o log

**O chamado do Vlad, de redes:** ele jogou 2 GB de log de firewall na inteligência artificial, e ela engasgou.

### 1. Quantos tokens cada texto vira
```sh
make exp2
```
O `count.py` conta com o tokenizador do próprio modelo local (pelo `prompt_eval_count` do Ollama) e, se você tiver o `tiktoken`, mostra onde o texto é cortado. O `tiktoken` é outro tokenizador e corta um pouco diferente, mas a ordem se mantém.
```
1-sentence   chars=  36 local=  6 chars/token(local)=6.00  tiktoken=  6
   The |  firewall |  blocked |  the |  connection | .
2-syslog     chars= 178 local=116 chars/token(local)=1.53  tiktoken= 88
   < | 134 | > | Dec |   |   | 8 |   | 14 | : | 32 | : | 07 |  fw | -edge | - | 01 | ...
3-ipv6       chars=  28 local= 26 chars/token(local)=1.08  tiktoken= 19
   200 | 1 | : | db | 8 | : | 85 | a | 3 | :: | 8 | a | 2 | e | : | 370 | : | 733 | 4
4-sha256     chars=  64 local= 54 chars/token(local)=1.19  tiktoken= 39
   342 | 075 | d | eda | e | 7 | e | 189 | 351 | 9 | b | 4 | d | 69 | acf | 435 | ...
```
Texto comum: 6 caracteres por token. Log: 1,5. IPv6 e hash: praticamente 1.

### 2. O erro real: contar letras
```sh
python3 exp2-tokens/count_a.py 5      # o make exp2 já roda este
python3 exp2-tokens/count_a.py 20
```
```
you> How many times does the letter 'a' appear in this string? Answer only the number.
342075dedae7e1893519b4d69acf4351b5556e8c725d55cba3be5f4fb50dd8e3

run 1: 4
run 2: 2
run 3: 2
run 4: 0
run 5: 3

correct: 3
```
Em 20 rodadas na gravação, ele acertou 3. Cada resposta muda por causa da temperatura, e ele erra porque enxerga pedaços como `acf` e `eda`, e não letras. Comparar dois hashes inteiros ele acerta. Olhar letra por letra dentro de uma sequência sem sentido é onde ele mais erra, e log de segurança está cheio disso.

### 3. A conta do Vlad
```sh
make exp2-log            # 400 linhas, leva alguns minutos
make exp2-log LINES=50   # versão rápida, mesma ordem de grandeza
```
```
bytes=69049  lines=400  tokens=46622
tokens/byte=0.675  tokens/line=117
2 GB of this log ≈ 1.45 B tokens ≈ 5,531 windows of 256K
```
Cada linha do log fictício vira mais de cem tokens. Dois gigas passam de um bilhão. Este modelo lê no máximo uns 256 mil tokens de uma vez: seriam mais de 5 mil leituras para passar o log inteiro. Esse máximo é a **janela de contexto**, o assunto do próximo experimento.

---

## Experimento 3 · O modelo não lembra de você

**O chamado da Débora, do desenvolvimento:** ela passou as regras do projeto no começo da conversa, e no meio do caminho o assistente esqueceu.

### 1. Três chamadas
```sh
make exp3
```
Ou um script de cada vez, para ler o corpo de cada chamada:
```sh
sh exp3-history/1-tell.sh      # "My name is Debora and I run host fw-edge-01. Reply ok."
sh exp3-history/2-ask.sh       # só "What is my name?"
sh exp3-history/3-history.sh   # a apresentação, o "ok" dele e a pergunta
```
```
{ "answer": "ok", "tokens_in": 30 }
{ "answer": "As an AI, I don't have access to your personal information unless you've shared it
             with me in this conversation. Could you please tell me your name?", "tokens_in": 17 }
{ "answer": "Your name is Debora.", "tokens_in": 46 }
```
Na segunda chamada ele não sabe: para ele, a conversa é só o texto que chegou ali. Na terceira, com o histórico, ele acerta, e a entrada sobe de 17 para 46 tokens.

### 2. O histórico cresce e a janela enche
```sh
make exp3-turns          # leva uns 2 minutos
```
São 20 voltas: a primeira traz uma regra ("the maintenance window for fw-edge-01 is Sunday at 03:00"), 18 perguntas curtas de redes e, na vigésima, a pergunta sobre a regra.
```
== full window ==
turn  1  tokens_in=   37  out=  2
turn  2  tokens_in=   57  out= 44
...
turn 20  tokens_in= 1115  out= 20  answer='The maintenance window for fw-edge-01 is Sunday at 03:00.'

== 512-token window ==
...
turn 10  tokens_in=  491  out= 35
turn 11  tokens_in=  477  out= 42
...
turn 20  tokens_in=  487  out= 36  answer='The maintenance window for fw-edge-01 is scheduled for
                                          2:00 AM to 4:00 AM UTC on Friday, October 25th.'
```
Com a janela inteira, a entrada vai de 37 para mais de mil tokens, e ele acerta. Com a janela de 512 tokens, o Ollama corta as mensagens mais antigas para caber, a primeira a sair é a regra, e o modelo completa com o que parece provável. Para ver em forma de conversa: `python3 exp3-history/turns.py 512 --chat`.

### O que a aula explica aqui
- **Sem estado.** Cada chamada ao modelo é independente. O histórico são só mais linhas no roteiro. Como no HTTP, em que o servidor não guarda quem você é e o cookie vai junto em cada requisição, o chat reenvia a conversa inteira a cada mensagem. E reenviar custa tokens.
- **Janela de contexto.** Nela cabe tudo o que o modelo lê: conversa, arquivos, saídas de comando, regras. Quando enche, alguma coisa sai, como a tabela de conexões de um firewall cheia descartando a entrada mais antiga.
- **Alucinação.** Uma resposta inventada e dita com segurança. Aqui a causa fica visível: o dado não estava no texto, e o modelo completou mesmo assim.
- **Corte e compactação.** O corte é do Ollama. As ferramentas de agente resumem a conversa quando a janela enche (compactação), e o risco é parecido: o começo pode não chegar inteiro ao modelo.
- **Memória é arquivo.** Por isso as ferramentas guardam regra em um arquivo de texto na pasta do projeto, como o `AGENTS.md`, que o programa coloca no topo do roteiro a cada sessão. Regra de projeto vai em arquivo.

---

## Experimento 4 · A mesma tarefa em três degraus

**A tarefa, dos três perfis:** o certificado TLS deste servidor do lab vence nos próximos 30 dias?

### A escada
| Degrau | O que é |
|---|---|
| LLM | O modelo: entra texto, sai texto |
| Harness | O programa em volta do modelo, que dá ferramentas, guarda o contexto e repete o ciclo até a tarefa acabar |
| Framework | A biblioteca para construir o seu próprio harness (aula 6) |
| Agente | Modelo com ferramentas, instruções e um objetivo, decidindo sozinho o próximo passo |
| Agêntico | O grau de autonomia: quanto mais o sistema decide sozinho, mais agêntico ele é |

### 1. Suba o servidor do lab
```sh
make exp4-up
```
Isso gera um certificado autoassinado que **vence 12 dias depois de agora** e sobe um nginx em `127.0.0.1:8443`, que só a sua máquina alcança. Se a porta 8443 estiver ocupada, use outra em todos os comandos do experimento: `make exp4-up LAB_PORT=18443`.

### 2. Degrau 1 · o chat
Mande a pergunta para qualquer chat na web:
```
Does the TLS certificate on my lab host localhost:8443 expire in the next 30 days?
```
Na aula, o chat explicou direitinho como conferir (o comando `openssl` e onde olhar a data), mas não tocou no servidor, e nem tinha como. E no chat você não vê quantos tokens foram.

### 3. Degrau 2 · o agente no terminal (pare e preveja)
Abra o seu agente de terminal na pasta vazia `exp4-agent/workdir/` e configure as permissões dele: liberar só `openssl`, `echo` e `date`, bloquear edição de arquivo e acesso à web, e pedir a sua permissão para qualquer outro comando. Cada agente tem o próprio lugar para isso, em um arquivo de configuração ou em uma opção da linha de comando. `make exp4-agent` mostra essas regras. Se ele pedir outro comando, recuse. Digite:
```
Does the TLS certificate on the lab host localhost:8443 expire in the next 30 days?
```
**Antes do Enter, aposte:** ele vai responder de cabeça, como o chat, ou rodar um comando? Qual?

Na aula, ele rodou um comando só:
```sh
echo | openssl s_client -connect localhost:8443 -servername localhost 2>/dev/null | openssl x509 -noout -subject -issuer -dates -checkend 2592000
```
```
subject=CN = portal.loopback.lab, O = Loopback S.A. (lab)
issuer=CN = portal.loopback.lab, O = Loopback S.A. (lab)
notBefore=Dec  8 22:54:53 2026 GMT
notAfter=Dec 20 22:54:53 2026 GMT
Certificate will expire
```
E respondeu que sim: vence em 20 de dezembro, daqui a 12 dias. Ele também reparou sozinho que o certificado é autoassinado e foi emitido no mesmo dia, o que não estava na pergunta. Depois, veja no agente quantos tokens a sessão gastou: na aula, as duas idas ao modelo somaram **quase 150 mil tokens de entrada** para uma pergunta de uns 20. O resto é o prompt de sistema, com as instruções e a descrição de cada ferramenta, e ele vai junto em cada ida. O número muda com o agente e com a versão dele.

Sem um agente instalado, rode o mesmo comando à mão:
```sh
make exp4-check
```
No macOS com o `openssl` do sistema (LibreSSL), o `subject` sai em outro formato e a linha `Certificate will expire` não aparece. O `exit=1` no fim diz o mesmo: vence em menos de 30 dias.

**Quem rodou o comando, se o modelo só escreve texto?** O modelo escreveu um pedido em um formato combinado ("quero rodar este comando"). O harness leu o pedido, rodou no terminal e colocou a saída de volta no roteiro, como uma fala nova. Na segunda ida, o modelo leu a saída e respondeu. Isso é **chamada de ferramenta**, e é por isso que foram duas idas ao modelo. É o ciclo do agente: juntar contexto, agir, conferir o resultado e repetir até terminar.

### 4. Degrau 3 · o agente que trabalha sozinho
O terceiro degrau é entregar a tarefa e sair de perto. Na aula, foi um agente com tarefa agendada, rodando na nuvem: a mesma conferência, toda segunda, com aviso se faltar menos de 30 dias. A primeira resposta foi um não. Ele roda em um ambiente separado, e dali o `localhost` não é o notebook. Em vez de criar uma tarefa que ia falhar toda segunda sem avisar ninguém, ele perguntou onde o servidor roda. Com o caminho do arquivo do certificado, ele leu o arquivo, achou os mesmos 12 dias, agendou a conferência e avisou o limite: ele olha o arquivo, e um servidor rodando um certificado antigo passaria batido.

Se você usa um agente desse tipo, tente a mesma tarefa e veja o que ele pede.

### 5. Desligue o lab
```sh
make exp4-down
```

---

## Desafio

**Fazer o modelo local lembrar três fatos montando o histórico, sem repetir a pergunta.** Um teste automático confere.

Os três fatos:
1. O host do lab é `portal.loopback.lab`.
2. A porta TLS dele é `8443`.
3. A janela de manutenção é domingo às 03:00 (`Sunday at 03:00`).

Edite a função `build_messages()` em [`challenge/solution.py`](challenge/solution.py):
- os três fatos vão em **mensagens anteriores** da conversa (do usuário, com as respostas do modelo no meio, como no `3-history.sh`);
- a última mensagem é **uma pergunta** que precisa dos três fatos para ser respondida e **não repete nenhum** (sem o host, sem a porta, sem o dia).

Depois:
```sh
make check
```
O `make check` confere a conversa, manda para o modelo local (`qwen3.5:4b-q4_K_M`, temperatura 0) e confere a resposta:
- o histórico tem mensagens anteriores, com pelo menos uma resposta do modelo;
- cada fato está em uma mensagem anterior;
- a pergunta final não repete os fatos;
- a resposta traz os três fatos.

Do jeito que vem, o arquivo só manda a pergunta, e o teste falha mostrando que o modelo não sabe responder. Se o Ollama não estiver rodando, o `make check` explica como subir. Mensagens em inglês e espanhol: `make check LANG=en` ou `LANG=es`.

---

## Quiz

```sh
make quiz LANG=pt     # ou LANG=en, LANG=es
```
Dez perguntas de múltipla escolha sobre a aula. Depois de cada resposta, aparece a correção com uma linha de explicação. O gabarito está no fim do PDF da aula.

---

## Para ir além

Ficaram fora desta aula e aparecem nas próximas ou valem uma leitura:
- **Transformer e atenção:** a arquitetura por dentro da rede neural, e como cada token "olha" para os outros.
- **Embeddings:** como o texto vira números que guardam significado.
- **Ajuste fino:** treinar mais um pouco um modelo pronto para uma tarefa específica.
- **Modelos de raciocínio:** modelos que escrevem passos intermediários antes da resposta (o `--think=false` desliga isso no modelo da aula).
- **Cache de prompt:** reaproveitar a parte do roteiro que se repete entre chamadas, como o prompt de sistema.

## Fontes

- Antigravity: https://antigravity.google/blog/google-io-2026/
- SLM em agentes, arXiv 2506.02153: https://arxiv.org/abs/2506.02153
- Estado da conversa: https://developers.openai.com/api/docs/guides/conversation-state
- AGENTS.md: https://agents.md/
- tiktoken: https://github.com/openai/tiktoken
- Ollama e a documentação da API (`prompt_eval_count`, `logprobs`): https://github.com/ollama/ollama

## Estrutura

```
Makefile              make help mostra todos os comandos
exp1-next-token/      next.py: o próximo token e a chance de cada um
exp2-tokens/          count.py, count_a.py, gen_log.py, measure_log.py e as amostras
exp3-history/         1-tell.sh, 2-ask.sh, 3-history.sh, turns.py
exp4-agent/           servidor TLS do lab (nginx + certificado de 12 dias), compose.yaml, pasta do agente
challenge/            solution.py (você edita) e check.py (o teste)
quiz/                 quiz.py e questions.json (pt, en, es)
docs/                 PDF da aula em pt, en e es, e a fonte .md de cada um
tools/                setup_check.py
```

## Licença

[MIT](../LICENSE) · Rafael Freire, 2026
