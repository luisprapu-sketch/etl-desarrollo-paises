"""Perfilado de tablas con PySpark.

Uso en un notebook:
    from perfilado import perfilar
    perfil = perfilar(spark.table("workspace.accidentes_madrid.bronze_accidentes"))
    display(perfil)

Devuelve un DataFrame con una fila por columna y estas métricas:
filas, tipo_declarado, nulos, vacios, pct_nulos_vacios, distintos,
min_texto / max_texto (orden alfabético), min_num / max_num (solo si hay
valores numéricos), pct_entero, pct_decimal, pct_fecha (tipo inferido en
columnas de texto), top_valores (categóricas) y top_patrones (formato).
"""
from pyspark.sql import functions as F
from pyspark.sql.types import StringType

COLUMNAS_TECNICAS = {"_ingest_ts", "_source_file", "_corrupt_record"}


def _patron(c):
    """Sustituye letras por A y dígitos por 9 para ver el formato del valor."""
    return F.regexp_replace(F.regexp_replace(c, r"[A-Za-zÁ-ú]", "A"), r"[0-9]", "9")


def _top(df, nombre, expr_valor, n):
    """Los n valores más frecuentes de una expresión, como texto 'valor (cuántos)'."""
    filas = (
        df.select(expr_valor.alias("v")).where(F.col("v").isNotNull())
        .groupBy("v").count().orderBy(F.desc("count"), "v").limit(n).collect()
    )
    return "; ".join(f"{r['v']} ({r['count']})" for r in filas)


def perfilar(df, top_n=5, max_categorias=50, excluir_tecnicas=True):
    """Perfila todas las columnas de un DataFrame. Ver el docstring del módulo."""
    columnas = [c for c in df.columns if not (excluir_tecnicas and c in COLUMNAS_TECNICAS)]
    filas = df.count()
    resultado = []
    for nombre in columnas:
        c = F.col(f"`{nombre}`")
        txt = c.cast("string")
        informado = txt.isNotNull() & (F.trim(txt) != "")
        valor = F.when(informado, F.trim(txt))
        agg = df.agg(
            F.sum(F.when(c.isNull(), 1).otherwise(0)).alias("nulos"),
            F.sum(F.when(c.isNotNull() & (F.trim(txt) == ""), 1).otherwise(0)).alias("vacios"),
            F.countDistinct(valor).alias("distintos"),
            F.min(valor).alias("min_texto"),
            F.max(valor).alias("max_texto"),
            F.min(F.expr(f"try_cast(trim(cast(`{nombre}` as string)) as double)")).alias("min_num"),
            F.max(F.expr(f"try_cast(trim(cast(`{nombre}` as string)) as double)")).alias("max_num"),
            F.sum(F.when(F.expr(f"try_cast(trim(cast(`{nombre}` as string)) as bigint)").isNotNull(), 1).otherwise(0)).alias("n_entero"),
            F.sum(F.when(F.expr(f"try_cast(trim(cast(`{nombre}` as string)) as double)").isNotNull(), 1).otherwise(0)).alias("n_decimal"),
            F.sum(F.when(F.expr(f"try_cast(trim(cast(`{nombre}` as string)) as date)").isNotNull(), 1).otherwise(0)).alias("n_fecha"),
        ).first()
        n_inf = filas - (agg["nulos"] or 0) - (agg["vacios"] or 0)

        def pct(n):
            return round(100 * (n or 0) / n_inf, 2) if n_inf else None

        categorica = agg["distintos"] is not None and agg["distintos"] <= max_categorias
        resultado.append((
            nombre, df.schema[nombre].dataType.simpleString(), filas,
            int(agg["nulos"] or 0), int(agg["vacios"] or 0),
            round(100 * ((agg["nulos"] or 0) + (agg["vacios"] or 0)) / filas, 2) if filas else None,
            int(agg["distintos"] or 0), agg["min_texto"], agg["max_texto"],
            agg["min_num"], agg["max_num"],
            pct(agg["n_entero"]), pct(agg["n_decimal"]), pct(agg["n_fecha"]),
            _top(df, nombre, valor, top_n) if categorica else None,
            _top(df, nombre, _patron(valor), 3),
        ))
    return df.sparkSession.createDataFrame(resultado, schema=(
        "columna string, tipo_declarado string, filas long, nulos long, vacios long, "
        "pct_nulos_vacios double, distintos long, min_texto string, max_texto string, "
        "min_num double, max_num double, pct_entero double, pct_decimal double, "
        "pct_fecha double, top_valores string, top_patrones string"
    ))
