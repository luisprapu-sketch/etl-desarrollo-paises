# notebooks

Trabajo 1: 00 → 01a/01b/01c → 02 → 03a/03b/03c → 03d → 04

Trabajo 2 (capa gold): 05/06/07 → 08 → 09 → 10 → 11

| Notebook | Contenido | Responsable |
|---|---|---|
| 00_config | Parámetros, indicadores, catálogo y esquemas | Alejandro |
| 01a_extraccion_banco_mundial | API del Banco Mundial a raw y bronze (indicadores y lista de países) | Luis |
| 01b_extraccion_fmi | API del FMI a raw y bronze | Alejandro |
| 01c_extraccion_idh | CSV del IDH a raw y bronze | Luis |
| 02_perfilado | Perfilado de las tres fuentes y lista de problemas | Luis y Alejandro |
| 03a_silver_banco_mundial | silver_banco_mundial y silver_paises (R01-R06) | Luis|
| 03b_silver_fmi | silver_fmi y su cuarentena (R07-R11) | Alejandro |
| 03c_silver_idh | silver_idh (R12-R16) | Luis |
| 03d_silver_paises_anio | Unión por país y año, cuarentena, restricciones y comentarios (R17-R18) | Alejandro |
| 04_metricas_calidad | Tabla calidad_metricas y asserts | Alejandro |

## Trabajo 2 · capa gold

| Notebook | Contenido | Responsable |
|---|---|---|
| 05_gold_dim_fecha | dim_fecha generada con sequence() + explode() | Alejandro |
| 06_gold_dim_indicador | dim_indicador (SCD1) y clasificación de las medidas | Alejandro |
| 07_gold_dim_pais_scd2 | dim_pais con histórico (SCD2) y lote de cambios | Luis |
| 08_gold_fact_indicador | fact_indicador (una fila por país, indicador y año), MERGE e idempotencia | Luis |
| 09_gold_calidad | Comprobaciones de gold: grano, claves huérfanas, sumas de control | Luis |
| 10_gold_vistas_consumo | Vistas y agregados para consultar | Alejandro |
| 11_preguntas_negocio | Las 5 preguntas de negocio en SQL (P1, P2 y P5 Luis; P3 y P4 Alejandro) | Luis y Alejandro |
