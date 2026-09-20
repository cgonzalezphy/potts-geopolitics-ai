from __future__ import annotations

from dataclasses import dataclass

import numpy as np


VECINOS_VON_NEUMANN = (
    (-1, 0),
    (1, 0),
    (0, -1),
    (0, 1),
)


@dataclass(slots=True)
class ResultadoPaso:
    """
    Resultado de un intento de actualización de Metropolis.
    """

    aceptado: bool
    delta_energia: float
    estado_anterior: int
    estado_nuevo: int
    presion_anterior: int = 0
    presion_propuesta: int = 0
    bloqueado_por_alianza: bool = False


@dataclass(slots=True)
class ResultadoRedistribucion:
    """
    Resultado de una transferencia intracoalicional.
    """

    transferencias: int
    actor_donante: int | None
    actor_receptor: int | None
    diferencia_inicial: float
    diferencia_final: float


def validar_proporciones(
    proporciones: list[float] | np.ndarray,
    numero_actores: int,
) -> np.ndarray:
    """Valida y normaliza las proporciones iniciales."""
    valores = np.asarray(
        proporciones,
        dtype=float,
    )

    if valores.ndim != 1:
        raise ValueError(
            "Las proporciones deben formar un vector."
        )

    if len(valores) != numero_actores:
        raise ValueError(
            "Debe existir una proporción por cada actor."
        )

    if np.any(valores < 0):
        raise ValueError(
            "Las proporciones no pueden ser negativas."
        )

    suma = float(
        valores.sum()
    )

    if suma <= 0:
        raise ValueError(
            "La suma de las proporciones debe ser mayor que cero."
        )

    return valores / suma


def crear_lattice_con_proporciones(
    tamano: int,
    numero_actores: int,
    proporciones: list[float] | np.ndarray,
    rng: np.random.Generator,
) -> np.ndarray:
    """
    Crea una red cuadrada con las proporciones indicadas.

    Se asignan exactamente N² celdas.
    """
    if tamano < 2:
        raise ValueError(
            "El tamaño de la red debe ser al menos 2."
        )

    if numero_actores < 2:
        raise ValueError(
            "Debe haber al menos dos actores."
        )

    probabilidades = validar_proporciones(
        proporciones,
        numero_actores,
    )

    total_celdas = tamano * tamano

    cantidades = rng.multinomial(
        total_celdas,
        probabilidades,
    )

    estados = np.concatenate(
        [
            np.full(
                cantidad,
                estado,
                dtype=np.int16,
            )
            for estado, cantidad in enumerate(cantidades)
        ]
    )

    rng.shuffle(
        estados
    )

    return estados.reshape(
        (tamano, tamano)
    )


def obtener_vecino_aleatorio(
    i: int,
    j: int,
    filas: int,
    columnas: int,
    rng: np.random.Generator,
) -> tuple[int, int]:
    """Selecciona un vecino de Von Neumann."""
    indice = int(
        rng.integers(
            len(VECINOS_VON_NEUMANN)
        )
    )

    di, dj = VECINOS_VON_NEUMANN[indice]

    return (
        (i + di) % filas,
        (j + dj) % columnas,
    )


def valor_campo(
    campo: np.ndarray | None,
    i: int,
    j: int,
    estado: int,
) -> float:
    """Obtiene la ventaja estratégica de un actor."""
    if campo is None:
        return 0.0

    campo = np.asarray(
        campo,
        dtype=float,
    )

    if campo.ndim == 1:
        return float(
            campo[estado]
        )

    if campo.ndim == 3:
        return float(
            campo[i, j, estado]
        )

    raise ValueError(
        "El campo debe ser un vector de tamaño q "
        "o una matriz N x N x q."
    )


def obtener_mapa_bloques(
    matriz_interaccion: np.ndarray,
    mapa_bloques: np.ndarray | None,
) -> np.ndarray:
    """Devuelve el mapa de coaliciones."""
    numero_actores = matriz_interaccion.shape[0]

    if mapa_bloques is None:
        return np.arange(
            numero_actores,
            dtype=np.int16,
        )

    mapa = np.asarray(
        mapa_bloques,
        dtype=np.int16,
    )

    if (
        mapa.ndim != 1
        or len(mapa) != numero_actores
    ):
        raise ValueError(
            "El mapa de bloques debe contener "
            "un valor por actor."
        )

    return mapa


