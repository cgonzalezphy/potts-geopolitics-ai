# Auditoría de reproducibilidad previa a publicación

Fecha de auditoría: 2026-09-20  
Paquete de origen: `reproduccion_v14_ia(1).zip`  
Manuscrito contrastado: copia final de 18 páginas facilitada por el autor.

## Resultado

La selección pública conserva los artefactos que el anexo identifica como fuentes de los experimentos de 200 y 500 pares, junto con el núcleo del simulador, el modelo entrenado, métricas de validación y resultados ilustrativos.

### 200 pares

Se verificaron las identidades SHA-256 de los tres artefactos originales:

- CSV: `782627c08ab2680149b31f39059056e770af537ced1303267c280f225f7e0dcb`
- JSON: `c03687eb71d81609bb727afb1b71bb276d5b8dc0b79224298c5ed808afba89e3`
- código: `584387727b7bfb5bc749cf47d815e13c9186da2faf32ca3fcb38dbe51aa3f190`

El recálculo desde las 200 filas confirma:

- Δ Rojo medio = −18.2328 pp
- Δ Verde medio = +1.9184 pp
- Δ Azul medio = +16.3144 pp
- Δ coalición medio = −1.9184 pp
- cambios de ganador = 15/200 = 7.5%
- mínimo final de Azul = 30 celdas con redistribución y 12 sin redistribución
- extinciones exactas de Azul = 0 / 0

#### Corrección de signos de la coalición

El JSON histórico conserva una clasificación basada en diferencias de coma flotante: 42% positivas, 49% negativas y 9% nulas. El manuscrito final no usa esas frecuencias históricas. Reconstruyendo los recuentos enteros sobre N=625 celdas se obtienen:

- 77 mejoras = 38.5%
- 96 pérdidas = 48.0%
- 27 empates = 13.5%

Esto reclasifica nueve residuos numéricos como empates sin alterar las medias ni los intervalos publicados.

### 500 pares

Se verificó:

- dataset: 500 filas / 37 columnas
- SHA-256 del CSV: `3321296b4c644644af64118a8b85a5e2db17a88febcdd653d7f7c59647c9e291`
- redistribución activa en 380/500 pares
- Azul ausente ya en la activación: 107 pares
- Azul presente en activación: 393; sobrevive en 357 y desaparece en 36
- SHA-256 del modelo: `f9cf37638b086491319f3b4b41364b05e07d55f66acf30510c0b67109fcbefc7`

Las métricas almacenadas coinciden con las cifras redondeadas del manuscrito:

- Δ Azul: MAE 3.4442; R² 0.8398
- Δ Rojo+Azul: MAE 4.3507; R² 0.24185
- Δ desigualdad: MAE 7.5148; R² 0.77734
- supervivencia: balanced accuracy 0.94803; F1 0.97334; ROC AUC 0.98763

### Limpieza para publicación

Se excluyeron del paquete público:

- `__pycache__` y `.pyc`
- copias `.bak*`
- versiones geográficas que no corresponden al modelo abstracto del artículo
- modelos/datasets piloto no usados en los resultados finales
- directorios de backups candidatos
- exportaciones locales de entorno con rutas personales, salvo el `requirements_ia_publicable_v2_500.txt` histórico citado por el manuscrito
- logs y experimentos auxiliares no necesarios para sustentar las tablas publicadas

Las migraciones 007 y 008 se conservan únicamente en `archive/reconstructions_not_used_in_table3/` para mantener la transparencia indicada por el manuscrito.

## Observación antes de publicar

Falta únicamente decidir una licencia de software/datos y añadir la URL definitiva del repositorio a `CITATION.cff`, al README y al anexo del manuscrito.
