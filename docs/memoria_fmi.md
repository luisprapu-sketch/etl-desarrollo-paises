# Memoria — parte del FMI (borrador)

Borrador de Alejandro con las secciones de la fuente económica. Está ordenado por fases
del pipeline; hay que repartirlo en los apartados que pida el guion oficial de la memoria.

---

## 1. Fuente

FMI, API DataMapper, endpoint `https://www.imf.org/external/datamapper/api/v1/<indicador>`.
No requiere clave de acceso, por lo que el repositorio no contiene credenciales.
Licencia: términos de uso del FMI, gratuito para uso no comercial citando la fuente.

Indicadores usados, todos definidos en `00_config` y no escritos a mano en el código:

| Código | Nombre corto | Unidad |
|---|---|---|
| `NGDPDPC` | `pib_per_capita_usd` | dólares corrientes por habitante |
| `LP` | `poblacion_millones` | millones de personas |
| `NGDP_RPCH` | `crecimiento_pib` | % de variación anual |
| `PCPIPCH` | `inflacion` | % de variación anual |
| `GGXWDG_NGDP` | `deuda_publica_pib` | % del PIB |

Periodo del trabajo: 2010 a 2023 (widgets `anio_inicio` y `anio_fin` de `00_config`).

## 2. Extracción (`01b_extraccion_fmi`)

La llamada HTTP se hace con `get_texto()` de `src/peticiones_http.py`, una función compartida con
las otras dos fuentes. Incorpora:

- **Timeout** de 30 segundos, para que una API que no responde no deje el notebook colgado.
- **Tres reintentos** con espera creciente (2 y 4 segundos), para no insistir de golpe sobre un
  servidor saturado.
- **Control de códigos HTTP** diferenciado: un 200 devuelve el contenido; un 429 o un 5xx significan
  que el problema es del servidor y se reintenta; cualquier otro 4xx significa que la petición está
  mal construida (por ejemplo un código de indicador que no existe), y repetirla daría el mismo
  error, así que falla en el momento.

Si aun así la API no responde, el notebook recurre a la copia guardada en el volumen y solo se
detiene si tampoco existe esa copia.

Cada respuesta se guarda **sin modificar** en `/Volumes/workspace/desarrollo_paises/raw/fmi/`, un
fichero por indicador. Es un requisito de la capa raw: el fichero crudo tiene que ser exactamente
lo que contestó la API.

### Particularidad de esta fuente

El FMI no devuelve filas, sino un diccionario en tres niveles: indicador → país → año → valor.
Igual que con la API de tipos de cambio del laboratorio de la S3, cada fichero se abre con
`json.load` y se recorre con tres bucles `for`, uno por nivel, que van guardando una tupla por
dato. Con esa lista se crea el DataFrame con `spark.createDataFrame` y un esquema explícito, todo
como texto.

La API devuelve **todos los años que tiene**, desde 1980, y **previsiones** hasta varios años en
el futuro. En bronze se guarda todo tal cual; los años que sobran se quitan en silver (R08).

### Capa bronze

La tabla `bronze_fmi` guarda **todas las columnas como texto**, sin interpretar, siguiendo el mismo
criterio que las otras fuentes. Se añaden dos columnas técnicas: `_ingest_ts` (momento de la
ingesta) y `_source_file` (fichero del que salió cada fila).

Resultado: **51.635 filas** (5 indicadores, todos los países y grupos del FMI, años 1980 a 2031).

### Idempotencia

La escritura usa `mode("overwrite")`, de modo que volver a ejecutar el notebook reemplaza la tabla
en lugar de añadir filas. *(Pendiente: ejecutar dos veces y capturar `DESCRIBE HISTORY`.)*

## 3. Perfilado (`02_perfilado`, sección 3)

Se aplica `perfilar()`, la misma función que se usa con las otras fuentes, para que las tres se
midan con el mismo criterio. Después vienen las comprobaciones propias de esta fuente:

- Años fuera del periodo, incluidas las previsiones.
- Códigos que no son países de la lista del Banco Mundial (grupos del FMI y Kosovo con otro código).
- Valores vacíos o que no son números.
- Mínimo, máximo y media de cada indicador, que son los que permiten fijar los umbrales de R10.
- Repetidos.

## 4. Reglas de calidad

