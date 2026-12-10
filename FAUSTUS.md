# Silver en Faustus

El manifiesto publica el catálogo MCP del simulador y define las direcciones de la familia. Las herramientas de combates, entrenadores, gimnasios, ligas, copas, arenas, trabajos, retos, personajes y batallas campales siguen usando los datos de Silver.

## Abrir una ficha

Usa `hoard://silver/<tipo>/<id>` con el identificador de la herramienta de Silver. Los tipos son `battle`, `trainer`, `gym`, `league`, `cup`, `arena`, `job`, `run`, `character` y `mass`. Al abrirla desde el Hub, la ficha recibe el foco y queda marcada durante cuatro segundos.

## Memoria central

Las fichas de gimnasios, ligas y personajes pueden mostrar «Relacionado en la familia» cuando el nombre guardado tiene dos términos distintivos. Silver resuelve la dirección y construye la consulta con el nombre guardado. Las fichas de gimnasios y ligas suspenden la consulta durante la edición. Las descripciones de solo lectura enlazan las direcciones de la familia y las abren a través del Hub.

`x-knowledge` declara metadatos de solo lectura de las tablas de combates y retos. Los resultados y las partidas guardadas se consultan mediante las herramientas MCP de Silver.
