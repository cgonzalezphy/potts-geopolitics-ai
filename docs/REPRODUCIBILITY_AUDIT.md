# Auditoría de reproducibilidad previa a publicación

Fecha de auditoría: 2026-09-20  
Paquete de origen: `reproduccion_v14_ia(1).zip`  
Manuscrito contrastado: copia final de 18 páginas facilitada por el autor.

## Resultado

La selección de publicación conserva los artefactos que el anexo identifica como fuentes de los experimentos de 200 y 500 pares, junto con el núcleo del simulador, el modelo entrenado, métricas de validación y resultados ilustrativos.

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

### Escenarios ilustrativos de la sección 5

Tras eliminar las correspondencias de prueba con países u organizaciones reales, se conservaron únicamente las configuraciones abstractas por colores empleadas por el manuscrito. Se verificó:

- baja temperatura: reparto inicial exacto Rojo 84 %, Verde 0 %, Azul 16 %; Azul desaparece en el barrido 239 con la configuración conservada;
- frontera competitiva: reparto inicial 55,56 % / 33,33 % / 11,11 % para Rojo / Verde / Azul; Rojo alcanza 100 % en el barrido 194, por tanto antes del barrido 219 consignado como horizonte registrado en el manuscrito;
- escenario multipolar: en el barrido 326 quedan Rojo 14,78 %, Verde 23,89 % y Azul 61,33 %; Naranja, Negro y Blanco han desaparecido.

La trayectoria de referencia y su continuación Amarillo–Azul permanecen documentadas en `VALIDACION_ESCENARIO_PRINCIPAL.md` y `resultados/escenario_principal/`.

### Limpieza para publicación

Se excluyeron del paquete público:

- `__pycache__` y `.pyc`
- copias `.bak*`
- correspondencias de prueba con países, organizaciones o conflictos reales; los escenarios conservados son abstractos
- modelos/datasets piloto no usados en los resultados finales
- directorios de backups candidatos
- backups y exportaciones auxiliares no necesarias para sustentar las tablas del manuscrito
- logs y experimentos auxiliares no necesarios, salvo registros/manifiestos históricos conservados por trazabilidad. Algunos de esos registros contienen rutas absolutas del entorno original; no son instrucciones portables y no afectan a la reproducción descrita en `PROTOCOLO_REPRODUCCION.md`.

Las migraciones 007 y 008 se conservan únicamente en `archive/reconstructions_not_used_in_table3/` para mantener la transparencia indicada por el manuscrito.

## Revisión documental del 20 de septiembre de 2026

El paquete recibido para esta comprobación fue `potts-geopolitics-ai_v1.0.0_publication-package_final.1.zip`, con SHA-256 `1aaed06d9e90a89904eb72276a76abcc1fffab66ca9ff40a325156568abfb55a`, idéntica a la huella mostrada en el borrador de release facilitado por el autor. Sus 95 huellas de `SHA256SUMS.txt` coinciden y cubren los 96 archivos salvo el propio manifiesto. El README coincide con el texto de GitHub aportado, una vez retirada la decoración de la página.

La revisión actual corrige las referencias al nombre anterior `cgonzalezhi` por `cgonzalezphy`, completa las instrucciones para repetir la generación y el entrenamiento sin sobrescribir los artefactos archivados, y distingue las comprobaciones locales del estado remoto. El código, los CSV, el modelo, las figuras y los manifiestos históricos permanecen sin cambios. Se regenera únicamente el manifiesto global para los archivos documentales revisados.

### Registros históricos conservados

- La «Tabla 5» citada por el manifiesto original de 200 pares y por `verificacion_tabla5.txt` corresponde a una numeración anterior; sus resultados pertenecen a la tabla 3 del manuscrito final. El 42 % de mejora del bloque en esos registros es la frecuencia histórica en coma flotante; la publicación utiliza 38,5 % con recuentos enteros, como se explica arriba.
- El rótulo «PILOTO V1» que subsiste en el log del entrenamiento es texto histórico. Las rutas con sufijo `publicable_v2_500`, el conjunto de 500 pares, el script y sus huellas identifican la ejecución utilizada.
- `entorno/versiones_clave.txt` y el freeze de IA son capturas de entorno distintas: Matplotlib 3.10.9 frente a 3.11.0. No se modifica ninguno para forzar una igualdad retrospectiva.
- Los comentarios históricos del núcleo sobre continuidad geográfica y tasa máxima se interpretan con la especificación del manuscrito: la selección fronteriza no garantiza conectividad y el redondeo hacia arriba permite dos celdas sobre N=625 para la tasa nominal de 0,20 %.

### Comprobaciones de ejecución en esta revisión

Se repitieron los 200 pares completos (400 simulaciones), comparando 12.200 campos deterministas con tolerancia absoluta de 1e−10. No se encontraron discrepancias; el residuo máximo fue 1,42e−14. Se recalcularon todos los intervalos bootstrap del experimento y las medias y desviaciones de las 50 particiones de validación guardadas. También se regeneraron las configuraciones de las 500 filas, se repitieron los pares 1 y 500 y la demostración de la tabla 6, y se comprobaron los escenarios de la tabla 1. Las retículas inicial, 32 y 184 coinciden exactamente con los archivos archivados.

El modelo entrenado archivado contiene 500 árboles en cada forest y 16 entradas. En la demostración predice +25,46842413, +5,46968051 y −45,46716775 puntos porcentuales, con probabilidad de supervivencia 0,99695942: son las cifras de la tabla 6 a la precisión publicada. La carga y predicción se efectuaron con NumPy 2.3.5, pandas 2.2.3, scikit-learn 1.8.0 y joblib 1.5.3; se registraron advertencias por la diferencia con scikit-learn 1.9.0 del modelo. Esta comprobación acredita esa predicción concreta, sin atribuir compatibilidad general entre versiones.

En esta revisión no se repitieron las 1.000 simulaciones del conjunto de 500 pares ni todo el entrenamiento con validación cruzada, ni se reconstruyó el entorno histórico. El PASS de `verify_article_artifacts.py` tiene un alcance menor: identidades principales, recálculos del experimento de 200 pares y contraste de métricas almacenadas. No debe confundirse con la repetición íntegra de los experimentos ni con validación empírica.

## Estado antes de compartir el repositorio

La página y la release facilitadas muestran un repositorio privado y una release Draft. No se ha comprobado el árbol remoto completo, la etiqueta, su commit objetivo ni la configuración de inmutabilidad mediante una sesión autenticada. El enlace `untagged-*` es provisional. Consultar `RELEASE_CHECKLIST.md` para sincronizar el contenido revisado y comprobar el acceso que recibirá la revista. El correo editorial aportado no impone autorización previa para publicar el código; esa condición no debe atribuirse a la revista.
