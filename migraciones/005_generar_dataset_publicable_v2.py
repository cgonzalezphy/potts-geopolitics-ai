from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np


RAIZ = Path(__file__).resolve().parents[1]

if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from simulacion.simulador import ConfiguracionSimulacion, SimuladorPotts


ACTORES = ["Rojo", "Verde", "Azul"]
TAMANO_RED = 25
BARRIDOS_TOTALES = 50

CARPETA_DATOS = RAIZ / "ia_coaliciones" / "datos"


def sha256_archivo(ruta: Path) -> str:
    calculador = hashlib.sha256()

    with ruta.open("rb") as fichero:
        for bloque in iter(lambda: fichero.read(1024 * 1024), b""):
            calculador.update(bloque)

    return calculador.hexdigest()


def generar_proporciones(
    rng: np.random.Generator,
) -> tuple[float, float, float]:
    """
    Genera escenarios donde Azul suele ser el actor débil,
    pero conserva una presencia inicial suficiente.
    """
    while True:
        proporciones = rng.dirichlet(
            np.array([4.0, 3.0, 1.6])
        ) * 100.0

        rojo, verde, azul = map(float, proporciones)

        if (
            30.0 <= rojo <= 65.0
            and 20.0 <= verde <= 55.0
            and 5.0 <= azul <= 25.0
        ):
            return rojo, verde, azul


def crear_simulador(
    parametros: dict[str, Any],
) -> SimuladorPotts:
    configuracion = ConfiguracionSimulacion(
        actores=ACTORES.copy(),
        proporciones=[
            parametros["inicial_rojo"],
            parametros["inicial_verde"],
            parametros["inicial_azul"],
        ],
        coaliciones=[],
        tamano=TAMANO_RED,
        temperatura=parametros["temperatura"],
        semilla=parametros["semilla_simulacion"],
        cohesion_interna=parametros["cohesion_interna"],
        cooperacion_aliados=parametros["cooperacion_aliados"],
        hostilidad=parametros["hostilidad"],
        peso_presion_coalicion=(
            parametros["peso_presion_coalicion"]
        ),
        redistribucion_activa=False,
        umbral_diferencia_coalicion=(
            parametros["umbral_redistribucion"]
        ),
        tasa_transferencia_coalicion=(
            parametros["tasa_transferencia"]
        ),
    )

    return SimuladorPotts(configuracion=configuracion)


def porcentajes(
    simulador: SimuladorPotts,
) -> list[float]:
    metricas = simulador.obtener_metricas()

    return [
        float(valor)
        for valor in metricas["porcentajes"]
    ]


def clasificar_efecto(
    azul_control: float,
    azul_coalicion: float,
    delta_azul: float,
    delta_coalicion: float,
) -> str:
    if azul_coalicion <= 0.0:
        return "no_salva_azul"

    if azul_control <= 0.0 and azul_coalicion > 0.0:
        if delta_coalicion < -1.0:
            return "rescata_azul_con_coste"
        return "rescata_azul_sin_coste_relevante"

    if delta_azul >= 5.0 and delta_coalicion < -1.0:
        return "protege_azul_con_coste"

    if delta_azul >= 5.0:
        return "protege_azul_sin_coste_relevante"

    if delta_azul <= -5.0:
        return "perjudica_azul"

    return "efecto_moderado"


def generar_parametros(
    rng: np.random.Generator,
) -> dict[str, Any]:
    rojo, verde, azul = generar_proporciones(rng)

    return {
        "semilla_simulacion": int(
            rng.integers(1, 2_147_483_647)
        ),
        "inicial_rojo": rojo,
        "inicial_verde": verde,
        "inicial_azul": azul,
        "temperatura": float(rng.uniform(0.50, 2.00)),
        "cohesion_interna": float(rng.uniform(0.80, 1.20)),
        "cooperacion_aliados": float(rng.uniform(0.20, 0.90)),
        "hostilidad": float(rng.uniform(-1.00, -0.20)),
        "peso_presion_coalicion": float(
            rng.uniform(0.50, 1.50)
        ),
        "redistribucion_activa": bool(
            rng.random() < 0.75
        ),
        "umbral_redistribucion": float(
            rng.uniform(0.05, 0.30)
        ),
        "tasa_transferencia": float(
            rng.uniform(0.0005, 0.0050)
        ),
        "barrido_activacion": int(
            rng.integers(0, 16)
        ),
    }


