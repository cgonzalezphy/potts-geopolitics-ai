from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import gradio as gr
import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


RAIZ = Path(__file__).resolve().parent

if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from simulacion.simulador import ConfiguracionSimulacion, SimuladorPotts


# ============================================================
# ARCHIVOS Y CONFIGURACIÓN
# ============================================================

RUTA_MODELO = (
    RAIZ
    / "ia_coaliciones"
    / "modelos"
    / "modelo_rf_coaliciones_publicable_v2_500.joblib"
)

ACTORES = [
    "Rojo",
    "Verde",
    "Azul",
]

TAMANO_RED = 25
BARRIDOS_TOTALES = 50


if not RUTA_MODELO.exists():
    raise FileNotFoundError(
        f"No existe el modelo entrenado: {RUTA_MODELO}"
    )


PAQUETE_MODELO = joblib.load(RUTA_MODELO)

MODELO_REGRESION = PAQUETE_MODELO["modelo_regresion"]
MODELO_SUPERVIVENCIA = PAQUETE_MODELO["modelo_supervivencia"]

VARIABLES_ENTRADA = list(
    PAQUETE_MODELO["variables_entrada"]
)

OBJETIVOS_REGRESION = list(
    PAQUETE_MODELO["objetivos_regresion"]
)


# ============================================================
# FUNCIONES DEL MODELO DE POTTS
# ============================================================

def crear_simulador(
    *,
    rojo: float,
    verde: float,
    azul: float,
    temperatura: float,
    semilla: int,
    cohesion: float,
    cooperacion: float,
    hostilidad: float,
    presion: float,
    umbral: float,
    tasa: float,
) -> SimuladorPotts:
    configuracion = ConfiguracionSimulacion(
        actores=ACTORES.copy(),
        proporciones=[
            rojo,
            verde,
            azul,
        ],
        coaliciones=[],
        tamano=TAMANO_RED,
        temperatura=temperatura,
        semilla=semilla,
        cohesion_interna=cohesion,
        cooperacion_aliados=cooperacion,
        hostilidad=hostilidad,
        peso_presion_coalicion=presion,
        redistribucion_activa=False,
        umbral_diferencia_coalicion=umbral,
        tasa_transferencia_coalicion=tasa,
    )

    return SimuladorPotts(
        configuracion=configuracion
    )


def obtener_porcentajes(
    simulador: SimuladorPotts,
) -> list[float]:
    metricas = simulador.obtener_metricas()

    return [
        float(valor)
        for valor in metricas["porcentajes"]
    ]


def ejecutar_barridos(
    simulador: SimuladorPotts,
    numero: int,
) -> None:
    if numero <= 0:
        return

    simulador.ejecutar_barridos(
        numero_barridos=numero,
        registrar_cada_barrido=False,
    )


# ============================================================
# COMPARACIÓN IA FRENTE A POTTS
# ============================================================

