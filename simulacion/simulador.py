from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock

import numpy as np

from core.interacciones import (
    construir_mapa_bloques,
    construir_matriz_interaccion,
)
from core.metricas import calcular_metricas
from core.modelo_potts import (
    ResultadoRedistribucion,
    crear_lattice_con_proporciones,
    ejecutar_intentos,
    redistribuir_territorio_coalicion,
)


@dataclass(slots=True)
class ConfiguracionSimulacion:
    """Parámetros de una simulación."""

    actores: list[str]
    proporciones: list[float]
    coaliciones: list[set[int]]

    tamano: int = 50
    temperatura: float = 1.0
    semilla: int = 2026

    cohesion_interna: float = 1.0
    cooperacion_aliados: float = 0.55
    hostilidad: float = -0.65

    peso_presion_coalicion: float = 1.0

    redistribucion_activa: bool = True
    umbral_diferencia_coalicion: float = 0.20
    tasa_transferencia_coalicion: float = 0.002

    campo: np.ndarray | None = None


@dataclass
class SimuladorPotts:
    """Motor del modelo de Potts geopolítico."""

    configuracion: ConfiguracionSimulacion

    lattice: np.ndarray = field(
        init=False
    )

    matriz_interaccion: np.ndarray = field(
        init=False
    )

    mapa_bloques: np.ndarray = field(
        init=False
    )

    rng: np.random.Generator = field(
        init=False
    )

    numero_intentos: int = field(
        default=0,
        init=False,
    )

    numero_barridos: float = field(
        default=0.0,
        init=False,
    )

    transferencias_acumuladas: int = field(
        default=0,
        init=False,
    )

    transferencias_ultimo_barrido: int = field(
        default=0,
        init=False,
    )

    historial: list[dict[str, object]] = field(
        default_factory=list,
        init=False,
    )

    ultimo_evento_redistribucion: list[
        dict[str, object]
    ] = field(
        default_factory=list,
        init=False,
    )

    lock: RLock = field(
        default_factory=RLock,
        init=False,
        repr=False,
    )

    def __post_init__(self) -> None:
        self._validar_configuracion()
        self.reiniciar()

    @property
    def numero_actores(self) -> int:
        return len(
            self.configuracion.actores
        )

    def _validar_coaliciones(
        self,
        coaliciones: list[set[int]],
    ) -> None:
        actores_asignados: set[int] = set()

        for coalicion in coaliciones:
            if len(coalicion) < 2:
                raise ValueError(
                    "Cada coalición debe contener "
                    "al menos dos actores."
                )

            for actor in coalicion:
                if (
                    actor < 0
                    or actor >= self.numero_actores
                ):
                    raise ValueError(
                        f"El índice de actor {actor} no es válido."
                    )

                if actor in actores_asignados:
                    raise ValueError(
                        "Un actor no puede pertenecer "
                        "a más de una coalición."
                    )

                actores_asignados.add(
                    actor
                )

    def _validar_configuracion(self) -> None:
        if len(
            self.configuracion.actores
        ) < 2:
            raise ValueError(
                "La simulación necesita al menos dos actores."
            )

        if len(
            set(self.configuracion.actores)
        ) != len(
            self.configuracion.actores
        ):
            raise ValueError(
                "Los nombres de los actores no pueden repetirse."
            )

        if len(
            self.configuracion.proporciones
        ) != len(
            self.configuracion.actores
        ):
            raise ValueError(
                "Debe indicarse una proporción por cada actor."
            )

        if self.configuracion.tamano < 2:
            raise ValueError(
                "El tamaño de la red debe ser al menos 2."
            )

        if self.configuracion.temperatura < 0:
            raise ValueError(
                "La temperatura no puede ser negativa."
            )

        if self.configuracion.peso_presion_coalicion < 0:
            raise ValueError(
                "El peso de presión no puede ser negativo."
            )

        if not 0.0 <= (
            self.configuracion.umbral_diferencia_coalicion
        ) <= 1.0:
            raise ValueError(
                "El umbral de diferencia debe estar entre 0 y 1."
            )

        if not 0.0 <= (
            self.configuracion.tasa_transferencia_coalicion
        ) <= 1.0:
            raise ValueError(
                "La tasa de transferencia debe estar entre 0 y 1."
            )

        self._validar_coaliciones(
            self.configuracion.coaliciones
        )

    def _crear_matriz_interaccion(
        self,
    ) -> np.ndarray:
        return construir_matriz_interaccion(
            numero_actores=self.numero_actores,
            coaliciones=self.configuracion.coaliciones,
            cohesion_interna=(
                self.configuracion.cohesion_interna
            ),
            cooperacion_aliados=(
                self.configuracion.cooperacion_aliados
            ),
            hostilidad=(
                self.configuracion.hostilidad
            ),
        )

    def _crear_mapa_bloques(
        self,
    ) -> np.ndarray:
        return construir_mapa_bloques(
            numero_actores=self.numero_actores,
            coaliciones=self.configuracion.coaliciones,
        )

    def reiniciar(
        self,
        semilla: int | None = None,
    ) -> None:
        """Reinicia la red y el historial."""
        with self.lock:
            if semilla is not None:
                self.configuracion.semilla = int(
                    semilla
                )

            self.rng = np.random.default_rng(
                self.configuracion.semilla
            )

            self.matriz_interaccion = (
                self._crear_matriz_interaccion()
            )

            self.mapa_bloques = (
                self._crear_mapa_bloques()
            )

            self.lattice = crear_lattice_con_proporciones(
                tamano=self.configuracion.tamano,
                numero_actores=self.numero_actores,
                proporciones=(
                    self.configuracion.proporciones
                ),
                rng=self.rng,
            )

            self.numero_intentos = 0
            self.numero_barridos = 0.0
            self.transferencias_acumuladas = 0
            self.transferencias_ultimo_barrido = 0
            self.ultimo_evento_redistribucion = []
            self.historial = []

            self.registrar_estado(
                tasa_aceptacion=0.0,
                transferencias_barrido=0,
                detalles_transferencia=[],
            )

    def ejecutar(
        self,
        intentos: int,
        registrar: bool = True,
    ) -> dict[str, object]:
        """
        Ejecuta intentos sin aplicar automáticamente
        redistribución intracoalicional.
        """
        if intentos < 1:
            raise ValueError(
                "El número de intentos debe ser mayor que cero."
            )

        with self.lock:
            tasa_aceptacion = ejecutar_intentos(
                lattice=self.lattice,
                numero_intentos=intentos,
                temperatura=(
                    self.configuracion.temperatura
                ),
                matriz_interaccion=(
                    self.matriz_interaccion
                ),
                rng=self.rng,
                campo=self.configuracion.campo,
                mapa_bloques=self.mapa_bloques,
                peso_presion_coalicion=(
                    self.configuracion.peso_presion_coalicion
                ),
            )

            self.numero_intentos += intentos

            self.numero_barridos = (
                self.numero_intentos
                / self.lattice.size
            )

            if registrar:
                return self.registrar_estado(
                    tasa_aceptacion=tasa_aceptacion,
                    transferencias_barrido=0,
                    detalles_transferencia=[],
                )

            metricas = self.obtener_metricas()
            metricas["tasa_aceptacion"] = (
                tasa_aceptacion
            )

            return metricas

    def _aplicar_redistribucion(
        self,
    ) -> list[ResultadoRedistribucion]:
        """
        Aplica la política de solidaridad a cada coalición.
        """
        if not self.configuracion.redistribucion_activa:
            return []

        resultados = []

        for coalicion in self.configuracion.coaliciones:
            resultado = redistribuir_territorio_coalicion(
                lattice=self.lattice,
                coalicion=coalicion,
                rng=self.rng,
                umbral_diferencia=(
                    self.configuracion
                    .umbral_diferencia_coalicion
                ),
                tasa_transferencia=(
                    self.configuracion
                    .tasa_transferencia_coalicion
                ),
            )

            resultados.append(
                resultado
            )

        return resultados

    def ejecutar_barridos(
        self,
        numero_barridos: int = 1,
        registrar_cada_barrido: bool = True,
    ) -> list[dict[str, object]]:
        """
        Ejecuta barridos Monte Carlo y, después de cada uno,
        aplica la política de redistribución.
        """
        if numero_barridos < 1:
            raise ValueError(
                "El número de barridos debe ser mayor que cero."
            )

        registros = []

        for _ in range(numero_barridos):
            with self.lock:
                tasa_aceptacion = ejecutar_intentos(
                    lattice=self.lattice,
                    numero_intentos=int(
                        self.lattice.size
                    ),
                    temperatura=(
                        self.configuracion.temperatura
                    ),
                    matriz_interaccion=(
                        self.matriz_interaccion
                    ),
                    rng=self.rng,
                    campo=self.configuracion.campo,
                    mapa_bloques=self.mapa_bloques,
                    peso_presion_coalicion=(
                        self.configuracion
                        .peso_presion_coalicion
                    ),
                )

                self.numero_intentos += int(
                    self.lattice.size
                )

                self.numero_barridos = (
                    self.numero_intentos
                    / self.lattice.size
                )

                resultados_transferencia = (
                    self._aplicar_redistribucion()
                )

                transferencias_barrido = sum(
                    resultado.transferencias
                    for resultado
                    in resultados_transferencia
                )

                self.transferencias_ultimo_barrido = (
                    transferencias_barrido
                )

                self.transferencias_acumuladas += (
                    transferencias_barrido
                )

                detalles = []

                for resultado in resultados_transferencia:
                    if resultado.actor_donante is None:
                        continue

                    detalles.append(
                        {
                            "transferencias": (
                                resultado.transferencias
                            ),
                            "actor_donante": (
                                resultado.actor_donante
                            ),
                            "actor_receptor": (
                                resultado.actor_receptor
                            ),
                            "diferencia_inicial": (
                                resultado.diferencia_inicial
                            ),
                            "diferencia_final": (
                                resultado.diferencia_final
                            ),
                        }
                    )

                self.ultimo_evento_redistribucion = (
                    detalles
                )

                if registrar_cada_barrido:
                    registro = self.registrar_estado(
                        tasa_aceptacion=(
                            tasa_aceptacion
                        ),
                        transferencias_barrido=(
                            transferencias_barrido
                        ),
                        detalles_transferencia=(
                            detalles
                        ),
                    )
                else:
                    registro = self.obtener_metricas()

                    registro["tasa_aceptacion"] = (
                        tasa_aceptacion
                    )

                    registro["transferencias_barrido"] = (
                        transferencias_barrido
                    )

                registros.append(
                    registro
                )

        return registros

    def obtener_metricas(
        self,
    ) -> dict[str, object]:
        """Devuelve las métricas actuales."""
        return calcular_metricas(
            lattice=self.lattice,
            numero_actores=self.numero_actores,
            matriz_interaccion=self.matriz_interaccion,
            campo=self.configuracion.campo,
            mapa_bloques=self.mapa_bloques,
            peso_presion_coalicion=(
                self.configuracion.peso_presion_coalicion
            ),
        )

    def registrar_estado(
        self,
        tasa_aceptacion: float,
        transferencias_barrido: int = 0,
        detalles_transferencia: list[
            dict[str, object]
        ] | None = None,
    ) -> dict[str, object]:
        """Registra una fotografía del sistema."""
        metricas = self.obtener_metricas()

        registro = {
            "intentos": self.numero_intentos,
            "barridos": self.numero_barridos,
            "temperatura": (
                self.configuracion.temperatura
            ),
            "tasa_aceptacion": float(
                tasa_aceptacion
            ),
            "transferencias_barrido": int(
                transferencias_barrido
            ),
            "transferencias_acumuladas": int(
                self.transferencias_acumuladas
            ),
            "detalles_transferencia": (
                detalles_transferencia or []
            ),
            **metricas,
        }

        self.historial.append(
            registro
        )

        return registro

    def cambiar_temperatura(
        self,
        temperatura: float,
    ) -> None:
        """Cambia la temperatura sin reiniciar."""
        if temperatura < 0:
            raise ValueError(
                "La temperatura no puede ser negativa."
            )

        with self.lock:
            self.configuracion.temperatura = float(
                temperatura
            )

    def cambiar_coaliciones(
        self,
        coaliciones: list[set[int]],
        registrar_evento: bool = True,
    ) -> dict[str, object] | None:
        """Cambia las coaliciones conservando la malla."""
        self._validar_coaliciones(
            coaliciones
        )

        with self.lock:
            self.configuracion.coaliciones = [
                set(coalicion)
                for coalicion in coaliciones
            ]

            self.matriz_interaccion = (
                self._crear_matriz_interaccion()
            )

            self.mapa_bloques = (
                self._crear_mapa_bloques()
            )

            if registrar_evento:
                return self.registrar_estado(
                    tasa_aceptacion=0.0,
                    transferencias_barrido=0,
                    detalles_transferencia=[],
                )

        return None

    def cambiar_politica_cohesion(
        self,
        activa: bool,
        umbral_diferencia: float,
        tasa_transferencia: float,
    ) -> None:
        """
        Modifica la política de redistribución sin reiniciar.
        """
        if not 0.0 <= umbral_diferencia <= 1.0:
            raise ValueError(
                "El umbral debe estar entre 0 y 1."
            )

        if not 0.0 <= tasa_transferencia <= 1.0:
            raise ValueError(
                "La tasa debe estar entre 0 y 1."
            )

        with self.lock:
            self.configuracion.redistribucion_activa = bool(
                activa
            )

            self.configuracion.umbral_diferencia_coalicion = float(
                umbral_diferencia
            )

            self.configuracion.tasa_transferencia_coalicion = float(
                tasa_transferencia
            )

    def obtener_lattice(
        self,
    ) -> np.ndarray:
        """Devuelve una copia segura de la red."""
        with self.lock:
            return self.lattice.copy()

    def obtener_historial(
        self,
    ) -> list[dict[str, object]]:
        """Devuelve una copia del historial."""
        with self.lock:
            return list(
                self.historial
            )

    def resumen(
        self,
    ) -> dict[str, object]:
        """Genera un resumen del estado actual."""
        metricas = self.obtener_metricas()

        indice_dominante = int(
            metricas["actor_dominante"]
        )

        return {
            "actores": list(
                self.configuracion.actores
            ),
            "tamano": self.configuracion.tamano,
            "temperatura": (
                self.configuracion.temperatura
            ),
            "semilla": self.configuracion.semilla,
            "intentos": self.numero_intentos,
            "barridos": self.numero_barridos,
            "actor_dominante": (
                self.configuracion.actores[
                    indice_dominante
                ]
            ),
            "porcentaje_dominante": (
                metricas["porcentaje_dominante"]
            ),
            "energia_por_celda": (
                metricas["energia_por_celda"]
            ),
            "entropia_normalizada": (
                metricas["entropia_normalizada"]
            ),
            "densidad_fronteras": (
                metricas["densidad_fronteras"]
            ),
            "densidad_fronteras_hostiles": (
                metricas.get(
                    "densidad_fronteras_hostiles",
                    metricas["densidad_fronteras"],
                )
            ),
            "fragmentacion": (
                metricas["fragmentacion"]
            ),
            "redistribucion_activa": (
                self.configuracion.redistribucion_activa
            ),
            "umbral_diferencia_coalicion": (
                self.configuracion
                .umbral_diferencia_coalicion
            ),
            "tasa_transferencia_coalicion": (
                self.configuracion
                .tasa_transferencia_coalicion
            ),
            "transferencias_ultimo_barrido": (
                self.transferencias_ultimo_barrido
            ),
            "transferencias_acumuladas": (
                self.transferencias_acumuladas
            ),
            "ultimo_evento_redistribucion": (
                list(
                    self.ultimo_evento_redistribucion
                )
            ),
        }
