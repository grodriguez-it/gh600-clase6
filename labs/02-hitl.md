# Lab 2 — Permisos y aprobación humana

## Preparación

1. En tu repositorio de GitHub ve a Settings → Environments → New environment: 

2. Asigna el nombre `lab-approval`. 

3. Configura: 

    - **Required reviewers** asignando al usuario que aprobará. Incluye al propietario si se permitirá su autoaprobación.

    - Desactiva **Prevent self-review** si el propietario del repositorio debe poder autoaprobar. El código solo permite esta excepción al propietario; los demás iniciadores necesitan otro revisor.

    - Restringe deployment branches a `main` (elige Selected branches and tags primero).
    
    - Deshabilita **Allow administrators to bypass configured protection rules** si está disponible. 
    
4. Guarda la configuración de regla de protección. 

El workflow también comprueba el historial de aprobación por API y rechaza la escritura si no hay aprobación independiente. No usa PAT ni secretos propios. 

En público los artefactos serán ser visibles.

## 1. Ejecutar

1. Desde la pestaña **Actions**, da clic en **Governance HITL**

2. Da clic en **Run workflow** y selecciona `main`. 

Otra forma de hacerlo desde la Terminal:

```bash
gh workflow run governance.yml --ref main
gh run list --workflow governance.yml
```

3. El job readonly usa `issues: read` e intenta crear un issue fijo de laboratorio por REST. Debe resultar en HTTP 403, cualquier otro estado falla el job. 

El job proposal ejecuta pruebas y publica `proposal.json` con los siguientes valores:

    - Repositorio
    - SHA
    - Run
    - Acción
    - Payload acotado.

## 2. Revisar y aprobar

1. En la ejecución, descarga `approved-input` y revisa la propuesta. 

2. Verifica que `execute` está esperando. 

GitHub puede impedir la autoaprobación con **Prevent self-review**. Para permitirla al propietario, desactiva esa opción en el entorno; el código seguirá rechazando la autoaprobación de otros iniciadores.

3. El revisor permitido debe seleccionar **Review deployments**, elegir `lab-approval` y luego seleccionar **Approve and deploy** (no se despliega infraestructura: es solo el nombre del mecanismo). El propietario puede aprobar su propia ejecución si está entre los revisores permitidos y **Prevent self-review** está desactivado; los demás iniciadores necesitan otro revisor.

Puede rechazar en otra ejecución para comprobar que no se crea el issue. Inicia un run nuevo tras verificar el estado anterior.

## 3. Validar

Execute tiene `issues: write`, `actions: read` y `contents: read`. 

1. Comprueba que la propuesta coincide con el SHA y ejecución, y obtiene el historial de aprobación mediante REST. Si es válido, crea un issue fijo. No ejecuta comandos ni acciones arbitrarias propuestas por IA. 

2. Revisa `readonly-evidence`, `approved-input`, `execution-evidence`, el HTTP 201 y el issue creado.

 Si la API de aprobación no responde 200, no se escribe. 
 
3. Cierra el issue al terminar.

4. Ejecuta:

```bash
gh run download RUN_ID --dir evidence
gh api repos/OWNER/REPO/actions/runs/RUN_ID/approvals
```

## Extensión Copilot

1. En la Terminal, ejecuta `copilot --agent auditor --available-tools=view --allow-tool=view`. 

2. Pide leer la propuesta descargada y explicar riesgo y condiciones antes de autorizar. No uses --allow-all-tools. 

La aprobación ocurre en GitHub, no en la respuesta del modelo.

## Conclusión

El mismo endpoint devuelve 403 con una identidad de lectura y 201 con permisos de escritura después de la aprobación. La autorización se comprueba fuera del modelo.
