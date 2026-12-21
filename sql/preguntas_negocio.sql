-- Trabajo 2 · Preguntas de negocio sobre la capa gold (workspace.desarrollo_paises)
-- Son las mismas consultas del notebook 11, donde está la salida de cada una.
USE workspace.desarrollo_paises;

-- P1. Por cuartiles de gasto público medio en educación (% del PIB), ¿cambian la matrícula y la finalización de primaria?
-- Resultado: del cuartil 1 (2,3 % del PIB) al 3 (4,7 %) la secundaria sube del 68 % al 94 % y la finalización del 81 % al 95 %; el cuartil 4 (8,1 %) no mejora más.
WITH por_pais AS (
  SELECT iso3,
         AVG(gasto_educacion_pib) AS gasto_educacion,
         AVG(matricula_primaria) AS matricula_primaria,
         AVG(matricula_secundaria) AS matricula_secundaria,
         AVG(finalizacion_primaria) AS finalizacion_primaria
  FROM gold_pais_anio
  GROUP BY iso3
),
cuartiles AS (
  SELECT *, NTILE(4) OVER (ORDER BY gasto_educacion) AS cuartil_gasto
  FROM por_pais
  WHERE gasto_educacion IS NOT NULL
)
SELECT cuartil_gasto,
       COUNT(*) AS paises,
       ROUND(AVG(gasto_educacion), 2) AS gasto_educacion_pib,
       ROUND(AVG(matricula_primaria), 1) AS matricula_primaria,
       ROUND(AVG(matricula_secundaria), 1) AS matricula_secundaria,
       ROUND(AVG(finalizacion_primaria), 1) AS finalizacion_primaria
FROM cuartiles
GROUP BY cuartil_gasto
ORDER BY cuartil_gasto;

-- P2. Alfabetización, matrícula universitaria e IDH según el nivel de renta del país ese año (SCD2) frente al actual.
-- Resultado: de renta baja a alta, alfabetización del 58 % al 97 %, universidad del 8 % al 65 % e IDH de 0,49 a 0,89; 488 de 2.935 datos país-año (17 %) tienen hoy otro nivel.
SELECT v.nivel_renta AS nivel_renta_ese_anio,
       COUNT(*) AS paises_anio,
       SUM(CASE WHEN v.nivel_renta <> a.nivel_renta THEN 1 ELSE 0 END) AS con_otro_nivel_hoy,
       ROUND(AVG(v.alfabetizacion_adultos), 1) AS alfabetizacion,
       ROUND(AVG(v.matricula_terciaria), 1) AS matricula_universitaria,
       ROUND(AVG(v.idh), 3) AS idh
FROM gold_pais_anio v
JOIN dim_pais a ON a.iso3 = v.iso3 AND a.es_actual
GROUP BY v.nivel_renta
ORDER BY idh;

-- P3. Gasto educativo por tramos de inflación y de deuda, y desviación respecto a la media del propio país.
-- Resultado: con inflación del 10 % o más se gasta un 3,98 % del PIB frente al 4,57 % con menos del 2 %, pero dentro de cada país la diferencia es de ±0,02 puntos; la deuda no muestra patrón.
WITH base AS (
  SELECT iso3, anio, gasto_educacion_pib, inflacion, deuda_publica_pib,
         gasto_educacion_pib - AVG(gasto_educacion_pib) OVER (PARTITION BY iso3) AS dif_vs_media_pais
  FROM gold_pais_anio
  WHERE gasto_educacion_pib IS NOT NULL
),
tramos AS (
  SELECT 'Inflación' AS factor,
         CASE WHEN inflacion < 2 THEN '1. menos del 2 %'
              WHEN inflacion < 5 THEN '2. del 2 al 5 %'
              WHEN inflacion < 10 THEN '3. del 5 al 10 %'
              ELSE '4. 10 % o más' END AS tramo,
         gasto_educacion_pib, dif_vs_media_pais
  FROM base
  WHERE inflacion IS NOT NULL
  UNION ALL
  SELECT 'Deuda pública' AS factor,
         CASE WHEN deuda_publica_pib < 30 THEN '1. menos del 30 % del PIB'
              WHEN deuda_publica_pib < 60 THEN '2. del 30 al 60 % del PIB'
              WHEN deuda_publica_pib < 90 THEN '3. del 60 al 90 % del PIB'
              ELSE '4. 90 % del PIB o más' END AS tramo,
         gasto_educacion_pib, dif_vs_media_pais
  FROM base
  WHERE deuda_publica_pib IS NOT NULL
)
SELECT factor,
       tramo,
       COUNT(*) AS paises_anio,
       ROUND(AVG(gasto_educacion_pib), 2) AS gasto_educacion_pib,
       ROUND(AVG(dif_vs_media_pais), 2) AS dif_vs_media_pais
