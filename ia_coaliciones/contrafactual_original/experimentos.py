from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from config import SIMULACIONES_DIR
from core.interacciones import (
    describir_coaliciones,
    parsear_coaliciones,
)
from simulacion.simulador import (
    ConfiguracionSimulacion,
    SimuladorPotts,
)


ACTORES = [
    "Rojo",
    "Verde",
    "Azul",
]


def normalizar_porcentajes(
    porcentajes: list[float],
) -> np.ndarray:
    """Normaliza los porcentajes para que sumen cien."""
    valores = np.asarray(
        porcentajes,
        dtype=float,
    )

    if valores.ndim != 1:
        raise ValueError(
            "Los porcentajes deben formar un vector."
        )

    if len(valores) != len(ACTORES):
        raise ValueError(
            "Debe indicarse un porcentaje para cada actor."
        )

    if np.any(valores < 0):
        raise ValueError(
            "Los porcentajes no pueden ser negativos."
        )

    suma = float(
        valores.sum()
    )

    if suma <= 0:
        raise ValueError(
            "La suma de porcentajes debe ser mayor que cero."
        )

    return valores * (
        100.0 / suma
    )


def nombre_columna(
    actor: str,
) -> str:
    """Convierte el nombre del actor en identificador de columna."""
    return (
        actor
        .strip()
        .casefold()
        .replace(" ", "_")
    )


def convertir_json(
    valor: Any,
) -> Any:
    """Convierte valores de NumPy y Path para poder guardarlos en JSON."""
    if isinstance(valor, dict):
        return {
            str(clave): convertir_json(contenido)
            for clave, contenido in valor.items()
        }

    if isinstance(valor, (list, tuple)):
        return [
            convertir_json(contenido)
            for contenido in valor
        ]

    if isinstance(valor, np.ndarray):
        return valor.tolist()

    if isinstance(valor, np.integer):
        return int(valor)

    if isinstance(valor, np.floating):
        return float(valor)

    if isinstance(valor, np.bool_):
        return bool(valor)

    if isinstance(valor, Path):
        return str(valor)

    return valor


def construir_configuracion(
    proporciones: np.ndarray,
    coaliciones: list[set[int]],
    tamano: int,
    barridos: int,
    semilla: int,
    temperatura: float,
    cohesion: float,
    cooperacion: float,
    hostilidad: float,
    peso_presion: float,
    redistribucion_activa: bool,
    umbral_diferencia: float,
    tasa_transferencia: float,
) -> ConfiguracionSimulacion:
    """
    Construye una configuración para una rama del experimento.

    El argumento barridos no forma parte directamente de la
    configuración, pero se conserva en la firma para hacer explícito
    el horizonte experimental.
    """
    _ = barridos

    return ConfiguracionSimulacion(
        actores=list(ACTORES),
        proporciones=proporciones.tolist(),
        coaliciones=[
            set(coalicion)
            for coalicion in coaliciones
        ],
        tamano=tamano,
        temperatura=temperatura,
        semilla=semilla,
        cohesion_interna=cohesion,
        cooperacion_aliados=cooperacion,
        hostilidad=hostilidad,
        peso_presion_coalicion=peso_presion,
        redistribucion_activa=redistribucion_activa,
        umbral_diferencia_coalicion=(
            umbral_diferencia
        ),
        tasa_transferencia_coalicion=(
            tasa_transferencia
            if redistribucion_activa
            else 0.0
        ),
    )


def determinar_actores_coalicion(
    coaliciones: list[set[int]],
    proporciones: np.ndarray,
) -> tuple[int, int, set[int]]:
    """
    Determina el miembro inicialmente fuerte y el débil.

    El experimento contrafactual se centra en una coalición.
    """
    if len(coaliciones) != 1:
        raise ValueError(
            "El experimento requiere exactamente una coalición."
        )

    coalicion = set(
        coaliciones[0]
    )

    if len(coalicion) < 2:
        raise ValueError(
            "La coalición debe contener al menos dos actores."
        )

    actor_fuerte = max(
        coalicion,
        key=lambda indice: proporciones[indice],
    )

    actor_debil = min(
        coalicion,
        key=lambda indice: proporciones[indice],
    )

    return (
        actor_fuerte,
        actor_debil,
        coalicion,
    )


