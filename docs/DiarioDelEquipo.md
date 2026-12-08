# Diario del equipo — GameHub

**Grupo:** 3  
**Nombre del proyecto:** GameHub  
**Miembros actuales:** Javier Muriel, Enrique Purcell, Irene Rufián  
**Antiguos miembros:** Emilio Díaz y Marco Visentin (baja el 02/12/2026)

---

## Histórico de modificaciones del documento

| Versión | Fecha | Realizada por | Breve descripción de los cambios |
|---|---|---|---|
| 1.0.0 | 06/11/2026 | Irene Rufián | Añadidas la reunión 01 y la decisión D-01. |
| 1.1.0 | 08/11/2026 | Marco Visentin | Añadidas la decisión D-02 y la sección "Registro de incidencias". Completado el nombre del proyecto. |
| 1.2.0 | 08/11/2026 | Javier Muriel | Añadida la decisión D-03. |
| 1.3.0 | 02/12/2026 | Irene Rufián | Añadida la reunión 03 y sus decisiones. |
| 2.0.0 | 03/12/2026 | Irene Rufián | Conversión del documento a Markdown (D-13). Unificados los dos registros de incidencias en uno. Actualizada la vigencia de D-05 y D-06. Corregidas erratas. |
| 2.1.0 | 06/12/2026 | Irene Rufián | Añadida la reunión 04. Añadidas las decisiones D-14 a D-17 y la incidencia I-03. |

---

## Actas de reunión

### Reunión 01

| | |
|---|---|
| **Fecha** | 06/11/2026 |
| **Asistentes** | Emilio Díaz, Javier Muriel, Enrique Purcell, Irene Rufián |
| **Ausencias** | Marco Visentin |
| **Orden del día** | Vista general de la documentación que hay que hacer, división de tareas y asignación. |
| **Decisiones tomadas** | D-01 |

**Tareas asignadas**

| Tarea | Responsable | Fecha comprometida |
|---|---|---|
| Redactar en el acta fundacional la identificación del equipo y el tipo de hub. | Emilio Díaz | Antes del 09/11/2026 |
| Documentar en el acta fundacional los roles y las responsabilidades, y hacer la primera versión del diario del equipo. | Irene Rufián | Antes del 09/11/2026 |
| Redactar en el acta fundacional los acuerdos de comunicación. | Enrique Purcell | Antes del 09/11/2026 |
| Redactar en el acta fundacional la política y gestión de ramas. | Javier Muriel | Antes del 09/11/2026 |
| Redactar en el acta fundacional el régimen interno y las sanciones. | Marco Visentin | Antes del 09/11/2026 |

**Punto siguiente:** cada miembro del grupo debe leer el acta fundacional completa y firmarla antes de la entrega.

---

### Reunión 02

| | |
|---|---|
| **Fecha** | 22/11/2026 |
| **Asistentes** | Emilio Díaz, Javier Muriel, Enrique Purcell, Irene Rufián, Marco Visentin |
| **Ausencias** | — |
| **Orden del día** | Organizar y dividir los work items, y establecer el orden de trabajo y la metodología de revisión. |
| **Decisiones tomadas** | D-04, D-05, D-06 |

**Tareas asignadas**

| Tarea | Responsable | Fecha comprometida |
|---|---|---|
| Adapt GameHub explorer #7 y Create GameHub seeders #6 | Emilio Díaz | Antes del 30/11/2026 |
| Adapt Zenodo/fakenodo sync for GameHub #8 | Irene Rufián | Antes del 30/11/2026 |
| Create GameDataset model #2 | Enrique Purcell | Antes del 30/11/2026 |
| Create GameHub table preview #5 | Javier Muriel | Antes del 30/11/2026 |
| Adapt CSV upload flow #4 y Implement GameHub CSV validation #3 | Marco Visentin | Antes del 30/11/2026 |


---

### Reunión 03

| | |
|---|---|
| **Fecha** | 02/12/2026 |
| **Asistentes** | Javier Muriel, Enrique Purcell, Irene Rufián |
| **Ausencias** | — |
| **Orden del día** | Reorganizar el proyecto tras la baja de dos miembros del grupo. |
| **Decisiones tomadas** | D-07, D-08, D-09, D-10, D-11, D-12, D-13 |