def ejecutar_par(
    numero_par: int,
    parametros: dict[str, Any],
) -> dict[str, Any]:
    control = crear_simulador(parametros)
    coalicion = crear_simulador(parametros)

    barrido_activacion = parametros["barrido_activacion"]

    if barrido_activacion > 0:
        control.ejecutar_barridos(
            numero_barridos=barrido_activacion,
            registrar_cada_barrido=False,
        )

        coalicion.ejecutar_barridos(
            numero_barridos=barrido_activacion,
            registrar_cada_barrido=False,
        )

    estado_activacion_control = porcentajes(control)
    estado_activacion_coalicion = porcentajes(coalicion)

    if not np.allclose(
        estado_activacion_control,
        estado_activacion_coalicion,
        atol=1e-12,
    ):
        raise RuntimeError(
            "El par dejó de ser idéntico antes de activar "
            "la coalición."
        )

    coalicion.cambiar_coaliciones(
        [{0, 2}],
        registrar_evento=True,
    )

    coalicion.cambiar_politica_cohesion(
        activa=parametros["redistribucion_activa"],
        umbral_diferencia=(
            parametros["umbral_redistribucion"]
        ),
        tasa_transferencia=(
            parametros["tasa_transferencia"]
        ),
    )

    barridos_restantes = (
        BARRIDOS_TOTALES - barrido_activacion
    )

    control.ejecutar_barridos(
        numero_barridos=barridos_restantes,
        registrar_cada_barrido=False,
    )

    coalicion.ejecutar_barridos(
        numero_barridos=barridos_restantes,
        registrar_cada_barrido=False,
    )

    final_control = porcentajes(control)
    final_coalicion = porcentajes(coalicion)

    resumen_coalicion = coalicion.resumen()

    total_control = final_control[0] + final_control[2]
    total_coalicion = final_coalicion[0] + final_coalicion[2]

    desigualdad_control = abs(
        final_control[0] - final_control[2]
    )

    desigualdad_coalicion = abs(
        final_coalicion[0] - final_coalicion[2]
    )

    delta_azul = final_coalicion[2] - final_control[2]
    delta_total = total_coalicion - total_control
    delta_desigualdad = (
        desigualdad_coalicion - desigualdad_control
    )

    clase = clasificar_efecto(
        azul_control=final_control[2],
        azul_coalicion=final_coalicion[2],
        delta_azul=delta_azul,
        delta_coalicion=delta_total,
    )

    return {
        "par": numero_par,
        "semilla_simulacion": parametros[
            "semilla_simulacion"
        ],
        "tamano_red": TAMANO_RED,
        "barridos_totales": BARRIDOS_TOTALES,
        "barrido_activacion": barrido_activacion,
        "inicial_rojo": parametros["inicial_rojo"],
        "inicial_verde": parametros["inicial_verde"],
        "inicial_azul": parametros["inicial_azul"],
        "temperatura": parametros["temperatura"],
        "cohesion_interna": parametros[
            "cohesion_interna"
        ],
        "cooperacion_aliados": parametros[
            "cooperacion_aliados"
        ],
        "hostilidad": parametros["hostilidad"],
        "peso_presion_coalicion": parametros[
            "peso_presion_coalicion"
        ],
        "redistribucion_activa": int(
            parametros["redistribucion_activa"]
        ),
        "umbral_redistribucion": parametros[
            "umbral_redistribucion"
        ],
        "tasa_transferencia": parametros[
            "tasa_transferencia"
        ],
        "activacion_rojo": estado_activacion_control[0],
        "activacion_verde": estado_activacion_control[1],
        "activacion_azul": estado_activacion_control[2],
        "azul_vivo_activacion": int(
            estado_activacion_control[2] > 0.0
        ),
        "control_final_rojo": final_control[0],
        "control_final_verde": final_control[1],
        "control_final_azul": final_control[2],
        "control_final_coalicion": total_control,
        "control_desigualdad": desigualdad_control,
        "control_supervive_azul": int(
            final_control[2] > 0.0
        ),
        "coalicion_final_rojo": final_coalicion[0],
        "coalicion_final_verde": final_coalicion[1],
        "coalicion_final_azul": final_coalicion[2],
        "coalicion_final_total": total_coalicion,
        "coalicion_desigualdad": desigualdad_coalicion,
        "coalicion_supervive_azul": int(
            final_coalicion[2] > 0.0
        ),
        "transferencias_acumuladas": int(
            resumen_coalicion.get(
                "transferencias_acumuladas",
                0,
            )
        ),
        "delta_azul": delta_azul,
        "delta_coalicion": delta_total,
        "delta_desigualdad": delta_desigualdad,
        "clase_efecto": clase,
    }


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--pares",
        type=int,
        default=500,
    )

    parser.add_argument(
        "--semilla-maestra",
        type=int,
        default=2026,
    )

    argumentos = parser.parse_args()

    if argumentos.pares < 2:
        raise ValueError(
            "Se necesitan al menos dos pares."
        )

    CARPETA_DATOS.mkdir(
        parents=True,
        exist_ok=True,
    )

    nombre_base = (
        f"dataset_pareado_coaliciones_v2_"
        f"{argumentos.pares}"
    )

    csv_salida = CARPETA_DATOS / f"{nombre_base}.csv"
    json_salida = CARPETA_DATOS / f"{nombre_base}.json"
    hash_salida = CARPETA_DATOS / f"{nombre_base}.sha256"

    for ruta in (csv_salida, json_salida, hash_salida):
        if ruta.exists():
            raise FileExistsError(
                f"No se sobrescribe el archivo existente: {ruta}"
            )

    rng = np.random.default_rng(
        argumentos.semilla_maestra
    )

    filas: list[dict[str, Any]] = []

    print()
    print(
        f"Generando {argumentos.pares} "
        "pares contrafactuales..."
    )

    for indice in range(argumentos.pares):
        parametros = generar_parametros(rng)

        fila = ejecutar_par(
            numero_par=indice + 1,
            parametros=parametros,
        )

        filas.append(fila)

        if (
            (indice + 1) % 10 == 0
            or indice + 1 == argumentos.pares
        ):
            print(
                f"  {indice + 1} / "
                f"{argumentos.pares}"
            )

    with csv_salida.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as fichero:
        escritor = csv.DictWriter(
            fichero,
            fieldnames=list(filas[0].keys()),
        )

        escritor.writeheader()
        escritor.writerows(filas)

    clases = Counter(
        str(fila["clase_efecto"])
        for fila in filas
    )

    media_delta_azul = float(
        np.mean(
            [fila["delta_azul"] for fila in filas]
        )
    )

    media_delta_coalicion = float(
        np.mean(
            [fila["delta_coalicion"] for fila in filas]
        )
    )

    supervivencia_control = float(
        np.mean(
            [
                fila["control_supervive_azul"]
                for fila in filas
            ]
        )
    )

    supervivencia_coalicion = float(
        np.mean(
            [
                fila["coalicion_supervive_azul"]
                for fila in filas
            ]
        )
    )

    manifiesto = {
        "version_dataset": "2.0",
        "tipo": "contrafactual_pareado",
        "pares": argumentos.pares,
        "simulaciones_totales": argumentos.pares * 2,
        "semilla_maestra": argumentos.semilla_maestra,
        "actores": ACTORES,
        "coalicion": ["Rojo", "Azul"],
        "tamano_red": TAMANO_RED,
        "barridos_totales": BARRIDOS_TOTALES,
        "archivo_csv": csv_salida.name,
        "objetivos_regresion": [
            "coalicion_final_azul",
            "coalicion_final_total",
            "coalicion_desigualdad",
            "delta_azul",
            "delta_coalicion",
            "delta_desigualdad",
        ],
        "objetivos_clasificacion": [
            "coalicion_supervive_azul",
            "clase_efecto",
        ],
        "resumen": {
            "media_delta_azul": media_delta_azul,
            "media_delta_coalicion": (
                media_delta_coalicion
            ),
            "supervivencia_azul_control": (
                supervivencia_control
            ),
            "supervivencia_azul_coalicion": (
                supervivencia_coalicion
            ),
            "distribucion_clases": dict(clases),
        },
    }

    json_salida.write_text(
        json.dumps(
            manifiesto,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    hash_csv = sha256_archivo(csv_salida)
    hash_json = sha256_archivo(json_salida)

    hash_salida.write_text(
        f"{hash_csv}  {csv_salida.name}\n"
        f"{hash_json}  {json_salida.name}\n",
        encoding="utf-8",
    )

    print()
    print("=== DATASET PAREADO V1: OK ===")
    print("CSV:", csv_salida)
    print("Manifiesto:", json_salida)
    print("SHA-256:", hash_salida)
    print()
    print(
        "Supervivencia de Azul sin coalición:",
        f"{100.0 * supervivencia_control:.1f} %",
    )
    print(
        "Supervivencia de Azul con coalición:",
        f"{100.0 * supervivencia_coalicion:.1f} %",
    )
    print(
        "Efecto medio sobre Azul:",
        f"{media_delta_azul:+.2f} puntos",
    )
    print(
        "Efecto medio sobre Rojo+Azul:",
        f"{media_delta_coalicion:+.2f} puntos",
    )
    print()
    print("Distribución de clases:")

    for clase, cantidad in sorted(clases.items()):
        print(f"  {clase}: {cantidad}")


if __name__ == "__main__":
    main()