def obtener_valor_metrica(
    metricas: dict[str, object],
    nombre: str,
) -> float:
    """Obtiene una métrica escalar como float."""
    return float(
        metricas[nombre]
    )


def ejecutar_par_contrafactual(
    numero_par: int,
    semilla: int,
    proporciones: np.ndarray,
    coaliciones: list[set[int]],
    actor_fuerte: int,
    actor_debil: int,
    tamano: int,
    barridos: int,
    temperatura: float,
    cohesion: float,
    cooperacion: float,
    hostilidad: float,
    peso_presion: float,
    umbral_diferencia: float,
    tasa_transferencia: float,
) -> dict[str, object]:
    """
    Ejecuta dos simulaciones idénticas salvo por la redistribución.

    Rama A:
        redistribución activada.

    Rama B:
        redistribución desactivada.
    """
    inicio = time.perf_counter()

    configuracion_con = construir_configuracion(
        proporciones=proporciones,
        coaliciones=coaliciones,
        tamano=tamano,
        barridos=barridos,
        semilla=semilla,
        temperatura=temperatura,
        cohesion=cohesion,
        cooperacion=cooperacion,
        hostilidad=hostilidad,
        peso_presion=peso_presion,
        redistribucion_activa=True,
        umbral_diferencia=umbral_diferencia,
        tasa_transferencia=tasa_transferencia,
    )

    configuracion_sin = construir_configuracion(
        proporciones=proporciones,
        coaliciones=coaliciones,
        tamano=tamano,
        barridos=barridos,
        semilla=semilla,
        temperatura=temperatura,
        cohesion=cohesion,
        cooperacion=cooperacion,
        hostilidad=hostilidad,
        peso_presion=peso_presion,
        redistribucion_activa=False,
        umbral_diferencia=umbral_diferencia,
        tasa_transferencia=0.0,
    )

    simulador_con = SimuladorPotts(
        configuracion=configuracion_con
    )

    simulador_sin = SimuladorPotts(
        configuracion=configuracion_sin
    )

    lattice_inicial_con = (
        simulador_con.obtener_lattice()
    )

    lattice_inicial_sin = (
        simulador_sin.obtener_lattice()
    )

    if not np.array_equal(
        lattice_inicial_con,
        lattice_inicial_sin,
    ):
        raise RuntimeError(
            "Las ramas del experimento no tienen "
            "la misma configuración inicial."
        )

    metricas_iniciales = (
        simulador_con.obtener_metricas()
    )

    simulador_con.ejecutar_barridos(
        numero_barridos=barridos,
        registrar_cada_barrido=False,
    )

    simulador_sin.ejecutar_barridos(
        numero_barridos=barridos,
        registrar_cada_barrido=False,
    )

    metricas_con = (
        simulador_con.obtener_metricas()
    )

    metricas_sin = (
        simulador_sin.obtener_metricas()
    )

    porcentajes_iniciales = np.asarray(
        metricas_iniciales["porcentajes"],
        dtype=float,
    )

    porcentajes_con = np.asarray(
        metricas_con["porcentajes"],
        dtype=float,
    )

    porcentajes_sin = np.asarray(
        metricas_sin["porcentajes"],
        dtype=float,
    )

    deltas = (
        porcentajes_con
        - porcentajes_sin
    )

    coalicion = set(
        coaliciones[0]
    )

    porcentaje_coalicion_con = float(
        np.sum(
            porcentajes_con[
                list(coalicion)
            ]
        )
    )

    porcentaje_coalicion_sin = float(
        np.sum(
            porcentajes_sin[
                list(coalicion)
            ]
        )
    )

    fila: dict[str, object] = {
        "numero_par": numero_par,
        "semilla": semilla,
        "tamano_red": tamano,
        "numero_barridos": barridos,
        "temperatura": temperatura,
        "cohesion_interna": cohesion,
        "cooperacion_aliados": cooperacion,
        "hostilidad": hostilidad,
        "peso_presion_coalicion": peso_presion,
        "umbral_diferencia": umbral_diferencia,
        "tasa_transferencia": tasa_transferencia,
        "coalicion": describir_coaliciones(
            coaliciones,
            ACTORES,
        ),
        "actor_fuerte_inicial": (
            ACTORES[actor_fuerte]
        ),
        "actor_debil_inicial": (
            ACTORES[actor_debil]
        ),
        "transferencias_acumuladas": int(
            simulador_con.transferencias_acumuladas
        ),
        "ganador_con_redistribucion": (
            ACTORES[
                int(
                    metricas_con[
                        "actor_dominante"
                    ]
                )
            ]
        ),
        "ganador_sin_redistribucion": (
            ACTORES[
                int(
                    metricas_sin[
                        "actor_dominante"
                    ]
                )
            ]
        ),
        "cambio_ganador": int(
            int(
                metricas_con[
                    "actor_dominante"
                ]
            )
            != int(
                metricas_sin[
                    "actor_dominante"
                ]
            )
        ),
        "coalicion_final_con": (
            porcentaje_coalicion_con
        ),
        "coalicion_final_sin": (
            porcentaje_coalicion_sin
        ),
        "delta_coalicion": (
            porcentaje_coalicion_con
            - porcentaje_coalicion_sin
        ),
        "duracion_segundos": float(
            time.perf_counter()
            - inicio
        ),
    }

    for indice, actor in enumerate(ACTORES):
        clave = nombre_columna(actor)

        fila[
            f"porcentaje_inicial_{clave}"
        ] = float(
            porcentajes_iniciales[indice]
        )

        fila[
            f"porcentaje_con_{clave}"
        ] = float(
            porcentajes_con[indice]
        )

        fila[
            f"porcentaje_sin_{clave}"
        ] = float(
            porcentajes_sin[indice]
        )

        fila[
            f"delta_{clave}"
        ] = float(
            deltas[indice]
        )

        fila[
            f"extinto_con_{clave}"
        ] = int(
            porcentajes_con[indice] < 1.0
        )

        fila[
            f"extinto_sin_{clave}"
        ] = int(
            porcentajes_sin[indice] < 1.0
        )

    clave_fuerte = nombre_columna(
        ACTORES[actor_fuerte]
    )

    clave_debil = nombre_columna(
        ACTORES[actor_debil]
    )

    fila["delta_actor_fuerte"] = float(
        fila[
            f"delta_{clave_fuerte}"
        ]
    )

    fila["delta_actor_debil"] = float(
        fila[
            f"delta_{clave_debil}"
        ]
    )

    fila["actor_debil_mejora"] = int(
        fila["delta_actor_debil"] > 0
    )

    fila["actor_debil_empeora"] = int(
        fila["delta_actor_debil"] < 0
    )

    metricas_comparadas = [
        "entropia_normalizada",
        "densidad_fronteras",
        "densidad_fronteras_hostiles",
        "fragmentacion",
        "indice_dominio",
        "energia_por_celda",
    ]

    for metrica in metricas_comparadas:
        valor_con = obtener_valor_metrica(
            metricas_con,
            metrica,
        )

        valor_sin = obtener_valor_metrica(
            metricas_sin,
            metrica,
        )

        fila[
            f"{metrica}_con"
        ] = valor_con

        fila[
            f"{metrica}_sin"
        ] = valor_sin

        fila[
            f"delta_{metrica}"
        ] = (
            valor_con
            - valor_sin
        )

    return fila


