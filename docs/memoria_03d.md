# Memoria — unión por país y año, `03d` (borrador)

Borrador de Alejandro con la parte del notebook `03d_silver_paises_anio`. Igual que
`memoria_fmi.md`, está ordenado por pasos del notebook; hay que repartirlo en los apartados que
pida el guion oficial de la memoria.

---

## 1. Para qué sirve

Las tres fuentes llegan a silver por separado, cada una con su forma:

| Tabla | Forma | Filas |
|---|---|---|
| `silver_banco_mundial` | una fila por país y año, un indicador por columna | 2.909 |
| `silver_fmi` | una fila por país, año **e indicador** | 13.455 |
| `silver_idh` | una fila por país y año | 2.688 |

El `03d` las junta en una sola tabla, `silver_paises_anio`, con **una fila por país y año** y todas
las variables en columnas: educación y desigualdad (Banco Mundial), economía (FMI) e IDH (PNUD).
Además añade la región y el nivel de renta de cada país desde `silver_paises`, que hacen falta para
las preguntas por región del Trabajo 2.

La clave de la unión es el **código ISO3 del país + el año**.

## 2. Girar el FMI

El FMI no se puede unir tal como está: España en 2015 ocupa cinco filas, una por indicador. Antes de
unir se gira con `groupBy("iso3", "anio").pivot("nombre_indicador")`, de forma que cada indicador
pasa a ser una columna (`pib_per_capita_usd`, `poblacion_millones`, `crecimiento_pib`, `inflacion`,
`deuda_publica_pib`). Los nombres de las columnas se toman de `INDICADORES_FMI` en `00_config`, no
se escriben a mano.

## 3. Reglas de calidad

| Regla | Problema | Acción | Dimensión |
|---|---|---|---|
| R17 | Filas del FMI o del IDH con un país y año que no existe en el Banco Mundial | Cuarentena con la fuente y el motivo | Integridad referencial |
| R18 | Una fuente con dos filas del mismo país y año multiplicaría las filas al unir | Se comprueba antes y después de unir; si falla, el notebook se para | Unicidad |

### Cómo se une (R17)

**La base es el Banco Mundial**, porque es la fuente principal del trabajo. A cada una de sus filas
se le añaden las columnas del FMI y del IDH del mismo país y año con un `left join`. Hay dos casos:

- **Al país y año del Banco Mundial le falta el FMI o el IDH.** La fila se queda, con esas columnas
  vacías. Es un hueco real (el organismo no publicó el dato ese año) y quitar la fila haría perder
  también los datos de educación, que sí existen.
- **El FMI o el IDH tienen un país y año que no está en el Banco Mundial.** Esa fila no tiene a qué
  unirse. Para que no se pierda sin dejar rastro, se busca con un `left_anti` join y va a
  `silver_paises_anio_cuarentena` con la fuente de la que viene y el motivo.

![Filas del FMI y del IDH sin pareja en el Banco Mundial](evidencias/03d_r17_cuarentena.png)

### Comprobación de unicidad (R18)

Antes de unir se comprueba que en el Banco Mundial, en el FMI ya girado y en el IDH no hay dos filas
con el mismo país y año. Las tres fuentes ya quitaron sus repetidos en su propio notebook, así que
sale cero, pero se comprueba igualmente: es lo que garantiza que el `left join` no duplica filas.

Después de unir se comprueba lo mismo sobre el resultado, y además que tiene **exactamente las
mismas filas que el Banco Mundial**. Si cualquiera de las dos cosas falla, un `assert` para el
notebook antes de escribir nada.

### Resultado

| Paso | Filas |
|---|---|
| Base: `silver_banco_mundial` | 2.909 |
| **`silver_paises_anio`** | **2.909**, igual que la base (R18 se cumple) |
| Cuarentena: FMI sin pareja en el Banco Mundial | 24 |
| Cuarentena: IDH sin pareja en el Banco Mundial | 21 |
| **Total en `silver_paises_anio_cuarentena`** | **45** |

## 4. Cobertura de la unión

De las 2.909 filas, cuántas tienen dato de cada fuente:

| Con dato de | Filas | % |
|---|---|---|
| FMI (PIB por habitante) | 2.670 | 91,8 % |
| IDH | 2.667 | 91,7 % |
| Las tres fuentes | 2.605 | 89,5 % |

Casi nueve de cada diez países y años tienen las tres fuentes. Los huecos no son un error del
proceso: son años en los que el FMI o el PNUD no publicaron el dato de ese país.

![Cobertura de la unión](evidencias/03d_cobertura.png)

## 5. Capa silver (`silver_paises_anio`)

### Columnas

21 columnas de datos más `_ingest_ts`:

