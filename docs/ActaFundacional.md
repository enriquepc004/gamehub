# Acta fundacional — GameHub

**Grupo:** 3
**Nombre del proyecto:** GameHub
**Asignatura:** Evolución y Gestión de la Configuración (EGC), curso 2026/2027
**Versión vigente:** 2.2.0 (10/12/2026)

---

## Histórico de modificaciones del documento

| Versión | Fecha | Realizada por | Breve descripción de los cambios |
|---|---|---|---|
| 1.0.0 | 06/11/2026 | Irene Rufián | Creación de la plantilla del documento. |
| 1.1.0 | 06/11/2026 | Enrique Purcell | Definición de los acuerdos de comunicación. |
| 1.2.0 | 06/11/2026 | Irene Rufián | Redacción de roles y responsabilidades. Redacción del apartado "Firmas y conformidad". |
| 1.2.1 | 08/11/2026 | Irene Rufián | Corrección de erratas. |
| 1.3.0 | 08/11/2026 | Emilio Díaz | Redacción de los apartados "Identificación del equipo" y "Tipo de hub". |
| 1.4.0 | 08/11/2026 | Marco Visentin | Redacción del apartado "Régimen interno y sanciones". |
| 1.4.1 | 08/11/2026 | Irene Rufián | Corrección de estilo general del texto. |
| 1.5.0 | 08/11/2026 | Javier Muriel | Redacción del apartado "Política y gestión de ramas". |
| 1.5.1 | 22/11/2026 | Enrique Purcell | Corrección de los workflows que se van a usar. |
| 1.5.2 | 27/11/2026 | Enrique Purcell | Nuevo subapartado sobre la gestión y clasificación de los issues (lección aprendida en el seguimiento). |
| 2.0.0 | 02/12/2026 | Irene Rufián | Decisiones de la reunión 3 tras la baja de dos integrantes: nueva composición del equipo, redefinición de roles, reparto de work items, revisión del flujo de trabajo, ajuste de CI/CD, nuevos apartados sobre fakenodo y entorno de desarrollo, y corrección de erratas. Esta versión indicaba que fakenodo se usaba por defecto en desarrollo y pruebas y que los revisores se asignaban por rotación. |
| 2.1.0 | 06/12/2026 | Irene Rufián | Decisiones D-14 a D-16 de la reunión 04 y normas aprendidas durante el desarrollo: una rama por sub-issue, numeración y comprobación de migraciones, lista de revisión, nueva revisión si la rama cambia tras la aprobación, integración segura en `trunk`, documentación siempre por rama `docs/` y configuración inicial del entorno y variable `DOMAIN` en el despliegue. Corregida la tabla de work items y la referencia a la rotación de revisores. |
| 2.2.0 | 10/12/2026 | Irene Rufián | Actualizado al estado final del proyecto: funcionamiento real de fakenodo en cada entorno (D-18), los siete workflows de GitHub Actions, despliegue en Render y arranque del entorno con fakenodo. Completados los cambios de la versión 2.1.0 que no se habían incorporado al documento. |

---

## 1. Identificación del equipo

**Nombre del grupo:** GameHub

Desde el 02/12/2026 el equipo tiene **tres integrantes**. Dos integrantes dejaron el equipo en esa fecha. La baja se comunicó al tutor y al coordinador de la asignatura y queda registrada en el diario del equipo.

| Nombre y apellidos | UVUS | Correo | Usuario en GitHub | Estado |
|---|---|---|---|---|
| Javier Muriel Salas | XPV4843 | javmursal@alum.us.es | javimuriel | En el equipo |
| Irene Rufián Jiménez | LFK1277 | irerufjim@alum.us.es | irerufjim | En el equipo |
| Enrique Julio Purcell Cichy | SCN8443 | enrpurcic@alum.us.es | enriquepc004 | En el equipo |
| Emilio Díaz Arcenegui | FSS8078 | emidiaarc@alum.us.es | Emiliodiar | Baja el 02/12/2026 |
| Marco Visentin López | CYB6650 | marvislop@alum.us.es | MarcoVL603 | Baja el 02/12/2026 |

---

## 2. Tipo de hub

GameHub es un hub de datasets de videojuegos. En vez de modelos UVL, cada dataset contiene uno o varios ficheros CSV con una lista de juegos de Steam, un juego por fila.

Cada fila recoge los datos básicos de un juego: nombre, fecha de lanzamiento, desarrolladora, géneros, plataformas, precio y valoraciones. Cuando se sube un fichero, GameHub comprueba que el CSV es válido y que tiene todas las columnas obligatorias.

