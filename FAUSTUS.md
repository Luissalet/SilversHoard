# Silver en Faustus

El manifiesto publica el catálogo MCP del simulador y define las direcciones de la familia. Las herramientas de combates, entrenadores, gimnasios, ligas, copas, arenas, trabajos, retos, personajes y batallas campales siguen usando los datos de Silver.

## Abrir una ficha

Usa `hoard://silver/<tipo>/<id>` con el identificador de la herramienta de Silver. Los tipos son `battle`, `trainer`, `gym`, `league`, `cup`, `arena`, `job`, `run`, `character` y `mass`. Al abrirla desde el Hub, la ficha recibe el foco y queda marcada durante cuatro segundos.

## Personajes de las historias

- `cast_list` enseña los personajes que guardan las demás apps y cuáles tienen ya entrenador; con `changed=true`, aquellos cuya ficha es más nueva que su entrenador.
- `cast_bring {uris}` hace entrenadores de varios a la vez y, con `cup`, empieza una copa entre ellos. `trainer_from_character` hace uno. El mismo personaje tiene siempre el mismo equipo.
- `trainer_refresh_character` propone lo que ha cambiado en la ficha. No lo aplica: la persona conserva o descarta cada cambio.

## Contar un combate

`battle_tell` y `cup_tell` devuelven en prosa un combate terminado o una copa, en Markdown y sin modelo de lenguaje, para usarlo en un texto, leerlo en voz alta o presentarlo.

## Memoria central

Las fichas de gimnasios, ligas y personajes pueden mostrar «Relacionado en la familia» cuando el nombre guardado tiene dos términos distintivos. Silver resuelve la dirección y construye la consulta con el nombre guardado. Las fichas de gimnasios y ligas suspenden la consulta durante la edición. Las descripciones de solo lectura enlazan las direcciones de la familia y las abren a través del Hub.

`x-knowledge` declara metadatos de solo lectura de las tablas de combates y retos. Los resultados y las partidas guardadas se consultan mediante las herramientas MCP de Silver.
