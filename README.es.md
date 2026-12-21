# Silver's Hoard

La sonda de solo lectura `silver_link_health` comprueba la conexión HTTP autenticada del agente sin argumentos ni abrir combates ni arrancar el motor.

Un simulador de combates Pokémon sobre el motor de Pokémon Showdown, con entrenadores, rivales con IA, gimnasios, ligas, combates en tiempo real y páginas jugables que se pueden enviar a amigos. Forma parte de la familia Hoard. [English](README.md)

![Combate](docs/screens/battle.png)

## Qué es

Silver's Hoard ejecuta combates Pokémon de las generaciones 1 a 9, con formatos individuales y dobles, mediante el simulador `@pkmn`. Creas entrenadores (equipo, nivel y estilo de IA, avatar y frases de combate), juegas contra la IA o contra otra persona, o dejas que dos IA luchen y ves la repetición. Además incluye series, torneos, copas, gimnasios, ligas, personajes de los juegos, instalaciones de combate y minijuegos.

En tiempo real, los entrenadores combaten con los mismos equipos en una arena 2D vista desde arriba, con tiempos de recarga en lugar de turnos. Puedes exportar un entrenador o un gimnasio en una sola página HTML jugable con el motor y la IA incluidos.

Funciona en local (puerto 5230 por defecto), guarda sus datos en SQLite y ofrece herramientas mediante un servidor MCP. La interfaz está disponible en inglés y castellano, con el inglés seleccionado por defecto.

## Qué hace

### Entrenadores y equipos
- Crea entrenadores pegando una exportación de Showdown, PokéPaste, JSON o un equipo empaquetado, o armando el equipo en el editor; cada uno tiene nivel y estilo de IA, avatar, título y frases (inicio, último Pokémon, poca vida, victoria, derrota, después del combate).
- Cambio de táctica opcional, como los jefes de los juegos: cuando el equipo baja a la mitad de vida o saca al último Pokémon, la IA cambia de nivel o estilo y el entrenador dice una frase.
- El modelo de lenguaje de la familia (a través de Hoard Hub) puede escribir las frases a partir de un equipo y una personalidad, y la IA puede comentar sus propios movimientos en personaje.
- Avatares: cualquier sprite de entrenador de Showdown, una imagen propia, el arte oficial de personajes y clases de entrenador de los juegos, pixel art a partir de una foto o arte dibujado por Prospero's Hoard.
- Calculadora de daño, análisis de equipos, sets populares, puntos de estadística y regulaciones de Pokémon Champions y opciones para igualar los niveles de combate a 50 o 100.

### Personajes y ligas de los juegos
- Más de 200 líderes de gimnasio, miembros del Alto Mando, campeones, rivales, villanos, Cerebros de la Frontera y otros entrenadores, de Rojo/Azul a la novena generación, con equipos de cada encuentro, revancha, torneo, instalación y combate múltiple.
- Ligas completas de los juegos listas para instalar: gimnasios con medallas, Alto Mando y campeón. Cristal, Rojo Fuego/Verde Hoja, Esmeralda y HeartGold/SoulSilver usan equipos leídos del código de los juegos; el resto se construye con los equipos de los personajes.
- Instalaciones de combate con rachas (Torres Batalla, Metro, Maison, Árbol, Frontera Batalla de HeartGold/SoulSilver) y los diez eventos del Pokéathlon.

