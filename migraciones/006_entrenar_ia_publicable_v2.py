from __future__ import annotations

import csv
import hashlib
import json
import platform
import sys
from importlib.metadata import version
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import (
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    roc_auc_score,
)
from sklearn.model_selection import (
    RepeatedKFold,
    RepeatedStratifiedKFold,
)


# ============================================================
# RUTAS DEL PROYECTO
# ============================================================

RAIZ = Path(__file__).resolve().parents[1]

DATOS = (
    RAIZ
    / "ia_coaliciones"
    / "datos"
    / "dataset_pareado_coaliciones_v2_500.csv"
)

CARPETA_MODELOS = (
    RAIZ
    / "ia_coaliciones"
    / "modelos"
)

CARPETA_RESULTADOS = (
    RAIZ
    / "ia_coaliciones"
    / "resultados"
)

MODELO_SALIDA = (
    CARPETA_MODELOS
    / "modelo_rf_coaliciones_publicable_v2_500.joblib"
)

METRICAS_SALIDA = (
    CARPETA_RESULTADOS
    / "metricas_rf_coaliciones_publicable_v2_500.json"
)

CV_REGRESION_SALIDA = (
    CARPETA_RESULTADOS
    / "cv_regresion_rf_coaliciones_publicable_v2_500.csv"
)

CV_CLASIFICACION_SALIDA = (
    CARPETA_RESULTADOS
    / "cv_supervivencia_rf_coaliciones_publicable_v2_500.csv"
)

IMPORTANCIAS_SALIDA = (
    CARPETA_RESULTADOS
    / "importancias_rf_coaliciones_publicable_v2_500.csv"
)

MANIFIESTO_SALIDA = (
    CARPETA_RESULTADOS
    / "manifiesto_rf_coaliciones_publicable_v2_500.json"
)

REPRODUCCION_SALIDA = (
    CARPETA_RESULTADOS
    / "REPRODUCIR_IA_PUBLICABLE_V2_500.txt"
)

HASHES_SALIDA = (
    CARPETA_RESULTADOS
    / "SHA256_IA_PUBLICABLE_V2_500.txt"
)


# ============================================================
# PARÁMETROS REPRODUCIBLES DE LA IA
# ============================================================

SEMILLA_IA = 2026
REPETICIONES_CV = 10
PARTICIONES_CV = 5
ARBOLES = 500


# ============================================================
# VARIABLES DEL MODELO
# ============================================================

VARIABLES_ENTRADA = [
    "barrido_activacion",
    "inicial_rojo",
    "inicial_verde",
    "inicial_azul",
    "temperatura",
    "cohesion_interna",
    "cooperacion_aliados",
    "hostilidad",
    "peso_presion_coalicion",
    "redistribucion_activa",
    "umbral_redistribucion",
    "tasa_transferencia",
    "activacion_rojo",
    "activacion_verde",
    "activacion_azul",
    "azul_vivo_activacion",
]

OBJETIVOS_REGRESION = [
    "delta_azul",
    "delta_coalicion",
    "delta_desigualdad",
]

OBJETIVO_CLASIFICACION = (
    "coalicion_supervive_azul"
)


# ============================================================
# FUNCIONES AUXILIARES
# ============================================================

def sha256_archivo(
    ruta: Path,
) -> str:
    calculador = hashlib.sha256()

    with ruta.open("rb") as fichero:
        for bloque in iter(
            lambda: fichero.read(
                1024 * 1024
            ),
            b"",
        ):
            calculador.update(bloque)

    return calculador.hexdigest()


def comprobar_columnas(
    datos: pd.DataFrame,
) -> None:
    requeridas = (
        VARIABLES_ENTRADA
        + OBJETIVOS_REGRESION
        + [OBJETIVO_CLASIFICACION]
    )

    ausentes = [
        columna
        for columna in requeridas
        if columna not in datos.columns
    ]

    if ausentes:
        raise ValueError(
            "Faltan columnas necesarias: "
            + ", ".join(ausentes)
        )


def crear_regresor(
    semilla: int,
) -> RandomForestRegressor:
    return RandomForestRegressor(
        n_estimators=ARBOLES,
        max_features="sqrt",
        min_samples_leaf=2,
        random_state=semilla,
        n_jobs=-1,
    )


def crear_clasificador(
    semilla: int,
) -> RandomForestClassifier:
    return RandomForestClassifier(
        n_estimators=ARBOLES,
        max_features="sqrt",
        min_samples_leaf=2,
        class_weight="balanced_subsample",
        random_state=semilla,
        n_jobs=-1,
    )


