# LeanWeft

Harness de ingeniería ligero y adaptable para agentes de programación. Desarrolla y mantiene software con menos contexto, código y herramientas innecesarios, sin comprometer la corrección.

[English](README.md) · [Português](README.pt-BR.md)

## Inicio rápido

Pega esto en Claude Code, Codex, Antigravity u otro agente:

```text
Usa LeanWeft de https://github.com/lucas-explica/LeanWeft. Autorizo el acceso de solo lectura a este repositorio público. Lee BOOTSTRAP.md y sigue sus instrucciones en el proyecto actual. Reutiliza una instalación existente; si no existe, usa el modo sin instalación salvo que solicite la configuración nativa. No instales, cambies configuraciones ni guardes memoria sin autorización. Pregunta por mi objetivo si falta.
```

A continuación, describe tu tarea. Si el agente no puede acceder a GitHub, pega el contenido de [BOOTSTRAP.md](BOOTSTRAP.md). El modo sin instalación no requiere Python, Node.js ni servicios adicionales.

## Cómo funciona

LeanWeft adapta el flujo a la tarea y a su riesgo. Una pequeña corrección no necesita el mismo proceso que un producto nuevo o un cambio en un sistema crítico.

- Aclara solo lo que impide la siguiente decisión segura.
- Reutiliza código, bibliotecas y herramientas antes de introducir otros.
- Carga instrucciones especializadas solo cuando son necesarias.
- Valida el comportamiento y los contratos afectados, no solo el código generado.
- Aprende de resultados verificados cuando se autoriza la persistencia.

La instalación predeterminada para Claude/Codex incluye 12 skills de ingeniería, incluida `eh-onboard` manual, con `eh-solve` como única entrada automática. Producto, arquitectura, implementación, pruebas, seguridad y entrega se cargan según la necesidad. Usa `--skills lean` para instalar solo el enrutador o `--skills all` para todas las capacidades. Especialistas, escáneres, hooks y herramientas de aprendizaje son opcionales. Lean incluye las etapas ausentes del core como referencias bajo demanda; las funciones nativas son opcionales y están sujetas a los mismos criterios de evidencia. No impone ningún modelo, stack de aplicación ni servicio externo.

Pide en lenguaje natural encontrar o configurar capacidades de ingeniería. El enrutador incluye orientación para resolver skills y herramientas bajo demanda, sin selección adicional. El agente comprueba primero las skills y herramientas existentes y realiza los pasos aprobados cuando el cliente lo permite; el acceso externo, la instalación y la ejecución siguen requiriendo autorización. No se instala ninguna herramienta externa por defecto.

## Onboarding de desarrolladores

¿Llegas a un proyecto o reto técnico? Pide: `Usa LeanWeft para hacer mi onboarding en 5–10 minutos.` El core también ofrece `/eh-onboard` (Claude) o `$eh-onboard` (Codex). Obtén el contexto mínimo para contribuir con IA, no un curso sobre todo el código. Las instalaciones gestionadas antiguas pueden necesitar seleccionar core explícitamente; consulta [onboarding](docs/onboarding.md).

## Instalación nativa (opcional)

### Deja que tu agente lo instale

Pega esto en Claude Code, Codex o Antigravity desde el directorio del proyecto:

```text
Instala LeanWeft en mi proyecto actual desde https://github.com/lucas-explica/LeanWeft. Autorizo la lectura de este repositorio público y la adición de los archivos predeterminados del harness local. Lee BOOTSTRAP.md y docs/maintenance.md en la misma revisión; identifica el cliente y reutiliza una instalación íntegra. Para una nueva instalación, revisa el código y la vista previa de la instalación gestionada del núcleo desde una copia fuera de mi proyecto; aplica si solo añade los archivos esperados. Si no hay Python, usa adapters/README.md; no instales Python. Conserva las configuraciones y cambios existentes; pregunta solo por conflictos o permisos adicionales. Sin skills extra, dependencias, hooks, memoria de aprendizaje, cambios globales ni commits. Verifica la instalación, indica si hay que reiniciar el cliente y pregunta por mi objetivo.
```

Esta es una solicitud explícita de instalación, no solo de uso sin instalación. Los permisos del cliente siguen vigentes. Si una instalación existente necesita reparación o actualización, revísala por separado.


| Cliente | Skill predeterminada | Instrucciones del proyecto |
|---|---|---|
| Claude Code | `/eh-solve` | `.claude/rules/eh-runtime.md` |
| Codex | `$eh-solve` | `AGENTS.md` |
| Antigravity (experimental, perfil lean) | `eh-solve` mediante skill o prompt | `AGENTS.md` |

Para instalar desde una copia local de confianza, consulta [mantenimiento](docs/maintenance.md) (Python 3.11+ opcional) o [adaptadores manuales](adapters/README.md) (sin Python). Las configuraciones existentes no se sobrescriben en silencio. El instalador gestionado permite previsualizar, actualizar y revertir cambios. La activación depende de la versión del cliente.

## Mantener una instalación existente

Pega esto en tu agente de programación:

```text
Mantén LeanWeft en mi proyecto actual. Autorizo el acceso de solo lectura a https://github.com/lucas-explica/LeanWeft. Lee MAINTENANCE.md y sigue sus instrucciones. Diagnostica primero, pide autorización antes de descargas o cambios, conserva mi configuración y selección, y pregunta qué operación deseo si no la especifico.
```

Consulta el [bootstrap de mantenimiento](MAINTENANCE.md) para actualización, rollback, recuperación y monitorización opcional.

## Documentación

| Guía | Contenido |
|---|---|
| [Seguridad de aplicaciones](docs/security.md) | Amenazas, auditoría y corrección |
| [Inicio rápido](docs/getting-started.md) | Uso sin conexión y recuperación |
| [Flujos](docs/workflows.md) · [Prompts](docs/prompts.md) | Productos nuevos, cambios, pruebas y revisión |
| [Eficiencia](docs/efficiency.md) | Contexto, esfuerzo y complejidad |
| [Reutilización](docs/reuse.md) | Bibliotecas, diseño y arquitectura |
| [Skills](docs/skills.md) · [Herramientas](docs/tools.md) | Descubrimiento y adopción selectivos |
| [Aprendizaje](docs/learning.md) | Conocimiento del proyecto y observación local |
| [Mantenimiento](docs/maintenance.md) · [Configuración](docs/configuration.md) | Instalación, actualizaciones y hooks opcionales |
| [Monitorización](docs/monitoring.md) | Monitorización agregada de uso y evaluación del harness |
| [Validación](docs/validation.md) · [Benchmarks](benchmarks/README.md) | Evidencias, calidad y evaluación |

## Validación y seguridad

Ejecuta `python -m unittest discover -s tests -v` desde la raíz del repositorio. Las pruebas offline verifican comportamientos locales; el ahorro real de tokens y el cumplimiento de los agentes requieren evaluación con clientes reales. Consulta el protocolo de benchmarks para medirlos. LeanWeft no es un sandbox; conserva los permisos y el aislamiento del cliente. Véase [seguridad](SECURITY.md).

## Contribuciones

Consulta [CONTRIBUTING.md](CONTRIBUTING.md). El historial de cambios está en el [changelog](CHANGELOG.md). [Licencia MIT](LICENSE).
