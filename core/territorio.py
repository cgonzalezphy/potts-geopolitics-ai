from __future__ import annotations

from typing import Sequence

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap


def construir_paleta(
    actores: Sequence[str],
    colores_rgb: dict[str, tuple[int, int, int]],
) -> np.ndarray:
    """
    Construye una paleta RGB siguiendo el orden de los actores.
    """
    colores = []

    for actor in actores:
        if actor not in colores_rgb:
            raise ValueError(
                f"No existe un color RGB definido para el actor '{actor}'."
            )

        colores.append(
            colores_rgb[actor]
        )

    return np.asarray(
        colores,
        dtype=np.uint8,
    )


def crear_mapa_territorial(
    lattice: np.ndarray,
    actores: Sequence[str],
    colores_rgb: dict[str, tuple[int, int, int]],
    temperatura: float,
    barridos: float,
    titulo: str = "Mapa geopolítico",
):
    """
    Genera la figura del territorio ocupado por cada actor.
    """
    paleta = construir_paleta(
        actores,
        colores_rgb,
    )

    colores_normalizados = (
        paleta.astype(float) / 255.0
    )

    mapa_colores = ListedColormap(
        colores_normalizados
    )

    figura, eje = plt.subplots(
        figsize=(7, 7),
        dpi=100,
        facecolor="white",
    )

    eje.imshow(
        lattice,
        cmap=mapa_colores,
        vmin=-0.5,
        vmax=len(actores) - 0.5,
        interpolation="nearest",
    )

    eje.set_title(
        titulo,
        fontsize=14,
        fontweight="bold",
        pad=12,
    )

    eje.set_xticks([])
    eje.set_yticks([])

    # Rejilla visible únicamente en redes no demasiado grandes.
    if lattice.shape[0] <= 60:
        eje.set_xticks(
            np.arange(
                -0.5,
                lattice.shape[1],
                1,
            ),
            minor=True,
        )

        eje.set_yticks(
            np.arange(
                -0.5,
                lattice.shape[0],
                1,
            ),
            minor=True,
        )

        eje.grid(
            which="minor",
            linewidth=0.2,
            alpha=0.25,
        )

        eje.tick_params(
            which="minor",
            bottom=False,
            left=False,
        )

    eje.text(
        0.02,
        0.98,
        (
            f"T = {temperatura:.2f}\n"
            f"Barridos = {barridos:.2f}"
        ),
        transform=eje.transAxes,
        ha="left",
        va="top",
        fontsize=10,
        color="white",
        bbox={
            "boxstyle": "round,pad=0.35",
            "facecolor": "black",
            "alpha": 0.60,
            "edgecolor": "none",
        },
    )

    # Leyenda de actores.
    manejadores = []

    for indice, actor in enumerate(actores):
        manejador = plt.Line2D(
            [0],
            [0],
            marker="s",
            linestyle="",
            markersize=10,
            markerfacecolor=colores_normalizados[indice],
            markeredgecolor="black",
            label=actor,
        )

        manejadores.append(
            manejador
        )

    eje.legend(
        handles=manejadores,
        loc="upper right",
        bbox_to_anchor=(1.0, 1.0),
        framealpha=0.85,
        fontsize=9,
    )

    figura.tight_layout()

    return figura


def crear_grafico_porcentajes(
    historial: list[dict[str, object]],
    actores: Sequence[str],
    colores_rgb: dict[str, tuple[int, int, int]],
):
    """
    Representa la evolución territorial porcentual de los actores.
    """
    figura, eje = plt.subplots(
        figsize=(8, 5),
        dpi=100,
        facecolor="white",
    )

    if not historial:
        eje.text(
            0.5,
            0.5,
            "No hay datos registrados",
            transform=eje.transAxes,
            ha="center",
            va="center",
        )

        eje.set_axis_off()
        figura.tight_layout()

        return figura

    barridos = np.asarray(
        [
            float(registro["barridos"])
            for registro in historial
        ],
        dtype=float,
    )

    porcentajes = np.vstack(
        [
            np.asarray(
                registro["porcentajes"],
                dtype=float,
            )
            for registro in historial
        ]
    )

    paleta = construir_paleta(
        actores,
        colores_rgb,
    ).astype(float) / 255.0

    for indice, actor in enumerate(actores):
        eje.plot(
            barridos,
            porcentajes[:, indice],
            linewidth=2,
            color=paleta[indice],
            label=actor,
        )

    eje.set_title(
        "Evolución del control territorial",
        fontsize=13,
        fontweight="bold",
    )

    eje.set_xlabel(
        "Barridos Monte Carlo"
    )

    eje.set_ylabel(
        "Territorio (%)"
    )

    eje.set_ylim(
        0,
        100,
    )

    eje.grid(
        alpha=0.3
    )

    eje.legend(
        loc="best"
    )

    figura.tight_layout()

    return figura


