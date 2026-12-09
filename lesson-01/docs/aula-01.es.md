# Clase 1 · Del LLM al agente

<p class="sub">Resumen de la clase 1 de 6 · Rafael Freire · los comandos corren en el repositorio de la clase (<code>make help</code>)</p>

> **La idea de la clase:** el modelo es una función. Entra texto, sale texto. Todo lo que conoces como "la inteligencia artificial" es un programa alrededor de él.

## Experimento 1 · El modelo sin internet

**Ticket de Sandra (seguridad):** ¿se puede usar IA en una red aislada?

```
ollama run qwen3.5:4b-q4_K_M --verbose "In two sentences: why would a security team ..."
python3 exp1-next-token/next.py "The firewall blocked the"
```

- Con el Wi-Fi apagado, el ping no sale y el chat web no carga. El modelo de 3,3 GB en el disco responde, con **0 conexiones hacia afuera**.
- La pregunta con la respuesta: casi **100 tokens** (30 de entrada).
- `next.py` muestra la probabilidad de cada siguiente trozo: `connection` 13 %, `request` 9 %, `traffic` 6 %. Luego `to` 32 %, `the` 58 %... y sale "The firewall blocked the connection to the server."
- En la línea de log `[UFW`, apuesta por `BLOCK` con 72 %. Nadie escribió esa regla: vio suficientes logs en el entrenamiento.

**Conceptos:** siguiente token y probabilidad · temperatura (en el uso normal sortea entre los primeros; por eso la misma pregunta cambia de respuesta) · parámetros (unos 4 mil millones de números) y red neuronal · entrenamiento una sola vez, con fecha de corte, como un firmware de fábrica · el chat como guion `SYSTEM / USER / ASSISTANT` (prompt de sistema) · modelo abierto, LLM y SLM · prompt y token · probable no es verdadero.

## Experimento 2 · El tokenizador se come el log

**Ticket de Vlad (redes):** 2 GB de log de firewall, y la IA se atragantó.

```
make exp2         # count.py y count_a.py
make exp2-log     # gen_log.py 400 y measure_log.py
```

| Muestra | Caracteres | Tokens (modelo local) | Caracteres por token |
|---|---|---|---|
| The firewall blocked the connection. | 36 | 6 | 6,0 |
| Línea de syslog de firewall | 178 | 116 | 1,5 |
| IPv6 `2001:db8:85a3::8a2e:370:7334` | 28 | 26 | 1,1 |
| SHA-256 | 64 | 54 | 1,2 |

- **Contar letras falla:** "¿cuántas 'a' tiene este hash?" En 5 intentos: 4, 2, 2, 0, 3. En 20, acertó 3 (la respuesta es 3). Ve trozos como `acf` y `eda`, no letras.
- **La cuenta de Vlad:** 117 tokens por línea de log. 2 GB ≈ 1,45 mil millones de tokens ≈ 5.531 lecturas de la ventana de 256 mil tokens.

**Conceptos:** token y tokenizador · todo se cuenta en tokens (límite, precio, tiempo) · log, IPv6 y hash rinden de 4 a 5 veces menos que el texto común.

## Experimento 3 · El modelo no se acuerda de ti

**Ticket de Débora (desarrollo):** dio las reglas al comienzo de la conversación, y el asistente las olvidó.

```
sh exp3-history/1-tell.sh     # "My name is Debora ... Reply ok."   -> ok              (30 tokens)
sh exp3-history/2-ask.sh      # "What is my name?"                  -> no lo sabe      (17 tokens)
sh exp3-history/3-history.sh  # historial + pregunta                -> Your name is Debora. (46 tokens)
python3 exp3-history/turns.py        # 20 vueltas, ventana completa
python3 exp3-history/turns.py 512    # 20 vueltas, ventana de 512 tokens
```

- Cada llamada es **sin estado**. El chat parece recordar porque reenvía el historial: la entrada sube de 17 a 46 tokens.
- En 20 preguntas cortas, la entrada va de **37 a 1.115 tokens**.
- Regla en la vuelta 1: mantenimiento "Sunday at 03:00". En la vuelta 20, con la ventana completa: **"Sunday at 03:00"**. Con la ventana de 512: Ollama corta los mensajes más antiguos, la regla sale, y la respuesta se vuelve **"Friday, October 25th"**, inventada y dicha con seguridad.

**Conceptos:** sin estado (como HTTP, la cookie va en cada petición) · historial · ventana de contexto · corte (Ollama) y compactación (herramientas de agente) · alucinación · la memoria es un archivo (`AGENTS.md`), puesto arriba del guion en cada sesión.

## Experimento 4 · La misma tarea en tres escalones

**Tarea:** ¿el certificado TLS del servidor del lab vence en los próximos 30 días?

```
make exp4-up      # certificado de 12 días + nginx en 127.0.0.1:8443
make exp4-agent   # reglas del agente: solo openssl, echo y date
make exp4-check   # el mismo comando, a mano
```

| Escalón | Qué hizo | Resultado |
|---|---|---|
| Chat web | Explicó cómo comprobarlo con `openssl` | No tocó el servidor; tokens invisibles |
| Agente en la terminal | Ejecutó `openssl s_client ... -checkend 2592000` | Vence el 20/12, **12 días**; notó que es autofirmado; ≈ **150 mil tokens** en 2 idas al modelo, para una pregunta de unos 20 |
| Agente que trabaja solo | Rechazó el `localhost` (corre en otro entorno), leyó el archivo del certificado | Los mismos 12 días; comprobación programada cada lunes |

**La escalera:** LLM (el modelo) → harness (el programa alrededor: herramientas, contexto, ciclo) → framework (biblioteca para construir tu harness) → agente (modelo + herramientas + instrucciones + objetivo) → agéntico (grado de autonomía).

**Llamada a herramienta:** el modelo escribe un pedido ("quiero ejecutar este comando"), el harness lo ejecuta y devuelve la salida como una línea nueva, y el modelo responde en la segunda ida. Ciclo del agente: reunir contexto, actuar, comprobar, repetir.

## Desafío

Hacer que el modelo local recuerde **tres datos** armando el historial, **sin repetirlos en la pregunta**: el host `portal.loopback.lab`, el puerto TLS `8443` y el mantenimiento el domingo a las 03:00. Edita `build_messages()` en `challenge/solution.py` y ejecuta `make check LANG=es`. La prueba revisa que el historial tenga mensajes anteriores, que la pregunta final no repita los datos y que la respuesta traiga los tres.

<!-- QUIZ -->
