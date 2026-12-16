# GH-600 - Clase 6 — Seguridad y gobernanza

Escenario: tickets de soporte. 

## Requisitos

- Python 3.11+
- Git
- GitHub CLI (opcional)
- 2 usuarios de GitHub con acceso de escritura y 
- GitHub Copilot CLI para el análisis con IA. 
- No se necesitan PAT para los workflows. 

Usa exclusivamente un repositorio nuevo de laboratorio. Recuerda que si es público, cualquiera podrá ver código, issues y logs, no publiques datos sensibles. 

## Preparación

1. Clona el repositorio localmente.

2. Crea un entorno virtual con `python -m venv .venv` y actívalo con `source .venv/bin/activate` (macOS/Linux) o `.venv\Scripts\Activate.ps1` (PowerShell). No hay dependencias pip.

3. Ejecuta `python -m unittest discover -s tests -v` (8 pruebas). 

4. `python demo.py incident` prueba la recuperación local.

Este comando ejecuta un simulacro de incidente (modificar intencionalmente el comportamiento del método `close`) y recuperación en un repositorio Git local y aislado, sin afectar al repositorio principal ni realizar cambios en GitHub. Su objetivo es demostrar que podemos detectar una regresión, identificar el cambio responsable, revertirlo (utilizando `git revert` para deshacer el cambio defectuoso sin eliminar el historial de Git) y verificar que el sistema vuelve a funcionar correctamente.

5. Instala GitHub Copilot CLI: `npm install -g @github/copilot`, ejecuta `copilot` y usa `/login`. Comprueba `copilot --version`. La IA se usa como asesora, no como identidad privilegiada.

6. Copia `.github/CODEOWNERS.example` a `.github/CODEOWNERS` y reemplaza `@REVIEWER` por su usuario. No uses tu propio login si eres quien crea el PR. El colaborador debe aceptar la invitación.

7. Publica el repositorio nuevo con los siguientes comandos bash:

```bash
gh auth login
git init -b main
git add .
git commit -m 'GH600 clase 6 baseline'
gh repo create gh600-clase6 --public --source=. --remote=origin2 --push
```

La opción pública facilita los controles disponibles en Free/Pro/Team. Si tu organización exige privacidad, utiliza un plan compatible. No publiques credenciales. Comprueba que Github Issues y GitHub Actions estén habilitados, espera el primer CI exitoso antes de seleccionar el check obligatorio.

8. Invita a otro usuario como colaborador con escritura (desde Settings, Collaborators).

9. Configura ruleset y environment siguiendo los labs 1 y 2. No otorgues bypass. Usa un revisor distinto. 

## Laboratorios

- [01 — Guardrails](labs/01-guardrails.md)
- [02 — Mínimo privilegio y HITL](labs/02-hitl.md)
- [03 — Auditoría e incidentes](labs/03-incidentes.md)

## Resultados esperados

- Lab 1: 
   - Check con error y revisión pendiente bloquean PR
   - Con corrección y revisión, se desbloquea. 
   
- Lab 2: 
   - Código HTTP 403 con lectura, espera de aprobación.
   - Código HTTP 201 tras aprobación independiente
   - Sin aprobación no hay escritura. 

- Lab 3: 
   - Baseline 0, regresión 1, revert 0.
   - Tres SHA y evidencias.

## Límites

- El workflow real comprueba un rechazo HTTP, una aprobación independiente mediante la API de historial de revisiones y una creación de issue acotada. 
Si no existe aprobación verificable, falla sin escribir. 

- No es un motor de autorización de producción: un administrador que pueda modificar el workflow también puede cambiar sus controles, protege esos archivos. 

- No reintentar jobs con escritura: lanza una ejecución nueva solo después de comprobar el estado de la anterior. 

- La demo no garantiza exactamente una vez ante fallos de red. 

- El incidente es una regresión deliberada, no un ataque real ni código generado por un modelo. 

- El análisis opcional usa GitHub Copilot. 

- Los logs propios no son audit log organizacional ni trazas distribuidas. 

## Limpieza

1. Cierra PR e issues de laboratorio

2. Borra ramas de práctica cuando ya no se necesiten

3. Conserva evidencia redactada según política

4. Elimina artifacts al terminar si corresponde. 

5. Cancela runs pendientes. 

6. Elimina el repositorio solo cuando estés seguro de no necesitarlo. 

No hay PAT de workflow que revocar. Los archivos de la carpeta runs/ son locales y están ignorados por Git.

## Referencias

- https://learn.microsoft.com/es-mx/training/modules/governance-guardrails-operations/
- https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets
- https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments
- https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/review-deployments
- https://docs.github.com/en/actions/tutorials/authenticate-with-github_token
- https://docs.github.com/en/rest/actions/workflow-runs#get-the-review-history-for-a-workflow-run
- https://docs.github.com/en/copilot/how-tos/copilot-cli/use-copilot-cli/allowing-tools