def intervalo_bootstrap_media(
    valores: np.ndarray,
    rng: np.random.Generator,
    repeticiones: int = 5000,
    nivel: float = 0.95,
) -> tuple[float, float]:
    """
    Calcula un intervalo bootstrap percentil para la media.
    """
    datos = np.asarray(
        valores,
        dtype=float,
    )

    numero = len(datos)

    if numero == 0:
        return (
            float("nan"),
            float("nan"),
        )

    if numero == 1:
        return (
            float(datos[0]),
            float(datos[0]),
        )

    medias = np.empty(
        repeticiones,
        dtype=float,
    )

    tamano_lote = 500

    posicion = 0

    while posicion < repeticiones:
        cantidad = min(
            tamano_lote,
            repeticiones - posicion,
        )

        indices = rng.integers(
            0,
            numero,
            size=(
                cantidad,
                numero,
            ),
        )

        medias[
            posicion:
            posicion + cantidad
        ] = datos[
            indices
        ].mean(
            axis=1
        )

        posicion += cantidad

    alfa = (
        1.0
        - nivel
    ) / 2.0

    inferior, superior = np.quantile(
        medias,
        [
            alfa,
            1.0 - alfa,
        ],
    )

    return (
        float(inferior),
        float(superior),
    )


def resumir_delta(
    serie: pd.Series,
    rng: np.random.Generator,
    bootstrap: int,
) -> dict[str, float | int]:
    """
    Resume una variable de diferencia pareada.
    """
    valores = serie.to_numpy(
        dtype=float
    )

    numero = len(valores)

    media = float(
        np.mean(valores)
    )

    mediana = float(
        np.median(valores)
    )

    desviacion = float(
        np.std(
            valores,
            ddof=1,
        )
        if numero > 1
        else 0.0
    )

    error_estandar = float(
        desviacion
        / np.sqrt(numero)
        if numero > 0
        else float("nan")
    )

    intervalo_inferior, intervalo_superior = (
        intervalo_bootstrap_media(
            valores=valores,
            rng=rng,
            repeticiones=bootstrap,
        )
    )

    tamano_efecto = (
        media / desviacion
        if desviacion > 0.0
        else 0.0
    )

    return {
        "numero_pares": numero,
        "media": media,
        "mediana": mediana,
        "desviacion_estandar": desviacion,
        "error_estandar": error_estandar,
        "intervalo_95_inferior": (
            intervalo_inferior
        ),
        "intervalo_95_superior": (
            intervalo_superior
        ),
        "tamano_efecto_pareado": float(
            tamano_efecto
        ),
        "proporcion_positiva": float(
            np.mean(
                valores > 0.0
            )
        ),
        "proporcion_negativa": float(
            np.mean(
                valores < 0.0
            )
        ),
        "proporcion_nula": float(
            np.mean(
                valores == 0.0
            )
        ),
        "minimo": float(
            np.min(valores)
        ),
        "maximo": float(
            np.max(valores)
        ),
    }


