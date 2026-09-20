from pathlib import Path

# ============================================================
# RUTAS DEL PROYECTO
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

DATOS_DIR = BASE_DIR / "datos"
ESCENARIOS_DIR = DATOS_DIR / "escenarios"
SIMULACIONES_DIR = DATOS_DIR / "simulaciones"
MODELOS_DIR = DATOS_DIR / "modelos"
LOGS_DIR = BASE_DIR / "logs"

for directorio in (
    DATOS_DIR,
    ESCENARIOS_DIR,
    SIMULACIONES_DIR,
    MODELOS_DIR,
    LOGS_DIR,
):
    directorio.mkdir(
        parents=True,
        exist_ok=True,
    )


# ============================================================
# ACTORES Y COLORES
# ============================================================

COLORES_RGB = {
    "Rojo": (220, 50, 47),
    "Verde": (38, 139, 68),
    "Azul": (38, 100, 210),
    "Amarillo": (235, 190, 35),
    "Negro": (25, 25, 25),
}

ACTORES_PREDETERMINADOS = [
    "Rojo",
    "Verde",
    "Azul",
]


# ============================================================
# PARÁMETROS DEL MODELO
# ============================================================

TAMANO_RED_PREDETERMINADO = 50
TEMPERATURA_PREDETERMINADA = 1.0
SEMILLA_PREDETERMINADA = 2026

COHESION_INTERNA = 1.0
COOPERACION_ALIADOS = 0.55
HOSTILIDAD_ENTRE_ACTORES = -0.65

# Presión militar conjunta de la coalición.
PESO_PRESION_COALICION = 1.0

# Política de solidaridad intracoalicional.
REDISTRIBUCION_ACTIVA = True

# Diferencia territorial máxima tolerada entre el actor
# más fuerte y el más débil de una coalición.
# 0.20 equivale a veinte puntos porcentuales.
UMBRAL_DIFERENCIA_COALICION = 0.20

# Fracción máxima de la red transferida por barrido.
# 0.002 equivale al 0,2 % de las celdas por barrido.
TASA_TRANSFERENCIA_COALICION = 0.002

PASOS_POR_ACTUALIZACION = 500
