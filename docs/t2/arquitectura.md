# Trabajo 2 · Arquitectura

Documento de trabajo para el criterio C3. El diagrama va en `docs/t2/diagrama_arquitectura.png` y en la memoria.

## 1. Diagrama de extremo a extremo

Fuentes → raw → bronze → silver → gold → consumo, con la orquestación del Job.

*(Hacerlo en draw.io, Excalidraw o Mermaid y exportarlo a PNG.)*

## 2. Decisiones que hay que justificar (mínimo del enunciado)

- **ETL frente a ELT:**
- **Por qué medallion (o no):**
- **Batch frente a streaming:**
- **Estrategia de carga de cada tabla:**

| Tabla | Capa | Estrategia (overwrite, MERGE, SCD2…) | Por qué |
|---|---|---|---|
| | | | |

- **Dónde se controla la calidad:**
- **Producción:** CI/CD, monitorización, costes, seguridad y datos personales.
- **Qué cambiaría si el volumen se multiplicase por 1 000:**