### Combates
- Juega contra la IA, entre dos personas en un ordenador o deja que dos IA combatan en segundo plano. La pantalla por turnos muestra sprites, PS, estados, cambios de estadísticas, teracristalización, clima, terreno y trampas, con registro en castellano o inglés, animaciones de movimientos y sonido.
- Los siete niveles de IA incluyen el aleatorio, el maestro (búsqueda de árbol Monte Carlo con poke-engine opcional) y el neuronal (para individuales de las generaciones 1 a 4 y 9 si se configura). La opción de información oculta limita a la IA a lo que se ha revelado en el combate.
- Series de N combates con porcentajes de victoria, KO y MVP; torneos de hasta 64 entrenadores (eliminatoria o liguilla); bancos de pruebas de variantes de equipo; copas con cuadro en vivo donde juegas tus partidos y la IA juega el resto.
- Combates masivos de hasta 1.100 Pokémon en un mismo campo: todos contra todos, ejércitos o muchos contra unos pocos gigantes. Puedes mirar, controlar a un Pokémon o exportar una página jugable.
- Repeticiones con navegación por turnos, avisos de habilidades, estadísticas y un periódico del combate que se puede imprimir. Prueba otro movimiento desde una repetición terminada o guarda una posición sugerida como ejercicio. El reto diario con equipos de alquiler y el cuestionario de tipos son modos de práctica independientes.
- Cada turno de una repetición tiene su propia dirección: copia un enlace a él, guárdalo con un título en el cuaderno de repeticiones o reproduce solo ese turno. Los filtros y las búsquedas del historial quedan en la dirección, así que al volver o recargar siguen ahí.
- Partidas reservadas: una biblioteca de juegos de la familia reserva una hora y esta aplicación deja el combate listo con ese formato. Conserva la misma dirección cuando la reserva se mueve, mientras se juega y como repetición. Al terminar, los minutos y la repetición vuelven a la sesión, turno a turno. También puedes vincular cualquier combate terminado a una sesión ya registrada. Consulta [Sesiones de juego](docs/GAME_SESSIONS.md).
- Abre una sala para jugar con otra persona por turnos o en tiempo real. Los amigos de la misma red pueden entrar por enlace. Configura una URL pública en Ajustes para dar un enlace a quienes estén fuera de la red.

### Tiempo real
- Juega combates individuales, dobles y múltiples de la Frontera en una arena vista desde arriba. En los combates múltiples de la Frontera hay dos entrenadores por lado, con un Pokémon en el campo por entrenador. Los movimientos tienen una recarga propia y, salvo los de prioridad en su perfil normal, un tiempo de preparación; por lo general no gastan PP. En el Castillo Batalla se gastan PP y se conservan entre combates. Puedes apuntar o esquivar golpes, embestidas, proyectiles, rayos, conos y ataques de área. Las explosiones dirigidas al suelo pueden caer donde estaba el objetivo. Los equipos que cumplen las condiciones pueden usar megaevolución, dinamax, gigamax, movimientos Z y ultraexplosión.
- Presentación con pantalla VS, Poké Balls lanzadas, rótulos, fotogramas de impacto, efectos de cámara, público y bocadillos con las frases de los entrenadores.
- Diseñador de arenas propias (rocas, suelos, simetría, plantillas y clima inicial) y suelos tomados de los juegos.
- Efectos de movimiento en pixel art (`pixelfx`) y un explorador de efectos.

### Gimnasios, ligas y copas
- Gimnasios con líder, entrenadores, medalla y reglas de nivel; ligas con gimnasios, Alto Mando, campeón y salón de la fama.
- Mapas de gimnasio andables pintados casilla a casilla, con línea de visión de los entrenadores, hielo, flechas, interruptores y edificios de pixel art; los entrenadores que te ven te retan.
- Decoración animada en los mapas de gimnasio: antorcha, fuente, macizo de flores y estandarte con el color del tipo del gimnasio. Se colocan en el editor del mapa como los edificios, o con `gym_save` (`map.props`, hasta 48 piezas). Se mueven en el editor, al recorrer el gimnasio y en la página jugable, no se pueden atravesar y se quedan quietas si el sistema pide reducir el movimiento.
- Progreso por entrenador: récords, rachas, KO, medallas, logros y una Pokédex de especies usadas, vistas y derrotadas.

### Retratos, sprites y medios
- La biblioteca instalada de retratos PMD ofrece hasta 16 expresiones por forma y paleta (normal y variocolor), visibles en la introducción VS, las barras y las reacciones. Las páginas jugables incorporan la biblioteca instalada cuando está disponible.
- **Retratos** (se abre desde los créditos; `portrait_coverage`) enseña las 16 expresiones de cada forma en las dos paletas, las que faltan y las que casi no se distinguen.
- Sprites, gritos y música de Showdown guardados en caché al primer uso, con animaciones de movimientos y fondos de combate de Showdown. También puedes importar tu propia música y organizarla en listas de reproducción.
- Exportación de combates en vídeo (WebM o MP4 si está disponible la conversión), carteles de entrenador, concursos y bases secretas.