def guardar_csv(
    ruta: Path,
    filas: list[dict[str, Any]],
) -> None:
    if not filas:
        raise ValueError(
            f"No hay filas para guardar en {ruta}"
        )

    with ruta.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as fichero:
        escritor = csv.DictWriter(
            fichero,
            fieldnames=list(
                filas[0].keys()
            ),
        )

        escritor.writeheader()
        escritor.writerows(filas)


# ============================================================
# VALIDACIÓN DE LA REGRESIÓN
# ============================================================

def validar_regresion(
    x: pd.DataFrame,
    y: pd.DataFrame,
) -> list[dict[str, Any]]:
    validacion = RepeatedKFold(
        n_splits=PARTICIONES_CV,
        n_repeats=REPETICIONES_CV,
        random_state=SEMILLA_IA,
    )

    resultados: list[
        dict[str, Any]
    ] = []

    divisiones = validacion.split(x)

    for numero_fold, (
        indices_entrenamiento,
        indices_prueba,
    ) in enumerate(
        divisiones,
        start=1,
    ):
        modelo = crear_regresor(
            SEMILLA_IA + numero_fold
        )

        x_entrenamiento = x.iloc[
            indices_entrenamiento
        ]

        x_prueba = x.iloc[
            indices_prueba
        ]

        y_entrenamiento = y.iloc[
            indices_entrenamiento
        ]

        y_prueba = y.iloc[
            indices_prueba
        ]

        modelo.fit(
            x_entrenamiento,
            y_entrenamiento,
        )

        predicciones = modelo.predict(
            x_prueba
        )

        for indice_objetivo, objetivo in enumerate(
            OBJETIVOS_REGRESION
        ):
            reales = (
                y_prueba[objetivo]
                .to_numpy()
            )

            predichos = predicciones[
                :,
                indice_objetivo,
            ]

            mae = mean_absolute_error(
                reales,
                predichos,
            )

            rmse = float(
                np.sqrt(
                    mean_squared_error(
                        reales,
                        predichos,
                    )
                )
            )

            r2 = r2_score(
                reales,
                predichos,
            )

            resultados.append(
                {
                    "fold": numero_fold,
                    "objetivo": objetivo,
                    "n_entrenamiento": int(
                        len(
                            indices_entrenamiento
                        )
                    ),
                    "n_prueba": int(
                        len(
                            indices_prueba
                        )
                    ),
                    "mae": float(mae),
                    "rmse": float(rmse),
                    "r2": float(r2),
                }
            )

    return resultados


# ============================================================
# VALIDACIÓN DE LA CLASIFICACIÓN
# ============================================================

def validar_clasificacion(
    x: pd.DataFrame,
    y: pd.Series,
) -> list[dict[str, Any]]:
    validacion = RepeatedStratifiedKFold(
        n_splits=PARTICIONES_CV,
        n_repeats=REPETICIONES_CV,
        random_state=SEMILLA_IA,
    )

    resultados: list[
        dict[str, Any]
    ] = []

    divisiones = validacion.split(
        x,
        y,
    )

    for numero_fold, (
        indices_entrenamiento,
        indices_prueba,
    ) in enumerate(
        divisiones,
        start=1,
    ):
        modelo = crear_clasificador(
            SEMILLA_IA + numero_fold
        )

        x_entrenamiento = x.iloc[
            indices_entrenamiento
        ]

        x_prueba = x.iloc[
            indices_prueba
        ]

        y_entrenamiento = y.iloc[
            indices_entrenamiento
        ]

        y_prueba = y.iloc[
            indices_prueba
        ]

        modelo.fit(
            x_entrenamiento,
            y_entrenamiento,
        )

        predicciones = modelo.predict(
            x_prueba
        )

        probabilidades = (
            modelo.predict_proba(
                x_prueba
            )[:, 1]
        )

        auc = roc_auc_score(
            y_prueba,
            probabilidades,
        )

        resultados.append(
            {
                "fold": numero_fold,
                "n_entrenamiento": int(
                    len(
                        indices_entrenamiento
                    )
                ),
                "n_prueba": int(
                    len(
                        indices_prueba
                    )
                ),
                "accuracy": float(
                    accuracy_score(
                        y_prueba,
                        predicciones,
                    )
                ),
                "balanced_accuracy": float(
                    balanced_accuracy_score(
                        y_prueba,
                        predicciones,
                    )
                ),
                "f1": float(
                    f1_score(
                        y_prueba,
                        predicciones,
                        zero_division=0,
                    )
                ),
                "roc_auc": float(auc),
            }
        )

    return resultados


