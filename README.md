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
- docs/: memoria, informe de calidad y evidencias
- muestras/: muestras pequeñas para pruebas

## Cómo ejecutar

Pendiente de completar.

## Parámetros

Pendiente de completar.
