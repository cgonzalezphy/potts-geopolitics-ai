# Reproducción completa de los resultados del artículo

Fecha: 20 de septiembre de 2026.

Se ejecutaron de nuevo los **700 pares completos (1.400 simulaciones)**, los escenarios ilustrativos, la demostración individual y el entrenamiento con validación cruzada. Los resultados coinciden con los del manuscrito. El CSV de 500 pares y el modelo reentrenado son idénticos byte a byte a los archivados.

## Material contrastado

- ZIP recibido: `potts-geopolitics-ai_v1.0.0_publication-package_reviewed (1)(1).zip`.
- SHA-256 del ZIP recibido: `da52d0f4bf9083c34c75126e9e1a6b28ad77835b9b703e424abb42af381affa6`.
- Word recibido: `Articulo_Potts_Geopolitica_Carmelo_Con_Repositorio(1).docx`.
- SHA-256 del Word recibido: `02de719e9b96872255389ec528aa5a3e40bf8a35cb3978c726278376a89f1f42`.

Las fuentes científicas, los datos, el modelo archivado y los manifiestos históricos se conservaron sin modificaciones. Las ejecuciones se realizaron en copias de trabajo, sin sustituir los resultados originales.

## Simulaciones de los 200 y 500 pares

Las semillas se regeneraron desde `default_rng(2026)` y `default_rng(20260714)`. En los 500 pares, los parámetros se volvieron a muestrear sin redondear mediante `generar_parametros()`; el CSV histórico se utilizó para comparar, no para proporcionar los parámetros de la simulación. Cada par se ejecutó con `ejecutar_par_contrafactual()` del programa original de 200 pares o `ejecutar_par()` de la migración 005, respectivamente. Se usaron dos procesos.

| Experimento | Ejecuciones | Comparación | Resultado |
| --- | ---: | --- | --- |
| 200 pares | 400 simulaciones | 12.200 campos deterministas | Todos sus valores textuales CSV idénticos; solo cambia el tiempo de ejecución |
| 500 pares | 1.000 simulaciones | 18.500 campos | CSV completo idéntico byte a byte |

El CSV regenerado de 500 pares tiene SHA-256 `3321296b4c644644af64118a8b85a5e2db17a88febcdd653d7f7c59647c9e291`, igual al original. La comparación numérica inicial mediante pandas presentaba residuos máximos de 1,42 × 10⁻¹⁴ debidos a la lectura decimal; la comparación textual confirmó la identidad de las salidas deterministas.

Entorno de simulación: Python 3.12.14, NumPy 2.3.5, pandas 2.2.3. Tiempos observados: 64,4 s para los 200 pares y 162,7 s para los 500 pares. Son tiempos de esta ejecución, no una garantía de rendimiento en otros equipos.

### Tabla 3

El bootstrap se recalculó sobre las nuevas salidas con 5.000 remuestreos y semilla 1.002.029, respetando el orden de columnas y los lotes originales.

| Magnitud | Resultado reproducido |
| --- | ---: |
| Efecto medio sobre Azul | +16,3144 pp |
| IC bootstrap 95 % de la media de Azul | [+15,624; +16,98004] pp |
| Efecto medio sobre Rojo | −18,2328 pp |
| Efecto medio sobre Verde | +1,9184 pp |
| Efecto medio sobre Rojo + Azul | −1,9184 pp |
| IC bootstrap 95 % de la media del bloque | [−3,61844; −0,11356] pp |
| Mejoras de Azul | 196/200 = 98 % |
| Tamaño de efecto pareado de Azul | 3,28240577 |
| Mejoras / pérdidas / empates del bloque | 77 / 96 / 27 |
| Cambios de ganador | 15/200 = 7,5 % |
| Extinciones exactas de Azul, con / sin redistribución | 0 / 0 |
| Mínimo de celdas finales de Azul, con / sin redistribución | 30 / 12 |

El JSON histórico conserva un 42 % de mejoras del bloque por clasificación de residuos de coma flotante. La tabla 3 utiliza 38,5 %, calculado con celdas enteras; se reproducen ambas cifras y se mantiene explícita la corrección. Las medias e intervalos coinciden con el Word a su precisión publicada.

### Conjunto de 500 pares

Se recuperan las 500 filas y 37 columnas, la redistribución habilitada en 380 pares y los recuentos de supervivencia: 107 ausencias previas a la activación, 393 casos presentes en ese momento, con 357 supervivencias y 36 extinciones posteriores. La semilla de la demostración, 31415926, está ausente del conjunto.

## Entrenamiento y validación de la IA

Se ejecutó íntegramente `migraciones/006_entrenar_ia_publicable_v2.py`, sin modificarlo: 50 particiones de regresión, 50 de clasificación y los dos ajustes finales sobre 500 observaciones. Cada bosque contiene 500 árboles.