def presion_bloque_local(
    lattice: np.ndarray,
    i: int,
    j: int,
    estado: int,
    mapa_bloques: np.ndarray,
) -> int:
    """
    Cuenta los vecinos pertenecientes al bloque del actor.

    Dos amarillos y un rojo aliados suman una presión de tres.
    """
    filas, columnas = lattice.shape

    bloque_objetivo = int(
        mapa_bloques[estado]
    )

    presion = 0

    for di, dj in VECINOS_VON_NEUMANN:
        vecino_i = (i + di) % filas
        vecino_j = (j + dj) % columnas

        estado_vecino = int(
            lattice[vecino_i, vecino_j]
        )

        bloque_vecino = int(
            mapa_bloques[estado_vecino]
        )

        if bloque_vecino == bloque_objetivo:
            presion += 1

    return presion


def energia_local(
    lattice: np.ndarray,
    i: int,
    j: int,
    estado: int,
    matriz_interaccion: np.ndarray,
    campo: np.ndarray | None = None,
) -> float:
    """Calcula la energía local actor-actor."""
    filas, columnas = lattice.shape
    energia = 0.0

    for di, dj in VECINOS_VON_NEUMANN:
        vecino_i = (i + di) % filas
        vecino_j = (j + dj) % columnas

        estado_vecino = int(
            lattice[vecino_i, vecino_j]
        )

        energia -= float(
            matriz_interaccion[
                estado,
                estado_vecino,
            ]
        )

    energia -= valor_campo(
        campo,
        i,
        j,
        estado,
    )

    return energia


def paso_metropolis(
    lattice: np.ndarray,
    temperatura: float,
    matriz_interaccion: np.ndarray,
    rng: np.random.Generator,
    campo: np.ndarray | None = None,
    mapa_bloques: np.ndarray | None = None,
    peso_presion_coalicion: float = 1.0,
) -> ResultadoPaso:
    """
    Ejecuta un intento de actualización de Metropolis.

    Reglas:

    1. Una celda propone adoptar el estado de un vecino.
    2. Los aliados no se conquistan entre sí.
    3. Los aliados suman su presión como un bloque.
    4. La aceptación depende de energía y temperatura.
    """
    if peso_presion_coalicion < 0:
        raise ValueError(
            "El peso de la presión no puede ser negativo."
        )

    mapa = obtener_mapa_bloques(
        matriz_interaccion,
        mapa_bloques,
    )

    filas, columnas = lattice.shape

    i = int(
        rng.integers(filas)
    )

    j = int(
        rng.integers(columnas)
    )

    estado_anterior = int(
        lattice[i, j]
    )

    vecino_i, vecino_j = obtener_vecino_aleatorio(
        i=i,
        j=j,
        filas=filas,
        columnas=columnas,
        rng=rng,
    )

    estado_propuesto = int(
        lattice[vecino_i, vecino_j]
    )

    if estado_propuesto == estado_anterior:
        return ResultadoPaso(
            aceptado=False,
            delta_energia=0.0,
            estado_anterior=estado_anterior,
            estado_nuevo=estado_anterior,
        )

    bloque_anterior = int(
        mapa[estado_anterior]
    )

    bloque_propuesto = int(
        mapa[estado_propuesto]
    )

    if bloque_anterior == bloque_propuesto:
        return ResultadoPaso(
            aceptado=False,
            delta_energia=0.0,
            estado_anterior=estado_anterior,
            estado_nuevo=estado_anterior,
            bloqueado_por_alianza=True,
        )

    energia_anterior = energia_local(
        lattice=lattice,
        i=i,
        j=j,
        estado=estado_anterior,
        matriz_interaccion=matriz_interaccion,
        campo=campo,
    )

    energia_propuesta = energia_local(
        lattice=lattice,
        i=i,
        j=j,
        estado=estado_propuesto,
        matriz_interaccion=matriz_interaccion,
        campo=campo,
    )

    presion_anterior = presion_bloque_local(
        lattice=lattice,
        i=i,
        j=j,
        estado=estado_anterior,
        mapa_bloques=mapa,
    )

    presion_propuesta = presion_bloque_local(
        lattice=lattice,
        i=i,
        j=j,
        estado=estado_propuesto,
        mapa_bloques=mapa,
    )

    delta_energia_actores = (
        energia_propuesta
        - energia_anterior
    )

    delta_energia_presion = (
        peso_presion_coalicion
        * (
            presion_anterior
            - presion_propuesta
        )
    )

    delta_energia = (
        delta_energia_actores
        + delta_energia_presion
    )

    aceptar = delta_energia <= 0.0

    if (
        not aceptar
        and temperatura > 0.0
    ):
        probabilidad = np.exp(
            -delta_energia / temperatura
        )

        aceptar = bool(
            rng.random() < probabilidad
        )

    if aceptar:
        lattice[i, j] = estado_propuesto

        return ResultadoPaso(
            aceptado=True,
            delta_energia=float(
                delta_energia
            ),
            estado_anterior=estado_anterior,
            estado_nuevo=estado_propuesto,
            presion_anterior=presion_anterior,
            presion_propuesta=presion_propuesta,
        )

    return ResultadoPaso(
        aceptado=False,
        delta_energia=float(
            delta_energia
        ),
        estado_anterior=estado_anterior,
        estado_nuevo=estado_anterior,
        presion_anterior=presion_anterior,
        presion_propuesta=presion_propuesta,
    )