**Nota:** las tareas asignadas en la Reunión 02 no se cumplieron por mala organización. Las tareas incompletas se redistribuyen.

**Tareas asignadas**

| Tarea | Responsable | Fecha comprometida |
|---|---|---|
| Actualizar la documentación y hacer el issue #200 (2FA). | Irene Rufián | Antes del 08/12/2026 |
| Hacer #202 (active session management) y #213 (embeddable badge). | Enrique Purcell | Antes del 08/12/2026 |
| Terminar los WIs obligatorios y comprobar que todos hacen su trabajo. | Javier Muriel | Antes del 08/12/2026 |

**Punto siguiente:** antes del 08/12/2026 habrá una reunión de seguimiento para comprobar que todo avanza según lo acordado. Si hay un desequilibrio en la carga de trabajo, se reasignarán las tareas pendientes. Cuando estén terminadas, haremos otra reunión para organizar la presentación y el vídeo.

---

### Reunión 04
 
| | |
|---|---|
| **Fecha** | 06/12/2026 |
| **Asistentes** | Javier Muriel, Enrique Purcell, Irene Rufián |
| **Ausencias** | --- |
| **Orden del día** | Seguimiento del trabajo comprometido en la reunión 03 y aprobación de las decisiones tomadas en los Issues desde entonces. |
| **Decisiones tomadas** | D-14, D-15, D-16, D-17|
 
**Estado del trabajo comprometido en la reunión 03**
 
