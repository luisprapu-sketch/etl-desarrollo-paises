# ETL Educación y Desarrollo por País

Pipeline sobre Databricks Free Edition: ingesta y calidad del dato en bronze y silver (Trabajo 1) y modelo dimensional en gold, orquestado con un Job (Trabajo 2).

**Autores:** Luis Prados y Alejandro Francisco Espí

## Pregunta de dominio

¿Cómo se relaciona la educación de cada país (matrícula, alfabetización, gasto) con su desarrollo humano y su situación económica entre 2010 y 2023?

Preguntas analíticas (se responden con SQL en el Trabajo 2):

1. ¿Los países que gastan más en educación tienen más matrícula y más finalización de primaria?
2. ¿Qué relación hay entre la alfabetización y la matrícula universitaria y el IDH?
3. ¿Afectan la inflación o la deuda pública al gasto educativo?
4. ¿Qué regiones han mejorado más su educación entre 2010 y 2023?
5. ¿Los países más desiguales (índice de Gini) tienen menos matrícula universitaria?

## Fuentes

La clave común es el **código ISO3 del país + el año**.

| Fuente | Qué aporta | Formato | Licencia |
|---|---|---|---|
| [Banco Mundial, World Development Indicators](https://api.worldbank.org/v2) | 10 indicadores de educación y desigualdad, y la lista de países | API REST, JSON | CC BY 4.0 |
| [FMI, DataMapper](https://www.imf.org/external/datamapper/api/v1) | PIB por habitante, población, crecimiento, inflación y deuda pública | API REST, JSON | Términos de uso del FMI: gratuito para uso no comercial, citando la fuente |
| [PNUD, Índice de Desarrollo Humano](https://hdr.undp.org/data-center/documentation-and-downloads) | IDH de cada país y año | CSV | CC BY 3.0 IGO |
| [Banco Mundial, clasificación por nivel de renta (vía Our World in Data)](https://ourworldindata.org/grapher/world-bank-income-groups) | Nivel de renta de cada país y año: lote de cambios de la SCD2 de `dim_pais` (Trabajo 2) | CSV | CC BY 4.0 |

Ninguna fuente necesita clave, así que el repositorio no contiene credenciales.

## Estructura

- notebooks/: notebooks de Databricks, numerados en orden de ejecución (ver notebooks/README.md)
- src/: funciones reutilizables
- docs/: memoria, informe de calidad y evidencias (docs/t2/: diseño del modelo, arquitectura y evidencias del Trabajo 2)
- jobs/: definición del Job de Databricks exportada (Trabajo 2)
- sql/: consultas SQL de las cinco preguntas de negocio (Trabajo 2)
- muestras/: muestras pequeñas para pruebas

## Cómo ejecutar

Requisitos: una cuenta de Databricks Free Edition con Unity Catalog. Ninguna fuente necesita clave.

1. En Databricks, **Workspace → Create → Git folder** y pega la URL de este repositorio.
2. Abre los notebooks de la carpeta `notebooks/` y ejecútalos con **Run all**, en este orden:

   | Paso | Notebook | Qué hace |
   |---|---|---|
   | 1 | `00_config` | Crea el esquema y el volumen `raw`, y define parámetros y nombres de tabla |
   | 2 | `01a`, `01b`, `01c` | Descargan las tres fuentes a `raw` y cargan las tablas bronze |
   | 3 | `02_perfilado` | Perfila las tres fuentes y lista los problemas de calidad |
   | 4 | `03a`, `03b`, `03c` | Limpian cada fuente a silver (R01-R16), con cuarentena y restricciones Delta |
   | 5 | `03d_silver_paises_anio` | Une las tres fuentes por país y año (R17-R18) |
   | 6 | `04_metricas_calidad` | Calcula la calidad de bronze y silver en `calidad_metricas` |

   No hace falta ejecutar `00_config` a mano en los demás: cada notebook lo llama con `%run ./00_config`.
3. Todos los notebooks se pueden volver a ejecutar enteros sin errores ni filas duplicadas (las tablas se sobrescriben).

**Si Databricks no tiene salida a Internet**, los notebooks 01 usan la copia que haya en el volumen. Para tenerla, desde la raíz del repositorio en tu ordenador:

    python src/descargar_apis.py

y sube cada fichero de `descargas/` a su carpeta del volumen: `/Volumes/workspace/desarrollo_paises/raw/banco_mundial/`, `.../fmi/` y `.../idh/`.

## Parámetros

Se definen como widgets en `00_config` y los usan todos los notebooks. Se pueden cambiar en la barra de widgets de arriba del notebook sin tocar el código.

| Widget | Valor por defecto | Para qué sirve |
|---|---|---|
| `catalogo` | `workspace` | Catálogo de Unity Catalog donde se crean las tablas |
| `esquema` | `desarrollo_paises` | Esquema donde se crean el volumen y todas las tablas |
| `volumen_raw` | `raw` | Volumen donde se guardan los ficheros crudos de cada fuente |
| `anio_inicio` | `2010` | Primer año que se descarga y se acepta en silver |
| `anio_fin` | `2023` | Último año que se descarga y se acepta en silver |
| `fecha_proceso` | fecha de hoy | Fecha del lote que se procesa (Trabajo 2); desde el Job llega como parámetro |

Los indicadores que se descargan (10 del Banco Mundial y 5 del FMI) están en los diccionarios `INDICADORES_BM` e `INDICADORES_FMI` de `00_config`. Si cambias los años, cambia también `ANIO_INICIO` y `ANIO_FIN` en `src/descargar_apis.py`.

## Trabajo 2 · Modelo dimensional y orquestación

Capa gold en estrella sobre las tablas silver del Trabajo 1. Grano de la tabla de hechos: **una fila por país, indicador y año**.

| Tabla | Tipo | Contenido | Carga |
|---|---|---|---|
| `fact_indicador` | Hechos | 33.633 filas de 16 indicadores (2010-2023) | Carga inicial + `MERGE` incremental idempotente |
| `dim_pais` | Dimensión SCD2 | 341 versiones de 217 países: el nivel de renta guarda histórico | `MERGE` SCD2 año a año |
| `dim_indicador` | Dimensión SCD1 | Los 16 indicadores con su fuente, unidad y tipo de medida | `MERGE` SCD1 |
| `dim_fecha` | Dimensión generada | Un día por fila de 2010 a 2023 (`sequence()` + `explode()`) | `overwrite` |
| `gold_pais_anio` | Vista de consumo | Una fila por país y año, una columna por indicador | `CREATE OR REPLACE VIEW` |
| `gold_renta_anio` | Agregado | Una fila por nivel de renta y año | `overwrite` |

Todas las dimensiones tienen el miembro desconocido `-1` y claves subrogadas deterministas con `xxhash64`.

### Cómo ejecutar el Trabajo 2

Antes, descarga el CSV de la clasificación por renta ([enlace](https://ourworldindata.org/grapher/world-bank-income-groups.csv?v=1&csvType=full&useColumnShortNames=false)) y súbelo a la carpeta `/Volumes/workspace/desarrollo_paises/raw/renta_historica/` del volumen: es el lote de cambios de `dim_pais`. Después, con las tablas silver creadas, ejecuta con **Run all** en este orden:

| Paso | Notebook | Qué hace |
|---|---|---|
| 1 | `05`, `06`, `07` | Dimensiones: `dim_fecha`, `dim_indicador` y `dim_pais` |
| 2 | `08_gold_fact_indicador` | Carga inicial, `MERGE` incremental y prueba de idempotencia |
| 3 | `09_gold_calidad` | Grano, claves huérfanas, sumas de control frente a silver y SCD2; falla si algo no cuadra |
| 4 | `10_gold_vistas_consumo` | Vista `gold_pais_anio` y agregado `gold_renta_anio` |
| 5 | `11_preguntas_negocio` | Las cinco preguntas en SQL (también en `sql/preguntas_negocio.sql`) |

El pipeline completo (extracción → silver → gold → preguntas) está orquestado por el Job `pipeline_t2_desarrollo_paises`, con 14 tareas en serverless y parámetros `catalogo`, `esquema` y `fecha_proceso`. Su definición está en `jobs/pipeline_t2.yml`. El diseño del modelo, la arquitectura y las capturas de evidencia están en `docs/t2/`.