def ejecutar_intentos(
    lattice: np.ndarray,
    numero_intentos: int,
    temperatura: float,
    matriz_interaccion: np.ndarray,
    rng: np.random.Generator,
    campo: np.ndarray | None = None,
    mapa_bloques: np.ndarray | None = None,
    peso_presion_coalicion: float = 1.0,
) -> float:
    """Ejecuta varios intentos de Metropolis."""
    if numero_intentos < 1:
        raise ValueError(
            "El número de intentos debe ser mayor que cero."
        )

    aceptados = 0

    for _ in range(numero_intentos):
        resultado = paso_metropolis(
            lattice=lattice,
            temperatura=temperatura,
            matriz_interaccion=matriz_interaccion,
            rng=rng,
            campo=campo,
            mapa_bloques=mapa_bloques,
            peso_presion_coalicion=(
                peso_presion_coalicion
            ),
        )

        aceptados += int(
            resultado.aceptado
        )

    return aceptados / numero_intentos


def ejecutar_barrido_monte_carlo(
    lattice: np.ndarray,
    temperatura: float,
    matriz_interaccion: np.ndarray,
    rng: np.random.Generator,
    campo: np.ndarray | None = None,
    mapa_bloques: np.ndarray | None = None,
    peso_presion_coalicion: float = 1.0,
) -> float:
    """Ejecuta N² intentos de actualización."""
    return ejecutar_intentos(
        lattice=lattice,
        numero_intentos=int(
            lattice.size
        ),
        temperatura=temperatura,
        matriz_interaccion=matriz_interaccion,
        rng=rng,
        campo=campo,
        mapa_bloques=mapa_bloques,
        peso_presion_coalicion=(
            peso_presion_coalicion
        ),
    )