def generar_resumen(
    dataframe: pd.DataFrame,
    argumentos: argparse.Namespace,
    proporciones: np.ndarray,
    actor_fuerte: int,
    actor_debil: int,
    coaliciones: list[set[int]],
) -> dict[str, object]:
    """Genera el resumen estadístico completo."""
    rng_bootstrap = np.random.default_rng(
        argumentos.semilla_maestra
        + 1_000_003
    )

    resumen_deltas: dict[str, object] = {}

    columnas_delta = [
        columna
        for columna in dataframe.columns
        if columna.startswith(
            "delta_"
        )
    ]

    for columna in columnas_delta:
        resumen_deltas[columna] = (
            resumir_delta(
                serie=dataframe[columna],
                rng=rng_bootstrap,
                bootstrap=argumentos.bootstrap,
            )
        )

    clave_debil = nombre_columna(
        ACTORES[actor_debil]
    )

    clave_fuerte = nombre_columna(
        ACTORES[actor_fuerte]
    )

    extincion_debil_con = float(
        dataframe[
            f"extinto_con_{clave_debil}"
        ].mean()
    )

    extincion_debil_sin = float(
        dataframe[
            f"extinto_sin_{clave_debil}"
        ].mean()
    )

    return {
        "fecha_generacion_utc": (
            datetime.now(
                timezone.utc
            ).isoformat()
        ),
        "diseno": (
            "Experimento contrafactual pareado: "
            "misma semilla y estado inicial, con y sin "
            "redistribución intracoalicional."
        ),
        "numero_pares": int(
            len(dataframe)
        ),
        "actores": ACTORES,
        "coalicion": describir_coaliciones(
            coaliciones,
            ACTORES,
        ),
        "actor_fuerte_inicial": (
            ACTORES[actor_fuerte]
        ),
        "actor_debil_inicial": (
            ACTORES[actor_debil]
        ),
        "porcentajes_solicitados": {
            actor: float(
                proporciones[indice]
            )
            for indice, actor in enumerate(
                ACTORES
            )
        },
        "parametros": {
            "tamano_red": argumentos.tamano,
            "numero_barridos": argumentos.barridos,
            "temperatura": argumentos.temperatura,
            "cohesion_interna": argumentos.cohesion,
            "cooperacion_aliados": (
                argumentos.cooperacion
            ),
            "hostilidad": argumentos.hostilidad,
            "peso_presion_coalicion": (
                argumentos.peso_presion
            ),
            "umbral_diferencia": (
                argumentos.umbral / 100.0
            ),
            "tasa_transferencia": (
                argumentos.tasa / 100.0
            ),
            "semilla_maestra": (
                argumentos.semilla_maestra
            ),
            "repeticiones_bootstrap": (
                argumentos.bootstrap
            ),
        },
        "resultado_principal": {
            "variable": (
                f"delta_{clave_debil}"
            ),
            "descripcion": (
                "Cambio territorial del aliado inicialmente "
                "débil atribuible a la redistribución."
            ),
            **resumen_deltas[
                f"delta_{clave_debil}"
            ],
        },
        "resultado_actor_fuerte": {
            "variable": (
                f"delta_{clave_fuerte}"
            ),
            "descripcion": (
                "Cambio territorial del aliado inicialmente "
                "fuerte atribuible a la redistribución."
            ),
            **resumen_deltas[
                f"delta_{clave_fuerte}"
            ],
        },
        "tasa_extincion_actor_debil": {
            "con_redistribucion": (
                extincion_debil_con
            ),
            "sin_redistribucion": (
                extincion_debil_sin
            ),
            "diferencia": (
                extincion_debil_con
                - extincion_debil_sin
            ),
        },
        "proporcion_cambio_ganador": float(
            dataframe[
                "cambio_ganador"
            ].mean()
        ),
        "transferencias": {
            "media": float(
                dataframe[
                    "transferencias_acumuladas"
                ].mean()
            ),
            "mediana": float(
                dataframe[
                    "transferencias_acumuladas"
                ].median()
            ),
            "minimo": int(
                dataframe[
                    "transferencias_acumuladas"
                ].min()
            ),
            "maximo": int(
                dataframe[
                    "transferencias_acumuladas"
                ].max()
            ),
        },
        "resumen_todas_las_diferencias": (
            resumen_deltas
        ),
    }


