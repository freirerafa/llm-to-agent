# Desafio da aula 2 · Lesson 2 challenge · Desafío de la clase 2

**pt** · Mude a escolha sem mudar a pergunta. Na parte 3, uma frase na descrição do `dig_lookup` fez o modelo usar o dig nas 10 rodadas. Aqui é o contrário: edite **só a descrição do `nslookup`** em `tools.json` (até 160 caracteres) para o modelo escolher o `nslookup` em pelo menos 9 de 10 rodadas, com a mesma pergunta. Rode `make check` na pasta `lesson-02`. Detalhes no [README](../README.md#desafio).

**en** · Change the choice without changing the question. In part 3, one sentence in the `dig_lookup` description made the model use dig in all 10 runs. Here you do the opposite: edit **only the `nslookup` description** in `tools.json` (up to 160 characters) so the model picks `nslookup` in at least 9 of 10 runs, with the same question. Run `make check LANG=en` in the `lesson-02` folder. Details in the [README](../README.en.md#challenge).

**es** · Cambia la elección sin cambiar la pregunta. En la parte 3, una frase en la descripción de `dig_lookup` hizo que el modelo usara dig en las 10 rondas. Aquí es al revés: edita **solo la descripción de `nslookup`** en `tools.json` (hasta 160 caracteres) para que el modelo elija `nslookup` en al menos 9 de 10 rondas, con la misma pregunta. Ejecuta `make check LANG=es` en la carpeta `lesson-02`. Detalles en el [README](../README.es.md#desafío).

| | pt | en | es |
|---|---|---|---|
| Pode mudar · You may change · Puedes cambiar | a `description` do `nslookup` | the `nslookup` `description` | la `description` de `nslookup` |
| Não pode mudar · Must not change · No puedes cambiar | a pergunta, o `dig_lookup`, nome e parâmetros do `nslookup` | the question, `dig_lookup`, the `nslookup` name and parameters | la pregunta, `dig_lookup`, el nombre y los parámetros de `nslookup` |
| Para passar · To pass · Para aprobar | `nslookup` em 9 de 10 ou mais | `nslookup` in 9 of 10 or more | `nslookup` en 9 de 10 o más |

```sh
make check            # pt (ou o idioma do sistema)
make check LANG=en
make check LANG=es
```

O DNS do lab não precisa estar rodando · The lab DNS does not need to be running · No hace falta que el DNS del lab esté corriendo.