Cada dataset tiene sus propios metadatos: título, descripción, autores, etiquetas y DOI. En la página del dataset se ve una vista previa de los juegos y se pueden descargar los ficheros. Los datos de ejemplo salen del Steam Games Dataset, un catálogo público de más de 120.000 juegos de Steam.

### 2.1. Datasets y columnas

GameHub incluye 4 datasets de ejemplo con 3 ficheros CSV cada uno. Todos los ficheros usan las mismas 15 columnas, tomadas del Steam Games Dataset.

**Por qué varios datasets**

- Cada dataset es una colección con un tema y metadatos propios (título, descripción, autores y etiquetas), igual que en UVLHub cada dataset es una publicación distinta.
- Dentro de cada dataset, los ficheros dividen la colección según un criterio: años, género o sistema. Así cada fichero tiene su propia vista previa y sus propias métricas, y se pueden comparar entre sí.
- El dataset original ocupa unos 440 MB y es demasiado grande para subirlo entero, así que cada fichero contiene una selección de entre 20 y 50 juegos.
- Todos los ficheros tienen las mismas columnas, por lo que basta un único validador, y los datos se pueden unir o comparar entre datasets.
- Son los 12 ficheros del seeder, igual que los 12 ficheros `.uvl` actuales, y también se usan en los tests.

| Columna | Obligatoria | Contenido |
|---|---|---|
| `app_id` | Sí | Identificador del juego en Steam |
| `name` | Sí | Nombre del juego |
| `release_date` | Sí | Fecha de lanzamiento, en formato AAAA-MM-DD |
| `price` | Sí | Precio; 0 si es gratuito |
| `windows` | Sí | `True` o `False` |
| `mac` | Sí | `True` o `False` |
| `linux` | Sí | `True` o `False` |
| `developers` | Sí | Estudios desarrolladores |
| `genres` | Sí | Géneros (Action, Indie, Strategy…) |
| `publishers` | No | Distribuidoras |
| `categories` | No | Modos de juego (Single-player, Multi-player, Co-op…) |
| `tags` | No | Etiquetas de los usuarios (Roguelike, Pixel Graphics…) |
| `metacritic_score` | No | Nota de 0 a 100; 0 si no tiene nota |
| `positive_reviews` | No | Número de reseñas positivas |
| `negative_reviews` | No | Número de reseñas negativas |

Las listas (géneros, etiquetas, etc.) van dentro de un mismo campo separadas por comas, igual que en el dataset original.

> **Nota sobre el CSV de origen:** en el CSV de Kaggle, la cabecera `DiscountDLC count` corresponde en realidad a dos columnas (`Discount` y `DLC count`). A partir de ahí, todos los nombres de columna están desplazados una posición. Hay que corregir la cabecera antes de extraer las columnas.

**Columnas que no se usan**

- **Textos largos:** About the game, Reviews y Notes.
- **Enlaces, imágenes y vídeos:** Header image, Website, Support url, Support email, Metacritic url, Screenshots y Movies.
- **Idiomas:** Supported languages y Full audio languages, porque son listas muy largas.
- **Otras métricas:** Estimated owners, Peak CCU, Required age, Discount, DLC count, User score, Score rank, Achievements, Recommendations y las cuatro columnas de tiempo de juego. Se quitan para simplificar y podrían añadirse en una versión futura.

### 2.2. Los 4 datasets

Cada fichero contiene los juegos que cumplen el filtro, ordenados por número de reseñas positivas.

| Dataset | Juegos que incluye | Ficheros |
|---|---|---|
| Roguelikes indie | Tags con "Roguelike" y Genres con "Indie" | Por año: 2018–2020, 2021–2023, 2024–2025 |
| Free-to-play multijugador | Price = 0 y Categories con "Multi-player" | Por género: Action, Strategy, RPG |
| Mejor valorados | Metacritic score ≥ 85 | Por década: 2000–2009, 2010–2019, 2020–2025 |
| Estrategia por sistema | Genres con "Strategy" | Por sistema: Windows, Mac, Linux |

### 2.3. Fakenodo

Para no depender de Zenodo durante el desarrollo y en los tests, GameHub usa **fakenodo**, un servicio aparte (carpeta `fakenodo/`) que simula la API de Zenodo (D-18). Responde a las operaciones que usa la aplicación: crear, consultar, editar y borrar deposiciones, subir ficheros, publicarlas y crear versiones nuevas. Los DOI que devuelve son ficticios (`10.0000/fakenodo.…`) y todas las versiones de una deposición comparten un *concept DOI*. Los datos se guardan en memoria, así que se pierden al reiniciar el servicio. Fakenodo no intenta replicar Zenodo completo, solo lo que necesita GameHub.