# ============================================================
# RESÚMENES DE MÉTRICAS
# ============================================================

def resumir_regresion(
    resultados: pd.DataFrame,
) -> dict[str, Any]:
    resumen: dict[
        str,
        Any,
    ] = {}

    for objetivo in OBJETIVOS_REGRESION:
        subconjunto = resultados[
            resultados["objetivo"]
            == objetivo
        ]

        resumen[objetivo] = {
            "mae_media": float(
                subconjunto["mae"].mean()
            ),
            "mae_desviacion": float(
                subconjunto["mae"].std()
            ),
            "rmse_media": float(
                subconjunto["rmse"].mean()
            ),
            "rmse_desviacion": float(
                subconjunto["rmse"].std()
            ),
            "r2_media": float(
                subconjunto["r2"].mean()
            ),
            "r2_desviacion": float(
                subconjunto["r2"].std()
            ),
        }

    return resumen


def resumir_clasificacion(
    resultados: pd.DataFrame,
) -> dict[str, float]:
    nombres_metricas = [
        "accuracy",
        "balanced_accuracy",
        "f1",
        "roc_auc",
    ]

    resumen: dict[
        str,
        float,
    ] = {}

    for metrica in nombres_metricas:
        resumen[
            f"{metrica}_media"
        ] = float(
            resultados[metrica].mean()
        )

        resumen[
            f"{metrica}_desviacion"
        ] = float(
            resultados[metrica].std()
        )

    return resumen


# ============================================================
# PROGRAMA PRINCIPAL
# ============================================================