### Compartir con amigos
- Exporta entrenadores, gimnasios y ligas como archivos `.hoardtrainer`, `.hoardgym` y `.hoardleague`. Los entrenadores también se exportan como códigos para compartir o texto de Showdown. Los entrenadores y gimnasios se pueden compartir como **página HTML jugable** con el motor, la IA y los retratos que estén instalados. Al exportar, elige combates por turnos, en tiempo real o deja que tu amigo decida en cada combate. Los retos semanales se juegan siempre por turnos.
- Los amigos pueden devolver un código de resultado. La aplicación reproduce las acciones registradas para comprobar que el resultado coincide con el código. Una partida automatizada también puede superar esa comprobación. Los códigos antiguos por turnos sin un registro de acciones se importan como resultados declarados. Los códigos van sin firma. Ganar un gimnasio da una medalla. La liga de amigos sigue los resultados por temporada y una votación permite elegir la regla del reto semanal.
- Comparte un ejercicio o un paquete de ejercicios como archivo `.silverexercise`.

### Personajes de tus historias
- Un personaje que guarda otra app de la familia (el reparto de una novela) se convierte en entrenador: las palabras de su ficha eligen los tipos del equipo y el estilo de la IA, y vienen con él su retrato, sus frases y su descripción. El mismo personaje tiene siempre el mismo equipo.
- **Reparto** enseña los personajes de las demás apps, marca los que ya combaten aquí y empieza una copa con los que elijas.
- Si el personaje cambia, solo se propone en el entrenador lo que ha cambiado; lo que editaste tú se queda. Una voz nueva no deja viejo el retrato.
- Los combates y las copas se cuentan en prosa, en español o en inglés y sin modelo de lenguaje: las salidas, los derribos, el momento en que cambia, las frases de los entrenadores y una tabla. El texto va a cualquier app que acepte texto.

### Pantallas y gestos
- Inicio enseña las dos esquinas listas para combatir, los últimos combates con los dos equipos como acabaron y lo que está en marcha. Entrenadores e Historial son listas con lo elegido al lado: el equipo y las frases de un entrenador, o la imagen y la crónica de un combate.
- Espacio abre un vistazo de lo elegido; Ctrl K busca entrenadores y hace lo que corresponde a la selección (combatir, enfrentarlos, copa, copiar la crónica, llevarlo a otra app); las cosas se arrastran a la bandeja o sobre un entrenador o un gimnasio. Tema oscuro y claro.

### Pantallas y gestos
- Inicio enseña las dos esquinas listas para combatir, los últimos combates con los dos equipos como acabaron y lo que está en marcha. Entrenadores e Historial son listas con lo elegido al lado: el equipo y las frases de un entrenador, o la imagen y la crónica de un combate.
- Espacio abre un vistazo de lo elegido; Ctrl K busca entrenadores y hace lo que corresponde a la selección (combatir, enfrentarlos, copa, copiar la crónica, llevarlo a otra app); las cosas se arrastran a la bandeja o sobre un entrenador o un gimnasio. Tema oscuro y claro.

### Cambios de los agentes
- Lo que un agente cambia en un entrenador, un gimnasio, una liga o una arena espera aparte, cosa a cosa: un movimiento, un objeto, una frase, el orden del gimnasio. Cada cambio se marca en su sitio, con Conservar y Descartar, y se puede deshacer.