def resolver_rutas(
    salida: str,
) -> tuple[Path, Path]:
    """Resuelve las rutas del CSV y del resumen JSON."""
    ruta = Path(
        salida
    )

    if not ruta.is_absolute():
        ruta = (
            SIMULACIONES_DIR
            / ruta
        )

    if ruta.suffix.lower() == ".csv":
        ruta_csv = ruta
    else:
        ruta_csv = ruta.with_suffix(
            ".csv"
        )

    ruta_json = ruta_csv.with_name(
        ruta_csv.stem
        + "_resumen.json"
    )

    ruta_csv.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    return (
        ruta_csv.resolve(),
        ruta_json.resolve(),
    )


def ejecutar_experimento(
    argumentos: argparse.Namespace,
) -> tuple[
    pd.DataFrame,
    dict[str, object],
]:
    """Ejecuta todos los pares contrafactuales."""
    proporciones = normalizar_porcentajes(
        [
            argumentos.rojo,
            argumentos.verde,
            argumentos.azul,
        ]
    )

    coaliciones = parsear_coaliciones(
        argumentos.coalicion,
        ACTORES,
    )

    (
        actor_fuerte,
        actor_debil,
        _,
    ) = determinar_actores_coalicion(
        coaliciones=coaliciones,
        proporciones=proporciones,
    )

    rng_maestro = np.random.default_rng(
        argumentos.semilla_maestra
    )

    semillas = rng_maestro.integers(
        0,
        2**32 - 1,
        size=argumentos.pares,
        dtype=np.uint32,
    )

    filas: list[dict[str, object]] = []

    inicio = time.perf_counter()

    intervalo = max(
        1,
        argumentos.pares // 10,
    )

    print(
        "Experimento contrafactual pareado"
    )

    print(
        "Coalición:",
        describir_coaliciones(
            coaliciones,
            ACTORES,
        ),
    )

    print(
        "Actor fuerte inicial:",
        ACTORES[actor_fuerte],
    )

    print(
        "Actor débil inicial:",
        ACTORES[actor_debil],
    )

    print(
        "Pares:",
        argumentos.pares,
    )

    print(
        "Barridos por rama:",
        argumentos.barridos,
    )

    print(
        "Red:",
        f"{argumentos.tamano} x {argumentos.tamano}",
    )

    print()

    for indice, semilla in enumerate(
        semillas,
        start=1,
    ):
        fila = ejecutar_par_contrafactual(
            numero_par=indice,
            semilla=int(semilla),
            proporciones=proporciones,
            coaliciones=coaliciones,
            actor_fuerte=actor_fuerte,
            actor_debil=actor_debil,
            tamano=argumentos.tamano,
            barridos=argumentos.barridos,
            temperatura=argumentos.temperatura,
            cohesion=argumentos.cohesion,
            cooperacion=argumentos.cooperacion,
            hostilidad=argumentos.hostilidad,
            peso_presion=argumentos.peso_presion,
            umbral_diferencia=(
                argumentos.umbral / 100.0
            ),
            tasa_transferencia=(
                argumentos.tasa / 100.0
            ),
        )

        filas.append(
            fila
        )

        if (
            indice % intervalo == 0
            or indice == argumentos.pares
        ):
            porcentaje = (
                100.0
                * indice
                / argumentos.pares
            )

            transcurrido = (
                time.perf_counter()
                - inicio
            )

            print(
                f"[{indice:>5}/{argumentos.pares}] "
                f"{porcentaje:6.2f} % | "
                f"{transcurrido:8.2f} s"
            )

    dataframe = pd.DataFrame(
        filas
    )

    resumen = generar_resumen(
        dataframe=dataframe,
        argumentos=argumentos,
        proporciones=proporciones,
        actor_fuerte=actor_fuerte,
        actor_debil=actor_debil,
        coaliciones=coaliciones,
    )

    return (
        dataframe,
        resumen,
    )