FROM tramos
GROUP BY factor, tramo
ORDER BY factor, tramo;

-- P4. Mejora anual media por región entre el primer y el último año con dato (al menos 5 años de diferencia).
-- Resultado: Asia del Sur mejora más (secundaria del 66 % al 82 %) y África subsahariana es segunda; Oriente Medio y América Latina empeoran en finalización de primaria.
WITH datos AS (
  SELECT p.region, f.iso3, i.nombre AS indicador, d.anio, f.valor
  FROM fact_indicador f
  JOIN dim_pais p ON f.sk_pais = p.sk_pais
  JOIN dim_fecha d ON f.sk_fecha = d.sk_fecha
  JOIN dim_indicador i ON f.sk_indicador = i.sk_indicador
  WHERE i.codigo IN ('SE.SEC.ENRR', 'SE.PRM.CMPT.ZS')
),
extremos AS (
  SELECT *,
         ROW_NUMBER() OVER (PARTITION BY iso3, indicador ORDER BY anio) AS n_inicio,
         ROW_NUMBER() OVER (PARTITION BY iso3, indicador ORDER BY anio DESC) AS n_final
  FROM datos
),
por_pais AS (
  SELECT region, iso3, indicador,
         MAX(CASE WHEN n_inicio = 1 THEN anio END) AS anio_inicio,
         MAX(CASE WHEN n_final = 1 THEN anio END) AS anio_final,
         MAX(CASE WHEN n_inicio = 1 THEN valor END) AS valor_inicio,
         MAX(CASE WHEN n_final = 1 THEN valor END) AS valor_final
  FROM extremos
  WHERE n_inicio = 1 OR n_final = 1
  GROUP BY region, iso3, indicador
),
por_region AS (
  SELECT region, indicador,
         COUNT(*) AS paises,
         ROUND(AVG(valor_inicio), 1) AS valor_inicio,
         ROUND(AVG(valor_final), 1) AS valor_final,
         ROUND(AVG((valor_final - valor_inicio) / (anio_final - anio_inicio)), 2) AS mejora_anual_puntos
  FROM por_pais
  WHERE anio_final - anio_inicio >= 5
  GROUP BY region, indicador
)
SELECT indicador,
       RANK() OVER (PARTITION BY indicador ORDER BY mejora_anual_puntos DESC) AS puesto,
       region, paises, valor_inicio, valor_final, mejora_anual_puntos
FROM por_region
ORDER BY indicador, puesto;

-- P5. Por cuartiles de Gini medio (años con Gini y matrícula a la vez), ¿baja la matrícula universitaria?
-- Resultado: del 58,4 % en el cuartil menos desigual al 26,7 % en el más desigual (139 países).
WITH por_pais AS (
  SELECT iso3,
         AVG(indice_gini) AS gini,
         AVG(matricula_terciaria) AS matricula_universitaria
  FROM gold_pais_anio
  WHERE indice_gini IS NOT NULL AND matricula_terciaria IS NOT NULL
  GROUP BY iso3
),
cuartiles AS (
  SELECT *, NTILE(4) OVER (ORDER BY gini) AS cuartil_gini
  FROM por_pais
)
SELECT cuartil_gini,
       COUNT(*) AS paises,
       ROUND(MIN(gini), 1) AS gini_min,
       ROUND(MAX(gini), 1) AS gini_max,
       ROUND(AVG(matricula_universitaria), 1) AS matricula_universitaria
FROM cuartiles
GROUP BY cuartil_gini
ORDER BY cuartil_gini;
