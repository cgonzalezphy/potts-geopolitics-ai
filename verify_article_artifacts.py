\
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
N = 625

EXPECTED_HASHES = {
    "ia_coaliciones/contrafactual_original/contrafactual_redistribucion.csv": "782627c08ab2680149b31f39059056e770af537ced1303267c280f225f7e0dcb",
    "ia_coaliciones/contrafactual_original/contrafactual_redistribucion_resumen.json": "c03687eb71d81609bb727afb1b71bb276d5b8dc0b79224298c5ed808afba89e3",
    "ia_coaliciones/contrafactual_original/experimentos.py": "584387727b7bfb5bc749cf47d815e13c9186da2faf32ca3fcb38dbe51aa3f190",
    "ia_coaliciones/datos/dataset_pareado_coaliciones_v2_500.csv": "3321296b4c644644af64118a8b85a5e2db17a88febcdd653d7f7c59647c9e291",
    "ia_coaliciones/modelos/modelo_rf_coaliciones_publicable_v2_500.joblib": "f9cf37638b086491319f3b4b41364b05e07d55f66acf30510c0b67109fcbefc7",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def close(a: float, b: float, tol: float = 1e-9) -> bool:
    return abs(a - b) <= tol


def cell_count(percent: str) -> int:
    return int(round(float(percent) * N / 100.0))


def main() -> None:
    errors: list[str] = []
    print("== SHA-256 ==")
    for rel, expected in EXPECTED_HASHES.items():
        actual = sha256(ROOT / rel)
        ok = actual == expected
        print(f"{'PASS' if ok else 'FAIL'}  {rel}")
        if not ok:
            errors.append(f"Hash mismatch: {rel}")

    print("\n== 200 paired experiment ==")
    path200 = ROOT / "ia_coaliciones/contrafactual_original/contrafactual_redistribucion.csv"
    with path200.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 200:
        errors.append(f"Expected 200 rows, found {len(rows)}")

    means = {}
    for col in ["delta_rojo", "delta_verde", "delta_azul", "delta_coalicion"]:
        means[col] = sum(float(r[col]) for r in rows) / len(rows)
    expected_means = {
        "delta_rojo": -18.2328,
        "delta_verde": 1.9184,
        "delta_azul": 16.3144,
        "delta_coalicion": -1.9184,
    }
    for col, expected in expected_means.items():
        ok = close(means[col], expected, 1e-10)
        print(f"{'PASS' if ok else 'FAIL'}  mean {col}: {means[col]:.4f}")
        if not ok:
            errors.append(f"Unexpected mean: {col}")

    signs = {"positive": 0, "negative": 0, "tie": 0}
    min_blue_with = N
    min_blue_without = N
    winner_changes = 0
    for r in rows:
        with_block = cell_count(r["porcentaje_con_rojo"]) + cell_count(r["porcentaje_con_azul"])
        without_block = cell_count(r["porcentaje_sin_rojo"]) + cell_count(r["porcentaje_sin_azul"])
        d = with_block - without_block
        if d > 0:
            signs["positive"] += 1
        elif d < 0:
            signs["negative"] += 1
        else:
            signs["tie"] += 1
        min_blue_with = min(min_blue_with, cell_count(r["porcentaje_con_azul"]))
        min_blue_without = min(min_blue_without, cell_count(r["porcentaje_sin_azul"]))
        winner_changes += int(float(r["cambio_ganador"]))

    expected_signs = {"positive": 77, "negative": 96, "tie": 27}
    ok = signs == expected_signs
    print(f"{'PASS' if ok else 'FAIL'}  coalition signs (integer cells): {signs}")
    if not ok:
        errors.append("Coalition sign counts differ")

    ok = winner_changes == 15
    print(f"{'PASS' if ok else 'FAIL'}  winner changes: {winner_changes}/200")
    if not ok:
        errors.append("Winner-change count differs")

    ok = (min_blue_with, min_blue_without) == (30, 12)
    print(f"{'PASS' if ok else 'FAIL'}  min Blue cells with/without: {min_blue_with}/{min_blue_without}")
    if not ok:
        errors.append("Minimum Blue counts differ")

    print("\n== 500-pair dataset and RF metrics ==")
    path500 = ROOT / "ia_coaliciones/datos/dataset_pareado_coaliciones_v2_500.csv"
    with path500.open(encoding="utf-8", newline="") as f:
        rows500 = list(csv.DictReader(f))
    if len(rows500) != 500:
        errors.append(f"Expected 500 rows, found {len(rows500)}")
    active = sum(int(float(r["redistribucion_activa"])) for r in rows500)
    absent_activation = sum(int(float(r["azul_vivo_activacion"])) == 0 for r in rows500)
    present_rows = [r for r in rows500 if int(float(r["azul_vivo_activacion"])) == 1]
    survive_present = sum(int(float(r["coalicion_supervive_azul"])) for r in present_rows)
    die_present = len(present_rows) - survive_present
    checks = [
        (active == 380, f"redistribution active: {active}/500"),
        (absent_activation == 107, f"Blue absent at activation: {absent_activation}/500"),
        (len(present_rows) == 393 and survive_present == 357 and die_present == 36,
         f"Blue present at activation: {len(present_rows)}; survives {survive_present}, disappears {die_present}"),
    ]
    for ok, msg in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {msg}")
        if not ok:
            errors.append(msg)

    metrics = json.loads((ROOT / "ia_coaliciones/resultados/metricas_rf_coaliciones_publicable_v2_500.json").read_text(encoding="utf-8"))
    metric_checks = {
        "R2 delta_azul": (metrics["regresion"]["delta_azul"]["r2_media"], 0.8398094390312116),
        "R2 delta_coalicion": (metrics["regresion"]["delta_coalicion"]["r2_media"], 0.2418489961419489),
        "R2 delta_desigualdad": (metrics["regresion"]["delta_desigualdad"]["r2_media"], 0.7773354144548879),
        "balanced accuracy": (metrics["supervivencia_azul"]["balanced_accuracy_media"], 0.9480349819221844),
        "F1": (metrics["supervivencia_azul"]["f1_media"], 0.9733422013075977),
        "ROC AUC": (metrics["supervivencia_azul"]["roc_auc_media"], 0.9876285972540224),
    }
    for name, (actual, expected) in metric_checks.items():
        ok = close(float(actual), expected, 1e-12)
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {float(actual):.6f}")
        if not ok:
            errors.append(f"Metric differs: {name}")

    print("\n== RESULT ==")
    if errors:
        print("FAIL")
        for error in errors:
            print(" -", error)
        raise SystemExit(1)
    print("PASS: archived artifacts reproduce the checked manuscript values.")


if __name__ == "__main__":
    main()