def imprimir_resultados(
    resumen: dict[str, object],
    ruta_csv: Path,
    ruta_json: Path,
) -> None:
    """Muestra los resultados principales."""
    resultado_debil = resumen[
        "resultado_principal"
    ]

    resultado_fuerte = resumen[
        "resultado_actor_fuerte"
    ]

    extincion = resumen[
        "tasa_extincion_actor_debil"
    ]

    print()
    print(
        "=" * 72
    )

    print(
        "RESULTADOS DEL EXPERIMENTO CONTRAFACTUAL"
    )

    print(
        "=" * 72
    )

    print()

    print(
        "Actor débil inicial:",
        resumen[
            "actor_debil_inicial"
        ],
    )

    print(
        "Efecto medio en el actor débil:",
        f'{resultado_debil["media"]:+.3f}',
        "puntos porcentuales",
    )

    print(
        "Intervalo bootstrap del 95 %:",
        (
            f'[{resultado_debil["intervalo_95_inferior"]:+.3f}, '
            f'{resultado_debil["intervalo_95_superior"]:+.3f}]'
        ),
    )

    print(
        "Pares en los que mejora:",
        (
            f'{100.0 * resultado_debil["proporcion_positiva"]:.2f} %'
        ),
    )

    print(
        "Tamaño de efecto pareado:",
        f'{resultado_debil["tamano_efecto_pareado"]:+.3f}',
    )

    print()

    print(
        "Actor fuerte inicial:",
        resumen[
            "actor_fuerte_inicial"
        ],
    )

    print(
        "Efecto medio en el actor fuerte:",
        f'{resultado_fuerte["media"]:+.3f}',
        "puntos porcentuales",
    )

    print()

    print(
        "Extinción del actor débil con redistribución:",
        (
            f'{100.0 * extincion["con_redistribucion"]:.2f} %'
        ),
    )

    print(
        "Extinción del actor débil sin redistribución:",
        (
            f'{100.0 * extincion["sin_redistribucion"]:.2f} %'
        ),
    )

    print(
        "Cambios en el ganador:",
        (
            f'{100.0 * resumen["proporcion_cambio_ganador"]:.2f} %'
        ),
    )

    print()

    print(
        "CSV de pares:",
        ruta_csv,
    )

    print(
        "Resumen estadístico:",
        ruta_json,
    )