El servicio que se usa se elige con la variable de entorno `ZENODO_API_URL`:

| Entorno | Servicio |
|---|---|
| Docker de desarrollo (`docker-compose.dev.yml`) | fakenodo, en su propio contenedor. nginx publica sus registros en `/fakenodo/records/<id>`. |
| Local con `flask run` | El sandbox de Zenodo, salvo que se arranque fakenodo aparte y se indique su dirección en `ZENODO_API_URL`. |
| Tests | Los tests de `app/features` simulan las respuestas HTTP. Los de `tests/test_fakenodo_*.py` prueban fakenodo directamente y, en los de integración, lo arrancan como servidor HTTP real. |
| Producción (Render) | No hay fakenodo. Sin token de Zenodo, los datasets nuevos se guardan sin DOI y la aplicación lo avisa. |

Los enlaces al registro de cada dataset se construyen a partir de la misma configuración.

---

## 3. Roles y responsabilidades

Cada integrante tiene unas responsabilidades principales, pero todos colaboran en las tareas comunes del equipo cuando hace falta.

- **Project Manager — Javier Muriel.** Coordina el proyecto, planifica las tareas, fija las prioridades, vigila que se cumplan los plazos y organiza al equipo. También se encarga del seguimiento y del registro de incidencias.
- **Gestora de documentación y calidad — Irene Rufián.** Es la principal redactora de la documentación y la encargada de revisarla. También vela por la calidad de las pruebas y apoya al responsable de despliegue en todo lo relacionado con los tests.
- **Responsable de despliegue (DevOps) — Enrique Purcell.** Gestiona el repositorio Git, supervisa la integración, mantiene los workflows de CI/CD y prepara los despliegues. Mantiene también la infraestructura y la configuración necesarias para ejecutar el proyecto. Su prioridad inmediata es dejar los workflows funcionando.
- **Desarrolladores — todos.** Escriben el código de sus work items y sus tests, y revisan el código de sus compañeros.

Además, cada integrante anota en el diario del equipo las decisiones que toma.

### 3.1. Reparto de work items

| Work item | Dificultad | Responsable |
|---|---|---|
| WI newdataset (GameHub, datasets CSV) | Obligatorio | Javier Muriel |
| WI fakenodo | Obligatorio | Javier Muriel |
| #200 Two-factor authentication (2FA) | H | Irene Rufián |
| #202 Active session management | H | Enrique Purcell |
| #213 Embeddable badge | M | Enrique Purcell |

El estado de cada work item y de sus sub-issues se sigue en el GitHub Project del equipo.

