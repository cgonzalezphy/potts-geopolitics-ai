# Correspondencia entre el manuscrito y los artefactos

## Secciones 3–4: formulación e implementación

- `config.py`
- `core/modelo_potts.py`
- `core/interacciones.py`
- `core/metricas.py`
- `core/territorio.py`
- `simulacion/simulador.py`

## Sección 5: escenarios ilustrativos

- `casos_practicos.py` (escenarios abstractos de baja temperatura, frontera competitiva y multipolar)
- `app.py` (interfaz Gradio; sin correspondencias con países u organizaciones reales)
- `reproducir_escenario_principal.py`
- `resultados/escenario_principal/`
- `resultados/escenario_principal_sin_redistribucion/`
- `VALIDACION_ESCENARIO_PRINCIPAL.md`

Los resultados archivados contienen las capturas y métricas de la trayectoria de referencia y su continuación con coalición Amarillo–Azul.

## Sección 6 / Tabla 3: 200 pares

Artefactos **autoritativos**:

- `ia_coaliciones/contrafactual_original/experimentos.py`
- `ia_coaliciones/contrafactual_original/contrafactual_redistribucion.csv`
- `ia_coaliciones/contrafactual_original/contrafactual_redistribucion_resumen.json`
- `ia_coaliciones/contrafactual_original/MANIFIESTO_CONTRAFACTUAL_ORIGINAL.json`
- `ia_coaliciones/contrafactual_original/SHA256_CONTRAFACTUAL_ORIGINAL.txt`

Las migraciones 007 y 008 están separadas en `archive/reconstructions_not_used_in_table3/` porque el manuscrito declara explícitamente que no sustentan los resultados publicados.

## Sección 7 / Tablas 4–6: 500 pares + Random Forest

Generación del dataset:

- `migraciones/005_generar_dataset_publicable_v2.py`
- `ia_coaliciones/datos/dataset_pareado_coaliciones_v2_500.csv`
- `ia_coaliciones/datos/dataset_pareado_coaliciones_v2_500.json`

Entrenamiento y evaluación:

- `migraciones/006_entrenar_ia_publicable_v2.py`
- `ia_coaliciones/modelos/modelo_rf_coaliciones_publicable_v2_500.joblib`
- `ia_coaliciones/resultados/metricas_rf_coaliciones_publicable_v2_500.json`
- `ia_coaliciones/resultados/cv_regresion_rf_coaliciones_publicable_v2_500.csv`
- `ia_coaliciones/resultados/cv_supervivencia_rf_coaliciones_publicable_v2_500.csv`
- `ia_coaliciones/resultados/importancias_rf_coaliciones_publicable_v2_500.csv`
- `ia_coaliciones/resultados/manifiesto_rf_coaliciones_publicable_v2_500.json`

Demostración individual / interfaz:

- `app_ia_comparacion.py`

## Anexo de reproducción

- `PROTOCOLO_REPRODUCCION.md`
- `verify_article_artifacts.py`
- `SHA256SUMS.txt`
- manifiestos SHA-256 específicos junto a cada experimento

El anexo actualizado identifica el repositorio `https://github.com/cgonzalezphy/potts-geopolitics-ai` y la versión de reproducción `v1.0.0`. La referencia al repositorio no acredita por sí misma acceso público; el estado y la publicación de la release se comprueban aparte.
