# notebooks

Orden de ejecución: 00 → 01a/01b/01c → 02 → 03a/03b/03c → 03d → 04

| Notebook | Contenido | Responsable |
|---|---|---|
| 00_config | Parámetros, catálogo y esquemas | Alejandro |
| 01a_extraccion_accidentes | XLSX a CSV y carga en raw | Luis |
| 01b_extraccion_clima | API Open-Meteo a raw | Alejandro |
| 01c_extraccion_festivos | API Nager.Date a raw | Luis |
| 02_perfilado | Perfilado de las tres fuentes | Luis y Alejandro |
| 03a_normalizacion_accidentes | stg_accidentes_normalizado (R01-R08, R12) | Luis |
| 03b_silver_clima | silver_clima (R13, R14) | Alejandro |
| 03c_silver_festivos | silver_festivos (R15) | Luis |
| 03d_silver_accidentes | silver_accidentes y cuarentena (R09-R11, R16) | Alejandro |
| 04_metricas_calidad | Tabla calidad_metricas y asserts | Alejandro |
