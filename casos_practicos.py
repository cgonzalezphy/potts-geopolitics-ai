from __future__ import annotations

import numpy as np

from simulacion.simulador import (
    ConfiguracionSimulacion,
    SimuladorPotts,
)


ACTORES_BAJA_TEMPERATURA = [
    "Rojo",
    "Verde",
    "Azul",
]


def crear_lattice_baja_temperatura(
    tamano: int = 50,
    lado_central: int = 20,
    grosor_marco: int = 6,
    incluir_perturbacion: bool = True,
) -> np.ndarray:
    """
    Crea un dominio central azul rodeado por un marco rojo.

    Estados:
        0 = Rojo: entorno exterior.
        1 = Verde: pequeña perturbación interna.
        2 = Azul: bloque central cohesionado.
    """
    if tamano < 20:
        raise ValueError(
            "El tamaño debe ser como mínimo 20."
        )

    if lado_central >= tamano:
        raise ValueError(
            "El bloque central debe ser menor que la red."
        )

    lattice = np.zeros(
        (tamano, tamano),
        dtype=np.int16,
    )

    centro = tamano // 2
    mitad = lado_central // 2

    fila_inicio = centro - mitad
    fila_fin = fila_inicio + lado_central

    columna_inicio = centro - mitad
    columna_fin = columna_inicio + lado_central

    # Dominio central azul.
    lattice[
        fila_inicio:fila_fin,
        columna_inicio:columna_fin,
    ] = 2

    # Marco rojo explícito alrededor del bloque central.
    marco_fila_inicio = max(
        0,
        fila_inicio - grosor_marco,
    )
    marco_fila_fin = min(
        tamano,
        fila_fin + grosor_marco,
    )

    marco_columna_inicio = max(
        0,
        columna_inicio - grosor_marco,
    )
    marco_columna_fin = min(
        tamano,
        columna_fin + grosor_marco,
    )

    lattice[
        marco_fila_inicio:marco_fila_fin,
        marco_columna_inicio:marco_columna_fin,
    ] = 0

    # Restauramos el cuadrado azul después de dibujar el marco.
    lattice[
        fila_inicio:fila_fin,
        columna_inicio:columna_fin,
    ] = 2

    # Pequeño enclave distinto para estudiar su reabsorción.
    if incluir_perturbacion:
        lattice[
            centro - 1:centro + 2,
            centro - 1:centro + 2,
        ] = 1

    return lattice


def crear_simulador_baja_temperatura(
    tamano: int = 50,
    temperatura: float = 0.10,
    semilla: int = 2026,
    incluir_perturbacion: bool = True,
) -> SimuladorPotts:
    lattice = crear_lattice_baja_temperatura(
        tamano=tamano,
        lado_central=20,
        grosor_marco=6,
        incluir_perturbacion=(
            incluir_perturbacion
        ),
    )

    conteos = np.bincount(
        lattice.ravel(),
        minlength=len(
            ACTORES_BAJA_TEMPERATURA
        ),
    )

    proporciones = (
        conteos
        / lattice.size
        * 100.0
    ).tolist()

    configuracion = ConfiguracionSimulacion(
        actores=(
            ACTORES_BAJA_TEMPERATURA.copy()
        ),
        proporciones=proporciones,
        coaliciones=[],
        tamano=tamano,
        temperatura=float(temperatura),
        semilla=int(semilla),
        cohesion_interna=1.50,
        cooperacion_aliados=0.0,
        hostilidad=-0.80,
        peso_presion_coalicion=1.0,
        redistribucion_activa=False,
        umbral_diferencia_coalicion=0.20,
        tasa_transferencia_coalicion=0.002,
    )

    simulador = SimuladorPotts(
        configuracion=configuracion
    )

    # El núcleo abstracto inicializa aleatoriamente según
    # proporciones. Sustituimos esa distribución por la
    # geometría sintética diseñada para el caso práctico.
    simulador.lattice = lattice.copy()

    simulador.numero_intentos = 0
    simulador.historial = []
    simulador.transferencias_acumuladas = 0
    simulador.ultimo_evento_redistribucion = []

    simulador.registrar_estado(
        tasa_aceptacion=0.0,
        transferencias_barrido=0,
        detalles_transferencia=[],
    )

    return simulador


