# ETL Educación y Desarrollo por País

Pipeline de ingesta y calidad del dato (Trabajo 1) sobre Databricks Free Edition. Continúa en el Trabajo 2 (modelo dimensional y lakehouse).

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

Ninguna fuente necesita clave, así que el repositorio no contiene credenciales.

## Estructura

- notebooks/: notebooks de Databricks, numerados en orden de ejecución (ver notebooks/README.md)
- src/: funciones reutilizables
- docs/: memoria, informe de calidad y evidencias (docs/t2/: diseño del modelo, arquitectura y evidencias del Trabajo 2)
- jobs/: definición del Job de Databricks exportada (Trabajo 2)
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

Los indicadores que se descargan (10 del Banco Mundial y 5 del FMI) están en los diccionarios `INDICADORES_BM` e `INDICADORES_FMI` de `00_config`. Si cambias los años, cambia también `ANIO_INICIO` y `ANIO_FIN` en `src/descargar_apis.py`.

## Trabajo 2 · Modelo dimensional (en curso)

Capa gold en estrella sobre las tablas silver del Trabajo 1:

| Tabla | Tipo | Grano / contenido |
|---|---|---|
| fact_indicador | Hechos | Una fila por país, indicador y año |
| dim_pais | Dimensión SCD2 | Países con histórico (nivel de renta) |
| dim_indicador | Dimensión SCD1 | Los 16 indicadores y su tipo de medida |
| dim_fecha | Dimensión generada | Fechas del periodo de los hechos |

Notebooks 05 a 11 (ver notebooks/README.md), orquestados con un Job (jobs/). El diseño y la arquitectura se
documentan en docs/t2/.
