from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

# Incorporar la raíz del proyecto antes de importar paquetes locales.
RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from simulacion.simulador import ConfiguracionSimulacion, SimuladorPotts

ACTORES = ["Rojo", "Verde", "Azul"]
N_PARES = 200
BARRIDOS = 50
SEMILLA_MAESTRA = 2026
BOOTSTRAP = 5000

DATOS = RAIZ / "ia_coaliciones" / "datos"
RESULTADOS = RAIZ / "ia_coaliciones" / "resultados"
CSV_SALIDA = DATOS / "contrafactual_redistribucion_v1_200.csv"
JSON_SALIDA = RESULTADOS / "resumen_contrafactual_redistribucion_v1_200.json"
FIGURA_SALIDA = RESULTADOS / "figura12_contrafactual_redistribucion_v1_200.png"
HASHES_SALIDA = RESULTADOS / "SHA256_CONTRAFACTUAL_REDISTRIBUCION_V1_200.txt"

# Valores publicados en la Tabla 5. La comprobación se realiza
# sobre los valores redondeados que aparecen en el manuscrito.
ESPERADOS = {
    "media_delta_azul": 16.314,
    "ic95_delta_azul_inferior": 15.624,
    "ic95_delta_azul_superior": 16.980,
    "efecto_estandarizado_azul": 3.282,
    "media_delta_rojo": -18.233,
    "media_delta_verde": 1.918,
    "media_delta_coalicion": -1.918,
    "porcentaje_mejora_azul": 98.0,
    "porcentaje_mejora_coalicion": 42.0,
    "porcentaje_cambio_ganador": 7.5,
    "extinciones_azul_sin": 0,
    "extinciones_azul_con": 0,
}