- **2FA (#200, Irene Rufián):** integradas en `trunk` #23 (campos del modelo), #24 (activar desde el perfil) y #27 (desactivar). #25 (código al iniciar sesión) en revisión. Quedan *Recovery codes* y *Enforce 2FA on every login path*, que dependen de #25.
- **Sesiones (#202, Enrique Purcell):** terminado Active session management e integrado a `trunk`. 
- **WIs obligatorios (Javier Muriel):** #5 (vista previa de la tabla) en curso. 
- **CI/CD y despliegue:** integrados en `trunk` el arreglo de los tests E2E y la carga de datos iniciales en producción .
- **Documentación:** el acta y el diario v2.0.0 se han integrado en `trunk` (#43).
 
**Tareas asignadas**
 
| Tarea | Responsable | Fecha comprometida |
|---|---|---|
| Terminar 2FA | Irene Rufián | 8/12/2026 |
| Hacer los WIs obligatorios | Javier Muriel | 08/12/2026 |
| Hacer Embeddable badge (for GitHub/Websites) | Enrique Purcell | 08/12/2026 |

**Punto siguiente:** establecer una reunión cuando estén terminadas las tareas comprometidas para organizar la presentación y el vídeo.

---

## Registro de decisiones

| ID | Fecha | Decisión | Alternativas descartadas | Motivo | Documentos afectados y versión | Vigencia |
|---|---|---|---|---|---|---|
| D-01 | 06/11/2026 | La documentación se hace en Word. | Hacer la documentación en Markdown. | Si la documentación está en Markdown en el repositorio, puede haber conflictos. | Diario del Equipo EGC.docx; Acta Fundacional EGC.docx | Revocada el 02/12/2026 por D-13 |
| D-02 | 08/11/2026 | Régimen interno de tres avisos acumulables. Al tercero, o ante una falta grave, se escala al tutor. | Sistema de puntos de penalización. Expulsar a un integrante por votación interna. | Es fácil de aplicar, deja constancia en el diario y respeta que solo el profesorado puede dar de baja a un integrante. | Acta Fundacional EGC.docx (V1.4.0); Diario del Equipo EGC.docx (V1.1.0) | Vigente |
| D-03 | 08/11/2026 | Seguir la nomenclatura de ramas `<tipo>/<descripcion-corta>`, con los tipos `feature/`, `fix/`, `docs/`, `refactor/`, `test/`, `chore/` y `hotfix/`. | No usar ninguna nomenclatura y nombrar las ramas libremente. Cualquier otra nomenclatura. | Es una nomenclatura sencilla, con tipos de rama intuitivos que permiten distinguir cada rama. | Acta Fundacional EGC.docx (V1.5.0); Diario del Equipo EGC.docx (V1.2.0) | Vigente |
| D-04 | 22/11/2026 | Dividir el WI 1 en sub-issues, con responsables y un orden de trabajo. | Trabajar directamente sobre el WI sin dividirlo. | Facilita el reparto de tareas, el trabajo en paralelo y el seguimiento del progreso. | Diario del Equipo EGC.docx; GitHub Issues y Projects | Vigente |
| D-05 | 22/11/2026 | Mantener los workflows de GitHub Actions del repositorio original. | Crear workflows nuevos desde cero. | Aprovechar la configuración existente y evitar trabajo innecesario. | Diario del Equipo EGC.docx; repositorio de GitHub | Vigente, con el cambio de trigger de `CI_pytest` aprobado en D-12 |
| D-06 | 22/11/2026 | Revisar los commits de los compañeros antes de integrar los cambios en `trunk`. | Integrar los cambios sin revisión previa. | Detectar errores y mantener la calidad e integridad del código compartido. | Diario del Equipo EGC.docx; Acta Fundacional EGC.docx | Vigente, completada por D-11 |
| D-07 | 02/12/2026 | Seguir con el proyecto como equipo de 3 tras las bajas de Emilio Díaz y Marco Visentin, y proponer al tutor el nuevo alcance. | Abandonar el proyecto. | Los tres integrantes que quedamos nos comprometemos a terminar el proyecto. | Acta Fundacional (V2.0.0); Diario del Equipo | Vigente |
| D-08 | 02/12/2026 | Redefinir los roles: Javier es Project Manager y se encarga del seguimiento; Irene, de documentación y calidad; Enrique, de DevOps. | Mantener los roles originales y dejar sin cubrir el seguimiento y la calidad. | El acta mencionaba funciones que no tenía asignadas nadie. Con tres personas, cada una tiene que cubrir más de un rol. | Acta Fundacional (V2.0.0) | Vigente |
| D-09 | 02/12/2026 | Repartir los WIs: Javier hace newdataset y fakenodo; Irene, #200; Enrique, #202 y #213. | Repartir los WIs obligatorios entre los tres. | Se busca que la carga de trabajo esté equilibrada entre todos los miembros. | Acta Fundacional (V2.0.0); GitHub Issues y Projects | Vigente |
| D-10 | 02/12/2026 | La sesión del servidor se crea después del segundo factor, y el orden de integración de #200 y #202 se acuerda en los Issues. | Que cada uno desarrolle su WI por separado y se resuelvan los conflictos al integrar. | Los dos WIs modifican el login y la cookie de "remember me", así que hay mucho riesgo de conflicto en `trunk`. | Acta Fundacional (V2.0.0); Issues #200 y #202 | Vigente |
| D-11 | 02/12/2026 | Registrar las revisiones y las aprobaciones en el Issue y añadir una definición de terminado al flujo de trabajo. | Seguir aprobando por WhatsApp. | El enunciado pide que las decisiones sean trazables y que el profesorado pueda consultarlas, y WhatsApp no lo permite. | Acta Fundacional (V2.0.0), apartado 5.3 | Vigente |
| D-12 | 02/12/2026 | Ejecutar `CI_pytest` en cualquier push y usar el tipo `feat` en los commits. | Mantener `CI_pytest` solo en `main`, como en la configuración original. | El acta exige que `trunk` pase las pruebas, y con el trigger original eso no se comprobaba. Además, un commit con el tipo `feature:` hace fallar `CI_commits`. | Acta Fundacional (V2.0.0), apartados 5.2 y 6.1; workflow `CI_pytest` | Vigente |
| D-13 | 02/12/2026 | La documentación se hace en Markdown. | Seguir haciéndola en Word. | Los documentos se versionan con Git igual que el código: se ve qué cambió, quién lo cambió y cuándo, y el profesorado puede consultarlo directamente en GitHub. No hace falta subir un PDF nuevo en cada cambio. Los conflictos en Markdown son de texto y se resuelven como en el código, mientras que un .docx no se puede fusionar. | Acta Fundacional (V2.0.0) y Diario del Equipo (V2.0.0), los dos en formato .md | Vigente |
| D-14 | 05/12/2026 | Cuando un work item se divide en sub-issues, se crea una rama por cada sub-issue. El issue padre no tiene rama propia y se cierra cuando todas sus sub-issues están cerradas. | Una sola rama por work item. | El acta pide ramas cortas, ligadas a un Issue concreto e integradas con frecuencia. Con una rama por work item, ninguna sub-issue se podría cerrar hasta el final y aumentaría el riesgo de conflictos en `trunk`. | Acta Fundacional, apartado 5 | Vigente |
| D-15 | 05/12/2026 | La migración de sesiones en #31 conserva el número `003` y la del 2FA (#23) pasa a ser `004`. A partir de ahora, en caso de coincidencia, conserva el número la rama que se integra primero en `trunk`. | Mantener el 2FA como `003` y renumerar la migración de sesiones. | #23 se integró primero y D-10 ya fijaba ese orden. Dos migraciones con el mismo número rompen `flask db upgrade` y `CI_pytest`. | `migrations/versions/`; Issues #23 y #31 | Vigente |
| D-16 | 06/12/2026 | Configurar la variable `DOMAIN` en Render con el dominio público del servicio. Construir las URL de los datasets desde la configuración, sin el `http://` fijo. | Dejarlo como está. Corregir ya el código. | Sin `DOMAIN`, los enlaces a los datasets en el despliegue apuntan a `localhost`, y la aplicación desplegada se va a enseñar en el vídeo y en la defensa. Configurar la variable es inmediato; cambiar el código necesita tests y revisión. | Configuración de Render | Vigente |
| D-17 | 06/12/2026 | No se van a quitar los commits previos al fork. | Reescribir el historial. | Habría que hacer *force push* sobre `trunk` y `main`, que el acta prohíbe (apartado 8.3). Cambiarían los identificadores de todos los commits, se romperían los clones y las ramas abiertas del equipo y dejarían de valer las referencias a commits en los Issues y en el diario. | Repositorio de GitHub (historial de `trunk` y `main`) | Vigente |
| D-18 | 08/12/2026 | Ejecutar fakenodo como servicio independiente en Docker Compose. | Implementarlo como una feature de Rosemary dentro de GameHub. | GameHub puede usar su cliente HTTP de Zenodo cambiando la dirección mediante `ZENODO_API_URL`. Al ejecutarse en otro contenedor, podemos probar la comunicación entre ambos servicios y reiniciar fakenodo por separado. Docker Compose ya forma parte del entorno de desarrollo. | Diario del Equipo; Issues #9 y #10 | Vigente |

---

## Registro de incidencias

Incidencias del régimen interno (apartado 8 del acta fundacional). Las anota el Project Manager, o la gestora de documentación si la incidencia afecta al Project Manager.

Estados posibles: abierta, cerrada (plan de recuperación cumplido) o escalada al profesorado.

| ID | Fecha | Integrante | Incidencia | Medida aplicada | Estado |
|---|---|---|---|---|---|
| I-01 | 02/12/2026 | Emilio Díaz | Deja el equipo. | Se redistribuyen sus tareas (D-09) y se comunica al tutor y al coordinador (D-07). | Cerrada |
| I-02 | 02/12/2026 | Marco Visentin | Deja el equipo. | Se redistribuyen sus tareas (D-09) y se comunica al tutor y al coordinador (D-07). | Cerrada |
| I-03 | 05/12/2026 | Irene Rufián | Dos commits directos en `main` (`4cb80b0` y `b431fa8`) con mensajes que no siguen Conventional Commits. | No se reescribe el historial, porque el *force push* sobre `main` está prohibido. El acta y el diario se integran en `trunk` siguiendo el flujo de trabajo, mediante el issue #43 y la rama `docs/team-diary-v2`. | Cerrada |