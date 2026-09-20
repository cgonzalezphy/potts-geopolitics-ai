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

**Importante:** las migraciones 007 y 008 conservadas en `archive/reconstructions_not_used_in_table3/` son reconstrucciones posteriores y **no sustentan la Tabla 3**.

## 3. Experimento de 500 pares y metamodelo

Generación publicada:

```bash
python migraciones/005_generar_dataset_publicable_v2.py   --pares 500 --semilla-maestra 20260714
```

El script evita sobrescribir el CSV publicado. Para repetir la generación, trabajar en otra copia del repositorio o apartar previamente los tres artefactos `dataset_pareado_coaliciones_v2_500.*`.

Entrenamiento y validación interna:

```bash
python migraciones/006_entrenar_ia_publicable_v2.py
```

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

`requirements.txt` es la especificación portable mínima del repositorio. El fichero histórico completo `ia_coaliciones/resultados/requirements_ia_publicable_v2_500.txt` se conserva sin modificar para trazabilidad.

## 5. Alcance

Reproducir los resultados del simulador no constituye validación contra conflictos geopolíticos reales. Las métricas del Random Forest son de validación interna en el dominio simulado del artículo.
