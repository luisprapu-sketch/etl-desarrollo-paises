# Trabajo 2 · Documentación y evidencias

| Fichero | Qué es |
|---|---|
| `T2_Prados_Espi_Memoria.pdf` | Memoria del Trabajo 2 (y su `.docx` editable) |
| `diseno_modelo.md` | Diseño del modelo: proceso, grano, matriz bus, dimensiones, SCD y medidas |
| `arquitectura.md` | Arquitectura de extremo a extremo y justificación de las decisiones |
| `diagrama_arquitectura.png` | Diagrama fuentes → raw → bronze → silver → gold → consumo, con el Job |
| `job_grafo.png` | Grafo del Job `pipeline_t2_desarrollo_paises` (14 tareas) |
| `job_ejecucion.png` | Ejecución correcta del Job |
| `job_historial.png` | Historial de ejecuciones del Job (dos correctas y una cancelada a mano) |
| `fact_describe_history.png` | `DESCRIBE HISTORY` de `fact_indicador` tras la prueba de idempotencia |

La definición del Job está en `jobs/pipeline_t2.yml` y las consultas de las preguntas en `sql/preguntas_negocio.sql`.
