"""Perfilado de una tabla: una fila por columna con sus métricas de calidad.

Uso en un notebook:
    from perfilado import perfilar
    display(perfilar(spark.table("workspace.accidentes_madrid.bronze_accidentes")))

Qué devuelve (una fila por columna):
    filas, nulos, vacios, pct_nulos_vacios, distintos,
    min_texto / max_texto   -> mínimo y máximo por orden alfabético
    min_num / max_num       -> mínimo y máximo si los valores se pueden leer como número
    pct_entero, pct_decimal, pct_fecha -> % de valores que se pueden convertir a ese tipo
    top_valores             -> los valores más repetidos (solo si hay pocos distintos)
    top_patrones            -> formato de los valores (A = letra, 9 = dígito)

Todo se calcula con consultas SQL, una por columna.
"""

COLUMNAS_TECNICAS = ["_ingest_ts", "_source_file", "_corrupt_record"]


def _mas_frecuentes(spark, expresion, cuantos):
    """Devuelve los valores más repetidos como texto: 'valor (veces); valor (veces)'.

    La columna auxiliar se llama valor_perfil para que no choque con una columna de la
    tabla que se llame valor.
    """
    consulta = f"""
        SELECT valor_perfil, count(*) AS veces
        FROM perfil_tabla
        LATERAL VIEW OUTER explode(array({expresion})) t AS valor_perfil
        WHERE valor_perfil IS NOT NULL
        GROUP BY valor_perfil
        ORDER BY veces DESC, valor_perfil
        LIMIT {cuantos}
    """
    texto = ""
    for fila in spark.sql(consulta).collect():
        if texto != "":
            texto = texto + "; "
        texto = texto + f"{fila['valor_perfil']} ({fila['veces']})"
    return texto


def perfilar(df, top_n=5, max_categorias=50):
    """Perfila todas las columnas de un DataFrame (menos las técnicas)."""
    spark = df.sparkSession
    df.createOrReplaceTempView("perfil_tabla")
    filas = df.count()

    resultado = []
    for nombre in df.columns:
        if nombre in COLUMNAS_TECNICAS:
            continue

        # El valor de la columna como texto, y el mismo sin espacios y sin vacíos
        texto = f"cast(`{nombre}` AS string)"
        valor = f"nullif(trim({texto}), '')"

        fila = spark.sql(f"""
            SELECT
                sum(CASE WHEN `{nombre}` IS NULL THEN 1 ELSE 0 END)           AS nulos,
                sum(CASE WHEN trim({texto}) = '' THEN 1 ELSE 0 END)           AS vacios,
                count(DISTINCT {valor})                                       AS distintos,
                min({valor})                                                  AS min_texto,
                max({valor})                                                  AS max_texto,
                min(try_cast({valor} AS double))                              AS min_num,
                max(try_cast({valor} AS double))                              AS max_num,
                sum(CASE WHEN try_cast({valor} AS bigint) IS NOT NULL THEN 1 ELSE 0 END) AS n_entero,
                sum(CASE WHEN try_cast({valor} AS double) IS NOT NULL THEN 1 ELSE 0 END) AS n_decimal,
                sum(CASE WHEN try_cast({valor} AS date)   IS NOT NULL THEN 1 ELSE 0 END) AS n_fecha
            FROM perfil_tabla
        """).first()

        nulos = fila["nulos"] or 0
        vacios = fila["vacios"] or 0
        informados = filas - nulos - vacios

        # Porcentajes de conversión sobre los valores informados
        if informados > 0:
            pct_entero = round(100 * fila["n_entero"] / informados, 2)
            pct_decimal = round(100 * fila["n_decimal"] / informados, 2)
            pct_fecha = round(100 * fila["n_fecha"] / informados, 2)
        else:
            pct_entero = pct_decimal = pct_fecha = None

        if filas > 0:
            pct_nulos_vacios = round(100 * (nulos + vacios) / filas, 2)
        else:
            pct_nulos_vacios = None

        # Valores más repetidos: solo en columnas con pocas categorías
        if fila["distintos"] <= max_categorias:
            top_valores = _mas_frecuentes(spark, valor, top_n)
        else:
            top_valores = None

        # Formato: letras -> A y dígitos -> 9
        patron = f"regexp_replace(regexp_replace({valor}, '[A-Za-zÁ-ú]', 'A'), '[0-9]', '9')"
        top_patrones = _mas_frecuentes(spark, patron, 3)

        resultado.append((
            nombre, df.schema[nombre].dataType.simpleString(), filas,
            int(nulos), int(vacios), pct_nulos_vacios, int(fila["distintos"]),
            fila["min_texto"], fila["max_texto"], fila["min_num"], fila["max_num"],
            pct_entero, pct_decimal, pct_fecha, top_valores, top_patrones,
        ))

    esquema = (
        "columna string, tipo_declarado string, filas long, nulos long, vacios long, "
        "pct_nulos_vacios double, distintos long, min_texto string, max_texto string, "
        "min_num double, max_num double, pct_entero double, pct_decimal double, "
        "pct_fecha double, top_valores string, top_patrones string"
    )
    return spark.createDataFrame(resultado, schema=esquema)
