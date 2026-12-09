# Job del pipeline (Trabajo 2)

Aquí va la definición del Job **exportada desde Databricks** (Jobs & Pipelines → el Job → *View as code* → YAML/JSON).
No se escribe a mano: se crea el Job en la interfaz y se exporta.

## Tareas previstas

```
01a, 01b, 01c  (extracción a bronze)
      ↓
03a, 03b, 03c  (silver por fuente)
      ↓
03d  (silver_paises_anio)
      ↓
05, 06, 07  (dimensiones)
      ↓
08  (fact_indicador, MERGE)
      ↓
09  (calidad: falla el Job si algo no cuadra)  →  10 (vistas de consumo)
```

Requisitos: al menos 3 tareas con dependencias, computación serverless y parámetros por `dbutils.widgets`
(catálogo, esquema, fecha de proceso). Hay que guardar al menos una ejecución correcta.

Fichero a dejar aquí: `pipeline_t2.yml`.