La reproducción coincidente utiliza NumPy 2.5.1, pandas 2.3.3, scikit-learn 1.9.0, SciPy 1.18.0 y joblib 1.5.3. Python fue 3.12.14, frente a 3.12.12 en el registro histórico, y se utilizaron distribuciones binarias de PyPI en vez de Conda. No se afirma identidad completa de entornos. Pese a esas diferencias, se obtuvo **el mismo archivo de modelo**, con SHA-256 `f9cf37638b086491319f3b4b41364b05e07d55f66acf30510c0b67109fcbefc7`.

Los 50 resultados de clasificación coinciden numéricamente de forma exacta; la mayor diferencia de las métricas de regresión es 5,33 × 10⁻¹⁵. La ejecución completa del entrenamiento duró 69,3 s.

### Tabla 5

| Salida | Métrica | Media (DE), reproducida y coincidente con el Word |
| --- | --- | --- |
| Δ Azul | MAE; R² | 3,44 (0,35) pp; 0,840 (0,025) |
| Δ Rojo + Azul | MAE; R² | 4,35 (0,76) pp; 0,242 (0,128) |
| Δ desigualdad | MAE; R² | 7,51 (0,89) pp; 0,777 (0,047) |
| Supervivencia de Azul | Exactitud equilibrada | 0,948 (0,028) |
| Supervivencia de Azul | F1; ROC AUC | 0,973 (0,012); 0,988 (0,013) |

También se ensayó el entrenamiento con las versiones inicialmente disponibles (NumPy 2.3.5, pandas 2.2.3 y scikit-learn 1.8.0). Ese ajuste produjo pequeñas variaciones: el MAE de Azul se redondea a 3,45, el de desigualdad a 7,52 y la DE de F1 a 0,013. No se incorpora ese ajuste al paquete. Esta comprobación muestra por qué la reproducción debe respetar las versiones documentadas.

### Tabla 6

Se ejecutaron las funciones originales de `app_ia_comparacion.py`, incluida la simulación, con semilla 31415926. El modelo archivado y el nuevo ajuste coincidente producen:

| Salida | Simulación | Predicción | Error predicción − simulación |
| --- | ---: | ---: | ---: |
| Δ Azul | +26,40 pp | +25,47 pp | −0,93 pp |
| Δ Rojo + Azul | −1,76 pp | +5,47 pp | +7,23 pp |
| Δ desigualdad | −54,56 pp | −45,47 pp | +9,09 pp |
| Supervivencia de Azul | Sí | Sí; 99,70 % | Acierto binario |

Se mantiene el error de signo del bloque que el artículo explica. La reproducción de la cifra de supervivencia no acredita su calibración probabilística.

## Escenarios y figuras

Las retículas inicial, del barrido 32 y del 184 son idénticas a las archivadas. En el barrido 32, Amarillo tiene 31,68 % y Azul 13,96 %; en el 184, 46,12 % y 26,12 %, respectivamente, con 111 transferencias acumuladas. La trayectoria de baja temperatura pierde Azul en el barrido 239; en la frontera competitiva Rojo alcanza el 100 % en el 194, antes del horizonte 219. En el multipolar, en el barrido 326 quedan Rojo 14,7778 %, Verde 23,8889 % y Azul 61,3333 %. Estos resultados concuerdan con la tabla 1.

Se inspeccionaron el texto del código y los paneles gráficos. Los territorios son retículas abstractas; no se encontraron asignaciones a países, organizaciones o conflictos reales en el ZIP recibido.

## Depuración del paquete y ajuste del anexo

Se retiraron **41 archivos** del ZIP recibido: la variante ilustrativa sin redistribución que no aparece en el artículo, las reconstrucciones 007/008, una gráfica antigua, subgráficas y JSON duplicados, una captura de entorno secundaria, un fichero vacío y documentación administrativa redundante. El registro completo de lo retirado figura en `verification_20260920.json`.

La gráfica antigua `figura12_contrafactual_redistribucion_v1_200.png` mostraba Azul +17,162 pp, Rojo −18,808 pp y bloque −1,646 pp: cifras de otra reconstrucción, ajenas a la figura 3 del Word. Se sustituyó por `resultados/figura3_redistribucion.png`, calculada con el CSV original y reproducible mediante `reproducir_figura3.py`.

Se conservan las fuentes necesarias para el simulador, las interfaces descritas en el artículo, los escenarios abstractos publicados, los dos conjuntos de datos, el modelo y todos los archivos cubiertos por los manifiestos históricos específicos. Algunas denominaciones históricas como «Tabla 5», «PILOTO V1» y la nota sobre reconstrucciones permanecen en esos registros para preservar su identidad; se explican en el README.

El Word acompañante modifica solamente los párrafos primero y cuarto del anexo: elimina la afirmación de que las reconstrucciones se incluyen y documenta la reproducción completa realizada. El cuerpo científico, las tablas, las figuras, las nueve ecuaciones nativas y las notas se conservan. El manifiesto global del ZIP se regenera para la selección depurada.

## Alcance de la conclusión

Esta comprobación acredita la reproducción computacional de los resultados contrastados y su correspondencia con las cifras del Word. No añade un conjunto predictivo independiente ni validación empírica de fenómenos geopolíticos. Se revisaron los archivos proporcionados; no se modificó ni verificó mediante acceso autenticado el estado remoto de GitHub.