| Regla | Problema | Acción | Dimensión |
|---|---|---|---|
| R07 | Kosovo es `UVK` en el FMI y `XKX` en el Banco Mundial | Se cambia al código del Banco Mundial | Consistencia |
| R08 | Años anteriores al periodo y previsiones posteriores | Se filtran (no son errores, están fuera del alcance) | Actualidad |
| R09 | Códigos que no son países (grupos del FMI) | Cuarentena | Integridad referencial |
| R10 | Valores vacíos, no numéricos o imposibles | Cuarentena | Validez |
| R11 | Filas repetidas por país, año e indicador | Se deja una | Unicidad |

Umbrales de R10:

| Indicador | Rango | Justificación |
|---|---|---|
| PIB por habitante | mayor que 0 | No puede ser cero ni negativo |
| Población | mayor que 0 | No puede ser cero ni negativa |
| Crecimiento del PIB | entre −100 y 100 % | Por debajo de −100 % el PIB sería negativo |
| Inflación | mayor o igual que −100 % | No hay límite superior: ha habido hiperinflaciones reales |
| Deuda pública | entre 0 y 1.000 % del PIB | Ningún país se acerca a 1.000 % |

### Resultado

| Paso | Filas |
|---|---|
| Bronze | 51.635 |
| Quitadas por R08 (años fuera de 2010–2023) | 35.816 |
| Cambiadas por R07 (Kosovo `UVK` → `XKX`) | 152 en bronze, 70 dentro del periodo |
| **Silver** | **13.455** |
| **Cuarentena** | **2.364**, todas por «código que no es un país» (35 códigos de grupos del FMI) |

Ningún valor ha caído en los rangos de R10 ni hay repetidos (R11): las reglas se dejan igualmente
porque protegen contra una carga futura con errores.

## 5. Capa silver (`03b_silver_fmi`)

### Tipado

| Columna en bronze | Columna en silver | Tipo |
|---|---|---|
| `iso3` | `iso3` | STRING, sin espacios y en mayúsculas |
| `anio` | `anio` | INT |
| `indicador` | `indicador` | STRING |
| — | `nombre_indicador` | STRING |
| `valor` | `valor` | DOUBLE |

La conversión usa `try_cast` y no `cast`: si un valor no se pudiera convertir, devuelve nulo en vez
de interrumpir la ejecución, y ese nulo lo recoge R10 y manda la fila a cuarentena.

### Restricciones de la tabla

Se añaden dos restricciones Delta **después** de limpiar, porque `ADD CONSTRAINT` falla si la tabla
ya contiene filas que las incumplen:

- `NOT NULL` sobre `iso3`.
- `CHECK (anio >= 2010 AND anio <= 2023)`.

El notebook retira estas restricciones antes de sobrescribir la tabla y las vuelve a poner después,
porque Delta no permite reemplazar una tabla que las tiene activas.

### Demostración de que un dato inválido es rechazado

| Intento | Error devuelto |
|---|---|
| `anio = 1900` | `[DELTA_VIOLATE_CONSTRAINT_WITH_VALUES] CHECK constraint anio_en_periodo ((anio >= 2010) AND (anio <= 2023)) violated by row with values` |
| `iso3 = NULL` | `[DELTA_NOT_NULL_CONSTRAINT_VIOLATED] NOT NULL constraint violated for column: iso3.` |

*(Captura: salida de ambas celdas.)*

### Documentación de la tabla

Se añadió `COMMENT` a las dos tablas y a cada una de sus columnas.

### Comprobaciones finales

El notebook termina con asserts que fallan si algo no cuadra: sin repetidos, sin países ni valores
nulos, todos los años dentro del periodo, todos los códigos son países y Kosovo ya no usa `UVK`.

## 6. Limitaciones

- El FMI no devuelve los años que no tiene: sus huecos no aparecen como celdas vacías sino como
  filas que faltan, y por eso la medida de calidad por celdas le da el 100 %.
- Algunos indicadores incluyen estimaciones del propio FMI para los últimos años.

---

## Pendientes antes de entregar

- [x] Rellenar los números tras ejecutar.
- [ ] Insertar las capturas señaladas.
- [ ] Repartir estas secciones en los apartados del guion oficial de la memoria.
- [ ] Redactar la declaración de uso de IA.
