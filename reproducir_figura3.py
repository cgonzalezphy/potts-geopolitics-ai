"""Regenera la figura 3 desde el CSV autoritativo de los 200 pares."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import fmean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    base = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=base / "ia_coaliciones/contrafactual_original/contrafactual_redistribucion.csv")
    parser.add_argument("--salida", type=Path, default=base / "resultados/figura3_redistribucion.png")
    args = parser.parse_args()
    with args.csv.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    if len(rows) != 200:
        raise ValueError("La figura publicada corresponde a 200 pares.")
    deltas = {name: [] for name in ("rojo", "verde", "azul", "coalicion")}
    for row in rows:
        for name in ("rojo", "verde", "azul"):
            value = float(row[f"porcentaje_con_{name}"]) - float(row[f"porcentaje_sin_{name}"])
            if not math.isclose(value, float(row[f"delta_{name}"]), rel_tol=0, abs_tol=1e-10):
                raise ValueError(f"Diferencia inconsistente en el par {row['numero_par']}: {name}")
            deltas[name].append(value)
        value = deltas["rojo"][-1] + deltas["azul"][-1]
        if not math.isclose(value, float(row["delta_coalicion"]), rel_tol=0, abs_tol=1e-10):
            raise ValueError(f"Diferencia inconsistente de coalición en el par {row['numero_par']}")
        deltas["coalicion"].append(value)
    means = {name: fmean(values) for name, values in deltas.items()}
    labels = ["Rojo\n(miembro fuerte)", "Verde\n(actor externo)", "Azul\n(miembro débil)", "Coalición\nRojo-Azul"]
    values = list(means.values())
    fig, ax = plt.subplots(figsize=(10, 4.8))
    bars = ax.bar(range(4), values, color="#1f77b4", width=0.7)
    ax.axhline(0, color="#555555", linewidth=0.9)
    ax.set_axisbelow(True)
    ax.yaxis.grid(True, alpha=0.22)
    ax.set_xticks(range(4), labels)
    ax.set_ylabel("Efecto medio (puntos porcentuales)")
    ax.set_title("Efecto de la redistribución sobre el territorio final")
    ax.set_ylim(min(values) - 4, max(values) + 4)
    for bar, value in zip(bars, values):
        ax.annotate(f"{value:+.3f}", (bar.get_x() + bar.get_width() / 2, value),
                    xytext=(0, 4 if value >= 0 else -4), textcoords="offset points",
                    ha="center", va="bottom" if value >= 0 else "top")
    fig.tight_layout()
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.salida, dpi=300, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print(json.dumps({"pares": len(rows), "efectos_medios_pp": means, "figura": str(args.salida)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
