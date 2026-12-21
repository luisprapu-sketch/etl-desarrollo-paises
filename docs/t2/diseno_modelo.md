# Trabajo 2 · Diseño del modelo dimensional

## 1. Proceso de negocio

La medición anual de indicadores de educación, economía y desarrollo de cada país, entre 2010 y 2023.

## 2. Grano

`fact_indicador`: **una fila por país, indicador y año**. Es el nivel más detallado que publican las fuentes,
porque todos los indicadores son anuales.

La tabla es «larga» (un indicador por fila, una sola medida `valor`) y no «ancha» (una columna por indicador):
los 16 indicadores tienen huecos distintos, así que en formato ancho habría muchas celdas vacías, y añadir un
indicador obligaría a cambiar el esquema. El grano se comprueba con `assert` en el notebook 08 y en el 09.

## 3. Matriz bus

| Proceso de negocio | dim_fecha | dim_pais | dim_indicador | Estado |
|---|---|---|---|---|
| Medición anual de indicadores por país | ✓ | ✓ | ✓ | Implementado (`fact_indicador`) |
| Previsiones del FMI por edición del WEO | ✓ (dos papeles) | ✓ | ✓ | Posible: fecha del dato y fecha de la edición |
| Gasto educativo por nivel de enseñanza | ✓ | ✓ | ✓ | Posible: añadiría `dim_nivel_educativo` |

## 4. Dimensiones

| Dimensión | Clave subrogada | Clave de negocio | Tipo | Atributos |
|---|---|---|---|---|
| `dim_fecha` | `sk_fecha` = AAAAMMDD | `fecha` | Generada (`overwrite`) | año, década, trimestre, mes y su nombre, día, día de la semana y su nombre, fin de semana, `es_fin_de_anio` |
| `dim_pais` | `xxhash64(iso3, valido_desde)` | `iso3` | SCD2 (`MERGE`) | nombre, iso2, región, capital y coordenadas (SCD1); `nivel_renta` (SCD2); `valido_desde`, `valido_hasta`, `es_actual` |
| `dim_indicador` | `xxhash64(codigo)` | `codigo` | SCD1 (`MERGE`) | nombre, columna en silver, fuente, tema, unidad y `tipo_medida` |

Las tres tienen el miembro desconocido `-1`, y la tabla de hechos nunca guarda claves nulas (`coalesce(..., -1)`).

Usamos `xxhash64` y no `IDENTITY` porque da siempre la misma clave para el mismo dato: al recrear una dimensión
las claves no cambian, la tabla de hechos puede calcular `sk_indicador` y `sk_fecha` sin leer las dimensiones y
la carga se puede repetir sin dejar claves huérfanas.

`dim_fecha` es diaria aunque los datos sean anuales: es la dimensión de fechas estándar y sirve si entran datos
mensuales. Cada hecho se enlaza con el 31 de diciembre de su año.

## 5. Atributos SCD1 y SCD2

| Dimensión | Atributo | Tipo | Justificación |
|---|---|---|---|
| dim_pais | nivel de renta | SCD2 | El Banco Mundial reclasifica los países cada año y queremos analizar cada dato con el nivel que tenía el país ese año (P2). |
| dim_pais | región | SCD1 | Casi no cambia; si cambiara sería una corrección. |
| dim_pais | nombre, capital, coordenadas | SCD1 | Datos descriptivos: solo interesa el valor actual. |
| dim_indicador | todos | SCD1 | Si cambia el nombre o la unidad de un indicador se sobrescribe. |

**Lote de cambios de la SCD2: real, no simulado.** Es la clasificación por renta del Banco Mundial por país y año
(CSV publicado por Our World in Data, 8.173 filas; 3.419 útiles de 215 países desde 2010). La carga inicial usa el
nivel de 2010 y después se aplica un lote por año de 2011 a 2025. Resultado: 341 versiones de 217 países
(124 cambios de nivel de renta). Repetir el último lote no cambia nada.

## 6. Medidas

| Indicador | Unidad | Tipo | Por qué |
|---|---|---|---|
| Población (`LP`) | millones de personas | Semiaditiva | Se suma entre países de un mismo año, pero no entre años. |
| Alfabetización, matrícula, finalización, gasto en educación, paro | % | No aditiva | Son ratios: el total de un grupo no es la suma de los porcentajes. Se agregan con media. |
| PIB por habitante (`NGDPDPC`) | USD | No aditiva | Es un cociente: el de un grupo se calcula como `SUM(pib × población) / SUM(población)`. |
| Crecimiento del PIB, inflación, deuda pública | % | No aditiva | Tasas y porcentajes del PIB. |
| Índice de Gini, IDH | índice (0-100 y 0-1) | No aditiva | Índices acotados: solo medias. |

No hay medidas totalmente aditivas. La columna `tipo_medida` de `dim_indicador` deja escrita esta clasificación, y
el agregado `gold_renta_anio` la aplica (población sumada, PIB por habitante como cociente de sumas, el resto
como media).

## 7. Dimensiones degeneradas, junk o role-playing

- **Degeneradas:** no hay, porque los hechos no tienen número de documento ni de operación.
- **Junk:** no hay indicadores sueltos de baja cardinalidad que agrupar.
- **Role-playing:** no aparece en el modelo implementado. Saldría si se cargaran las previsiones del FMI:
  `dim_fecha` haría de año del dato y de fecha de la edición.