def describir_lattice(
    lattice: np.ndarray,
) -> None:
    valores, conteos = np.unique(
        lattice,
        return_counts=True,
    )

    print(
        "Forma:",
        lattice.shape,
    )

    for codigo, cantidad in zip(
        valores,
        conteos,
    ):
        actor = (
            ACTORES_BAJA_TEMPERATURA[
                int(codigo)
            ]
        )

        porcentaje = (
            100.0
            * int(cantidad)
            / lattice.size
        )

        print(
            f"{actor:8s}: "
            f"{int(cantidad):4d} celdas "
            f"({porcentaje:6.2f} %)"
        )


if __name__ == "__main__":
    simulador = (
        crear_simulador_baja_temperatura()
    )

    lattice = simulador.obtener_lattice()

    describir_lattice(
        lattice
    )

    centro = lattice.shape[0] // 2

    print()
    print(
        "Celda central:",
        ACTORES_BAJA_TEMPERATURA[
            int(lattice[centro, centro])
        ],
    )

    print(
        "Temperatura:",
        simulador.configuracion.temperatura,
    )

    print(
        "Coaliciones:",
        simulador.configuracion.coaliciones,
    )

    print(
        "Redistribución:",
        simulador.configuracion.redistribucion_activa,
    )

    print(
        "Caso de baja temperatura: OK"
    )



# ============================================================
# CASO PRÁCTICO: FRONTERA ENTRE DOMINIOS — UCRANIA
# ============================================================

ACTORES_FRONTERA_UCRANIA = [
    "Rojo",
    "Verde",
    "Azul",
]


def crear_lattice_frontera_ucrania(
    tamano: int = 30,
) -> np.ndarray:
    """
    Caso docente de Ucrania situado entre dos dominios.

    Cada bloque visual representa una celda conceptual:

        Verde   Verde   Rojo
        Verde   Azul    Rojo
        Rojo    Rojo    Rojo

    Estados:
        0 = Rojo: Rusia y su esfera de influencia.
        1 = Verde: Unión Europea / OTAN.
        2 = Azul: Ucrania como actor fronterizo.
    """
    if tamano < 3:
        raise ValueError(
            "La retícula debe tener al menos 3 filas."
        )

    if tamano % 3 != 0:
        raise ValueError(
            "El tamaño debe ser múltiplo de 3."
        )

    lado_bloque = tamano // 3

    # Patrón conceptual de nueve celdas.
    patron = np.array(
        [
            [1, 1, 0],
            [1, 2, 0],
            [0, 0, 0],
        ],
        dtype=np.int16,
    )

    # Cada celda conceptual se amplía para que sea
    # claramente visible en el mapa de Gradio.
    lattice = np.repeat(
        np.repeat(
            patron,
            lado_bloque,
            axis=0,
        ),
        lado_bloque,
        axis=1,
    )

    return lattice.astype(
        np.int16,
        copy=False,
    )


def crear_simulador_frontera_ucrania(
    tamano: int = 30,
    temperatura: float = 1.25,
    semilla: int = 2026,
) -> SimuladorPotts:
    """
    Crea la frontera asimétrica entre dos dominios:

    - tres bloques verdes;
    - cinco bloques rojos;
    - un bloque azul central.
    """
    lattice = crear_lattice_frontera_ucrania(
        tamano=tamano,
    )

    conteos = np.bincount(
        lattice.ravel(),
        minlength=len(
            ACTORES_FRONTERA_UCRANIA
        ),
    )

    proporciones = (
        conteos
        / lattice.size
        * 100.0
    ).tolist()

    configuracion = ConfiguracionSimulacion(
        actores=(
            ACTORES_FRONTERA_UCRANIA.copy()
        ),
        proporciones=proporciones,
        coaliciones=[],
        tamano=tamano,
        temperatura=float(
            temperatura
        ),
        semilla=int(
            semilla
        ),
        cohesion_interna=1.00,
        cooperacion_aliados=0.00,
        hostilidad=-0.65,
        peso_presion_coalicion=1.00,
        redistribucion_activa=False,
        umbral_diferencia_coalicion=0.20,
        tasa_transferencia_coalicion=0.002,
    )

    simulador = SimuladorPotts(
        configuracion=configuracion
    )

    # Sustituimos la distribución aleatoria por
    # la geometría exacta del caso práctico.
    simulador.lattice = lattice.copy()

    simulador.numero_intentos = 0
    simulador.historial = []
    simulador.transferencias_acumuladas = 0
    simulador.ultimo_evento_redistribucion = []

    simulador.registrar_estado(
        tasa_aceptacion=0.0,
        transferencias_barrido=0,
        detalles_transferencia=[],
    )

    return simulador