En la versión 2.0.0, el reparto indicaba que el badge (#213) dependía del issue #214. El estado final del badge se recoge en el [diario del equipo](DiarioDelEquipo.md#estado-final-del-proyecto-10122026).

**Coordinación entre #200 y #202.** Los dos work items modifican el inicio de sesión y la cookie de "remember me". Antes de empezar, los responsables acuerdan en qué punto se crea la sesión en el servidor, que será después del segundo factor, y en qué orden se integran en trunk. El acuerdo se anota en ambos Issues.

---

## 4. Acuerdos de comunicación

### 4.1. Canales oficiales

- **WhatsApp:** canal principal para la comunicación rápida del día a día: avisos, dudas breves y organización de reuniones.
- **Microsoft Teams:** reuniones online, compartir pantalla y temas que necesiten una explicación más detallada.
- **GitHub (Issues y GitHub Projects):** gestión del trabajo técnico. En el tablero Kanban se registran, asignan y organizan las tareas. Las revisiones y aprobaciones se registran en los Issues para que el profesorado pueda consultarlas.

### 4.2. Frecuencia de las reuniones

El equipo se reúne al menos una vez por semana para revisar el estado del proyecto y el avance de las tareas, detectar bloqueos y planificar la semana siguiente.

La fecha y la hora se acuerdan por WhatsApp con antelación, o al final de la reunión anterior. Si surge un problema importante o hay que tomar una decisión conjunta, se puede convocar una reunión extraordinaria.

### 4.3. Ausencia a las reuniones

Quien no pueda asistir a una reunión debe avisar antes al resto del equipo siempre que sea posible. Después tiene que consultar en el diario del equipo las decisiones tomadas y las tareas que se le hayan asignado. Si hace falta, otro integrante le resume los puntos más importantes.

### 4.4. Registro de decisiones

| Tipo de información | Dónde se registra |
|---|---|
| Decisiones técnicas | Issue correspondiente de GitHub y sus comentarios |
| Prioridades, reparto y planificación | GitHub Project del equipo |
| Acuerdos generales (organización, alcance, cambios en el equipo) | Diario del equipo, con la fecha y una breve descripción |

---

## 5. Política y gestión de ramas

El equipo usa el modelo **EGCFlow**. Tiene dos ramas permanentes, `trunk` y `main`, y el desarrollo se hace en ramas de tarea cortas que se integran con frecuencia en `trunk`.

- **`trunk`:** línea principal de integración. Recibe con frecuencia los cambios de las ramas de tarea. Siempre debe poder construirse, las pruebas tienen que pasar y el resto del equipo tiene que poder seguir trabajando a partir de ella.
- **`main`:** línea de entregas. Solo se actualiza cuando el equipo considera que un estado de `trunk` es lo bastante estable para entregarlo. Cada entrega lleva una etiqueta de versión, por ejemplo `v1.0.0`, `v1.1.0` o `v1.0.1`.
- **Ramas de tarea:** cada una contiene una funcionalidad, una corrección, una mejora de documentación o una refactorización concreta. Se crean desde `trunk` y se integran en `trunk` cuando la tarea está terminada, probada y revisada.

No se crean ramas por persona. Cada rama corresponde a una tarea, incidencia o funcionalidad concreta, para que sea fácil saber qué contiene y relacionarla con su Issue.

Cuando un work item se divide en sub-issues, se crea una rama por cada sub-issue. El issue padre no tiene rama propia y se cierra cuando todas sus sub-issues están cerradas.

### 5.1. Nomenclatura de ramas

Las ramas siguen el formato `<tipo>/<descripcion-corta>`, con la descripción en minúsculas y las palabras separadas por guiones.

| Tipo de rama | Uso |
|---|---|
| `feature/` | Nuevas funcionalidades o mejoras visibles para el usuario |
| `fix/` | Corrección de errores o comportamientos incorrectos |
| `docs/` | Documentación, guías de uso o comentarios explicativos |
| `refactor/` | Mejora de la estructura, la legibilidad o la calidad del código sin cambiar su comportamiento |
| `test/` | Añadir, mejorar o corregir pruebas automatizadas |
| `chore/` | Mantenimiento: dependencias, configuración del proyecto, etc. |
| `hotfix/` | Correcciones urgentes en una versión ya entregada |

### 5.2. Política de commits

Los commits deben ser **atómicos**: cada uno agrupa un único cambio lógico y completo que se pueda entender, revisar o deshacer por separado. No se mezclan en el mismo commit cambios que no tienen relación entre sí, como una corrección de un error, una refactorización y una actualización de dependencias.

Los mensajes tienen que ser descriptivos. No se usan mensajes genéricos como "cambios", "arreglos" o "avance". Siguen la convención **Conventional Commits**, que es la que comprueba el workflow `CI_commits`:

```
<tipo>: <descripción breve del cambio> (#<número-issue>)
```

Tipos permitidos: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `ci`, `style`, `perf`, `build`.

> **Ojo:** en los commits se escribe `feat`, aunque la rama se llame `feature/`. Un commit con el tipo `feature:` hace fallar `CI_commits`.

Ejemplo: `feat: validar columnas obligatorias del CSV (#12)`

### 5.3. Flujo de trabajo

Cada tarea pasa por estos estados del tablero Kanban:

**Backlog → Ready → In progress → In review → Done**

1. **Alta.** Toda tarea empieza como un Issue con tipo, prioridad (P0–P2), work item al que pertenece, responsable y criterios de aceptación. Se añade al tablero en *Backlog*.
2. **Ready.** La tarea pasa a *Ready* cuando todas sus dependencias están en *Done*.
3. **Inicio.** El responsable mueve la tarea a *In progress* y crea su rama a partir de `trunk` actualizado:
   ```bash
   git switch trunk && git pull
   git switch -c feature/descripcion-corta
   ```
4. **Desarrollo.** Se hacen commits pequeños y atómicos con la plantilla del apartado 5.2, y se añaden o actualizan los tests de la funcionalidad. La rama se sube con frecuencia para que se ejecute la CI.
5. **Preparación para revisión.** Se incorporan a la rama los últimos cambios de `trunk` y se resuelven los conflictos que haya:
   ```bash
   git fetch origin
   git merge origin/trunk
   ```
   Después se comprueba que los tests y los linters pasan en local y que la CI de la rama está en verde.
6. **Revisión.** La tarea pasa a *In review*. El responsable pide la revisión a otro integrante mencionándolo en un comentario del Issue, con el nombre de la rama y cómo ha comprobado los criterios de aceptación. WhatsApp se usa solo como aviso adicional. El revisor tiene 24 horas para responder. Para revisar, el revisor:
   - lee todo el código de la rama (`git diff origin/trunk...HEAD`) y comprueba que lo entiende;
   - comprueba que se cumplen todos los criterios de aceptación;
   - ejecuta los tests de todas las features (`python -m rosemary test`) y los linters;
   - si la rama incluye una migración, la comprueba como indica el apartado 5.7;
   - si hay cambios visibles en la web, arranca la aplicación y los prueba a mano;
   - comprueba que los commits siguen el apartado 5.2 y que la rama está al día con `trunk`.
7. **Resultado de la revisión.**
   - Si hay que hacer cambios, el revisor los explica en el Issue y la tarea vuelve a *In progress* (paso 4).
   - Si la revisión es satisfactoria, el revisor deja en el Issue un comentario de aprobación que indica el último commit revisado.
   - Si la rama recibe commits nuevos después de la aprobación (por ejemplo, al traer cambios de `trunk` o al renumerar una migración), el responsable pide otra revisión de esos commits antes de integrar.
8. **Integración.** El responsable integra la rama en `trunk`:
   ```bash
   git switch trunk
   git pull && git merge --no-ff feature/descripcion-corta -m "feat: <descripción> (#<issue>)"
   git push origin trunk
   ```
   El `&&` hace que, si `git pull` falla, no se ejecute el merge sobre un `trunk` desactualizado.
   Después comprueba que la CI de `trunk` está en verde. Si falla, se corrige en ese momento o se revierte la integración con `git revert -m 1 <commit>`.
9. **Cierre.** Se cierra el Issue con un enlace al commit de integración, la tarjeta pasa a *Done* y se borra la rama, tanto en local como en el remoto.
10. **Entrega.** Cuando el equipo acuerda en reunión que `trunk` está estable, el responsable de despliegue integra `trunk` en `main`, crea la etiqueta `vX.Y.Z` y publica la release en GitHub, lo que lanza `CD_dockerhub`.

**Definición de terminado.** Una tarea está en *Done* cuando se cumplen todas estas condiciones:

- El código está integrado en `trunk`.
- Tiene tests y pasan.
- La CI está en verde.
- Otro integrante la ha revisado y aprobado en el Issue.
- El Issue está cerrado.
- Si hacía falta, la documentación está actualizada.
- Si la tarea incluye una migración, se ha comprobado como indica el apartado 5.7.

### 5.4. Uso de pull requests

Para integrar el trabajo en `trunk` no se usan pull requests como mecanismo habitual: la integración se hace directamente con Git, siguiendo el apartado 5.3, y la revisión queda registrada en el Issue. Los pull requests solo se usan para proponer cambios al proyecto de otro equipo. En ese caso, el equipo receptor revisa la propuesta, la discute y decide si la acepta o la rechaza.

### 5.5. Protección de ramas

- No se hacen pushes directos a `main`.
- `main` solo recibe cambios desde `trunk`, cuando el equipo acuerda preparar una entrega estable.
- Cada entrega en `main` lleva una etiqueta que identifica la versión.
- Está prohibido el *force push* sobre `trunk` y sobre `main`.
- La documentación (acta fundacional, diario del equipo, README…) sigue el mismo flujo que el código: rama `docs/`, revisión e integración en `trunk`. Nunca se sube directamente a `main`.
- Si se sube por error un commit a `main`, no se reescribe el historial. El cambio se lleva a `trunk` con una rama de tarea y la incidencia se anota en el diario.

### 5.6. Gestión y clasificación de issues

El equipo organiza y sigue el trabajo con GitHub Issues y GitHub Projects. Cada Issue tiene un tipo, una prioridad, un responsable, el work item al que pertenece y un estado en el tablero Kanban.

**Tipos de issues**

| Tipo | Uso |
|---|---|
| Feature | Nuevas funcionalidades o mejoras del sistema |
| Bug | Corrección de errores o comportamientos inesperados |
| Task | Tareas técnicas u organizativas que no son una funcionalidad nueva |
| Test | Creación o mejora de pruebas automatizadas |
| Documentation | Elaboración o actualización de documentación |
| Chore | Mantenimiento, configuración y actualización de dependencias |

**Niveles de prioridad**

| Prioridad | Significado |
|---|---|
| P0 — Crítica | Errores graves o bloqueos que impiden que el proyecto funcione o que el equipo avance. Se atienden de inmediato. |
| P1 — Alta | Funcionalidades importantes o tareas de las que dependen otros integrantes. Van primero. |
| P2 — Normal | Tareas necesarias sin bloqueos importantes, que se hacen según la planificación. |

### 5.7. Migraciones de base de datos

Las migraciones se numeran de forma correlativa (`001`, `002`, `003`…). En cada archivo, `revision` es su número y `down_revision` el de la migración anterior.

- Si dos ramas crean a la vez una migración con el mismo número, la rama que se integra primero en `trunk` conserva el número. La otra, al traer los cambios de `trunk`, renombra su archivo con `git mv`, actualiza `revision` y `down_revision` y pide otra revisión.
- Antes de pedir la revisión, y el revisor antes de aprobar, se comprueba en local:
  ```bash
  flask db upgrade
  flask db check            # debe indicar "No new upgrade operations detected."
  flask db downgrade <anterior>
  flask db upgrade
  ```
- Al revisar ramas con migraciones distintas, se deshace la migración de una rama (`flask db downgrade <anterior>`) antes de cambiar a la otra, para que la base de datos local no quede en un estado mezclado.

---

## 6. CI/CD

El equipo usa GitHub Actions. Parte de los cinco workflows del repositorio original (D-05), a los que se han añadido `CI_unit` y `CI_e2e`: cinco de integración continua (CI) y dos de despliegue continuo (CD).

### 6.1. Integración continua (CI)

- **`CI_commits`:** se ejecuta en cada push y en cada pull request. Comprueba que los mensajes de commit siguen la convención Conventional Commits.
- **`CI_lint`:** se ejecuta en cada push y en cada pull request. Comprueba la calidad y el formato del código con Flake8, Black e isort.
- **`CI_unit`:** se ejecuta en cada push a cualquier rama y en los pull requests a `main` y `trunk`. Lanza los tests marcados como `unit` de `app/features/` y de `tests/`, incluidos los de fakenodo.
- **`CI_pytest`:** se ejecuta en los push y pull requests a `main`. Comprueba las migraciones (`flask db check`) y ejecuta los tests de `app/features/`, salvo los de Selenium, con una base de datos MariaDB. Su ejecución correcta en `main` es la que activa el despliegue. En las ramas de tarea y en `trunk`, los tests se comprueban con `CI_unit` en cada push y en local antes de pedir la revisión (apartado 5.3).
- **`CI_e2e`:** cada noche y a mano (*Run workflow*). Levanta el entorno de Docker con Selenium y ejecuta los tests `integration` y `e2e` de `app/features/` y de `tests/`.

### 6.2. Despliegue continuo (CD)

- **`CD_dockerhub`:** se ejecuta al publicar una release en GitHub. Construye la imagen Docker de la aplicación y la publica en Docker Hub.
- **`CD_webhook`:** se activa cuando `CI_pytest` termina correctamente tras un push a `main` y pide a Render que despliegue ese commit. Por eso, lo integrado en `trunk` solo llega a Render con una release en `main` (apartado 5.3, paso 10).

El servidor de despliegue (Render) necesita sus propias variables de entorno, configuradas en su panel y no en el repositorio. En particular, `DOMAIN` debe contener el dominio público del servicio, sin `http://` ni barra final. Si falta, los enlaces a los datasets apuntan a `localhost` (D-16).

### 6.3. Normas

- Una rama no se integra en `trunk` si algún workflow de CI ha fallado. Primero hay que corregir el problema.
- Después de cada integración se comprueba que la CI de `trunk` sigue en verde (apartado 5.3, paso 8).
- Los despliegues solo se hacen cuando se cumplen las condiciones de sus workflows.
- El responsable de despliegue mantiene los workflows, con el apoyo de la gestora de documentación y calidad en lo relacionado con las pruebas.

---

## 7. Entorno de desarrollo

Cada integrante tiene que poder levantar GameHub en su máquina, en local o en contenedor, porque en la defensa cada persona enseña su sistema instalado y funcionando.

- El entorno de referencia es **Docker**. Los pasos de instalación y arranque se documentan en el README del repositorio. Para tener GameHub con fakenodo:
  ```bash
  cp .env.docker.example .env
  docker compose -f docker/docker-compose.dev.yml up -d --build web nginx fakenodo
  docker compose -f docker/docker-compose.dev.yml exec web rosemary db:seed --reset -y
  ```
  La aplicación queda en `http://localhost`.
- En cada clon del repositorio se activan una vez los hooks de Git, que comprueban el formato de los commits antes de crearlos:
  ```bash
  git config --local core.hooksPath hooks
  ```
- Para trabajar fuera de Docker, desde la raíz del repositorio:
  ```bash
  export SPLENT_APP=app
  python -m rosemary test   # con python -m, rosemary encuentra el paquete app
  ```
- El fichero `.env` de cada integrante no se sube al repositorio. En su lugar se mantiene un `.env.example` actualizado.
- Qué servicio de Zenodo se usa en cada entorno se explica en el apartado 2.3.
- Antes de la defensa, cada integrante comprueba que puede instalar el proyecto desde cero siguiendo el README.

---

## 8. Régimen interno y sanciones

Las normas de este apartado son obligatorias desde la firma del acta y se aplican por igual a todos los integrantes, incluidos los que tienen roles de coordinación. Su objetivo no es castigar, sino detectar los problemas a tiempo y evitar que el trabajo de una persona acabe recayendo en el resto.

### 8.1. Criterios generales

- **Plazos:** una tarea vence en la fecha comprometida que figure en el acta de la reunión o en su tarjeta de GitHub Project. Se considera terminada cuando cumple la definición de terminado del apartado 5.3.
- **Tiempo de respuesta:** 24 horas para cualquier mensaje, mención en GitHub o petición de revisión que requiera respuesta. Si coincide con fin de semana o festivo, 48 horas.
- **Causas justificadas:** no cuenta como incumplimiento un retraso o una ausencia avisados con antelación por una causa razonable, como enfermedad, exámenes o motivos personales o laborales. No hace falta dar detalles: basta con avisar y, si procede, proponer una nueva fecha.
- **Registro:** el Project Manager anota cada incidencia en el registro de incidencias del diario del equipo, con la fecha, la persona afectada y la medida aplicada. Si la incidencia le afecta a él, la anota la gestora de documentación.

### 8.2. Sistema de avisos

Las incidencias no justificadas se gestionan mediante avisos, que se acumulan durante todo el proyecto. Los comunica por escrito el Project Manager, o la gestora de documentación si la incidencia afecta al Project Manager.

1. **Primer aviso:** se comunica en privado a la persona y se anota en el diario.
2. **Segundo aviso:** reunión breve con el Project Manager y la gestora de documentación para acordar un plan de recuperación con tareas y fechas concretas. Las tareas pendientes de la persona pueden reasignarse.
3. **Tercer aviso:** se escala al tutor siguiendo el procedimiento del apartado 8.4.

Los avisos no se borran del diario. Si la persona cumple el plan de recuperación, se deja constancia de ello.

### 8.3. Conflictos y acciones

| Conflicto | Acción |
|---|---|
| **Retrasos.** La tarea no está terminada en la fecha comprometida. | Si se avisa antes de que venza el plazo, se acuerda una nueva fecha en GitHub Project sin aviso, una sola vez por tarea. Si no se avisa, o tampoco se cumple la nueva fecha, hay aviso. Si el retraso supera 3 días o bloquea el trabajo de otro integrante, el Project Manager puede reasignar la tarea. |
| **Incumplir una tarea.** La tarea no se entrega, se abandona o no cumple lo acordado: no sigue la política de ramas, rompe `trunk` o no supera la revisión. | La persona tiene 48 horas desde que se le notifica para corregirla. Si un cambio rompe `trunk`, el responsable de despliegue puede revertirlo de inmediato. Si no la corrige en ese plazo, hay aviso y la tarea se reasigna. La reasignación se refleja en el Issue y en GitHub Project, para que el trabajo quede atribuido a quien lo hace realmente. |
| **Falta de asistencia a reuniones del equipo.** No acudir a la reunión semanal o a una extraordinaria. | Hay que avisar con al menos 12 horas de antelación, o en cuanto sea posible si es un imprevisto, y ponerse al día en 48 horas con el diario y las tareas asignadas. Una ausencia sin avisar supone un aviso. Dos ausencias seguidas sin avisar se escalan directamente al tutor. |
| **Falta a sesiones obligatorias de la asignatura.** Seguimientos del 9, 23 y 30 de noviembre y defensa del 14 y 16 de diciembre. | Se aplica la penalización de la asignatura: −0,25 puntos por cada seguimiento al que no se asista, y faltar a la defensa deja el proyecto con un 0. Si además no se avisó al equipo, hay aviso. Quien no pueda asistir debe dejar preparada su parte para que otro integrante la presente. |
| **No responder al equipo.** No contestar en el plazo fijado a un mensaje, mención o petición de revisión que le afecte. | Se le recuerda en privado. Si pasan otras 24 horas sin respuesta, hay aviso. Si no responde por ningún canal durante 5 días naturales, se trata como posible abandono y se escala directamente al tutor. |
| **No trabajar.** Pasar 7 días naturales sin actividad en las tareas asignadas (commits, Issues, revisiones) sin justificación, o acumular avisos por falta de implicación. | Se convoca una reunión extraordinaria con la persona para entender qué ocurre y acordar un plan de recuperación de una semana. Si no lo cumple, se escala al tutor y al coordinador de la asignatura para que medien o, si procede, den de baja al integrante. Sus tareas se redistribuyen y, si causa baja, se ajusta el número de WIs según las normas de la asignatura, con la aprobación del tutor. Quien decida dejar el proyecto debe comunicarlo cuanto antes al equipo y al coordinador. |
| **Desacuerdos técnicos u organizativos.** Puntos de vista distintos sobre cómo abordar una parte del trabajo. | Se debate en el Issue correspondiente o en la reunión semanal. Si no hay consenso, se vota por mayoría simple; con tres integrantes no puede haber empate si votan todos. Si alguien se abstiene o no está, decide el responsable del rol afectado o, si no hay uno claro, el Project Manager. La decisión se anota en el diario. Solo se acude al tutor si el desacuerdo bloquea el proyecto. |
| **Diferencias de nivel o de interés.** Unas partes salen mejor que otras por experiencia o motivación. | No se sanciona. El trabajo se reparte según los puntos fuertes de cada uno, y quien domine un tema ayuda al resto con revisiones de código o programación en pareja. Quien se bloquee debe pedir ayuda en cuanto lo detecte, no al final del plazo. |
| **Faltas graves.** Plagio o código copiado sin citar, atribuirse trabajo ajeno, borrar o sobrescribir a propósito el trabajo de otros (por ejemplo, con un *force push* sobre `trunk` o `main`) o faltas de respeto. | Se escala de inmediato al tutor y al coordinador de la asignatura, sin pasar por el sistema de avisos. |

### 8.4. Escalado de conflictos al profesorado

- **Cuándo:** al llegar al tercer aviso, tras 5 días sin respuesta, ante una falta grave o cuando un conflicto bloquee el proyecto durante más de una semana. Los conflictos graves se comunican también al coordinador de la asignatura lo antes posible.
- **Antes de escalar:** se informa a la persona afectada y se le da la oportunidad de explicar su versión, salvo que no responda.
- **Cómo:** el Project Manager envía un correo desde su cuenta institucional al tutor, con copia a todo el equipo, incluida la persona afectada. El correo describe el problema, las fechas, los avisos dados y las medidas ya intentadas, con enlaces a las evidencias (diario del equipo, Issues y GitHub Project). Si el conflicto afecta al Project Manager, el correo lo envía la gestora de documentación.
- **Después:** la comunicación y la respuesta del profesorado se registran en el diario. El equipo acepta lo que decida el profesorado, que puede mediar, reasignar trabajo o dar de baja a un integrante.

---

## 9. Firmas y conformidad

Los integrantes del equipo declaran que han leído y revisado este documento y que están de acuerdo con los acuerdos establecidos, la distribución de roles y responsabilidades, el reparto de work items y las normas de funcionamiento que recoge.

También se comprometen a respetar y cumplir lo establecido en esta acta durante todo el proyecto. Cualquier cambio en los acuerdos debe consensuarse entre los miembros del equipo y quedar documentado.

- **Fecha de aprobación de la versión 1:** 09/11/2026 (firmada por los cinco integrantes iniciales).
- **Fecha de aprobación de la versión 2.0:** 02/12/2026
- **Fecha de aprobación de la versión 2.1.0:** 06/12/2026 (reunión 04)
- **Fecha de aprobación de la versión 2.2.0:** 10/12/2026 (reunión 05)

**Tabla de firmas de la versión 2.0.0**

| Integrante | Firma |
|---|---|
| Javier Muriel Salas | |
| Irene Rufián Jiménez | |
| Enrique Julio Purcell Cichy | |
