# GameHub

GameHub es un repositorio de datasets de juegos de Steam en formato CSV, que asigna un DOI a los datasets publicados. Es un fork de [UVLHub](https://github.com/diverso-lab/uvlhub), de [DiversoLab](https://github.com/diverso-lab), adaptado por el equipo **GameHub (Grupo 3)** para la asignatura EGC, curso 2026/27, de la Universidad de Sevilla.

**Despliegue:** https://gamehub-wy0w.onrender.com

Además de los datasets de juegos, GameHub añade fakenodo (un simulador de Zenodo), la autenticación en dos pasos, la gestión de sesiones activas y un badge para insertar cada dataset en otras páginas.

## Documentación

- [Acta fundacional](docs/ActaFundacional.md): alcance, work items, EGCFlow, CI/CD y entornos.
- [Diario del equipo](docs/DiarioDelEquipo.md): reuniones, decisiones e incidencias.

## Arrancar GameHub con Docker

```bash
cp .env.docker.example .env
docker compose -f docker/docker-compose.dev.yml up -d --build web nginx fakenodo
docker compose -f docker/docker-compose.dev.yml exec web rosemary db:seed --reset -y
```

GameHub queda disponible en `http://localhost`. Puedes iniciar sesión como `user1@example.com` con la contraseña `1234`.

Para lanzar los tests:

```bash
docker compose -f docker/docker-compose.dev.yml exec web rosemary test
```

## Hooks de Git

Desde la raíz del repositorio, ejecuta esto una vez en cada clon, en Git Bash en Windows o en el Dev Container de Linux:

```bash
git config --local core.hooksPath hooks
```

- `commit-msg` comprueba la primera línea del mensaje del commit. Usa un Conventional Commit como `feat(upload): validate CSV files (#29)`. El ámbito y la referencia a la issue son opcionales, y un `!` antes de los dos puntos indica un cambio incompatible. Durante un merge se aceptan los mensajes que genera Git y los merges de EGCFlow que empiezan por `Merge `.
- `pre-commit` bloquea los commits que añaden la marca <code>NO&#45;COMMIT</code> en las líneas preparadas. Quítala y vuelve a añadir el archivo corregido antes de hacer el commit.

## Equipo

Javier Muriel (jefe de proyecto), Irene Rufián y Enrique Purcell.
