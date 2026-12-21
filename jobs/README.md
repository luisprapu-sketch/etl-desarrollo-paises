# Job del pipeline (Trabajo 2)

`pipeline_t2.yml` es la definición del Job `pipeline_t2_desarrollo_paises`, exportada desde Databricks
(Jobs & Pipelines → el Job → *View as code* → YAML). El Job se creó en la interfaz.

- **14 tareas** de tipo notebook, todas en cómputo serverless.
- **Parámetros del Job:** `catalogo` (`workspace`), `esquema` (`desarrollo_paises`) y `fecha_proceso`
  (`{{job.start_time.iso_date}}`). Sustituyen a los widgets de `00_config`.
- **Cola activada**, para que dos lanzamientos no se ejecuten a la vez.

```
01a, 01b, 01c            extracción a bronze
      ↓
03a, 03b, 03c            silver por fuente (03b espera también a 01a y 03c a 03a)
      ↓
03d                      silver_paises_anio
      ↓
05, 06, 07               dimensiones
      ↓
08                       fact_indicador (carga inicial + MERGE)
      ↓
09                       calidad de gold: si una comprobación falla, el Job se para
      ↓
10 → 11                  vistas de consumo y preguntas de negocio
```

Las capturas del grafo y de una ejecución correcta están en `docs/t2/`.
