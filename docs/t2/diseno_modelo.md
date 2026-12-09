# Trabajo 2 · Diseño del modelo dimensional

Documento de trabajo para el criterio C1. Lo que se decida aquí pasa luego a la memoria.

## 1. Proceso de negocio

*(Qué proceso medimos. Idea: la medición anual de indicadores de educación, economía y desarrollo de cada país.)*

## 2. Grano

`fact_indicador`: **una fila por país, indicador y año.**

*(Explicar por qué es el nivel más atómico que tenemos y cómo se respeta en la carga.)*

## 3. Matriz bus

| Proceso de negocio | dim_fecha | dim_pais | dim_indicador | *(otras)* |
|---|---|---|---|---|
| Medición de indicadores por país y año | | | | |
| *(otros procesos posibles, aunque no se implementen)* | | | | |

## 4. Dimensiones

| Dimensión | Clave subrogada | Clave de negocio | Tipo | Atributos |
|---|---|---|---|---|
| dim_fecha | | | generada | |
| dim_pais | | iso3 | SCD2 | |
| dim_indicador | | codigo | SCD1 | |

Miembro desconocido `-1` en todas. Elección de clave subrogada (xxhash64 o IDENTITY) y por qué:

## 5. Atributos SCD1 y SCD2

| Dimensión | Atributo | SCD1 / SCD2 | Justificación |
|---|---|---|---|
| dim_pais | nivel de renta | | |
| dim_pais | región | | |
| dim_pais | nombre | | |

Origen del lote de cambios de la SCD2 (real o simulado) y cómo se ha creado:

## 6. Medidas

| Indicador | Unidad | Aditiva / semiaditiva / no aditiva | Por qué |
|---|---|---|---|
| | | | |

Las no aditivas se calculan en la consulta a partir de las aditivas.

## 7. Dimensiones degeneradas, junk o role-playing

*(Valorar si aparece alguna en nuestro dominio. Si no, decir por qué.)*
