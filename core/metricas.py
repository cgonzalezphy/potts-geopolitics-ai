from __future__ import annotations

from collections import deque

import numpy as np

from core.modelo_potts import calcular_energia_total


VECINOS = (
    (-1, 0),
    (1, 0),
    (0, -1),
    (0, 1),
)


def contar_estados(
    lattice: np.ndarray,
    numero_actores: int,
) -> np.ndarray:
    """Cuenta las celdas ocupadas por cada actor."""
    return np.bincount(
        lattice.ravel(),
        minlength=numero_actores,
    )


def calcular_proporciones(
    lattice: np.ndarray,
    numero_actores: int,
) -> np.ndarray:
    """Calcula la proporción territorial de cada actor."""
    conteos = contar_estados(
        lattice,
        numero_actores,
    )

    return conteos / lattice.size


def calcular_porcentajes(
    lattice: np.ndarray,
    numero_actores: int,
) -> np.ndarray:
    """Calcula el porcentaje territorial de cada actor."""
    return (
        calcular_proporciones(
            lattice,
            numero_actores,
        )
        * 100.0
    )


def entropia_shannon(
    lattice: np.ndarray,
    numero_actores: int,
) -> float:
    """Calcula la entropía de Shannon territorial."""
    proporciones = calcular_proporciones(
        lattice,
        numero_actores,
    )

    proporciones_positivas = proporciones[
        proporciones > 0
    ]

    return float(
        -np.sum(
            proporciones_positivas
            * np.log(proporciones_positivas)
        )
    )


def entropia_normalizada(
    lattice: np.ndarray,
    numero_actores: int,
) -> float:
    """Calcula la entropía normalizada en el intervalo [0, 1]."""
    if numero_actores <= 1:
        return 0.0

    return float(
        entropia_shannon(
            lattice,
            numero_actores,
        )
        / np.log(numero_actores)
    )


def densidad_fronteras(
    lattice: np.ndarray,
) -> float:
    """Calcula la proporción de enlaces entre actores distintos."""
    diferencias_derecha = (
        lattice
        != np.roll(
            lattice,
            shift=-1,
            axis=1,
        )
    )

    diferencias_abajo = (
        lattice
        != np.roll(
            lattice,
            shift=-1,
            axis=0,
        )
    )

    fronteras = (
        np.count_nonzero(
            diferencias_derecha
        )
        + np.count_nonzero(
            diferencias_abajo
        )
    )

    return float(
        fronteras
        / (2 * lattice.size)
    )


def densidad_fronteras_hostiles(
    lattice: np.ndarray,
    mapa_bloques: np.ndarray,
) -> float:
    """
    Calcula únicamente las fronteras entre bloques rivales.

    Las fronteras Rojo-Amarillo no se consideran hostiles si
    ambos pertenecen a la misma coalición.
    """
    bloques = mapa_bloques[
        lattice
    ]

    diferencias_derecha = (
        bloques
        != np.roll(
            bloques,
            shift=-1,
            axis=1,
        )
    )

    diferencias_abajo = (
        bloques
        != np.roll(
            bloques,
            shift=-1,
            axis=0,
        )
    )

    fronteras = (
        np.count_nonzero(
            diferencias_derecha
        )
        + np.count_nonzero(
            diferencias_abajo
        )
    )

    return float(
        fronteras
        / (2 * lattice.size)
    )


def componentes_conexas_actor(
    lattice: np.ndarray,
    actor: int,
) -> list[int]:
    """Obtiene los tamaños de las regiones conexas de un actor."""
    filas, columnas = lattice.shape

    visitado = np.zeros(
        lattice.shape,
        dtype=bool,
    )

    tamanos: list[int] = []

    for i in range(filas):
        for j in range(columnas):
            if visitado[i, j]:
                continue

            if int(lattice[i, j]) != actor:
                continue

            cola = deque(
                [(i, j)]
            )

            visitado[i, j] = True
            tamano = 0

            while cola:
                actual_i, actual_j = cola.popleft()
                tamano += 1

                for di, dj in VECINOS:
                    vecino_i = (
                        actual_i + di
                    ) % filas

                    vecino_j = (
                        actual_j + dj
                    ) % columnas

                    if visitado[vecino_i, vecino_j]:
                        continue

                    if int(
                        lattice[vecino_i, vecino_j]
                    ) != actor:
                        continue

                    visitado[vecino_i, vecino_j] = True

                    cola.append(
                        (vecino_i, vecino_j)
                    )

            tamanos.append(
                tamano
            )

    return tamanos


