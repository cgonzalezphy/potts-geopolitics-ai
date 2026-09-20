from __future__ import annotations

import re
from itertools import combinations

import numpy as np


def normalizar_nombre(nombre: str) -> str:
    """Normaliza el nombre de un actor para realizar comparaciones."""
    return nombre.strip().casefold()


def parsear_coaliciones(
    texto: str,
    actores: list[str],
) -> list[set[int]]:
    """
    Convierte una expresión como:

        {Rojo, Amarillo}, {Azul, Verde}

    en una lista de conjuntos con los índices de los actores.

    Un actor no puede aparecer simultáneamente en varias coaliciones.
    """
    if not texto or not texto.strip():
        return []

    indice_por_nombre = {
        normalizar_nombre(actor): indice
        for indice, actor in enumerate(actores)
    }

    bloques = re.findall(
        r"\{([^{}]+)\}",
        texto,
    )

    if not bloques:
        raise ValueError(
            "Las coaliciones deben escribirse entre llaves. "
            "Ejemplo: {Rojo, Amarillo}, {Azul, Verde}"
        )

    coaliciones: list[set[int]] = []
    actores_asignados: set[int] = set()

    for bloque in bloques:
        nombres = [
            nombre.strip()
            for nombre in bloque.split(",")
            if nombre.strip()
        ]

        indices: set[int] = set()

        for nombre in nombres:
            clave = normalizar_nombre(nombre)

            if clave not in indice_por_nombre:
                raise ValueError(
                    f"El actor '{nombre}' no está entre los actores activos: "
                    f"{', '.join(actores)}"
                )

            indice = indice_por_nombre[clave]

            if indice in actores_asignados:
                raise ValueError(
                    f"El actor '{actores[indice]}' aparece "
                    "en más de una coalición."
                )

            indices.add(indice)

        if len(indices) < 2:
            raise ValueError(
                "Cada coalición debe contener al menos dos actores."
            )

        coaliciones.append(indices)
        actores_asignados.update(indices)

    return coaliciones


def construir_mapa_bloques(
    numero_actores: int,
    coaliciones: list[set[int]] | None = None,
) -> np.ndarray:
    """
    Asigna a cada actor un identificador de bloque.

    Los actores que no pertenecen a una coalición forman bloques
    individuales. Los miembros de una misma coalición comparten
    identificador.

    Ejemplo:

        actores = [Rojo, Verde, Azul, Amarillo]
        coalición = {Rojo, Amarillo}

        mapa = [0, 1, 2, 0]
    """
    if numero_actores < 1:
        raise ValueError(
            "Debe existir al menos un actor."
        )

    mapa = np.arange(
        numero_actores,
        dtype=np.int16,
    )

    actores_asignados: set[int] = set()

    for coalicion in coaliciones or []:
        if len(coalicion) < 2:
            raise ValueError(
                "Cada coalición debe contener al menos dos actores."
            )

        identificador_bloque = min(coalicion)

        for actor in coalicion:
            if actor < 0 or actor >= numero_actores:
                raise ValueError(
                    f"El índice de actor {actor} no es válido."
                )

            if actor in actores_asignados:
                raise ValueError(
                    "Un actor no puede pertenecer "
                    "a más de una coalición."
                )

            actores_asignados.add(actor)
            mapa[actor] = identificador_bloque

    return mapa


def mismo_bloque(
    actor_a: int,
    actor_b: int,
    mapa_bloques: np.ndarray,
) -> bool:
    """Indica si dos actores pertenecen al mismo bloque."""
    return bool(
        mapa_bloques[actor_a]
        == mapa_bloques[actor_b]
    )


def construir_matriz_interaccion(
    numero_actores: int,
    coaliciones: list[set[int]] | None = None,
    cohesion_interna: float = 1.0,
    cooperacion_aliados: float = 0.55,
    hostilidad: float = -0.65,
) -> np.ndarray:
    """
    Construye la matriz simétrica de interacciones J.

    La presión militar o territorial de una coalición se calcula
    separadamente en el motor de Metropolis. Esta matriz representa
    la compatibilidad energética entre fronteras.

    Valores positivos:
        favorecen la proximidad.

    Valores negativos:
        penalizan la proximidad.
    """
    if numero_actores < 2:
        raise ValueError(
            "El modelo necesita al menos dos actores."
        )

    matriz = np.full(
        (numero_actores, numero_actores),
        hostilidad,
        dtype=float,
    )

    np.fill_diagonal(
        matriz,
        cohesion_interna,
    )

    for coalicion in coaliciones or []:
        for actor_a, actor_b in combinations(
            sorted(coalicion),
            2,
        ):
            matriz[actor_a, actor_b] = cooperacion_aliados
            matriz[actor_b, actor_a] = cooperacion_aliados

    return matriz


def describir_coaliciones(
    coaliciones: list[set[int]],
    actores: list[str],
) -> str:
    """Devuelve una descripción legible de las coaliciones."""
    if not coaliciones:
        return "Sin coaliciones activas"

    grupos = []

    for coalicion in coaliciones:
        nombres = [
            actores[indice]
            for indice in sorted(coalicion)
        ]

        grupos.append(
            "{" + ", ".join(nombres) + "}"
        )

    return " | ".join(grupos)