def crear_grafico_metricas(
    historial: list[dict[str, object]],
):
    """
    Representa la evolución de varias métricas normalizadas.
    """
    figura, eje = plt.subplots(
        figsize=(8, 5),
        dpi=100,
        facecolor="white",
    )

    if not historial:
        eje.text(
            0.5,
            0.5,
            "No hay datos registrados",
            transform=eje.transAxes,
            ha="center",
            va="center",
        )

        eje.set_axis_off()
        figura.tight_layout()

        return figura

    barridos = np.asarray(
        [
            float(registro["barridos"])
            for registro in historial
        ],
        dtype=float,
    )

    entropia = np.asarray(
        [
            float(registro["entropia_normalizada"])
            for registro in historial
        ]
    )

    fronteras = np.asarray(
        [
            float(registro["densidad_fronteras"])
            for registro in historial
        ]
    )

    fragmentacion = np.asarray(
        [
            float(registro["fragmentacion"])
            for registro in historial
        ]
    )

    dominio = np.asarray(
        [
            float(registro["indice_dominio"])
            for registro in historial
        ]
    )

    eje.plot(
        barridos,
        entropia,
        linewidth=2,
        label="Entropía normalizada",
    )

    eje.plot(
        barridos,
        fronteras,
        linewidth=2,
        label="Densidad de fronteras",
    )

    eje.plot(
        barridos,
        fragmentacion,
        linewidth=2,
        label="Fragmentación",
    )

    eje.plot(
        barridos,
        dominio,
        linewidth=2,
        label="Índice de dominio",
    )

    eje.set_title(
        "Evolución de las métricas del sistema",
        fontsize=13,
        fontweight="bold",
    )

    eje.set_xlabel(
        "Barridos Monte Carlo"
    )

    eje.set_ylabel(
        "Valor normalizado"
    )

    eje.set_ylim(
        0,
        1.05,
    )

    eje.grid(
        alpha=0.3
    )

    eje.legend(
        loc="best"
    )

    figura.tight_layout()

    return figura


def crear_grafico_energia(
    historial: list[dict[str, object]],
):
    """
    Representa la energía por celda y la tasa de aceptación.
    """
    figura, eje_energia = plt.subplots(
        figsize=(8, 5),
        dpi=100,
        facecolor="white",
    )

    if not historial:
        eje_energia.text(
            0.5,
            0.5,
            "No hay datos registrados",
            transform=eje_energia.transAxes,
            ha="center",
            va="center",
        )

        eje_energia.set_axis_off()
        figura.tight_layout()

        return figura

    barridos = np.asarray(
        [
            float(registro["barridos"])
            for registro in historial
        ],
        dtype=float,
    )

    energia = np.asarray(
        [
            float(registro["energia_por_celda"])
            for registro in historial
        ],
        dtype=float,
    )

    aceptacion = np.asarray(
        [
            float(registro["tasa_aceptacion"])
            for registro in historial
        ],
        dtype=float,
    )

    linea_energia = eje_energia.plot(
        barridos,
        energia,
        linewidth=2,
        label="Energía por celda",
    )

    eje_energia.set_xlabel(
        "Barridos Monte Carlo"
    )

    eje_energia.set_ylabel(
        "Energía por celda"
    )

    eje_energia.grid(
        alpha=0.3
    )

    eje_aceptacion = eje_energia.twinx()

    linea_aceptacion = eje_aceptacion.plot(
        barridos,
        aceptacion,
        linewidth=2,
        linestyle="--",
        label="Tasa de aceptación",
    )

    eje_aceptacion.set_ylabel(
        "Tasa de aceptación"
    )

    eje_aceptacion.set_ylim(
        0,
        1,
    )

    lineas = (
        linea_energia
        + linea_aceptacion
    )

    etiquetas = [
        linea.get_label()
        for linea in lineas
    ]

    eje_energia.legend(
        lineas,
        etiquetas,
        loc="best",
    )

    eje_energia.set_title(
        "Energía y dinámica de aceptación",
        fontsize=13,
        fontweight="bold",
    )

    figura.tight_layout()

    return figura