def numero_componentes_por_actor(
    lattice: np.ndarray,
    numero_actores: int,
) -> np.ndarray:
    """Calcula el número de regiones separadas de cada actor."""
    return np.array(
        [
            len(
                componentes_conexas_actor(
                    lattice,
                    actor,
                )
            )
            for actor in range(numero_actores)
        ],
        dtype=int,
    )


def mayor_componente_por_actor(
    lattice: np.ndarray,
    numero_actores: int,
) -> np.ndarray:
    """Devuelve el tamaño de la mayor región de cada actor."""
    resultados = np.zeros(
        numero_actores,
        dtype=int,
    )

    for actor in range(numero_actores):
        componentes = componentes_conexas_actor(
            lattice,
            actor,
        )

        if componentes:
            resultados[actor] = max(
                componentes
            )

    return resultados


def indice_fragmentacion(
    lattice: np.ndarray,
    numero_actores: int,
) -> float:
    """Calcula el índice global de fragmentación territorial."""
    conteos = contar_estados(
        lattice,
        numero_actores,
    )

    mayores = mayor_componente_por_actor(
        lattice,
        numero_actores,
    )

    fragmentacion = 0.0

    for actor in range(numero_actores):
        if conteos[actor] == 0:
            continue

        proporcion_actor = (
            conteos[actor]
            / lattice.size
        )

        cohesion_actor = (
            mayores[actor]
            / conteos[actor]
        )

        fragmentacion += (
            proporcion_actor
            * (1.0 - cohesion_actor)
        )

    return float(
        fragmentacion
    )


def indice_dominio(
    lattice: np.ndarray,
    numero_actores: int,
) -> float:
    """Calcula el parámetro de orden territorial."""
    proporciones = calcular_proporciones(
        lattice,
        numero_actores,
    )

    proporcion_maxima = float(
        np.max(proporciones)
    )

    if numero_actores <= 1:
        return 1.0

    return float(
        (
            numero_actores
            * proporcion_maxima
            - 1.0
        )
        / (
            numero_actores
            - 1.0
        )
    )


def actor_dominante(
    lattice: np.ndarray,
    numero_actores: int,
) -> tuple[int, float]:
    """Devuelve el actor dominante y su porcentaje."""
    porcentajes = calcular_porcentajes(
        lattice,
        numero_actores,
    )

    indice = int(
        np.argmax(porcentajes)
    )

    return (
        indice,
        float(porcentajes[indice]),
    )


def calcular_metricas(
    lattice: np.ndarray,
    numero_actores: int,
    matriz_interaccion: np.ndarray | None = None,
    campo: np.ndarray | None = None,
    mapa_bloques: np.ndarray | None = None,
    peso_presion_coalicion: float = 1.0,
) -> dict[str, object]:
    """Calcula conjuntamente las métricas principales."""
    porcentajes = calcular_porcentajes(
        lattice,
        numero_actores,
    )

    componentes = numero_componentes_por_actor(
        lattice,
        numero_actores,
    )

    mayores = mayor_componente_por_actor(
        lattice,
        numero_actores,
    )

    dominante, porcentaje_dominante = actor_dominante(
        lattice,
        numero_actores,
    )

    resultados: dict[str, object] = {
        "porcentajes": porcentajes,
        "entropia": entropia_shannon(
            lattice,
            numero_actores,
        ),
        "entropia_normalizada": entropia_normalizada(
            lattice,
            numero_actores,
        ),
        "densidad_fronteras": densidad_fronteras(
            lattice,
        ),
        "fragmentacion": indice_fragmentacion(
            lattice,
            numero_actores,
        ),
        "indice_dominio": indice_dominio(
            lattice,
            numero_actores,
        ),
        "componentes": componentes,
        "mayores_componentes": mayores,
        "actor_dominante": dominante,
        "porcentaje_dominante": porcentaje_dominante,
    }

    if mapa_bloques is not None:
        resultados["densidad_fronteras_hostiles"] = (
            densidad_fronteras_hostiles(
                lattice,
                mapa_bloques,
            )
        )

    if matriz_interaccion is not None:
        energia = calcular_energia_total(
            lattice=lattice,
            matriz_interaccion=matriz_interaccion,
            campo=campo,
            mapa_bloques=mapa_bloques,
            peso_presion_coalicion=peso_presion_coalicion,
        )

        resultados["energia_total"] = energia
        resultados["energia_por_celda"] = (
            energia / lattice.size
        )

    return resultados