def comparar_ia_con_potts(
    rojo: float,
    azul: float,
    temperatura: float,
    cohesion: float,
    cooperacion: float,
    hostilidad: float,
    presion: float,
    redistribucion: bool,
    umbral: float,
    tasa: float,
    barrido_activacion: int,
    semilla: int,
) -> tuple[Any, pd.DataFrame, str]:
    rojo = float(rojo)
    azul = float(azul)
    verde = 100.0 - rojo - azul

    temperatura = float(temperatura)
    cohesion = float(cohesion)
    cooperacion = float(cooperacion)
    hostilidad = float(hostilidad)
    presion = float(presion)
    umbral = float(umbral)
    tasa = float(tasa)

    barrido_activacion = int(barrido_activacion)
    semilla = int(semilla)

    if not 20.0 <= verde <= 55.0:
        raise gr.Error(
            "La proporción calculada de Verde debe estar "
            "entre 20 % y 55 %. "
            f"Valor actual: {verde:.2f} %."
        )

    if barrido_activacion < 0:
        raise gr.Error(
            "El barrido de activación no puede ser negativo."
        )

    if barrido_activacion > 15:
        raise gr.Error(
            "El modelo fue entrenado con activaciones "
            "entre los barridos 0 y 15."
        )

    # Ambos escenarios parten de exactamente la misma
    # configuración y semilla.
    control = crear_simulador(
        rojo=rojo,
        verde=verde,
        azul=azul,
        temperatura=temperatura,
        semilla=semilla,
        cohesion=cohesion,
        cooperacion=cooperacion,
        hostilidad=hostilidad,
        presion=presion,
        umbral=umbral,
        tasa=tasa,
    )

    coalicion = crear_simulador(
        rojo=rojo,
        verde=verde,
        azul=azul,
        temperatura=temperatura,
        semilla=semilla,
        cohesion=cohesion,
        cooperacion=cooperacion,
        hostilidad=hostilidad,
        presion=presion,
        umbral=umbral,
        tasa=tasa,
    )

    # --------------------------------------------------------
    # Fase previa a la alianza
    # --------------------------------------------------------

    ejecutar_barridos(
        control,
        barrido_activacion,
    )

    ejecutar_barridos(
        coalicion,
        barrido_activacion,
    )

    activacion_control = obtener_porcentajes(
        control
    )

    activacion_coalicion = obtener_porcentajes(
        coalicion
    )

    if not np.allclose(
        activacion_control,
        activacion_coalicion,
        atol=1e-12,
    ):
        raise RuntimeError(
            "Los escenarios control y coalición dejaron "
            "de ser idénticos antes de activar la alianza."
        )

    # --------------------------------------------------------
    # La IA predice antes de completar la simulación
    # --------------------------------------------------------

    fila_entrada = {
        "barrido_activacion": barrido_activacion,
        "inicial_rojo": rojo,
        "inicial_verde": verde,
        "inicial_azul": azul,
        "temperatura": temperatura,
        "cohesion_interna": cohesion,
        "cooperacion_aliados": cooperacion,
        "hostilidad": hostilidad,
        "peso_presion_coalicion": presion,
        "redistribucion_activa": int(
            bool(redistribucion)
        ),
        "umbral_redistribucion": umbral,
        "tasa_transferencia": tasa,
        "activacion_rojo": activacion_control[0],
        "activacion_verde": activacion_control[1],
        "activacion_azul": activacion_control[2],
        "azul_vivo_activacion": int(
            activacion_control[2] > 0.0
        ),
    }

    entrada_ia = pd.DataFrame(
        [fila_entrada],
        columns=VARIABLES_ENTRADA,
    ).astype(float)

    prediccion_regresion = (
        MODELO_REGRESION.predict(
            entrada_ia
        )[0]
    )

    predicciones = {
        objetivo: float(
            prediccion_regresion[indice]
        )
        for indice, objetivo
        in enumerate(
            OBJETIVOS_REGRESION
        )
    }

    probabilidades = (
        MODELO_SUPERVIVENCIA.predict_proba(
            entrada_ia
        )[0]
    )

    clases = list(
        MODELO_SUPERVIVENCIA.classes_
    )

    if 1 not in clases:
        raise RuntimeError(
            "El clasificador no contiene la clase 1."
        )

    indice_supervivencia = clases.index(1)

    probabilidad_supervivencia = float(
        probabilidades[
            indice_supervivencia
        ]
    )

    supervivencia_predicha = int(
        probabilidad_supervivencia >= 0.5
    )

    # --------------------------------------------------------
    # Activación real de la coalición
    # --------------------------------------------------------

    coalicion.cambiar_coaliciones(
        [
            {
                0,
                2,
            }
        ],
        registrar_evento=True,
    )

    coalicion.cambiar_politica_cohesion(
        activa=bool(redistribucion),
        umbral_diferencia=umbral,
        tasa_transferencia=tasa,
    )

    barridos_restantes = (
        BARRIDOS_TOTALES
        - barrido_activacion
    )

    ejecutar_barridos(
        control,
        barridos_restantes,
    )

    ejecutar_barridos(
        coalicion,
        barridos_restantes,
    )

    final_control = obtener_porcentajes(
        control
    )

    final_coalicion = obtener_porcentajes(
        coalicion
    )

    # --------------------------------------------------------
    # Resultados observados del modelo de Potts
    # --------------------------------------------------------

    total_control = (
        final_control[0]
        + final_control[2]
    )

    total_coalicion = (
        final_coalicion[0]
        + final_coalicion[2]
    )

    desigualdad_control = abs(
        final_control[0]
        - final_control[2]
    )

    desigualdad_coalicion = abs(
        final_coalicion[0]
        - final_coalicion[2]
    )

    observados = {
        "delta_azul": (
            final_coalicion[2]
            - final_control[2]
        ),
        "delta_coalicion": (
            total_coalicion
            - total_control
        ),
        "delta_desigualdad": (
            desigualdad_coalicion
            - desigualdad_control
        ),
    }

    supervivencia_observada = int(
        final_coalicion[2] > 0.0
    )

    acierto_supervivencia = (
        supervivencia_predicha
        == supervivencia_observada
    )

    # --------------------------------------------------------
    # Tabla IA frente a Potts
    # --------------------------------------------------------

    nombres = {
        "delta_azul": "Efecto sobre Azul",
        "delta_coalicion": "Efecto sobre Rojo + Azul",
        "delta_desigualdad": "Cambio de desigualdad",
    }

    filas_tabla = []

    for objetivo in OBJETIVOS_REGRESION:
        observado = observados[objetivo]
        predicho = predicciones[objetivo]
        error = predicho - observado

        filas_tabla.append(
            {
                "Variable": nombres.get(
                    objetivo,
                    objetivo,
                ),
                "Potts observado": observado,
                "IA predicho": predicho,
                "Error IA - Potts": error,
                "Error absoluto": abs(error),
            }
        )

    tabla = pd.DataFrame(
        filas_tabla
    )

    # --------------------------------------------------------
    # Gráfica comparativa
    # --------------------------------------------------------

    etiquetas = [
        nombres[objetivo]
        for objetivo in OBJETIVOS_REGRESION
    ]

    valores_observados = [
        observados[objetivo]
        for objetivo in OBJETIVOS_REGRESION
    ]

    valores_predichos = [
        predicciones[objetivo]
        for objetivo in OBJETIVOS_REGRESION
    ]

    posiciones = np.arange(
        len(etiquetas)
    )

    anchura = 0.36

    figura, eje = plt.subplots(
        figsize=(10, 5.5)
    )

    eje.bar(
        posiciones - anchura / 2,
        valores_observados,
        anchura,
        label="Potts observado",
    )

    eje.bar(
        posiciones + anchura / 2,
        valores_predichos,
        anchura,
        label="IA predicho",
    )

    eje.axhline(
        0.0,
        linewidth=1.0,
    )

    eje.set_xticks(
        posiciones
    )

    eje.set_xticklabels(
        etiquetas,
        rotation=10,
        ha="right",
    )

    eje.set_ylabel(
        "Variación territorial "
        "(puntos porcentuales)"
    )

    eje.set_title(
        "Comparación entre la predicción de la IA "
        "y el resultado del modelo de Potts"
    )

    eje.legend()
    eje.grid(
        axis="y",
        alpha=0.25,
    )

    figura.tight_layout()

    # --------------------------------------------------------
    # Informe textual
    # --------------------------------------------------------

    palabra_acierto = (
        "ACIERTO"
        if acierto_supervivencia
        else "ERROR"
    )

    prediccion_texto = (
        "sobrevivirá"
        if supervivencia_predicha
        else "no sobrevivirá"
    )

    observado_texto = (
        "sobrevivió"
        if supervivencia_observada
        else "no sobrevivió"
    )

    resumen = f"""
## Comparación IA frente a simulación Potts

### Configuración evaluada

- **Semilla nueva:** `{semilla}`
- **Proporciones solicitadas:** Rojo `{rojo:.2f} %`,
  Verde `{verde:.2f} %`, Azul `{azul:.2f} %`
- **Activación de la coalición:** barrido `{barrido_activacion}`
- **Temperatura:** `{temperatura:.3f}`
- **Redistribución:** `{"activa" if redistribucion else "inactiva"}`

### Estado cuando se activa la coalición

- Rojo: **{activacion_control[0]:.2f} %**
- Verde: **{activacion_control[1]:.2f} %**
- Azul: **{activacion_control[2]:.2f} %**

### Predicción de supervivencia

La IA estimó una probabilidad de supervivencia de Azul del
**{100.0 * probabilidad_supervivencia:.2f} %** y predijo que
Azul **{prediccion_texto}**.

En la simulación completa de Potts, Azul **{observado_texto}**
con un territorio final del **{final_coalicion[2]:.2f} %**.

**Resultado de la clasificación: {palabra_acierto}.**

### Resultado territorial final

| Escenario | Rojo | Verde | Azul | Rojo + Azul |
|---|---:|---:|---:|---:|
| Sin coalición | {final_control[0]:.2f} % | {final_control[1]:.2f} % | {final_control[2]:.2f} % | {total_control:.2f} % |
| Con coalición | {final_coalicion[0]:.2f} % | {final_coalicion[1]:.2f} % | {final_coalicion[2]:.2f} % | {total_coalicion:.2f} % |

> La IA no predice acontecimientos geopolíticos reales.
> Predice la respuesta del simulador de Potts dentro del
> espacio de parámetros utilizado durante el entrenamiento.
"""

    return (
        figura,
        tabla,
        resumen,
    )


