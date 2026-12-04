# Memoria — parte del clima (borrador)

Borrador de Alejandro con las secciones de la fuente meteorológica. Está ordenado por fases
del pipeline; hay que repartirlo en los apartados que pida el guion oficial de la memoria.

---

## 1. Fuente

Open-Meteo Historical Weather API, endpoint `https://archive-api.open-meteo.com/v1/archive`.
No requiere clave de acceso, por lo que el repositorio no contiene credenciales.

Parámetros usados, todos definidos como widgets en `00_config` y no escritos a mano en el código:

| Parámetro | Valor |
|---|---|
| Coordenadas | 40.4168, -3.7038 (Madrid) |
| Periodo | 2024-01-01 a 2024-12-31 |
| Zona horaria | Europe/Madrid |
| Variables diarias | `temperature_2m_max`, `temperature_2m_min`, `precipitation_sum`, `rain_sum`, `wind_speed_10m_max` |

**Pendiente:** completar la cita y la licencia de Open-Meteo en el apartado de fuentes.

## 2. Extracción (`01b_extraccion_clima`)

La llamada HTTP se hace con `get_texto()` de `src/peticiones_http.py`, una función compartida que
también sirve para la API de festivos. Incorpora:

- **Timeout** de 15 segundos, para que una API que no responde no deje el notebook colgado.
- **Tres reintentos** con espera creciente (2, 4 y 8 segundos), para no insistir de golpe sobre un
  servidor saturado.
- **Control de códigos HTTP** diferenciado: un 200 devuelve el contenido; un 429 o un 5xx significan
  que el problema es del servidor y se reintenta; cualquier otro 4xx significa que la petición está
  mal construida (por ejemplo una fecha inválida), y repetirla daría el mismo error, así que falla
  en el momento en lugar de perder tiempo.

Si aun así la API no responde, el notebook recurre a la copia guardada en el volumen y solo se
detiene si tampoco existe esa copia.

La respuesta se guarda **sin modificar** en
`/Volumes/workspace/accidentes_madrid/raw/clima/clima_madrid_2024.json`. Es un requisito de la capa
raw: el fichero crudo tiene que ser exactamente lo que contestó la API.

### Particularidad de esta fuente

Open-Meteo no devuelve filas, sino un objeto con **seis arrays paralelos** (uno por variable, más
las fechas), todos de la misma longitud. Para convertirlo a una fila por día se usa `arrays_zip`,
que une los seis arrays en uno solo de estructuras, y `explode`, que convierte cada estructura en
una fila. Las otras dos fuentes del trabajo (XLSX y la API de festivos) ya llegan como filas y no
necesitan este paso.

### Capa bronze

La tabla `bronze_clima_diario` guarda **todas las columnas como texto**, sin interpretar, siguiendo
el mismo criterio que las otras dos fuentes. Se añaden dos columnas técnicas: `_ingest_ts` (momento
de la ingesta) y `_source_file` (fichero del que salió cada fila).

Resultado: **366 filas**, una por día de 2024, que es bisiesto.

### Idempotencia

La escritura usa `mode("overwrite")`, de modo que volver a ejecutar el notebook reemplaza la tabla
en lugar de añadir filas.

**Evidencia:** el notebook se ejecutó dos veces seguidas y `DESCRIBE HISTORY` muestra dos
operaciones `CREATE OR REPLACE TABLE AS SELECT` (versiones 0 y 2). La segunda registra
`numRemovedFiles: 1`, es decir, borró el fichero anterior. El recuento se mantuvo en 366 filas y no
pasó a 732. *(Captura: historial de la tabla.)*

## 3. Perfilado (`02_perfilado`, sección 3)

Se aplica `perfilar()`, la misma función que se usa con accidentes y festivos, para que las tres
fuentes se midan con el mismo criterio. A continuación vienen las comprobaciones propias de una
serie diaria, que un perfilado genérico no puede deducir:

- Cobertura del calendario: comparar las fechas presentes contra el año completo generado con
  `sequence`, para detectar días ausentes.
- Fechas repetidas.
- Nulos y valores no convertibles a número en cada variable.
- Mínimo, máximo y media de cada variable, que son los que permiten fijar y justificar los umbrales
  de la regla R13.
- Coherencia entre variables.

Estas comprobaciones son las que justifican las reglas R13 y R14: no se eligieron de antemano, sino
a partir de lo que mostró el perfilado.

## 4. Reglas de calidad

### R13 — Rangos plausibles y coherencia

| Comprobación | Umbral | Justificación |
|---|---|---|
| Temperatura máxima y mínima | entre −20 y 50 °C | Deja fuera cualquier valor imposible en Madrid con margen amplio sobre los extremos históricos registrados. **Pendiente: citar la fuente de esos extremos.** |
| Precipitación y lluvia | entre 0 y 200 mm | No puede ser negativa; el límite superior deja holgura sobre el récord diario. |
| Viento máximo | entre 0 y 200 km/h | No puede ser negativo; el límite superior está muy por encima de cualquier racha registrada. |
| Máxima ≥ mínima | — | Coherencia interna: una máxima menor que la mínima indica un error de origen. |
| Lluvia ≤ precipitación | margen de 0,01 | La lluvia está contenida dentro de la precipitación total, que incluye además nieve y granizo. El margen absorbe errores de redondeo. |