def sha256_archivo(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()


def crear_simulador(semilla: int, redistribucion: bool) -> SimuladorPotts:
    configuracion = ConfiguracionSimulacion(
        actores=ACTORES.copy(),
        proporciones=[50.0, 40.0, 10.0],
        coaliciones=[],
        tamano=25,
        temperatura=1.0,
        semilla=semilla,
        cohesion_interna=1.0,
        cooperacion_aliados=0.55,
        hostilidad=-0.65,
        peso_presion_coalicion=1.0,
        redistribucion_activa=False,
        umbral_diferencia_coalicion=0.20,
        tasa_transferencia_coalicion=0.002,
    )
    simulador = SimuladorPotts(configuracion=configuracion)
    simulador.cambiar_coaliciones([{0, 2}], registrar_evento=False)
    simulador.cambiar_politica_cohesion(
        activa=redistribucion,
        umbral_diferencia=0.20,
        tasa_transferencia=0.002,
    )
    return simulador


def porcentajes(simulador: SimuladorPotts) -> np.ndarray:
    metricas = simulador.obtener_metricas()
    return np.asarray(metricas["porcentajes"], dtype=float)


def ejecutar_par(semilla: int) -> dict[str, float | int]:
    control = crear_simulador(semilla, redistribucion=False)
    tratamiento = crear_simulador(semilla, redistribucion=True)

    control.ejecutar_barridos(BARRIDOS, registrar_cada_barrido=False)
    tratamiento.ejecutar_barridos(BARRIDOS, registrar_cada_barrido=False)

    x0 = porcentajes(control)
    x1 = porcentajes(tratamiento)
    delta = x1 - x0

    return {
        "semilla": int(semilla),
        "final_sin_rojo": float(x0[0]),
        "final_sin_verde": float(x0[1]),
        "final_sin_azul": float(x0[2]),
        "final_con_rojo": float(x1[0]),
        "final_con_verde": float(x1[1]),
        "final_con_azul": float(x1[2]),
        "delta_rojo": float(delta[0]),
        "delta_verde": float(delta[1]),
        "delta_azul": float(delta[2]),
        "delta_coalicion": float(delta[0] + delta[2]),
        "mejora_azul": int(delta[2] > 0),
        "mejora_coalicion": int(delta[0] + delta[2] > 0),
        "cambio_ganador": int(np.argmax(x0) != np.argmax(x1)),
        "extincion_azul_sin": int(x0[2] == 0),
        "extincion_azul_con": int(x1[2] == 0),
    }


def intervalo_bootstrap(
    valores: np.ndarray,
    rng: np.random.Generator,
) -> tuple[float, float]:
    indices = rng.integers(
        0,
        len(valores),
        size=(BOOTSTRAP, len(valores)),
    )
    medias = valores[indices].mean(axis=1)
    inferior, superior = np.quantile(medias, [0.025, 0.975])
    return float(inferior), float(superior)


def verificar_resultados(resumen: dict[str, float | int | list[float]]) -> None:
    comprobaciones = {
        "media_delta_azul": round(float(resumen["media_delta_azul"]), 3),
        "ic95_delta_azul_inferior": round(float(resumen["ic95_delta_azul"][0]), 3),
        "ic95_delta_azul_superior": round(float(resumen["ic95_delta_azul"][1]), 3),
        "efecto_estandarizado_azul": round(float(resumen["efecto_estandarizado_azul"]), 3),
        "media_delta_rojo": round(float(resumen["media_delta_rojo"]), 3),
        "media_delta_verde": round(float(resumen["media_delta_verde"]), 3),
        "media_delta_coalicion": round(float(resumen["media_delta_coalicion"]), 3),
        "porcentaje_mejora_azul": round(100.0 * float(resumen["proporcion_mejora_azul"]), 1),
        "porcentaje_mejora_coalicion": round(100.0 * float(resumen["proporcion_mejora_coalicion"]), 1),
        "porcentaje_cambio_ganador": round(100.0 * float(resumen["proporcion_cambio_ganador"]), 1),
        "extinciones_azul_sin": int(resumen["extinciones_azul_sin"]),
        "extinciones_azul_con": int(resumen["extinciones_azul_con"]),
    }

    errores = []
    for nombre, esperado in ESPERADOS.items():
        obtenido = comprobaciones[nombre]
        estado = "OK" if obtenido == esperado else "DIFERENTE"
        print(f"{estado:10s} {nombre}: obtenido={obtenido} esperado={esperado}")
        if obtenido != esperado:
            errores.append((nombre, obtenido, esperado))

    if errores:
        detalle = "; ".join(
            f"{nombre}: {obtenido} != {esperado}"
            for nombre, obtenido, esperado in errores
        )
        raise RuntimeError(
            "La ejecución no reproduce exactamente los valores publicados: "
            + detalle
        )

    print("VERIFICACIÓN TABLA 5: OK")


def main() -> None:
    DATOS.mkdir(parents=True, exist_ok=True)
    RESULTADOS.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(SEMILLA_MAESTRA)
    semillas = rng.integers(1, 2_147_483_647, size=N_PARES)
    filas = [ejecutar_par(int(semilla)) for semilla in semillas]

    with CSV_SALIDA.open("w", newline="", encoding="utf-8") as fichero:
        escritor = csv.DictWriter(fichero, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)

    columnas = {
        nombre: np.asarray([fila[nombre] for fila in filas], dtype=float)
        for nombre in (
            "delta_rojo",
            "delta_verde",
            "delta_azul",
            "delta_coalicion",
        )
    }
    delta_azul = columnas["delta_azul"]
    ic95 = intervalo_bootstrap(delta_azul, rng)

    resumen = {
        "version": "contrafactual-redistribucion-v1-200",
        "pares": N_PARES,
        "barridos": BARRIDOS,
        "semilla_maestra": SEMILLA_MAESTRA,
        "bootstrap_remuestreos": BOOTSTRAP,
        "media_delta_rojo": float(columnas["delta_rojo"].mean()),
        "media_delta_verde": float(columnas["delta_verde"].mean()),
        "media_delta_azul": float(delta_azul.mean()),
        "media_delta_coalicion": float(columnas["delta_coalicion"].mean()),
        "ic95_delta_azul": [ic95[0], ic95[1]],
        "efecto_estandarizado_azul": float(
            delta_azul.mean() / delta_azul.std(ddof=1)
        ),
        "proporcion_mejora_azul": float(
            np.mean([fila["mejora_azul"] for fila in filas])
        ),
        "proporcion_mejora_coalicion": float(
            np.mean([fila["mejora_coalicion"] for fila in filas])
        ),
        "proporcion_cambio_ganador": float(
            np.mean([fila["cambio_ganador"] for fila in filas])
        ),
        "extinciones_azul_sin": int(
            sum(fila["extincion_azul_sin"] for fila in filas)
        ),
        "extinciones_azul_con": int(
            sum(fila["extincion_azul_con"] for fila in filas)
        ),
    }

    JSON_SALIDA.write_text(
        json.dumps(resumen, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    etiquetas = ["Rojo", "Verde", "Azul", "Coalición\nRojo-Azul"]
    medias = [
        resumen["media_delta_rojo"],
        resumen["media_delta_verde"],
        resumen["media_delta_azul"],
        resumen["media_delta_coalicion"],
    ]
    figura, eje = plt.subplots(figsize=(8, 4.5))
    barras = eje.bar(etiquetas, medias)
    eje.axhline(0.0, linewidth=1.0)
    eje.set_ylabel("Efecto medio (puntos porcentuales)")
    eje.set_title("Efecto de la redistribución sobre el territorio final")
    for barra, valor in zip(barras, medias):
        eje.text(
            barra.get_x() + barra.get_width() / 2,
            valor + (0.35 if valor >= 0 else -0.75),
            f"{valor:+.3f}",
            ha="center",
            va="bottom" if valor >= 0 else "top",
        )
    figura.tight_layout()
    figura.savefig(FIGURA_SALIDA, dpi=300, bbox_inches="tight")
    plt.close(figura)

    print(json.dumps(resumen, indent=2, ensure_ascii=False))
    print()
    verificar_resultados(resumen)

    archivos = [
        Path(__file__).resolve(),
        CSV_SALIDA,
        JSON_SALIDA,
        FIGURA_SALIDA,
    ]
    with HASHES_SALIDA.open("w", encoding="utf-8") as fichero:
        for ruta in archivos:
            fichero.write(
                f"{sha256_archivo(ruta)}  {ruta.relative_to(RAIZ)}\n"
            )

    print(f"CSV: {CSV_SALIDA}")
    print(f"Resumen: {JSON_SALIDA}")
    print(f"Figura: {FIGURA_SALIDA}")
    print(f"Hashes: {HASHES_SALIDA}")


if __name__ == "__main__":
    main()