def main() -> None:
    if not DATOS.exists():
        raise FileNotFoundError(
            f"No existe el dataset: {DATOS}"
        )

    CARPETA_MODELOS.mkdir(
        parents=True,
        exist_ok=True,
    )

    CARPETA_RESULTADOS.mkdir(
        parents=True,
        exist_ok=True,
    )

    salidas = [
        MODELO_SALIDA,
        METRICAS_SALIDA,
        CV_REGRESION_SALIDA,
        CV_CLASIFICACION_SALIDA,
        IMPORTANCIAS_SALIDA,
        MANIFIESTO_SALIDA,
        REPRODUCCION_SALIDA,
        HASHES_SALIDA,
    ]

    existentes = [
        ruta
        for ruta in salidas
        if ruta.exists()
    ]

    if existentes:
        nombres = "\n".join(
            str(ruta)
            for ruta in existentes
        )

        raise FileExistsError(
            "No se sobrescriben resultados "
            "existentes:\n"
            + nombres
        )

    datos = pd.read_csv(DATOS)

    comprobar_columnas(datos)

    x = datos[
        VARIABLES_ENTRADA
    ].astype(float)

    y_regresion = datos[
        OBJETIVOS_REGRESION
    ].astype(float)

    y_clasificacion = datos[
        OBJETIVO_CLASIFICACION
    ].astype(int)

    if y_clasificacion.nunique() != 2:
        raise ValueError(
            "La variable de supervivencia "
            "debe contener las clases 0 y 1."
        )

    conteos_clases = (
        y_clasificacion
        .value_counts()
        .sort_index()
    )

    if conteos_clases.min() < PARTICIONES_CV:
        raise ValueError(
            "La clase minoritaria no tiene "
            "suficientes muestras para "
            f"{PARTICIONES_CV} particiones."
        )

    print()
    print(
        "Validando modelos de regresión..."
    )

    resultados_regresion = (
        validar_regresion(
            x,
            y_regresion,
        )
    )

    print(
        "Validando clasificador de "
        "supervivencia..."
    )

    resultados_clasificacion = (
        validar_clasificacion(
            x,
            y_clasificacion,
        )
    )

    guardar_csv(
        CV_REGRESION_SALIDA,
        resultados_regresion,
    )

    guardar_csv(
        CV_CLASIFICACION_SALIDA,
        resultados_clasificacion,
    )

    df_regresion = pd.DataFrame(
        resultados_regresion
    )

    df_clasificacion = pd.DataFrame(
        resultados_clasificacion
    )

    resumen_regresion = (
        resumir_regresion(
            df_regresion
        )
    )

    resumen_clasificacion = (
        resumir_clasificacion(
            df_clasificacion
        )
    )

    print(
        "Entrenando modelos finales "
        "sobre las 500 observaciones..."
    )

    modelo_regresion = crear_regresor(
        SEMILLA_IA
    )

    modelo_clasificacion = (
        crear_clasificador(
            SEMILLA_IA
        )
    )

    modelo_regresion.fit(
        x,
        y_regresion,
    )

    modelo_clasificacion.fit(
        x,
        y_clasificacion,
    )

    importancias: list[
        dict[str, Any]
    ] = []

    for indice, variable in enumerate(
        VARIABLES_ENTRADA
    ):
        importancias.append(
            {
                "variable": variable,
                "importancia_regresion": float(
                    modelo_regresion
                    .feature_importances_[
                        indice
                    ]
                ),
                "importancia_supervivencia": float(
                    modelo_clasificacion
                    .feature_importances_[
                        indice
                    ]
                ),
            }
        )

    importancias.sort(
        key=lambda fila: max(
            fila[
                "importancia_regresion"
            ],
            fila[
                "importancia_supervivencia"
            ],
        ),
        reverse=True,
    )

    guardar_csv(
        IMPORTANCIAS_SALIDA,
        importancias,
    )

    paquete_modelo = {
        "version": "2.0-candidato-publicacion",
        "tipo": (
            "Aprendizaje supervisado "
            "Random Forest"
        ),
        "semilla_ia": SEMILLA_IA,
        "variables_entrada": (
            VARIABLES_ENTRADA
        ),
        "objetivos_regresion": (
            OBJETIVOS_REGRESION
        ),
        "objetivo_clasificacion": (
            OBJETIVO_CLASIFICACION
        ),
        "modelo_regresion": (
            modelo_regresion
        ),
        "modelo_supervivencia": (
            modelo_clasificacion
        ),
        "advertencia": (
            "Modelo candidato entrenado con "
            "500 pares contrafactuales. "
            "Debe validarse con un conjunto "
            "independiente antes de su publicación."
        ),
    }

    joblib.dump(
        paquete_modelo,
        MODELO_SALIDA,
        compress=3,
    )

    metricas = {
        "version": "2.0-candidato-publicacion",
        "dataset": DATOS.name,
        "muestras": int(len(datos)),
        "semilla_ia": SEMILLA_IA,
        "validacion": {
            "regresion": (
                "RepeatedKFold"
            ),
            "clasificacion": (
                "RepeatedStratifiedKFold"
            ),
            "particiones": (
                PARTICIONES_CV
            ),
            "repeticiones": (
                REPETICIONES_CV
            ),
            "folds_totales": (
                PARTICIONES_CV
                * REPETICIONES_CV
            ),
        },
        "regresion": (
            resumen_regresion
        ),
        "supervivencia_azul": (
            resumen_clasificacion
        ),
        "distribucion_supervivencia": {
            str(clase): int(cantidad)
            for clase, cantidad
            in conteos_clases.items()
        },
    }

    METRICAS_SALIDA.write_text(
        json.dumps(
            metricas,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    versiones = {
        paquete: version(paquete)
        for paquete in [
            "numpy",
            "pandas",
            "scikit-learn",
            "joblib",
        ]
    }

    manifiesto = {
        "version": "2.0-candidato-publicacion",
        "descripcion": (
            "IA supervisada para predecir "
            "los efectos de coaliciones en "
            "el modelo de Potts."
        ),
        "dataset": {
            "ruta": str(
                DATOS.relative_to(RAIZ)
            ),
            "sha256": (
                sha256_archivo(DATOS)
            ),
            "filas": int(len(datos)),
        },
        "modelo": {
            "algoritmo_regresion": (
                "RandomForestRegressor"
            ),
            "algoritmo_clasificacion": (
                "RandomForestClassifier"
            ),
            "numero_arboles": ARBOLES,
            "max_features": "sqrt",
            "min_samples_leaf": 2,
            "class_weight": (
                "balanced_subsample"
            ),
            "semilla": SEMILLA_IA,
            "variables_entrada": (
                VARIABLES_ENTRADA
            ),
            "objetivos_regresion": (
                OBJETIVOS_REGRESION
            ),
            "objetivo_clasificacion": (
                OBJETIVO_CLASIFICACION
            ),
        },
        "validacion": {
            "particiones": (
                PARTICIONES_CV
            ),
            "repeticiones": (
                REPETICIONES_CV
            ),
        },
        "entorno": {
            "python": sys.version,
            "plataforma": (
                platform.platform()
            ),
            "versiones": versiones,
        },
        "limitacion": (
            "Los resultados corresponden a un "
            "modelo candidato. La evaluación "
            "final utilizará un conjunto "
            "independiente de simulaciones."
        ),
    }

    MANIFIESTO_SALIDA.write_text(
        json.dumps(
            manifiesto,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    texto_reproduccion = "\n".join(
        [
            "REPRODUCCIÓN DE LA IA CANDIDATA V2",
            "",
            "1. Activar el entorno:",
            "   conda activate laboratorio",
            "",
            "2. Acceder al proyecto:",
            (
                "   cd /mnt/datos/web/"
                "potts_geopolitico/"
                "reproduccion_v14_ia"
            ),
            "",
            "3. Generar el dataset:",
            (
                "   python migraciones/"
                "005_generar_dataset_"
                "publicable_v2.py "
                "--pares 500 "
                "--semilla-maestra 20260714"
            ),
            "",
            "4. Entrenar la IA:",
            (
                "   python migraciones/"
                "006_entrenar_ia_"
                "publicable_v2.py"
            ),
            "",
            "5. Semilla de la IA:",
            "   2026",
            "",
            "6. Validación:",
            (
                "   5 particiones y "
                "10 repeticiones."
            ),
            "",
            "7. Algoritmos:",
            "   RandomForestRegressor",
            "   RandomForestClassifier",
            "",
            "8. Número de árboles:",
            "   500",
            "",
            "Advertencia metodológica:",
            (
                "Este modelo candidato utiliza "
                "500 pares contrafactuales, "
                "pero todavía requiere una "
                "evaluación independiente."
            ),
            "",
        ]
    )

    REPRODUCCION_SALIDA.write_text(
        texto_reproduccion,
        encoding="utf-8",
    )

    archivos_hash = [
        DATOS,
        Path(__file__).resolve(),
        MODELO_SALIDA,
        METRICAS_SALIDA,
        CV_REGRESION_SALIDA,
        CV_CLASIFICACION_SALIDA,
        IMPORTANCIAS_SALIDA,
        MANIFIESTO_SALIDA,
        REPRODUCCION_SALIDA,
    ]

    with HASHES_SALIDA.open(
        "w",
        encoding="utf-8",
    ) as fichero:
        for ruta in archivos_hash:
            fichero.write(
                f"{sha256_archivo(ruta)}  "
                f"{ruta.relative_to(RAIZ)}"
                "\n"
            )

    print()
    print(
        "=== IA PILOTO V1 "
        "ENTRENADA: OK ==="
    )

    print()
    print(
        "Muestras:",
        len(datos),
    )

    print(
        "Árboles por modelo:",
        ARBOLES,
    )

    print(
        "Folds evaluados:",
        PARTICIONES_CV
        * REPETICIONES_CV,
    )

    print()
    print("Regresión:")

    for objetivo in OBJETIVOS_REGRESION:
        resultado = (
            resumen_regresion[
                objetivo
            ]
        )

        print(
            f"  {objetivo}: "
            f"MAE="
            f"{resultado['mae_media']:.3f}, "
            f"RMSE="
            f"{resultado['rmse_media']:.3f}, "
            f"R²="
            f"{resultado['r2_media']:.3f}"
        )

    print()
    print(
        "Clasificación de "
        "supervivencia de Azul:"
    )

    print(
        "  Balanced accuracy:",
        f"{resumen_clasificacion[
            'balanced_accuracy_media'
        ]:.3f}",
    )

    print(
        "  F1:",
        f"{resumen_clasificacion[
            'f1_media'
        ]:.3f}",
    )

    print(
        "  ROC AUC:",
        f"{resumen_clasificacion[
            'roc_auc_media'
        ]:.3f}",
    )

    print()
    print(
        "Cinco variables más "
        "importantes:"
    )

    for fila in importancias[:5]:
        print(
            f"  {fila['variable']}: "
            f"regresión="
            f"{fila[
                'importancia_regresion'
            ]:.3f}, "
            f"supervivencia="
            f"{fila[
                'importancia_supervivencia'
            ]:.3f}"
        )

    print()
    print(
        "Modelo:",
        MODELO_SALIDA,
    )

    print(
        "Métricas:",
        METRICAS_SALIDA,
    )

    print(
        "Importancias:",
        IMPORTANCIAS_SALIDA,
    )

    print(
        "Manifiesto:",
        MANIFIESTO_SALIDA,
    )

    print(
        "Reproducción:",
        REPRODUCCION_SALIDA,
    )

    print(
        "Hashes:",
        HASHES_SALIDA,
    )


if __name__ == "__main__":
    main()