## Límites
- Los sprites y el audio de Showdown que falten se pueden descargar bajo demanda a la caché. Si falta un sprite, el Pokémon puede aparecer con sus iniciales. Las páginas jugables llevan los recursos que se incrustaron al exportarlas.
- En los equipos de personajes tomados de tablas públicas, si faltan los IV o los EV se usan 31 IV y 0 EV. Durante el combate solo se usan objetos equipados.
- En tiempo real, los formatos triples se juegan como individuales. La teracristalización y algunos movimientos de copia o dirigidos a aliados requieren un formato compatible por turnos.
- El nivel maestro busca jugadas en individuales de la novena generación y usa el nivel experto cuando la búsqueda no está disponible. En combates por turnos, el experto evalúa posibles jugadas en individuales y combina las opciones de ambos Pokémon en dobles.
- Los jefes de la Frontera como Espinal y Azucena componen sus equipos a partir de un catálogo de sets.

## Cómo arrancarlo

Requisitos: Node.js 20 o superior, Python 3.11 o superior.

Windows:

```powershell
git clone https://github.com/Luissalet/SilversHoard.git
cd SilversHoard
python -m venv venv
npm ci                                 # motor y cliente
npm run build                          # interfaz y plantilla de la página jugable
venv\Scripts\python -m pip install -r requirements.txt
venv\Scripts\python -m silvers_hoard   # http://127.0.0.1:5230
```

Linux y macOS:

```sh
git clone https://github.com/Luissalet/SilversHoard.git
cd SilversHoard
python3 -m venv venv
npm ci                             # motor y cliente
npm run build                      # interfaz y plantilla de la página jugable
venv/bin/python -m pip install -r requirements.txt
venv/bin/python -m silvers_hoard   # http://127.0.0.1:5230
```

Extras opcionales: `requirements-master.txt` (IA maestra, con la compilación para la novena generación descrita en el archivo), `requirements-video.txt` (captura de vídeo y carteles con Playwright y un navegador compatible) y `requirements-icon.txt` (generación de iconos). Configura `neural_ai_python` en Ajustes para activar la IA neuronal con un entorno de Python independiente. Consulta `neural_ai` en el catálogo de herramientas para ver cómo configurarlo.

El servidor escucha en `127.0.0.1` y usa el puerto `5230` por defecto. Cambia el puerto con `--port` o `SILVER_PORT`, y la dirección de escucha con `--host`. Usa `--browser` para abrir la interfaz al arrancar. `PORT_STRICT=1` exige el puerto solicitado. `SILVER_ALLOWED_HOSTS` añade nombres de servidor admitidos y `SILVER_NODE` indica el ejecutable de Node cuando Ajustes no tiene una ruta válida.

Por defecto, `data/` contiene `silver.db`, `settings.json`, avatares, exportaciones y cachés. Puedes cambiar la carpeta con `--data-dir` o `SILVER_DATA_DIR`. `SILVER_PVP_HOST` define la dirección de escucha del servidor de salas (por defecto, `0.0.0.0`). Su puerto por defecto es 5240 y se puede cambiar en Ajustes. `SILVER_BROWSER_EXECUTABLE` indica el ejecutable del navegador para las capturas.

## Conexión con Faustus y Hoard Hub

