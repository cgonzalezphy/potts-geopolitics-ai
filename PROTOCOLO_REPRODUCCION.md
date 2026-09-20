# Protocolo de reproducción

Este repositorio conserva tres niveles distintos: **integridad de artefactos**, **recálculo estadístico** y **repetición de simulaciones/entrenamiento**. No deben confundirse con validación empírica del modelo.

## 1. Verificación rápida de integridad y resultados publicados

```bash
python verify_article_artifacts.py
```

La comprobación verifica las huellas SHA-256 principales, recalcula los efectos medios y las frecuencias por recuentos enteros de los 200 pares y contrasta los metadatos/métricas del conjunto de 500 pares.

## 2. Experimento de 200 pares

Configuración publicada:

- red: 25 × 25
- Rojo / Verde / Azul nominales: 50% / 40% / 10%
- coalición: Rojo–Azul en ambas ramas
- T = 1.0
- cohesión = 1.0
- cooperación = 0.55
- hostilidad = -0.65
- presión coalicional λ = 1.0
- redistribución: activa frente a desactivada
- umbral = 20 pp
- tasa nominal = 0.20% de la red por barrido
- 50 barridos por rama
- 200 pares
- semilla maestra = 2026
- bootstrap = 5,000 remuestreos

Código histórico autoritativo:

```text
ia_coaliciones/contrafactual_original/experimentos.py
```

El script escribe por defecto en `datos/simulaciones/`. Para no mezclar una nueva ejecución con los artefactos archivados, se recomienda indicar una salida distinta:

Desde la raíz del repositorio, ejecutar como módulo para que Python resuelva correctamente los imports del proyecto:

```bash
python -m ia_coaliciones.contrafactual_original.experimentos \
  --pares 200 --barridos 50 --tamano 25 \
  --rojo 50 --verde 40 --azul 10 \
  --coalicion "{Rojo, Azul}" \
  --temperatura 1.0 --cohesion 1.0 \
  --cooperacion 0.55 --hostilidad -0.65 \
  --peso-presion 1.0 --umbral 20 --tasa 0.20 \
  --semilla-maestra 2026 --bootstrap 5000 \
  --salida reproduccion_200_nueva
```

La invocación directa `python ia_coaliciones/contrafactual_original/experimentos.py ...` no es la recomendada desde la raíz porque puede dejar fuera del `sys.path` los módulos del proyecto.

La tabla 3 se sustenta en los artefactos originales de `ia_coaliciones/contrafactual_original/`. Las reconstrucciones posteriores 007 y 008 se excluyen de este paquete. El resumen histórico conserva sus frecuencias de signos en coma flotante; las frecuencias publicadas se recalculan por recuentos enteros, como hace `verify_article_artifacts.py`.

## 3. Experimento de 500 pares y metamodelo

Generación publicada:

```bash
python migraciones/005_generar_dataset_publicable_v2.py   --pares 500 --semilla-maestra 20260714
```

El script evita sobrescribir el CSV publicado. Antes de repetir la generación, crear una copia de trabajo del repositorio **y, dentro de esa copia**, mover los tres archivos siguientes a una carpeta de respaldo separada, conservando sus nombres. Una copia idéntica que todavía contenga estos archivos también abortará. Mantener intacto el paquete archivado original.

- `ia_coaliciones/datos/dataset_pareado_coaliciones_v2_500.csv`
- `ia_coaliciones/datos/dataset_pareado_coaliciones_v2_500.json`
- `ia_coaliciones/datos/dataset_pareado_coaliciones_v2_500.sha256`

Ejecutar después el comando de generación desde la raíz de la copia de trabajo. Si solo se quiere repetir el entrenamiento con los datos publicados, conservar estos tres archivos y pasar a la preparación del entrenamiento.

Antes de repetir el entrenamiento y la validación interna, mover también estas ocho salidas a la carpeta de respaldo **de la copia de trabajo**. El entrenador aborta si encuentra cualquiera de ellas. No basta con ejecutar el comando sobre una copia sin preparar.

- `ia_coaliciones/modelos/modelo_rf_coaliciones_publicable_v2_500.joblib`
- `ia_coaliciones/resultados/metricas_rf_coaliciones_publicable_v2_500.json`
- `ia_coaliciones/resultados/cv_regresion_rf_coaliciones_publicable_v2_500.csv`
- `ia_coaliciones/resultados/cv_supervivencia_rf_coaliciones_publicable_v2_500.csv`
- `ia_coaliciones/resultados/importancias_rf_coaliciones_publicable_v2_500.csv`
- `ia_coaliciones/resultados/manifiesto_rf_coaliciones_publicable_v2_500.json`
- `ia_coaliciones/resultados/REPRODUCIR_IA_PUBLICABLE_V2_500.txt`
- `ia_coaliciones/resultados/SHA256_IA_PUBLICABLE_V2_500.txt`

Conservar el CSV de entrada en su ubicación; podrá ser el archivado o el recién generado, según el objetivo. Ejecutar entonces:

```bash
python migraciones/006_entrenar_ia_publicable_v2.py
```

Las huellas del paquete archivado identifican las salidas originales. Un nuevo entrenamiento puede producir un artefacto distinto y debe conservar sus propias métricas, entorno y manifiestos; no debe sustituir silenciosamente el modelo histórico.

Configuración registrada:

- RandomForestRegressor multisalida
- RandomForestClassifier
- 500 árboles
- `max_features="sqrt"`
- `min_samples_leaf=2`
- clasificador con `class_weight="balanced_subsample"`
- semilla base = 2026
- 5 particiones × 10 repeticiones

## 4. Entorno histórico

El artículo registra Python 3.12.12, NumPy 2.5.1, pandas 2.3.3 y scikit-learn 1.9.0. El manifiesto del modelo añade joblib 1.5.3.

`requirements.txt` es la especificación portable mínima del repositorio. El fichero histórico completo `ia_coaliciones/resultados/requirements_ia_publicable_v2_500.txt` se conserva sin modificar para trazabilidad. No es un fichero portable de instalación: incluye rutas de compilación Conda.

## 5. Escenarios y figuras

En una copia de trabajo, la siguiente orden reproduce la trayectoria de referencia hasta el barrido 32 y su continuación con coalición hasta el 184:

```bash
python reproducir_escenario_principal.py
```

Este programa escribe en `resultados/escenario_principal/` y puede sobrescribir sus salidas. El paquete conserva los paneles completos de las figuras 1 y 2, las retículas NPY, los parámetros, las métricas y el historial CSV. El programa exporta además subgráficas y JSON redundantes que no se distribuyen en el paquete mínimo.

`casos_practicos.py` define los otros escenarios de la tabla 1 (baja temperatura, frontera competitiva y multipolar), disponibles en la interfaz abstracta:

```bash
python app.py
```

La figura 3 se genera exclusivamente a partir del CSV original de los 200 pares:

```bash
python reproducir_figura3.py
```

La demostración individual de la tabla 6 está implementada en:

```bash
python app_ia_comparacion.py
```

Utiliza semilla 31415926, activación en el barrido 0, red 25 × 25 y horizonte de 50 barridos, con los parámetros de la tabla 2 y control sin coalición. Sus predicciones se obtienen del modelo archivado.

## 6. Alcance

Reproducir los resultados del simulador no constituye validación contra conflictos geopolíticos reales. Las métricas del Random Forest son de validación interna en el dominio simulado del artículo.