Las filas que incumplen cualquiera de estas condiciones se desvían a una tabla de cuarentena con el
motivo concreto del rechazo escrito en una columna, en lugar de descartarse en silencio.

### R14 — Calendario completo y sin repetidos

- Se genera el año entero con `sequence` y se restan las fechas presentes, para detectar días que
  falten.
- Se agrupa por fecha para detectar duplicados.

### Resultado

**Ninguna fila fue rechazada: la tabla de cuarentena quedó vacía.** Las 366 filas pasaron las dos
reglas.

Conviene señalarlo explícitamente: una regla que se ejecuta y no encuentra nada que corregir sigue
siendo una comprobación válida, porque documenta que la fuente cumple. Lo que no aporta es un
ejemplo de corrección, y por eso se añadió la demostración del apartado siguiente.

## 5. Capa silver (`03b_silver_clima`)

### Tipado

Las seis columnas pasan de texto a su tipo real y se renombran incluyendo la unidad en el nombre,
para que no haya que consultar la documentación para saber en qué se mide cada una:

| Columna en bronze | Columna en silver | Tipo |
|---|---|---|
| `time` | `fecha` | DATE |
| `temperature_2m_max` | `temperatura_max_c` | DOUBLE |
| `temperature_2m_min` | `temperatura_min_c` | DOUBLE |
| `precipitation_sum` | `precipitacion_mm` | DOUBLE |
| `rain_sum` | `lluvia_mm` | DOUBLE |
| `wind_speed_10m_max` | `viento_max_kmh` | DOUBLE |

La conversión usa `try_cast` y no `cast`: si un valor no se pudiera convertir, devuelve nulo en vez
de interrumpir la ejecución, y ese nulo lo recoge R13 y manda la fila a cuarentena. Es decir, un
dato mal formado se trata como un problema de calidad y no como un fallo del proceso.

### Restricciones de la tabla

Se añaden dos restricciones Delta **después** de limpiar, porque `ADD CONSTRAINT` falla si la tabla
ya contiene filas que las incumplen:

- `NOT NULL` sobre `fecha`.
- `CHECK (precipitacion_mm >= 0)`.

El notebook retira estas restricciones antes de sobrescribir la tabla y las vuelve a poner después,
porque Delta no permite reemplazar una tabla que las tiene activas. Sin ese paso, la primera
ejecución funcionaría y la segunda fallaría.

### Demostración de que un dato inválido es rechazado

Dos inserciones deliberadamente inválidas, ambas rechazadas por el motor:

| Intento | Error devuelto |
|---|---|
| `precipitacion_mm = -5.0` | `DELTA_VIOLATE_CONSTRAINT_WITH_VALUES`: CHECK constraint `precipitacion_no_negativa (precipitacion_mm >= 0)` violated by row with values: `precipitacion_mm = -5.0` |
| `fecha = NULL` | `DELTA_NOT_NULL_CONSTRAINT_VIOLATED`: NOT NULL constraint violated for column: `fecha` |

*(Captura: salida de ambas celdas.)*

Esto demuestra que las restricciones son efectivas y no meramente declarativas: la protección la
aplica la propia tabla, no el código que escribe en ella.

### Documentación de la tabla

Se añadió `COMMENT` a las dos tablas y a cada una de sus columnas, indicando qué contiene y en qué
unidad se mide.

### Comprobaciones finales

El notebook termina con asserts que fallan si algo no cuadra: 366 filas, fechas sin repetir, ninguna
fecha nula, ninguna precipitación negativa y ninguna lluvia superior a la precipitación. Todas
pasaron.

## 6. Hallazgo sobre la calidad de esta fuente

La fuente meteorológica llegó **sin defectos**: 366 de 366 filas válidas, ningún día ausente,
ninguna fecha repetida, ningún valor fuera de rango ni incoherente.

Es un resultado esperable en una API bien mantenida que sirve datos ya validados, frente a un
fichero ofimático rellenado manualmente. No invalida las reglas: documenta que esta fuente es fiable
y sitúa el esfuerzo de limpieza del proyecto donde realmente hace falta, que es el fichero de
accidentes.

## 7. Limitaciones

- Solo se extraen cinco variables diarias. Si el análisis del Trabajo 2 necesitara datos horarios o
  variables adicionales (humedad, visibilidad, nieve), habría que ampliar la extracción.
- Se usa un único punto de medición para toda la ciudad. Un episodio de lluvia localizado en un
  distrito queda representado por el valor medio de ese punto.
- Los umbrales de R13 son deliberadamente amplios: detectan valores imposibles, no valores
  simplemente raros.

---

## Pendientes antes de entregar

- [ ] Citar correctamente Open-Meteo y su licencia.
- [ ] Citar la fuente de los extremos históricos de temperatura de Madrid que justifican R13.
- [ ] Insertar las capturas señaladas.
- [ ] Repartir estas secciones en los apartados del guion oficial de la memoria.
- [ ] Redactar la declaración de uso de IA.
