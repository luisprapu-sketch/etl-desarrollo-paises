# Trabajo 2 · Arquitectura

Documento de trabajo para el criterio C3. El diagrama va en `docs/t2/diagrama_arquitectura.png` y en la memoria.

## 1. Diagrama de extremo a extremo

![Arquitectura](diagrama_arquitectura.png)

Fuentes → raw → bronze → silver → gold → consumo, todo en Unity Catalog (`workspace.desarrollo_paises`) y
orquestado por el Job `pipeline_t2_desarrollo_paises` (definición en `jobs/pipeline_t2.yml`).

| Capa | Qué hay | Notebooks |
|---|---|---|
| Fuentes | API del Banco Mundial (JSON), API DataMapper del FMI (JSON), CSV del IDH del PNUD y CSV de clasificación por renta (Banco Mundial vía OWID, lote de cambios de la SCD2) | — |
| Raw | Volumen `raw`: cada respuesta guardada en bruto, sin tocar. Si la API falla se usa la última copia (fallback) | 01a, 01b, 01c |
| Bronze | `bronze_banco_mundial`, `bronze_paises`, `bronze_fmi`, `bronze_idh`: Delta, todo como texto, con `_ingest_ts` y `_source_file` | 01a, 01b, 01c |
| Silver | Una tabla limpia por fuente más `silver_paises` y `silver_paises_anio` (país-año con las tres fuentes); lo que no pasa las reglas va a cuarentena | 03a–03d |
| Gold | Modelo en estrella: `dim_fecha`, `dim_indicador`, `dim_pais` (SCD2) y `fact_indicador` | 05–08 |
| Consumo | Vista `gold_pais_anio`, agregado `gold_renta_anio` y las preguntas de negocio en SQL | 10, 11 |

## 2. Decisiones

### ETL frente a ELT

**ELT.** Primero se carga el dato tal cual llega (raw y bronze, todo como texto) y las transformaciones se hacen
después dentro de Databricks, con Spark. Así:
- Si una regla de limpieza está mal, se corrige y se vuelve a ejecutar desde bronze sin volver a llamar a las APIs.
- Queda el dato original para auditar qué llegó y cuándo (`_ingest_ts`, `_source_file`).
- El cómputo está donde están los datos; no hace falta un servidor de transformación aparte.

### Por qué medallion

Cada capa tiene una responsabilidad y se puede comprobar por separado:
- **Bronze** = lo que dio la fuente. No se pierde nada.
- **Silver** = dato limpio y tipado, con las reglas de calidad y la cuarentena. Es reutilizable para otros análisis.
- **Gold** = modelo pensado para consultar (estrella y vistas), con claves subrogadas e histórico.

Con tres fuentes de formatos distintos (dos JSON y dos CSV, uno en Latin-1), separar las capas evita mezclar en un
mismo paso la descarga, la limpieza y el modelado.

### Batch frente a streaming

**Batch.** Los indicadores son **anuales** y las fuentes se actualizan unas pocas veces al año. Un flujo en
streaming no aportaría nada y costaría más. El Job se lanza a mano o se programaría, por ejemplo, una vez al mes;
cada ejecución recibe `fecha_proceso` (por defecto, la fecha de inicio del Job).

### Estrategia de carga de cada tabla

| Tabla | Capa | Estrategia | Por qué |
|---|---|---|---|
| `bronze_*` | Bronze | `overwrite` | Cada extracción trae la foto completa de la fuente y es pequeña. Repetirla da el mismo resultado (idempotente). |
| `silver_*` y cuarentenas | Silver | `overwrite` | Se recalculan enteras desde bronze; así un cambio en una regla se aplica a todo el histórico. |
| `silver_paises_anio` | Silver | `overwrite` | Une las tres fuentes; se recalcula entera en cada ejecución. |
| `dim_fecha` | Gold | `overwrite` | Se genera con `sequence()` + `explode()`; no depende de ninguna fuente. |
| `dim_indicador` | Gold | `MERGE` (SCD1) | Si cambia el nombre o la unidad de un indicador se sobrescribe; no interesa el histórico. |
| `dim_pais` | Gold | `MERGE` (SCD2) | El nivel de renta cambia con los años y se quiere analizar cada dato con el nivel que tenía el país **ese año**. Nombre, región y capital son tipo 1. |
| `fact_indicador` | Gold | Carga inicial + `MERGE` incremental | Clave `(iso3, sk_indicador, sk_fecha)`: un lote nuevo actualiza o inserta sin duplicar. Repetir el lote no cambia nada. |
| `gold_pais_anio` | Consumo | Vista (`CREATE OR REPLACE VIEW`) | No copia datos y siempre enseña lo último de los hechos. |
| `gold_renta_anio` | Consumo | `overwrite` | Agregado pequeño; se recalcula entero. |

### Dónde se controla la calidad

1. **Extracción (01):** timeout, reintentos con backoff y control de códigos HTTP; fallback a la última copia.
2. **Silver (03):** reglas R01–R18 (agregados, tipos, rangos imposibles, duplicados, países sin datos…). Lo que no
   pasa va a tablas de **cuarentena** en vez de borrarse, y hay **CHECK constraints** en las tablas Delta.
3. **Métricas (04):** `calidad_metricas` mide completitud y validez antes y después de limpiar.
4. **Gold (05–08 y 10):** cada notebook termina con `assert` (claves únicas, miembro `-1`, sin huérfanos,
   idempotencia del MERGE).
5. **09 calidad:** va justo antes de las vistas de consumo. Si una comprobación falla, el Job se para y no se
   publican datos malos.

### Producción

- **CI/CD:** el código está en GitHub y Databricks lo usa a través de un Git folder. El siguiente paso sería
  trabajar con ramas y pull requests y desplegar el Job con Databricks Asset Bundles a partir de
  `jobs/pipeline_t2.yml`, con un entorno de desarrollo y otro de producción (cambiando el parámetro `esquema`).
- **Monitorización:** historial de ejecuciones del Job, el notebook 09 como barrera y `calidad_metricas` para
  seguir la calidad en el tiempo. En producción se activarían las notificaciones del Job por correo si falla
  (ahora no están configuradas).
- **Costes:** todo en serverless, que solo cobra mientras se ejecuta. El modo *performance optimized* arranca más
  rápido pero cuesta más; para un proceso anual bastaría el modo estándar.
- **Seguridad:** permisos con Unity Catalog (`GRANT` sobre el esquema a cada usuario). Las APIs no necesitan clave,
  así que no hay secretos en el código; si los hubiera, irían en *secret scopes*.
- **Datos personales:** no hay. Todos los datos son agregados por país y año.

### Qué cambiaría si el volumen se multiplicase por 1 000

- **Bronze incremental:** pasar de `overwrite` a añadir solo lo nuevo (por ejemplo con Auto Loader para los
  ficheros del volumen) en vez de releer todo.
- **Silver y gold incrementales:** procesar solo el lote de `fecha_proceso` con `MERGE`, no recalcular el histórico.
- **Organización física:** *liquid clustering* (o particiones) de `fact_indicador` por año e indicador, y
  `OPTIMIZE` periódico para no acumular ficheros pequeños.
- **Código:** evitar `collect()` y `count()` innecesarios y mover las comprobaciones pesadas a consultas agregadas.
- **Cómputo:** revisar tamaño y tiempo de las tareas y, si hiciera falta, separar el Job en varios por fuente.