# ============================================================
# INTERFAZ GRADIO
# ============================================================

with gr.Blocks(
    title="IA aplicada a coaliciones Potts"
) as demo:
    gr.Markdown(
        """
# IA aplicada a las coaliciones

La inteligencia artificial realiza una predicción antes de
completar la simulación. Después se ejecutan los dos escenarios
de Potts —control y coalición— y se mide el error real de la IA.
"""
    )

    with gr.Row():
        with gr.Column():
            gr.Markdown(
                "## Configuración territorial"
            )

            rojo = gr.Slider(
                minimum=30.0,
                maximum=65.0,
                value=50.0,
                step=0.5,
                label="Rojo inicial (%)",
            )

            azul = gr.Slider(
                minimum=5.0,
                maximum=25.0,
                value=10.0,
                step=0.5,
                label="Azul inicial (%)",
            )

            gr.Markdown(
                "Verde se calcula como "
                "`100 - Rojo - Azul`."
            )

            temperatura = gr.Slider(
                minimum=0.50,
                maximum=2.00,
                value=1.00,
                step=0.05,
                label="Temperatura",
            )

            barrido_activacion = gr.Slider(
                minimum=0,
                maximum=15,
                value=0,
                step=1,
                label=(
                    "Barrido de activación "
                    "de la coalición"
                ),
            )

            semilla = gr.Number(
                value=31415926,
                precision=0,
                label="Semilla de evaluación",
            )

        with gr.Column():
            gr.Markdown(
                "## Política de coalición"
            )

            cohesion = gr.Slider(
                minimum=0.80,
                maximum=1.20,
                value=1.00,
                step=0.02,
                label="Cohesión interna",
            )

            cooperacion = gr.Slider(
                minimum=0.20,
                maximum=0.90,
                value=0.55,
                step=0.05,
                label="Cooperación entre aliados",
            )

            hostilidad = gr.Slider(
                minimum=-1.00,
                maximum=-0.20,
                value=-0.65,
                step=0.05,
                label="Hostilidad frente al rival",
            )

            presion = gr.Slider(
                minimum=0.50,
                maximum=1.50,
                value=1.00,
                step=0.05,
                label="Peso de presión de la coalición",
            )

            redistribucion = gr.Checkbox(
                value=True,
                label="Redistribución interna activa",
            )

            umbral = gr.Slider(
                minimum=0.05,
                maximum=0.30,
                value=0.20,
                step=0.01,
                label="Umbral de redistribución",
            )

            tasa = gr.Slider(
                minimum=0.0005,
                maximum=0.0050,
                value=0.0020,
                step=0.0001,
                label="Tasa de transferencia",
            )

    boton = gr.Button(
        "🧠 Comparar predicción IA con Potts",
        variant="primary",
    )

    grafica = gr.Plot(
        label="IA frente a Potts"
    )

    tabla = gr.Dataframe(
        headers=[
            "Variable",
            "Potts observado",
            "IA predicho",
            "Error IA - Potts",
            "Error absoluto",
        ],
        interactive=False,
        label="Errores de predicción",
    )

    informe = gr.Markdown()

    boton.click(
        fn=comparar_ia_con_potts,
        inputs=[
            rojo,
            azul,
            temperatura,
            cohesion,
            cooperacion,
            hostilidad,
            presion,
            redistribucion,
            umbral,
            tasa,
            barrido_activacion,
            semilla,
        ],
        outputs=[
            grafica,
            tabla,
            informe,
        ],
    )


if __name__ == "__main__":
    servidor = os.environ.get(
        "POTTS_SERVER_NAME",
        "127.0.0.1",
    )

    puerto = int(
        os.environ.get(
            "POTTS_SERVER_PORT",
            "7860",
        )
    )

    demo.queue().launch(
        server_name=servidor,
        server_port=puerto,
        show_error=True,
    )