# ============================================================
# CASO PRÁCTICO: REGIÓN CRÍTICA — ORIENTE MEDIO
# ============================================================

ACTORES_ORIENTE_MEDIO = [
    "Rojo",
    "Verde",
    "Naranja",
    "Negro",
    "Blanco",
    "Azul",
]


def crear_lattice_region_critica_oriente_medio(
    tamano: int = 30,
) -> np.ndarray:
    """
    Región multipolar formada por seis estados.

    Cada macrobloque representa una celda conceptual:

        Rojo    Verde    Naranja
        Negro   Azul     Blanco
        Azul    Rojo     Verde

    Correspondencia conceptual:

        Rojo:
            Rusia / Irán.

        Verde:
            EE. UU. / OTAN / Israel.

        Naranja:
            Arabia Saudí / Turquía.

        Negro:
            Grupos no estatales.

        Blanco:
            ONU y mediadores neutrales.

        Azul:
            Estados fronterizos como Siria,
            Líbano o Irak.
    """
    if tamano < 3:
        raise ValueError(
            "La retícula debe tener al menos "
            "tres filas y tres columnas."
        )

    if tamano % 3 != 0:
        raise ValueError(
            "El tamaño debe ser múltiplo de 3."
        )

    # Códigos:
    # 0 = Rojo
    # 1 = Verde
    # 2 = Naranja
    # 3 = Negro
    # 4 = Blanco
    # 5 = Azul

    patron = np.array(
        [
            [0, 1, 2],
            [3, 5, 4],
            [5, 0, 1],
        ],
        dtype=np.int16,
    )

    lado_bloque = tamano // 3

    lattice = np.repeat(
        np.repeat(
            patron,
            lado_bloque,
            axis=0,
        ),
        lado_bloque,
        axis=1,
    )

    return lattice.astype(
        np.int16,
        copy=False,
    )


def crear_simulador_region_critica_oriente_medio(
    tamano: int = 30,
    temperatura: float = 1.75,
    semilla: int = 2026,
) -> SimuladorPotts:
    """
    Crea el escenario docente de una región crítica
    con varios bloques de influencia en competencia.
    """
    lattice = (
        crear_lattice_region_critica_oriente_medio(
            tamano=tamano,
        )
    )

    conteos = np.bincount(
        lattice.ravel(),
        minlength=len(
            ACTORES_ORIENTE_MEDIO
        ),
    )

    proporciones = (
        conteos
        / lattice.size
        * 100.0
    ).tolist()

    configuracion = ConfiguracionSimulacion(
        actores=ACTORES_ORIENTE_MEDIO.copy(),
        proporciones=proporciones,
        coaliciones=[],
        tamano=tamano,
        temperatura=float(
            temperatura
        ),
        semilla=int(
            semilla
        ),
        cohesion_interna=1.00,
        cooperacion_aliados=0.00,
        hostilidad=-0.40,
        peso_presion_coalicion=1.00,
        redistribucion_activa=False,
        umbral_diferencia_coalicion=0.20,
        tasa_transferencia_coalicion=0.002,
    )

    simulador = SimuladorPotts(
        configuracion=configuracion
    )

    # Sustituimos la distribución aleatoria por
    # la geometría docente exacta.
    simulador.lattice = lattice.copy()

    simulador.numero_intentos = 0
    simulador.historial = []
    simulador.transferencias_acumuladas = 0
    simulador.ultimo_evento_redistribucion = []

    simulador.registrar_estado(
        tasa_aceptacion=0.0,
        transferencias_barrido=0,
        detalles_transferencia=[],
    )

    return simulador
