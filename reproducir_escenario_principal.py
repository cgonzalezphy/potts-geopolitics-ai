from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

from config import (
    COHESION_INTERNA,
    COLORES_RGB,
    COOPERACION_ALIADOS,
    HOSTILIDAD_ENTRE_ACTORES,
    PESO_PRESION_COALICION,
    SEMILLA_PREDETERMINADA,
    TASA_TRANSFERENCIA_COALICION,
    UMBRAL_DIFERENCIA_COALICION,
)
from core.interacciones import (
    describir_coaliciones,
    parsear_coaliciones,
)
from core.territorio import (
    crear_grafico_energia,
    crear_grafico_metricas,
    crear_grafico_porcentajes,
    crear_mapa_territorial,
)
from simulacion.simulador import (
    ConfiguracionSimulacion,
    SimuladorPotts,
)


ACTORES = [
    "Rojo",
    "Verde",
    "Azul",
    "Amarillo",
    "Negro",
]

PROPORCIONES = [
    20,
    20,
    20,
    20,
    20,
]

TAMANO = 50
TEMPERATURA = 1.0
BARRIDO_SIN_COALICION = 32
BARRIDO_FINAL = 184

CARPETA_SALIDA = Path(
    "resultados/escenario_principal"
)


def normalizar_json(
    valor: Any,
) -> Any:
    """Convierte tipos NumPy y colecciones a JSON estándar."""
    if isinstance(
        valor,
        np.ndarray,
    ):
        return valor.tolist()

    if isinstance(
        valor,
        np.integer,
    ):
        return int(valor)

    if isinstance(
        valor,
        np.floating,
    ):
        return float(valor)

    if isinstance(
        valor,
        np.bool_,
    ):
        return bool(valor)

    if isinstance(
        valor,
        set,
    ):
        return sorted(
            normalizar_json(elemento)
            for elemento in valor
        )

    if isinstance(
        valor,
        tuple,
    ):
        return [
            normalizar_json(elemento)
            for elemento in valor
        ]

    if isinstance(
        valor,
        list,
    ):
        return [
            normalizar_json(elemento)
            for elemento in valor
        ]

    if isinstance(
        valor,
        dict,
    ):
        return {
            str(clave): normalizar_json(
                contenido
            )
            for clave, contenido
            in valor.items()
        }

    return valor


