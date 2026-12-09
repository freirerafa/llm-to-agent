![Clase 1 de 6 · Del LLM al agente](../docs/assets/img/banner-lesson-01-es.png)

# Clase 1 · Del LLM al agente

[Português](README.md) · [English](README.en.md) · **Español** · [Todas las clases](../README.md)

Página de la clase: **https://freirerafa.github.io/llm-to-agent/es/**

Video de la clase: **https://www.youtube.com/watch?v=mL4p7oDi4EU** (elige el audio en español en la configuración del reproductor)

Repositorio de la clase 1 de 6, gratuita, para quien trabaja en redes, seguridad o desarrollo y está empezando con inteligencia artificial. El video muestra cuatro experimentos corriendo en una laptop. Aquí corres los mismos cuatro en tu máquina, haces el desafío y repasas con el quiz.

| | Qué pasa | Comando |
|---|---|---|
| Experimento 1 | Un modelo pequeño responde sin internet, y ves la probabilidad de cada siguiente trozo de texto | `make exp1` |
| Experimento 2 | El tokenizador corta texto común, log, IPv6 y hash, y el modelo se equivoca al contar letras | `make exp2` |
| Experimento 3 | El modelo no se acuerda de ti: tres llamadas, el historial y la ventana que se llena | `make exp3` |
| Experimento 4 | La misma tarea (¿el certificado vence en 30 días?) en el chat, en el agente en la terminal y en el agente que trabaja solo | `make exp4-up` |
| Desafío | Hacer que el modelo recuerde tres datos armando el historial, sin repetirlos en la pregunta | `make check` |
| Quiz | 10 preguntas de repaso en la terminal | `make quiz LANG=es` |

El resumen de la clase en PDF está en [`docs/aula-01.es.pdf`](docs/aula-01.es.pdf).

## Requisitos