- Hoard Hub descubre la aplicación mediante `faustus-plugin.json` (id `silver`, puerto 5230). Silver publica eventos en el bus de la familia e incluye el copiloto de Faustus en la aplicación. Usa `HOARD_COPILOT=0` para desactivar el lanzador. Los clientes HTTP pueden consultar `GET /api/health` y `GET /api/overview`.
- El bloque `x-knowledge` del manifiesto dice a la memoria central de la familia qué sabe esta app: no escribe ningún tipo; los eventos que emite (`silver.battle.ended`, `silver.cup.won`, `silver.run.won`); y las tablas que su catálogo puede leer (`battles`, `runs` sin sus columnas ocultas). Ver docs/KNOWLEDGE.md del Hub.
- `x-family.materials` declara qué tiene la app (combates, entrenadores, copas, gimnasios, ligas, arenas, batallas campales, imágenes y canciones), qué acepta (personajes, archivos de entrenador, imágenes para un entrenador o un gimnasio, canciones MP3) y qué hace (vídeo, página jugable, póster). `GET /api/family/things`, `/things/preview` y `/material` los sirven con una vista dibujada de cada uno.
- Las direcciones de la familia abren combates, entrenadores, gimnasios, ligas, copas, arenas, trabajos, retos, personajes de los juegos y batallas campales en su ficha. Al llegar, la ficha se marca y recibe el foco.
- «Relacionado en la familia» busca en la memoria central por el nombre guardado en fichas de gimnasios, ligas y personajes de los juegos. Las direcciones que aparecen en las descripciones de gimnasios y ligas se pueden abrir. El catálogo de la familia expone metadatos de combates y retos en modo de solo lectura.
- Ejecuta `python mcp_server.py` para usar el puente MCP local por stdio. Una llamada a una herramienta puede arrancar la aplicación si hace falta. Usa `SILVER_BRIDGE_AUTOSTART=0` para conectar solo con una instancia en marcha. `SILVER_URL` indica la URL local y `SILVER_TOKEN_FILE` o `SILVER_TOKEN` proporciona la credencial de la aplicación. Las integraciones HTTP consultan el catálogo en `GET /api/agent/tools` y llaman a una herramienta en `POST /api/agent/call` con su nombre, argumentos y un token Bearer.
- El catálogo lista más de 200 herramientas para los flujos de la aplicación, entre ellas combates por turnos (`battle_start`, `battle_choose`, `battle_practice`, `battle_compare`), reglas y repeticiones en tiempo real (`rt_rules`, `battle_rt_inspect`), equipos (`damage_calc`, `stat_points`), salas (`pvp_open`), práctica (`daily_challenge`, `exercise_pack_export`), recursos (`pmd_library_status`, `music_library`) y formas de compartir (`export`, `import`). La herramienta `trash` permite recuperar entrenadores, gimnasios y ligas de la papelera.

## Estructura del proyecto

| Ruta | Contenido |
|---|---|
| `silvers_hoard/` | Backend FastAPI, controlador de combates, IA, compartir, herramientas MCP |
| `engine/` | Puente Node con `@pkmn/sim`, reglas, comprobaciones de paridad y tests |
| `client/` | Aplicación React, página jugable y página de amigos |
| `mcp_server.py` | Puente MCP para asistentes |
| `scripts/` | Constructores de personajes, sprites, biblioteca PMD y otros datos |
| `docs/` | Notas de funciones y capturas |
| `tests/` | Suite de tests de Python |
| `faustus-plugin.json` | Manifiesto del plugin |

## Desarrollo

```bash
npm test               # tests de Python y luego los del motor
npm run test:engine    # solo los tests del motor
npm run client         # servidor de desarrollo de Vite
python scripts/parity_poke_engine.py   # compara poke-engine con @pkmn/sim (requiere el extra master)
```

Instala los extras de pruebas de Python con `python -m pip install -e ".[dev]"` en el entorno virtual antes de ejecutar `npm test`. Consulta [docs/](docs/) para ver las notas de las funciones y [docs/PMD_LIBRARY.md](docs/PMD_LIBRARY.md) para la biblioteca de retratos.

## Capturas

<details>
<summary>Más capturas</summary>

![Tiempo real](docs/screens/realtime.png)
![Liga](docs/screens/league.png)
![Torneo](docs/screens/tournament.png)
![Página jugable](docs/screens/playable-page.png)
![Resultado de la página jugable](docs/screens/playable-page-result.png)

</details>

## Créditos y licencia

La página de Créditos lista fuentes, licencias y artistas de los sprites. El motor de combate usa Pokémon Showdown a través de los paquetes `@pkmn` (MIT). Los equipos de los juegos proceden de los desensamblados de pret y de tablas públicas como las de Bulbapedia (CC BY-NC-SA 2.5). Los nombres y las descripciones en castellano proceden de PokeAPI. Showdown sirve sprites, gritos y música que pertenecen a sus autores y estudios.

Es un proyecto de aficionados y no está afiliado a Nintendo, Game Freak, Creatures ni The Pokémon Company. Pokémon y los nombres relacionados son marcas de sus propietarios.

Código bajo licencia MIT, véase [LICENSE](LICENSE).