def construir_argumentos(
) -> argparse.Namespace:
    """Define los argumentos del experimento."""
    parser = argparse.ArgumentParser(
        description=(
            "Compara de forma pareada simulaciones con y sin "
            "redistribución intracoalicional."
        )
    )

    parser.add_argument(
        "--pares",
        type=int,
        default=200,
        help="Número de pares contrafactuales.",
    )

    parser.add_argument(
        "--barridos",
        type=int,
        default=50,
        help="Barridos Monte Carlo por rama.",
    )

    parser.add_argument(
        "--tamano",
        type=int,
        default=25,
        help="Tamaño N de la red N x N.",
    )

    parser.add_argument(
        "--rojo",
        type=float,
        default=50.0,
    )

    parser.add_argument(
        "--verde",
        type=float,
        default=40.0,
    )

    parser.add_argument(
        "--azul",
        type=float,
        default=10.0,
    )

    parser.add_argument(
        "--coalicion",
        type=str,
        default="{Rojo, Azul}",
    )

    parser.add_argument(
        "--temperatura",
        type=float,
        default=1.0,
    )

    parser.add_argument(
        "--cohesion",
        type=float,
        default=1.0,
    )

    parser.add_argument(
        "--cooperacion",
        type=float,
        default=0.55,
    )

    parser.add_argument(
        "--hostilidad",
        type=float,
        default=-0.65,
    )

    parser.add_argument(
        "--peso-presion",
        type=float,
        default=1.0,
    )

    parser.add_argument(
        "--umbral",
        type=float,
        default=20.0,
        help=(
            "Diferencia máxima tolerada entre aliados, "
            "en puntos porcentuales."
        ),
    )

    parser.add_argument(
        "--tasa",
        type=float,
        default=0.20,
        help=(
            "Porcentaje máximo de la red transferido "
            "en cada barrido."
        ),
    )

    parser.add_argument(
        "--semilla-maestra",
        type=int,
        default=2026,
    )

    parser.add_argument(
        "--bootstrap",
        type=int,
        default=5000,
        help="Repeticiones del intervalo bootstrap.",
    )

    parser.add_argument(
        "--salida",
        type=str,
        default=(
            "contrafactual_redistribucion"
        ),
    )

    argumentos = parser.parse_args()

    if argumentos.pares < 2:
        parser.error(
            "--pares debe ser al menos 2."
        )

    if argumentos.barridos < 1:
        parser.error(
            "--barridos debe ser al menos 1."
        )

    if argumentos.tamano < 10:
        parser.error(
            "--tamano debe ser al menos 10."
        )

    if not 0.0 <= argumentos.umbral <= 100.0:
        parser.error(
            "--umbral debe estar entre 0 y 100."
        )

    if not 0.0 <= argumentos.tasa <= 100.0:
        parser.error(
            "--tasa debe estar entre 0 y 100."
        )

    if argumentos.bootstrap < 100:
        parser.error(
            "--bootstrap debe ser al menos 100."
        )

    return argumentos


def main() -> None:
    """Punto de entrada."""
    argumentos = construir_argumentos()

    (
        dataframe,
        resumen,
    ) = ejecutar_experimento(
        argumentos
    )

    (
        ruta_csv,
        ruta_json,
    ) = resolver_rutas(
        argumentos.salida
    )

    dataframe.to_csv(
        ruta_csv,
        index=False,
    )

    ruta_json.write_text(
        json.dumps(
            convertir_json(
                resumen
            ),
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    imprimir_resultados(
        resumen=resumen,
        ruta_csv=ruta_csv,
        ruta_json=ruta_json,
    )


if __name__ == "__main__":
    main()