- **[Ollama](https://ollama.com/download)**, corriendo (app abierta u `ollama serve`). La clase usó la versión 0.40.21. `next.py` necesita una versión que devuelva `logprobs`.
- **El modelo de la clase**, unos 3,3 GB:
  ```sh
  ollama pull qwen3.5:4b-q4_K_M
  ```
- **Python 3.8 o más nuevo.** Los scripts usan solo la biblioteca estándar.
- **curl** y **jq**, para el experimento 3. En macOS: `brew install jq`. En Debian/Ubuntu: `sudo apt install jq`.
- **openssl** y **Docker** con `docker compose`, para el experimento 4.
- **Opcional:** un agente de terminal, para el experimento 4 (cualquiera que pida permiso antes de ejecutar un comando), y `pip install tiktoken`, para ver dónde se corta el texto en el experimento 2.

Funciona en macOS y Linux. En Windows, usa WSL.

```sh
git clone https://github.com/freirerafa/llm-to-agent.git
cd llm-to-agent/lesson-01
make setup-check     # revisa todo y dice qué falta
make help            # lista los comandos
```

Los números de abajo son de la grabación, el 08/12/2026, en una MacBook M1 Pro. En tu máquina cambian un poco, y el orden de magnitud se mantiene.

Todos los datos son ficticios: la empresa Loopback S.A., los hosts `fw-edge-01` y `portal.loopback.lab`, e IPs de documentación (RFC 5737 y RFC 3849). Sandra, Vlad y Débora son personajes.

---

## Experimento 1 · El modelo sin internet

**El ticket de Sandra, de seguridad:** ¿se puede usar inteligencia artificial en una red aislada, sin que nada salga a internet?

### 1. Una pregunta al modelo local
```sh
ollama run qwen3.5:4b-q4_K_M --think=false --verbose "In two sentences: why would a security team run an AI model on an isolated network?"
```
Salida de la clase (el texto de la respuesta cambia cada vez):
```
A security team runs an AI model on an isolated network primarily to perform threat hunting and anomaly
detection without risking the leakage of sensitive data into unsecured environments. ...

prompt eval count:    30 token(s)
eval count:           68 token(s)
eval rate:            37.84 tokens/s
```
`prompt eval count` es lo que entró (el prompt), y `eval count` es lo que salió. La pregunta y la respuesta sumaron casi cien tokens.

### 2. El siguiente trozo, uno a la vez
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
Ahora con una línea de log de firewall cortada a la mitad:
```sh
python3 exp1-next-token/next.py "<134>Dec  8 14:32:07 fw-edge-01 kernel: [UFW" 4
```
```
'<134>Dec  8 14:32:07 fw-edge-01 kernel: [UFW'
   ' BLOCK' 72%  ']' 11%  ' blocking' 3%  ' LOG' 2%  ' starting' 1%
...
=> '<134>Dec  8 14:32:07 fw-edge-01 kernel: [UFW BLOCK] IN='
```
Nadie escribió una regla que diga que ahí viene `BLOCK`. En el entrenamiento, el modelo vio suficientes logs de firewall para apostar por eso.

### 3. Sin internet (opcional)
Para ver que nada sale de la máquina, descarga el modelo antes y luego:
1. Apaga el Wi-Fi o desconecta el cable de red. Compruébalo con `ping -c 3 8.8.8.8`: tiene que fallar.
2. Ejecuta `make exp1` otra vez. El modelo responde igual.
3. Cuenta las conexiones de Ollama hacia afuera (macOS y Linux):
   ```sh
   make exp1-offline-check
   ```
   En la clase, el resultado fue `0`. En Linux, `ss -tnp | grep ollama` muestra lo mismo.
4. Vuelve a encender la red.

### Lo que la clase explica aquí
- **El modelo hace una sola cosa:** recibe un texto y calcula la probabilidad de cada posible siguiente trozo. Elige uno, lo pega al final y repite.
- **Temperatura.** `next.py` toma siempre el primero de la lista (temperatura 0). En el uso normal, el modelo sortea entre los primeros, y la temperatura controla cuánto arriesga. Por eso la misma pregunta puede volver con respuestas distintas.
- **Parámetros y red neuronal.** El archivo de 3 GB es una lista de unos 4 mil millones de números, los parámetros. El texto entra convertido en números, pasa por miles de millones de multiplicaciones y sale la lista de probabilidades.
- **Entrenamiento y fecha de corte.** El entrenamiento ajusta esos números una sola vez, antes de que el archivo llegue a ti, y termina en una fecha. Después es como un firmware grabado en fábrica: el texto pasa y los números no cambian. El modelo no aprende de tu conversación.
- **El modelo es una función: entra texto, sale texto.** Todo lo demás es un programa alrededor de él. Y elige lo probable, que no siempre es lo verdadero.
- **El chat es un guion de texto.** El programa arma `SYSTEM` (las instrucciones, el prompt de sistema), `USER` (tu mensaje) y un `ASSISTANT:` vacío, y el modelo completa la línea del asistente.
- **LLM y SLM.** Este es un modelo abierto (cualquiera lo descarga y lo corre) y pequeño, un SLM. El del navegador es un LLM, grande, en el servidor de otro. El pequeño corre en una red aislada y el dato no sale de casa. A cambio, sabe menos y se equivoca más.
- **Prompt y token.** El texto que envías es el prompt. Cada trozo es un token, y todo en un modelo se cuenta en tokens.

---

## Experimento 2 · El tokenizador se come el log

**El ticket de Vlad, de redes:** le tiró 2 GB de log de firewall a la inteligencia artificial, y se atragantó.

### 1. Cuántos tokens se vuelve cada texto
```sh
make exp2
```
`count.py` cuenta con el tokenizador del propio modelo local (por el `prompt_eval_count` de Ollama) y, si tienes `tiktoken`, muestra dónde se corta el texto. `tiktoken` es otro tokenizador y corta un poco distinto, pero el orden se mantiene.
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
Texto común: 6 caracteres por token. Log: 1,5. IPv6 y hash: prácticamente 1.

### 2. El error real: contar letras
```sh
python3 exp2-tokens/count_a.py 5      # make exp2 ya ejecuta este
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
En 20 intentos durante la grabación, acertó 3. Cada respuesta cambia por la temperatura, y se equivoca porque ve trozos como `acf` y `eda`, no letras. Comparar dos hashes enteros lo hace bien. Mirar letra por letra dentro de una secuencia sin sentido es donde más falla, y los logs de seguridad están llenos de eso.

### 3. La cuenta de Vlad
```sh
make exp2-log            # 400 líneas, tarda unos minutos
make exp2-log LINES=50   # versión rápida, mismo orden de magnitud
```
```
bytes=69049  lines=400  tokens=46622
tokens/byte=0.675  tokens/line=117
2 GB of this log ≈ 1.45 B tokens ≈ 5,531 windows of 256K
```
Cada línea del log ficticio se vuelve más de cien tokens. Dos gigas pasan de mil millones. Este modelo lee como máximo unos 256 mil tokens a la vez: harían falta más de 5 mil lecturas para pasar el log entero. Ese máximo es la **ventana de contexto**, el tema del próximo experimento.

---

## Experimento 3 · El modelo no se acuerda de ti

**El ticket de Débora, de desarrollo:** dio las reglas del proyecto al comienzo de la conversación, y a mitad de camino el asistente las olvidó.

### 1. Tres llamadas
```sh
make exp3
```
O un script a la vez, para leer el cuerpo de cada llamada:
```sh
sh exp3-history/1-tell.sh      # "My name is Debora and I run host fw-edge-01. Reply ok."
sh exp3-history/2-ask.sh       # solo "What is my name?"
sh exp3-history/3-history.sh   # la presentación, su "ok" y la pregunta
```
```
{ "answer": "ok", "tokens_in": 30 }
{ "answer": "As an AI, I don't have access to your personal information unless you've shared it
             with me in this conversation. Could you please tell me your name?", "tokens_in": 17 }
{ "answer": "Your name is Debora.", "tokens_in": 46 }
```
En la segunda llamada no lo sabe: para el modelo, la conversación es solo el texto que llegó en esa llamada. En la tercera, con el historial, acierta, y la entrada sube de 17 a 46 tokens.

### 2. El historial crece y la ventana se llena
```sh
make exp3-turns          # tarda unos 2 minutos
```
Son 20 vueltas: la primera trae una regla ("the maintenance window for fw-edge-01 is Sunday at 03:00"), luego 18 preguntas cortas de redes y, en la vigésima, la pregunta sobre la regla.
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
Con la ventana completa, la entrada va de 37 a más de mil tokens, y acierta. Con una ventana de 512 tokens, Ollama corta los mensajes más antiguos para que quepa, el primero en salir es la regla, y el modelo completa con lo que parece probable. Para verlo como conversación: `python3 exp3-history/turns.py 512 --chat`.

### Lo que la clase explica aquí
- **Sin estado.** Cada llamada al modelo es independiente. El historial son solo más líneas en el guion. Como en HTTP, donde el servidor no guarda quién eres y la cookie va en cada petición, el chat reenvía la conversación entera en cada mensaje. Y reenviar cuesta tokens.
- **Ventana de contexto.** En ella cabe todo lo que el modelo lee: conversación, archivos, salidas de comandos, reglas. Cuando se llena, algo sale, como la tabla de conexiones de un firewall llena descartando la entrada más antigua.
- **Alucinación.** Una respuesta inventada y dicha con seguridad. Aquí la causa se ve: el dato no estaba en el texto, y el modelo completó igual.
- **Corte y compactación.** El corte es de Ollama. Las herramientas de agente resumen la conversación cuando la ventana se llena (compactación), y el riesgo es parecido: el comienzo puede no llegar entero al modelo.
- **La memoria es un archivo.** Por eso las herramientas guardan las reglas en un archivo de texto en la carpeta del proyecto, como el `AGENTS.md`, que el programa pone arriba del guion en cada sesión. Las reglas del proyecto van en un archivo.

---

## Experimento 4 · La misma tarea en tres escalones

**La tarea, de los tres perfiles:** ¿el certificado TLS de este servidor del lab vence en los próximos 30 días?

### La escalera
| Escalón | Qué es |
|---|---|
| LLM | El modelo: entra texto, sale texto |
| Harness | El programa alrededor del modelo, que le da herramientas, guarda el contexto y repite el ciclo hasta terminar la tarea |
| Framework | La biblioteca para construir tu propio harness (clase 6) |
| Agente | Un modelo con herramientas, instrucciones y un objetivo, que decide solo el siguiente paso |
| Agéntico | El grado de autonomía: cuanto más decide solo un sistema, más agéntico es |

### 1. Levanta el servidor del lab
```sh
make exp4-up
```
Esto genera un certificado autofirmado que **vence 12 días después de ahora** y levanta un nginx en `127.0.0.1:8443`, al que solo llega tu máquina. Si el puerto 8443 está ocupado, usa otro en todos los comandos del experimento: `make exp4-up LAB_PORT=18443`.

### 2. Escalón 1 · el chat
Envía la pregunta a cualquier chat web:
```
Does the TLS certificate on my lab host localhost:8443 expire in the next 30 days?
```
En la clase, el chat explicó bien cómo comprobarlo (el comando `openssl` y dónde mirar la fecha), pero no tocó el servidor, ni tenía cómo. Y en el chat no ves cuántos tokens se usaron.

### 3. Escalón 2 · el agente en la terminal (para y predice)
Abre tu agente de terminal en la carpeta vacía `exp4-agent/workdir/` y configura sus permisos: permitir solo `openssl`, `echo` y `date`, bloquear la edición de archivos y el acceso a la web, y pedir tu permiso para cualquier otro comando. Cada agente tiene su lugar para esto, en un archivo de configuración o en una opción de la línea de comandos. `make exp4-agent` muestra estas reglas. Si pide otro comando, recházalo. Escribe:
```
Does the TLS certificate on the lab host localhost:8443 expire in the next 30 days?
```
**Antes de pulsar Enter, apuesta:** ¿va a responder de memoria, como el chat, o va a ejecutar un comando? ¿Cuál?

En la clase, ejecutó un solo comando:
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
Y respondió que sí: vence el 20 de diciembre, dentro de 12 días. También notó solo que el certificado es autofirmado y fue emitido ese mismo día, algo que no estaba en la pregunta. Después, mira en el agente cuántos tokens gastó la sesión: en la clase, las dos idas al modelo sumaron **casi 150 mil tokens de entrada** para una pregunta de unos 20. El resto es el prompt de sistema, con las instrucciones y la descripción de cada herramienta, y va en cada ida. El número cambia con el agente y con su versión.

Sin un agente instalado, ejecuta el mismo comando a mano:
```sh
make exp4-check
```
En macOS con el `openssl` del sistema (LibreSSL), el `subject` sale en otro formato y la línea `Certificate will expire` no aparece. El `exit=1` al final dice lo mismo: vence en menos de 30 días.

**¿Quién ejecutó el comando, si el modelo solo escribe texto?** El modelo escribió un pedido en un formato acordado ("quiero ejecutar este comando"). El harness leyó el pedido, lo ejecutó en la terminal y puso la salida de vuelta en el guion, como una línea nueva. En la segunda ida, el modelo leyó la salida y respondió. Eso es una **llamada a herramienta**, y por eso hubo dos idas al modelo. Es el ciclo del agente: reunir contexto, actuar, comprobar el resultado y repetir hasta terminar.

### 4. Escalón 3 · el agente que trabaja solo
El tercer escalón es entregar la tarea y alejarse. En la clase fue un agente con una tarea programada, corriendo en la nube: la misma comprobación, cada lunes, con aviso si faltaban menos de 30 días. La primera respuesta fue un no. Corre en un entorno separado, y desde ahí `localhost` no es la laptop. En lugar de crear una tarea que iba a fallar cada lunes sin avisar a nadie, preguntó dónde corre el servidor. Con la ruta del archivo del certificado, leyó el archivo, encontró los mismos 12 días, programó la comprobación y avisó el límite: mira el archivo, así que un servidor que siga con un certificado viejo pasaría desapercibido.

Si usas un agente de este tipo, prueba la misma tarea y mira qué te pide.

### 5. Apaga el lab
```sh
make exp4-down
```

---

## Desafío

**Hacer que el modelo local recuerde tres datos armando el historial, sin repetirlos en la pregunta.** Una prueba automática lo comprueba.

Los tres datos:
1. El host del lab es `portal.loopback.lab`.
2. Su puerto TLS es `8443`.
3. La ventana de mantenimiento es el domingo a las 03:00 (`Sunday at 03:00`).

Edita la función `build_messages()` en [`challenge/solution.py`](challenge/solution.py):
- los tres datos van en **mensajes anteriores** de la conversación (del usuario, con las respuestas del modelo en medio, como en `3-history.sh`);
- el último mensaje es **una pregunta** que necesita los tres datos para responderse y **no repite ninguno** (sin el host, sin el puerto, sin el día).

Luego:
```sh
make check LANG=es
```
`make check` revisa la conversación, la envía al modelo local (`qwen3.5:4b-q4_K_M`, temperatura 0) y revisa la respuesta:
- el historial tiene mensajes anteriores, con al menos una respuesta del modelo;
- cada dato está en un mensaje anterior;
- la pregunta final no repite los datos;
- la respuesta trae los tres datos.

Tal como viene, el archivo solo envía la pregunta, y la prueba falla mostrando que el modelo no sabe responder. Si Ollama no está corriendo, `make check` explica cómo iniciarlo.

---

## Quiz

```sh
make quiz LANG=es     # o LANG=pt, LANG=en
```
Diez preguntas de opción múltiple sobre la clase. Después de cada respuesta aparece la corrección con una línea de explicación. Las respuestas están al final del PDF de la clase.

---

## Para ir más allá

Quedaron fuera de esta clase; aparecen en las próximas o vale la pena leer sobre ellos:
- **Transformer y atención:** la arquitectura dentro de la red neuronal, y cómo cada token "mira" a los demás.
- **Embeddings:** cómo el texto se vuelve números que guardan significado.
- **Ajuste fino:** entrenar un poco más un modelo listo para una tarea específica.
- **Modelos de razonamiento:** modelos que escriben pasos intermedios antes de la respuesta (`--think=false` lo apaga en el modelo de la clase).
- **Caché de prompt:** reaprovechar la parte del guion que se repite entre llamadas, como el prompt de sistema.

## Fuentes

- Antigravity: https://antigravity.google/blog/google-io-2026/
- SLM en agentes, arXiv 2506.02153: https://arxiv.org/abs/2506.02153
- Estado de la conversación: https://developers.openai.com/api/docs/guides/conversation-state
- AGENTS.md: https://agents.md/
- tiktoken: https://github.com/openai/tiktoken
- Ollama y la documentación de su API (`prompt_eval_count`, `logprobs`): https://github.com/ollama/ollama

## Estructura

```
Makefile              make help muestra todos los comandos
exp1-next-token/      next.py: el siguiente token y la probabilidad de cada uno
exp2-tokens/          count.py, count_a.py, gen_log.py, measure_log.py y las muestras
exp3-history/         1-tell.sh, 2-ask.sh, 3-history.sh, turns.py
exp4-agent/           servidor TLS del lab (nginx + certificado de 12 días), compose.yaml, carpeta del agente
challenge/            solution.py (lo editas tú) y check.py (la prueba)
quiz/                 quiz.py y questions.json (pt, en, es)
docs/                 PDF de la clase en pt, en y es, y la fuente .md de cada uno
tools/                setup_check.py
```

## Licencia

[MIT](../LICENSE) · Rafael Freire, 2026