| Origen | Columnas |
|---|---|
| Clave | `iso3`, `anio` |
| Banco Mundial | `pais` y los 10 indicadores de educación, desigualdad y paro |
| `silver_paises` | `region`, `nivel_renta` |
| FMI | los 5 indicadores económicos |
| PNUD | `idh` |

### Restricciones de la tabla

Se añaden **después** de escribir la tabla, porque `ADD CONSTRAINT` falla si alguna fila ya las
incumple:

- `NOT NULL` en `iso3` y en `anio`: son la clave, una fila sin ellas no se puede unir con nada.
- `CHECK (anio >= 2010 AND anio <= 2023)`: el periodo del trabajo.
- `CHECK (idh IS NULL OR (idh >= 0 AND idh <= 1))`: el IDH, cuando hay dato, está entre 0 y 1. Se
  repite aunque `silver_idh` ya lo tenga, porque las restricciones son de cada tabla y no pasan de
  una a otra al unirlas.

Para que el notebook se pueda ejecutar varias veces, antes de sobrescribir la tabla se retiran las
restricciones (`DROP CONSTRAINT IF EXISTS` y `DROP NOT NULL`) y después se vuelven a poner: Delta no
deja cambiar el esquema de una tabla que las tiene activas.

### Demostración de que un dato inválido es rechazado

Tres intentos de insertar un dato inválido. Los tres fallan:

| Intento | Error devuelto |
|---|---|
| `anio = 1900` | `[DELTA_VIOLATE_CONSTRAINT_WITH_VALUES] CHECK constraint anio_en_periodo ((anio >= 2010) AND (anio <= 2023)) violated by row with values: anio : 1900` |
| `idh = 1.5` | `[DELTA_VIOLATE_CONSTRAINT_WITH_VALUES] CHECK constraint idh_entre_0_y_1 ((idh IS NULL) OR ((idh >= 0) AND (idh <= 1))) violated by row with values: idh : 1.5` |
| `iso3 = NULL` | `[DELTA_NOT_NULL_CONSTRAINT_VIOLATED] NOT NULL constraint violated for column: iso3.` |

![Rechazo del año 1900](evidencias/03d_rechazo_anio.png)

![Rechazo de un IDH de 1,5](evidencias/03d_rechazo_idh.png)

![Rechazo de un país nulo](evidencias/03d_rechazo_nulo.png)

### Documentación de la tabla

`COMMENT` en las dos tablas (`silver_paises_anio` y su cuarentena) y en cada columna de
`silver_paises_anio`, con qué significa, en qué unidad está y de qué fuente sale.

### Comprobaciones finales

El notebook termina con `assert` que fallan si algo no cuadra: la tabla no está vacía, tiene las
mismas filas que el Banco Mundial, no hay países y años repetidos ni claves nulas, todos los años
están en el periodo, el IDH está entre 0 y 1 y todos los códigos son países de `silver_paises`.

![Comprobaciones finales](evidencias/03d_comprobaciones.png)

## 6. Limitaciones

- La base es el Banco Mundial: un país y año que solo tenga datos del FMI o del IDH no entra en la
  tabla final (va a cuarentena). Se eligió así porque la pregunta del trabajo es sobre educación, y
  esos datos solo los da el Banco Mundial.
- La calidad por celdas de `silver_paises_anio` (78,16 % en el `04`) **no** es una mejora de la
  limpieza: es otra tabla, con más columnas, y el FMI y el IDH entran casi completos. La comparación
  antes/después hay que hacerla con la misma fuente (`banco_mundial`, sección 9 del `04`).

## 7. Uso de IA en esta parte

*(Borrador para la declaración de uso de IA; revisarlo y completarlo antes de entregar.)*

- **Herramienta:** Claude (Claude Code, de Anthropic).
- **Para qué:** generó el código y los comentarios del notebook `03d_silver_paises_anio` a partir
  del enunciado y de las tablas silver del resto del equipo; redactó los apartados «Cómo ejecutar» y
  «Parámetros» del README, la sección 9 del `04` y este borrador de la memoria.
- **Qué se revisó:** ejecución completa del `03d` en Databricks; se comprobó que las filas cuadran
  con el Banco Mundial (2.909), que las tres restricciones rechazan el dato inválido y que pasan
  todas las comprobaciones finales. *(Añadir aquí qué se cambió a mano, si se cambió algo.)*

---

## Pendientes antes de entregar

- [x] Rellenar los números tras ejecutar.
- [x] Insertar las capturas.
- [ ] Repartir estas secciones en los apartados del guion oficial de la memoria.
- [ ] Revisar y completar el apartado 7 (uso de IA).
