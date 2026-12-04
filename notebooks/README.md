# notebooks

Orden de ejecución: 00 → 01a/01b/01c → 02 → 03a/03b/03c → 03d → 04

| Notebook | Contenido | Responsable |
|---|---|---|
| 00_config | Parámetros, indicadores, catálogo y esquemas | Alejandro |
| 01a_extraccion_banco_mundial | API del Banco Mundial a raw y bronze (indicadores y lista de países) | Luis |
| 01b_extraccion_fmi | API del FMI a raw y bronze | Alejandro |
| 01c_extraccion_idh | CSV del IDH a raw y bronze | Luis |
| 02_perfilado | Perfilado de las tres fuentes y lista de problemas | Luis y Alejandro |
| 03a_silver_banco_mundial | silver_banco_mundial y silver_paises (R01-R06) | Luis (pendiente) |
| 03b_silver_fmi | silver_fmi y su cuarentena (R07-R11) | Alejandro |
| 03c_silver_idh | silver_idh (R12-R16) | Luis (pendiente) |
| 03d_silver_paises_anio | Unión por país y año, cuarentena, restricciones y comentarios (R17-R18) | Alejandro (pendiente) |
| 04_metricas_calidad | Tabla calidad_metricas y asserts | Alejandro |