def guardar_json(
    ruta: Path,
    contenido: Any,
) -> None:
    ruta.write_text(
        json.dumps(
            normalizar_json(contenido),
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def guardar_figura(
    figura,
    nombre: str,
) -> Path:
    ruta = CARPETA_SALIDA / nombre

    figura.savefig(
        ruta,
        dpi=180,
        bbox_inches="tight",
        facecolor="white",
    )

    return ruta


def figura_a_array(
    figura,
) -> np.ndarray:
    figura.canvas.draw()

    ancho, alto = (
        figura.canvas.get_width_height()
    )

    contenido = np.frombuffer(
        figura.canvas.buffer_rgba(),
        dtype=np.uint8,
    )

    return contenido.reshape(
        alto,
        ancho,
        4,
    ).copy()


def guardar_panel_estado(
    simulador: SimuladorPotts,
    etiqueta: str,
    titulo: str,
) -> None:
    lattice = (
        simulador.obtener_lattice()
        .copy()
    )

    historial = (
        simulador.obtener_historial()
    )

    configuracion = (
        simulador.configuracion
    )

    figura_mapa = crear_mapa_territorial(
        lattice=lattice,
        actores=ACTORES,
        colores_rgb=COLORES_RGB,
        temperatura=(
            configuracion.temperatura
        ),
        barridos=(
            simulador.numero_barridos
        ),
        titulo=titulo,
    )

    figura_porcentajes = (
        crear_grafico_porcentajes(
            historial=historial,
            actores=ACTORES,
            colores_rgb=COLORES_RGB,
        )
    )

    figura_metricas = (
        crear_grafico_metricas(
            historial=historial,
        )
    )

    figura_energia = (
        crear_grafico_energia(
            historial=historial,
        )
    )

    figuras = [
        (
            figura_mapa,
            f"{etiqueta}_mapa.png",
        ),
        (
            figura_porcentajes,
            f"{etiqueta}_porcentajes.png",
        ),
        (
            figura_metricas,
            f"{etiqueta}_metricas.png",
        ),
        (
            figura_energia,
            f"{etiqueta}_energia.png",
        ),
    ]

    imagenes = []

    for figura, nombre in figuras:
        guardar_figura(
            figura,
            nombre,
        )

        imagenes.append(
            figura_a_array(
                figura
            )
        )

    panel, ejes = plt.subplots(
        2,
        2,
        figsize=(16, 12),
    )

    titulos = [
        "Mapa territorial",
        "Control territorial",
        "Métricas normalizadas",
        "Energía y aceptación",
    ]

    for eje, imagen, subtitulo in zip(
        ejes.flat,
        imagenes,
        titulos,
    ):
        eje.imshow(
            imagen
        )

        eje.set_title(
            subtitulo,
            fontsize=12,
        )

        eje.axis(
            "off"
        )

    panel.suptitle(
        titulo,
        fontsize=16,
        fontweight="bold",
    )

    panel.tight_layout(
        rect=[
            0,
            0,
            1,
            0.97,
        ]
    )

    guardar_figura(
        panel,
        f"{etiqueta}_panel_completo.png",
    )

    for figura, _ in figuras:
        plt.close(
            figura
        )

    plt.close(
        panel
    )

    np.save(
        CARPETA_SALIDA
        / f"{etiqueta}_lattice.npy",
        lattice,
    )

    guardar_json(
        CARPETA_SALIDA
        / f"{etiqueta}_resumen.json",
        simulador.resumen(),
    )

    guardar_json(
        CARPETA_SALIDA
        / f"{etiqueta}_metricas.json",
        simulador.obtener_metricas(),
    )


def escribir_historial_csv(
    historial: list[dict[str, Any]],
) -> None:
    filas = []

    for registro in historial:
        fila: dict[str, Any] = {}

        for clave, valor in registro.items():
            if clave == "porcentajes":
                porcentajes = list(
                    valor
                )

                for actor, porcentaje in zip(
                    ACTORES,
                    porcentajes,
                ):
                    columna = (
                        "territorio_"
                        + actor.lower()
                    )

                    fila[columna] = float(
                        porcentaje
                    )

            elif isinstance(
                valor,
                (
                    int,
                    float,
                    str,
                    bool,
                    np.integer,
                    np.floating,
                ),
            ):
                fila[clave] = (
                    normalizar_json(
                        valor
                    )
                )

            else:
                fila[clave] = json.dumps(
                    normalizar_json(
                        valor
                    ),
                    ensure_ascii=False,
                )

        filas.append(
            fila
        )

    columnas = sorted(
        {
            columna
            for fila in filas
            for columna in fila
        }
    )

    ruta = (
        CARPETA_SALIDA
        / "historial_completo.csv"
    )

    with ruta.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as fichero:
        escritor = csv.DictWriter(
            fichero,
            fieldnames=columnas,
        )

        escritor.writeheader()
        escritor.writerows(
            filas
        )


def imprimir_porcentajes(
    simulador: SimuladorPotts,
    titulo: str,
) -> None:
    porcentajes = (
        simulador.obtener_metricas()[
            "porcentajes"
        ]
    )

    print()
    print(titulo)

    for actor, porcentaje in zip(
        ACTORES,
        porcentajes,
    ):
        print(
            f"  {actor:10s}: "
            f"{float(porcentaje):6.2f} %"
        )


def crear_simulador() -> SimuladorPotts:
    configuracion = (
        ConfiguracionSimulacion(
            actores=ACTORES.copy(),
            proporciones=(
                PROPORCIONES.copy()
            ),
            coaliciones=[],
            tamano=TAMANO,
            temperatura=TEMPERATURA,
            semilla=int(
                SEMILLA_PREDETERMINADA
            ),
            cohesion_interna=float(
                COHESION_INTERNA
            ),
            cooperacion_aliados=float(
                COOPERACION_ALIADOS
            ),
            hostilidad=float(
                HOSTILIDAD_ENTRE_ACTORES
            ),
            peso_presion_coalicion=float(
                PESO_PRESION_COALICION
            ),
            redistribucion_activa=False,
            umbral_diferencia_coalicion=float(
                UMBRAL_DIFERENCIA_COALICION
            ),
            tasa_transferencia_coalicion=float(
                TASA_TRANSFERENCIA_COALICION
            ),
        )
    )

    return SimuladorPotts(
        configuracion=configuracion
    )


def main() -> None:
    CARPETA_SALIDA.mkdir(
        parents=True,
        exist_ok=True,
    )

    simulador = crear_simulador()

    lattice_inicial = (
        simulador.obtener_lattice()
        .copy()
    )

    np.save(
        CARPETA_SALIDA
        / "lattice_inicial.npy",
        lattice_inicial,
    )

    parametros = {
        "actores": ACTORES,
        "proporciones_iniciales": (
            PROPORCIONES
        ),
        "tamano": TAMANO,
        "temperatura": TEMPERATURA,
        "semilla": int(
            SEMILLA_PREDETERMINADA
        ),
        "cohesion_interna": float(
            COHESION_INTERNA
        ),
        "cooperacion_aliados": float(
            COOPERACION_ALIADOS
        ),
        "hostilidad": float(
            HOSTILIDAD_ENTRE_ACTORES
        ),
        "peso_presion_coalicion": float(
            PESO_PRESION_COALICION
        ),
        "redistribucion_activa_hasta_barrido_32": False,
        "redistribucion_activa_desde_barrido_32": True,
        "umbral_diferencia_coalicion": float(
            UMBRAL_DIFERENCIA_COALICION
        ),
        "tasa_transferencia_coalicion": float(
            TASA_TRANSFERENCIA_COALICION
        ),
        "barrido_activacion_coalicion": (
            BARRIDO_SIN_COALICION
        ),
        "barrido_activacion_redistribucion": (
            BARRIDO_SIN_COALICION
        ),
        "barrido_final": BARRIDO_FINAL,
        "coalicion_activada": [
            "Amarillo",
            "Azul",
        ],
    }

    guardar_json(
        CARPETA_SALIDA
        / "parametros.json",
        parametros,
    )

    print(
        "Ejecutando fase sin coaliciones..."
    )

    simulador.ejecutar_barridos(
        numero_barridos=(
            BARRIDO_SIN_COALICION
        ),
        registrar_cada_barrido=True,
    )

    guardar_panel_estado(
        simulador=simulador,
        etiqueta="barrido_032",
        titulo=(
            "Escenario sin coaliciones "
            "— barrido 32"
        ),
    )

    imprimir_porcentajes(
        simulador,
        "Territorio en el barrido 32:",
    )

    coalicion = parsear_coaliciones(
        "{Amarillo, Azul}",
        ACTORES,
    )

    simulador.cambiar_coaliciones(
        coalicion,
        registrar_evento=True,
    )

    simulador.cambiar_politica_cohesion(
        activa=True,
        umbral_diferencia=float(
            UMBRAL_DIFERENCIA_COALICION
        ),
        tasa_transferencia=float(
            TASA_TRANSFERENCIA_COALICION
        ),
    )

    descripcion = describir_coaliciones(
        coalicion,
        ACTORES,
    )

    print()
    print(
        "Coalición activada sin reiniciar:",
        descripcion,
    )

    print(
        "Redistribución activada: "
        f"umbral={100.0 * float(UMBRAL_DIFERENCIA_COALICION):.2f} "
        "puntos; "
        f"tasa={100.0 * float(TASA_TRANSFERENCIA_COALICION):.3f} "
        "% por barrido."
    )

    barridos_restantes = (
        BARRIDO_FINAL
        - BARRIDO_SIN_COALICION
    )

    simulador.ejecutar_barridos(
        numero_barridos=barridos_restantes,
        registrar_cada_barrido=True,
    )

    guardar_panel_estado(
        simulador=simulador,
        etiqueta="barrido_184",
        titulo=(
            "Coalición Amarillo–Azul con redistribución "
            "— barrido 184"
        ),
    )

    imprimir_porcentajes(
        simulador,
        "Territorio en el barrido 184:",
    )

    historial = (
        simulador.obtener_historial()
    )

    guardar_json(
        CARPETA_SALIDA
        / "historial_completo.json",
        historial,
    )

    escribir_historial_csv(
        historial
    )

    guardar_json(
        CARPETA_SALIDA
        / "resumen_final.json",
        simulador.resumen(),
    )

    print()
    print(
        "Semilla utilizada:",
        int(
            SEMILLA_PREDETERMINADA
        ),
    )

    print(
        "Barridos finales:",
        simulador.numero_barridos,
    )

    print(
        "Resultados guardados en:",
        CARPETA_SALIDA.resolve(),
    )

    print(
        "Reproducción del escenario "
        "principal completada."
    )


if __name__ == "__main__":
    main()