def redistribuir_territorio_coalicion(
    lattice: np.ndarray,
    coalicion: set[int],
    rng: np.random.Generator,
    umbral_diferencia: float = 0.20,
    tasa_transferencia: float = 0.002,
) -> ResultadoRedistribucion:
    """
    Transfiere gradualmente territorio del aliado más fuerte
    al aliado más débil.

    La transferencia solo utiliza celdas del donante situadas
    junto al territorio del receptor. Esto mantiene continuidad
    geográfica y evita crear enclaves aleatorios.

    Cada celda transferida reduce la diferencia territorial entre
    ambos actores en 2 / N².
    """
    if not 0.0 <= umbral_diferencia <= 1.0:
        raise ValueError(
            "El umbral debe estar entre 0 y 1."
        )

    if not 0.0 <= tasa_transferencia <= 1.0:
        raise ValueError(
            "La tasa de transferencia debe estar entre 0 y 1."
        )

    if len(coalicion) < 2:
        return ResultadoRedistribucion(
            transferencias=0,
            actor_donante=None,
            actor_receptor=None,
            diferencia_inicial=0.0,
            diferencia_final=0.0,
        )

    actores = sorted(
        coalicion
    )

    conteos = {
        actor: int(
            np.count_nonzero(
                lattice == actor
            )
        )
        for actor in actores
    }

    actor_donante = max(
        actores,
        key=lambda actor: conteos[actor],
    )

    actor_receptor = min(
        actores,
        key=lambda actor: conteos[actor],
    )

    total = int(
        lattice.size
    )

    proporcion_donante = (
        conteos[actor_donante]
        / total
    )

    proporcion_receptor = (
        conteos[actor_receptor]
        / total
    )

    diferencia_inicial = (
        proporcion_donante
        - proporcion_receptor
    )

    if (
        diferencia_inicial
        <= umbral_diferencia
        or tasa_transferencia <= 0.0
    ):
        return ResultadoRedistribucion(
            transferencias=0,
            actor_donante=actor_donante,
            actor_receptor=actor_receptor,
            diferencia_inicial=(
                diferencia_inicial
            ),
            diferencia_final=(
                diferencia_inicial
            ),
        )

    exceso = (
        diferencia_inicial
        - umbral_diferencia
    )

    # Cada celda cedida disminuye la diferencia en dos celdas:
    # una menos para el fuerte y una más para el débil.
    transferencias_necesarias = int(
        np.ceil(
            exceso
            * total
            / 2.0
        )
    )

    limite_por_tasa = max(
        1,
        int(
            np.ceil(
                tasa_transferencia
                * total
            )
        ),
    )

    numero_objetivo = min(
        transferencias_necesarias,
        limite_por_tasa,
    )

    filas, columnas = lattice.shape
    candidatos = []

    for i in range(filas):
        for j in range(columnas):
            if int(
                lattice[i, j]
            ) != actor_donante:
                continue

            vecinos_receptor = 0
            vecinos_donante = 0

            for di, dj in VECINOS_VON_NEUMANN:
                vecino_i = (
                    i + di
                ) % filas

                vecino_j = (
                    j + dj
                ) % columnas

                estado_vecino = int(
                    lattice[
                        vecino_i,
                        vecino_j,
                    ]
                )

                if estado_vecino == actor_receptor:
                    vecinos_receptor += 1

                if estado_vecino == actor_donante:
                    vecinos_donante += 1

            if vecinos_receptor > 0:
                candidatos.append(
                    (
                        -vecinos_receptor,
                        vecinos_donante,
                        float(rng.random()),
                        i,
                        j,
                    )
                )

    if not candidatos:
        return ResultadoRedistribucion(
            transferencias=0,
            actor_donante=actor_donante,
            actor_receptor=actor_receptor,
            diferencia_inicial=(
                diferencia_inicial
            ),
            diferencia_final=(
                diferencia_inicial
            ),
        )

    # Primero se transfieren las celdas más integradas
    # en la frontera del receptor.
    candidatos.sort()

    seleccionados = candidatos[
        :numero_objetivo
    ]

    for _, _, _, i, j in seleccionados:
        lattice[i, j] = actor_receptor

    transferencias = len(
        seleccionados
    )

    diferencia_final = max(
        0.0,
        diferencia_inicial
        - (
            2.0
            * transferencias
            / total
        ),
    )

    return ResultadoRedistribucion(
        transferencias=transferencias,
        actor_donante=actor_donante,
        actor_receptor=actor_receptor,
        diferencia_inicial=(
            diferencia_inicial
        ),
        diferencia_final=(
            diferencia_final
        ),
    )


def calcular_energia_total(
    lattice: np.ndarray,
    matriz_interaccion: np.ndarray,
    campo: np.ndarray | None = None,
    mapa_bloques: np.ndarray | None = None,
    peso_presion_coalicion: float = 1.0,
) -> float:
    """Calcula la energía total del sistema."""
    mapa = obtener_mapa_bloques(
        matriz_interaccion,
        mapa_bloques,
    )

    filas, columnas = lattice.shape
    energia = 0.0

    enlaces = (
        (1, 0),
        (0, 1),
    )

    for i in range(filas):
        for j in range(columnas):
            estado = int(
                lattice[i, j]
            )

            for di, dj in enlaces:
                vecino_i = (
                    i + di
                ) % filas

                vecino_j = (
                    j + dj
                ) % columnas

                estado_vecino = int(
                    lattice[
                        vecino_i,
                        vecino_j,
                    ]
                )

                energia -= float(
                    matriz_interaccion[
                        estado,
                        estado_vecino,
                    ]
                )

                if (
                    mapa[estado]
                    == mapa[estado_vecino]
                ):
                    energia -= float(
                        peso_presion_coalicion
                    )

            energia -= valor_campo(
                campo,
                i,
                j,
                estado,
            )

    return energia
