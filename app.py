from __future__ import annotations

import os
from threading import RLock

import gradio as gr
import matplotlib
matplotlib.rcParams["svg.fonttype"] = "none"
import matplotlib.pyplot as plt

from config import (
    COHESION_INTERNA,
    COLORES_RGB,
    COOPERACION_ALIADOS,
    HOSTILIDAD_ENTRE_ACTORES,
    PESO_PRESION_COALICION,
    REDISTRIBUCION_ACTIVA,
    SEMILLA_PREDETERMINADA,
    TAMANO_RED_PREDETERMINADO,
    TASA_TRANSFERENCIA_COALICION,
    TEMPERATURA_PREDETERMINADA,
    UMBRAL_DIFERENCIA_COALICION,
)
from core.interacciones import (
    describir_coaliciones,
    parsear_coaliciones,
)
from core.territorio import (
    crear_grafico_energia,
    crear_grafico_metricas,
    crear_grafico_porcentajes,
    crear_mapa_territorial,
)
from simulacion.simulador import (
    ConfiguracionSimulacion,
    SimuladorPotts,
)


from casos_practicos import (
    crear_simulador_baja_temperatura,
    crear_simulador_frontera_ucrania,
    crear_simulador_region_critica_oriente_medio,
)


TODOS_LOS_ACTORES = [
    "Rojo",
    "Verde",
    "Azul",
    "Amarillo",
    "Negro",
    "Naranja",
    "Blanco",
]

COLORES_POR_ACTOR = {
    "Rojo": (216, 53, 102),
    "Verde": (61, 193, 132),
    "Azul": (61, 126, 211),
    "Amarillo": (232, 178, 44),
    "Negro": (43, 39, 53),
    "Naranja": (244, 135, 43),
    "Blanco": (222, 213, 239),
}


NUMERO_SALIDAS_COMPLETAS = 6


class ControlAplicacion:
    """Gestiona el simulador y la ejecución automática."""

    def __init__(self) -> None:
        self.lock = RLock()
        self.simulador: SimuladorPotts | None = None
        self.ejecutando = False
        self.barridos_por_tick = 1


control = ControlAplicacion()


def crear_simulador_predeterminado(
) -> SimuladorPotts:
    actores = [
        "Rojo",
        "Verde",
        "Azul",
    ]

    coaliciones = parsear_coaliciones(
        "{Rojo, Verde}",
        actores,
    )

    configuracion = ConfiguracionSimulacion(
        actores=actores,
        proporciones=[
            40,
            30,
            30,
        ],
        coaliciones=coaliciones,
        tamano=TAMANO_RED_PREDETERMINADO,
        temperatura=TEMPERATURA_PREDETERMINADA,
        semilla=SEMILLA_PREDETERMINADA,
        cohesion_interna=COHESION_INTERNA,
        cooperacion_aliados=COOPERACION_ALIADOS,
        hostilidad=HOSTILIDAD_ENTRE_ACTORES,
        peso_presion_coalicion=(
            PESO_PRESION_COALICION
        ),
        redistribucion_activa=(
            REDISTRIBUCION_ACTIVA
        ),
        umbral_diferencia_coalicion=(
            UMBRAL_DIFERENCIA_COALICION
        ),
        tasa_transferencia_coalicion=(
            TASA_TRANSFERENCIA_COALICION
        ),
    )

    return SimuladorPotts(
        configuracion=configuracion
    )


control.simulador = crear_simulador_predeterminado()


def obtener_proporciones_activas(
    actores: list[str],
    rojo: float,
    verde: float,
    azul: float,
    amarillo: float,
    negro: float,
    naranja: float,
    blanco: float,
) -> list[float]:
    mapa = {
        "Rojo": float(rojo),
        "Verde": float(verde),
        "Azul": float(azul),
        "Amarillo": float(amarillo),
        "Negro": float(negro),
        "Naranja": float(naranja),
        "Blanco": float(blanco),
    }

    proporciones = [
        mapa[actor]
        for actor in actores
    ]

    if sum(proporciones) <= 0:
        raise ValueError(
            "La suma de las proporciones activas "
            "debe ser mayor que cero."
        )

    return proporciones


def inicializar_simulacion(
    tamano: float,
    temperatura: float,
    semilla: float,
    actores: list[str],
    rojo: float,
    verde: float,
    azul: float,
    amarillo: float,
    negro: float,
    naranja: float,
    blanco: float,
    texto_coaliciones: str,
    cohesion: float,
    cooperacion: float,
    hostilidad: float,
    peso_presion: float,
    redistribucion_activa: bool,
    umbral_porcentaje: float,
    tasa_porcentaje: float,
    barridos_por_tick: float,
):
    try:
        actores = list(
            actores or []
        )

        if len(actores) < 2:
            raise ValueError(
                "Debes seleccionar al menos dos actores."
            )

        proporciones = obtener_proporciones_activas(
            actores=actores,
            rojo=rojo,
            verde=verde,
            azul=azul,
            amarillo=amarillo,
            negro=negro,
            naranja=naranja,
            blanco=blanco,
        )

        coaliciones = parsear_coaliciones(
            texto_coaliciones or "",
            actores,
        )

        configuracion = ConfiguracionSimulacion(
            actores=actores,
            proporciones=proporciones,
            coaliciones=coaliciones,
            tamano=int(tamano),
            temperatura=float(temperatura),
            semilla=int(semilla),
            cohesion_interna=float(cohesion),
            cooperacion_aliados=float(cooperacion),
            hostilidad=float(hostilidad),
            peso_presion_coalicion=float(
                peso_presion
            ),
            redistribucion_activa=bool(
                redistribucion_activa
            ),
            umbral_diferencia_coalicion=(
                float(umbral_porcentaje)
                / 100.0
            ),
            tasa_transferencia_coalicion=(
                float(tasa_porcentaje)
                / 100.0
            ),
        )

        simulador = SimuladorPotts(
            configuracion=configuracion
        )

        with control.lock:
            control.simulador = simulador
            control.ejecutando = False

            control.barridos_por_tick = max(
                1,
                int(barridos_por_tick),
            )

        return renderizar_estado(
            "✅ Simulación inicializada correctamente."
        )

    except Exception as error:
        return renderizar_estado(
            f"❌ No se pudo inicializar: {error}"
        )


def ejecutar_barridos_manual(
    numero_barridos: int,
):
    try:
        with control.lock:
            if control.simulador is None:
                raise RuntimeError(
                    "No existe una simulación inicializada."
                )

            control.simulador.ejecutar_barridos(
                numero_barridos=numero_barridos,
                registrar_cada_barrido=True,
            )

        return renderizar_estado(
            f"✅ Ejecutados {numero_barridos} barridos."
        )

    except Exception as error:
        return renderizar_estado(
            f"❌ Error durante la simulación: {error}"
        )


def iniciar_automatico(
    barridos_por_tick: float,
) -> str:
    with control.lock:
        if control.simulador is None:
            return (
                "❌ Debes inicializar primero la simulación."
            )

        control.barridos_por_tick = max(
            1,
            int(barridos_por_tick),
        )

        control.ejecutando = True

    return (
        "▶️ **Ejecución automática activada.** "
        f"{control.barridos_por_tick} barridos "
        "por actualización."
    )


def pausar_automatico() -> str:
    with control.lock:
        control.ejecutando = False

    return "⏸️ **Simulación pausada.**"


def actualizar_temperatura(
    temperatura: float,
) -> str:
    try:
        with control.lock:
            if control.simulador is None:
                raise RuntimeError(
                    "No existe una simulación inicializada."
                )

            control.simulador.cambiar_temperatura(
                float(temperatura)
            )

        return (
            "🌡️ Temperatura actualizada a "
            f"**{float(temperatura):.2f}**."
        )

    except Exception as error:
        return (
            "❌ No se pudo cambiar la temperatura: "
            f"{error}"
        )


def aplicar_coaliciones_sin_reiniciar(
    texto_coaliciones: str,
):
    try:
        with control.lock:
            if control.simulador is None:
                raise RuntimeError(
                    "No existe una simulación inicializada."
                )

            simulador = control.simulador

            actores_actuales = list(
                simulador.configuracion.actores
            )

            nuevas_coaliciones = parsear_coaliciones(
                texto_coaliciones or "",
                actores_actuales,
            )

            simulador.cambiar_coaliciones(
                nuevas_coaliciones,
                registrar_evento=True,
            )

            descripcion = describir_coaliciones(
                nuevas_coaliciones,
                actores_actuales,
            )

        return renderizar_estado(
            "🤝 Coaliciones modificadas sin reiniciar: "
            f"**{descripcion}**"
        )

    except Exception as error:
        return renderizar_estado(
            "❌ No se pudieron cambiar las coaliciones: "
            f"{error}"
        )


def aplicar_politica_cohesion_sin_reiniciar(
    activa: bool,
    umbral_porcentaje: float,
    tasa_porcentaje: float,
):
    try:
        with control.lock:
            if control.simulador is None:
                raise RuntimeError(
                    "No existe una simulación inicializada."
                )

            control.simulador.cambiar_politica_cohesion(
                activa=bool(activa),
                umbral_diferencia=(
                    float(umbral_porcentaje)
                    / 100.0
                ),
                tasa_transferencia=(
                    float(tasa_porcentaje)
                    / 100.0
                ),
            )

        estado = (
            "activada"
            if activa
            else "desactivada"
        )

        return renderizar_estado(
            "🔄 Política de cohesión "
            f"**{estado}**. "
            f"Umbral: {float(umbral_porcentaje):.1f} puntos. "
            f"Tasa: {float(tasa_porcentaje):.3f} % por barrido."
        )

    except Exception as error:
        return renderizar_estado(
            "❌ No se pudo modificar la política: "
            f"{error}"
        )


def cargar_caso_practico(
    nombre_caso: str,
):
    """
    Carga un escenario docente predeterminado y
    actualiza los controles generales de Gradio.
    """
    try:
        if (
            nombre_caso
            == "Baja temperatura — dominio estable"
        ):
            simulador = (
                crear_simulador_baja_temperatura(
                    tamano=50,
                    temperatura=0.10,
                    semilla=2026,
                    incluir_perturbacion=False,
                )
            )

            mensaje = (
                "🧊 **Caso: baja temperatura.**\n\n"
                "Dominio azul compacto rodeado por "
                "un dominio rojo. No hay coaliciones."
            )

            controles = (
                50,
                0.10,
                2026,
                [
                    "Rojo",
                    "Verde",
                    "Azul",
                ],
                84.00,
                0.00,
                16.00,
                0.00,
                0.00,
                0.00,
                0.00,
                "",
                1.50,
                0.00,
                -0.80,
                1.00,
                False,
                20.00,
                0.20,
                1,
            )

        elif (
            nombre_caso
            == "Frontera entre dominios — Ucrania"
        ):
            simulador = (
                crear_simulador_frontera_ucrania(
                    tamano=30,
                    temperatura=1.25,
                    semilla=2026,
                )
            )

            mensaje = (
                "🌍 **Caso: frontera entre dominios "
                "— Ucrania.**\n\n"
                "`Verde  Verde  Rojo`  \n"
                "`Verde  Azul   Rojo`  \n"
                "`Rojo   Rojo   Rojo`\n\n"
                "La celda azul representa al actor "
                "fronterizo. No hay coaliciones."
            )

            controles = (
                30,
                1.25,
                2026,
                [
                    "Rojo",
                    "Verde",
                    "Azul",
                ],
                55.56,
                33.33,
                11.11,
                0.00,
                0.00,
                0.00,
                0.00,
                "",
                1.00,
                0.00,
                -0.65,
                1.00,
                False,
                20.00,
                0.20,
                1,
            )

        elif (
            nombre_caso
            == "Región crítica multipolar — Oriente Medio"
        ):
            simulador = (
                crear_simulador_region_critica_oriente_medio(
                    tamano=30,
                    temperatura=1.75,
                    semilla=2026,
                )
            )

            mensaje = (
                "🧩 **Caso: región crítica multipolar "
                "— Oriente Medio.**\n\n"
                "`Rojo   Verde   Naranja`  \n"
                "`Negro  Azul    Blanco`  \n"
                "`Azul   Rojo    Verde`\n\n"
                "**Rojo:** Rusia / Irán.  \n"
                "**Verde:** EE. UU. / OTAN / Israel.  \n"
                "**Naranja:** Arabia Saudí / Turquía.  \n"
                "**Negro:** grupos no estatales.  \n"
                "**Blanco:** ONU y mediadores.  \n"
                "**Azul:** Estados fronterizos.\n\n"
                "No hay una mayoría absoluta alrededor "
                "del centro y la temperatura elevada "
                "favorece las fluctuaciones."
            )

            controles = (
                30,
                1.75,
                2026,
                [
                    "Rojo",
                    "Verde",
                    "Azul",
                    "Negro",
                    "Naranja",
                    "Blanco",
                ],
                22.22,
                22.22,
                22.22,
                0.00,
                11.11,
                11.11,
                11.11,
                "",
                1.00,
                0.00,
                -0.40,
                1.00,
                False,
                20.00,
                0.20,
                1,
            )

        else:
            raise ValueError(
                "Caso práctico no reconocido."
            )

        with control.lock:
            control.simulador = simulador
            control.ejecutando = False
            control.barridos_por_tick = 1

        salidas = renderizar_estado(
            mensaje
        )

        return (
            *salidas,
            *controles,
        )

    except Exception as error:
        salidas = renderizar_estado(
            "❌ No se pudo cargar el caso práctico: "
            f"{error}"
        )

        return (
            *salidas,
            *(
                gr.skip()
                for _ in range(20)
            ),
        )


def omitir_salidas_completas():
    return tuple(
        gr.skip()
        for _ in range(
            NUMERO_SALIDAS_COMPLETAS
        )
    )


def tick_automatico():
    with control.lock:
        if (
            not control.ejecutando
            or control.simulador is None
        ):
            return omitir_salidas_completas()

        control.simulador.ejecutar_barridos(
            numero_barridos=(
                control.barridos_por_tick
            ),
            registrar_cada_barrido=True,
        )

    return renderizar_estado(
        "▶️ Simulación automática en ejecución."
    )


def crear_descripcion_transferencia(
    simulador: SimuladorPotts,
) -> str:
    eventos = (
        simulador.ultimo_evento_redistribucion
    )

    if not eventos:
        return "Sin transferencias en el último barrido."

    lineas = []

    for evento in eventos:
        transferencias = int(
            evento["transferencias"]
        )

        if transferencias <= 0:
            continue

        donante = simulador.configuracion.actores[
            int(evento["actor_donante"])
        ]

        receptor = simulador.configuracion.actores[
            int(evento["actor_receptor"])
        ]

        lineas.append(
            f"{donante} → {receptor}: "
            f"{transferencias} celdas"
        )

    if not lineas:
        return "Sin transferencias en el último barrido."

    return "; ".join(
        lineas
    )


def crear_resumen_markdown(
    simulador: SimuladorPotts,
) -> str:
    resumen = simulador.resumen()
    metricas = simulador.obtener_metricas()

    actores = (
        simulador.configuracion.actores
    )

    porcentajes = metricas["porcentajes"]

    lineas_territorio = []

    for actor, porcentaje in zip(
        actores,
        porcentajes,
    ):
        lineas_territorio.append(
            f"| {actor} | "
            f"{float(porcentaje):.2f} % |"
        )

    tabla_territorio = "\n".join(
        [
            "| Actor | Territorio |",
            "|---|---:|",
            *lineas_territorio,
        ]
    )

    coaliciones = describir_coaliciones(
        simulador.configuracion.coaliciones,
        actores,
    )

    politica = (
        "Activada"
        if resumen["redistribucion_activa"]
        else "Desactivada"
    )

    descripcion_transferencia = (
        crear_descripcion_transferencia(
            simulador
        )
    )

    return f"""
### Estado cuantitativo

{tabla_territorio}

| Magnitud | Valor |
|---|---:|
| Barridos Monte Carlo | {float(resumen["barridos"]):.2f} |
| Intentos de actualización | {int(resumen["intentos"])} |
| Temperatura | {float(resumen["temperatura"]):.3f} |
| Actor dominante | {resumen["actor_dominante"]} |
| Dominio territorial | {float(resumen["porcentaje_dominante"]):.2f} % |
| Energía por celda | {float(resumen["energia_por_celda"]):.5f} |
| Entropía normalizada | {float(resumen["entropia_normalizada"]):.5f} |
| Densidad de fronteras | {float(resumen["densidad_fronteras"]):.5f} |
| Fronteras hostiles | {float(resumen["densidad_fronteras_hostiles"]):.5f} |
| Fragmentación | {float(resumen["fragmentacion"]):.5f} |
| Política de cohesión | {politica} |
| Diferencia máxima entre aliados | {100.0 * float(resumen["umbral_diferencia_coalicion"]):.2f} puntos |
| Tasa máxima de transferencia | {100.0 * float(resumen["tasa_transferencia_coalicion"]):.3f} % por barrido |
| Transferencias último barrido | {int(resumen["transferencias_ultimo_barrido"])} celdas |
| Transferencias acumuladas | {int(resumen["transferencias_acumuladas"])} celdas |

**Coaliciones activas:** {coaliciones}

**Última redistribución:** {descripcion_transferencia}
"""


def renderizar_estado(
    mensaje: str,
):
    with control.lock:
        simulador = control.simulador

        if simulador is None:
            return (
                None,
                None,
                None,
                None,
                "No existe una simulación inicializada.",
                mensaje,
            )

        plt.close(
            "all"
        )

        lattice = simulador.obtener_lattice()
        historial = simulador.obtener_historial()
        configuracion = simulador.configuracion

        colores_actores = {
            actor: COLORES_POR_ACTOR.get(
                actor,
                (128, 128, 128),
            )
            for actor
            in configuracion.actores
        }

        figura_mapa = crear_mapa_territorial(
            lattice=lattice,
            actores=configuracion.actores,
            colores_rgb=colores_actores,
            temperatura=configuracion.temperatura,
            barridos=simulador.numero_barridos,
            titulo="Mapa geopolítico",
        )

        figura_porcentajes = crear_grafico_porcentajes(
            historial=historial,
            actores=configuracion.actores,
            colores_rgb=colores_actores,
        )

        figura_metricas = crear_grafico_metricas(
            historial=historial,
        )

        figura_energia = crear_grafico_energia(
            historial=historial,
        )

        resumen = crear_resumen_markdown(
            simulador
        )

        estado_ejecucion = (
            "▶️ Automático"
            if control.ejecutando
            else "⏸️ Pausado"
        )

        estado = (
            f"{mensaje}\n\n"
            f"**Estado del motor:** "
            f"{estado_ejecucion}"
        )

        return (
            figura_mapa,
            figura_porcentajes,
            figura_metricas,
            figura_energia,
            resumen,
            estado,
        )


def cargar_aplicacion():
    return renderizar_estado(
        "✅ Simulador preparado."
    )


with gr.Blocks(
    title="Modelo de Potts geopolítico",
) as demo:

    gr.Markdown(
        """
# Modelo de Potts geopolítico

### Coaliciones, presión conjunta y solidaridad intracoalicional

Los miembros de una coalición no se conquistan entre sí,
suman su presión territorial frente a rivales y pueden aplicar
una política gradual de transferencia desde el aliado fuerte
hacia el aliado débil.

**Autor:** Carmelo González García  
**Universidad Europea Miguel de Cervantes**
"""
    )

    gr.Markdown(
        """
## Casos prácticos docentes

Selecciona un escenario predeterminado para cargar su
geometría, parámetros e interpretación física.
        """
    )

    with gr.Row():
        selector_caso = gr.Dropdown(
            choices=[
                "Baja temperatura — dominio estable",
                "Frontera entre dominios — Ucrania",
                "Región crítica multipolar — Oriente Medio",
            ],
            value=(
                "Baja temperatura — dominio estable"
            ),
            label="Caso práctico",
        )

        cargar_caso_btn = gr.Button(
            "📘 Cargar caso práctico",
            variant="primary",
        )

    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown(
                "## Configuración"
            )

            tamano = gr.Slider(
                minimum=20,
                maximum=150,
                value=TAMANO_RED_PREDETERMINADO,
                step=10,
                label="Tamaño de la red N × N",
            )

            temperatura = gr.Slider(
                minimum=0.0,
                maximum=5.0,
                value=TEMPERATURA_PREDETERMINADA,
                step=0.05,
                label="Temperatura",
            )

            semilla = gr.Number(
                value=SEMILLA_PREDETERMINADA,
                precision=0,
                label="Semilla aleatoria",
            )

            actores = gr.CheckboxGroup(
                choices=TODOS_LOS_ACTORES,
                value=[
                    "Rojo",
                    "Verde",
                    "Azul",
                ],
                label="Actores activos",
            )

            texto_coaliciones = gr.Textbox(
                value="{Rojo, Verde}",
                label="Coaliciones",
                placeholder=(
                    "{Rojo, Azul}, "
                    "{Verde, Amarillo}"
                ),
            )

            aplicar_coaliciones_btn = gr.Button(
                "🤝 Aplicar coaliciones sin reiniciar"
            )

        with gr.Column(scale=1):
            gr.Markdown(
                "## Proporciones iniciales"
            )

            proporcion_rojo = gr.Slider(
                0,
                100,
                value=40,
                step=1,
                label="% Rojo",
            )

            proporcion_verde = gr.Slider(
                0,
                100,
                value=30,
                step=1,
                label="% Verde",
            )

            proporcion_azul = gr.Slider(
                0,
                100,
                value=30,
                step=1,
                label="% Azul",
            )

            proporcion_amarillo = gr.Slider(
                0,
                100,
                value=0,
                step=1,
                label="% Amarillo",
            )

            proporcion_negro = gr.Slider(
                0,
                100,
                value=0,
                step=1,
                label="% Negro",
            )

            proporcion_naranja = gr.Slider(
                0,
                100,
                value=0,
                step=1,
                label="% Naranja",
            )

            proporcion_blanco = gr.Slider(
                0,
                100,
                value=0,
                step=1,
                label="% Blanco",
            )

        with gr.Column(scale=1):
            gr.Markdown(
                "## Interacciones"
            )

            cohesion = gr.Slider(
                minimum=-1.0,
                maximum=2.0,
                value=COHESION_INTERNA,
                step=0.05,
                label="Cohesión interna",
            )

            cooperacion = gr.Slider(
                minimum=-1.0,
                maximum=2.0,
                value=COOPERACION_ALIADOS,
                step=0.05,
                label="Cooperación entre aliados",
            )

            hostilidad = gr.Slider(
                minimum=-2.0,
                maximum=1.0,
                value=HOSTILIDAD_ENTRE_ACTORES,
                step=0.05,
                label="Interacción entre rivales",
            )

            peso_presion = gr.Slider(
                minimum=0.0,
                maximum=3.0,
                value=PESO_PRESION_COALICION,
                step=0.05,
                label="Peso de la presión de coalición",
            )

            barridos_por_tick = gr.Slider(
                minimum=1,
                maximum=20,
                value=1,
                step=1,
                label="Barridos por actualización",
            )

            inicializar_btn = gr.Button(
                "🔄 Inicializar / reiniciar",
                variant="primary",
            )

            aplicar_temperatura_btn = gr.Button(
                "🌡️ Aplicar temperatura sin reiniciar"
            )

    gr.Markdown(
        "## Política de solidaridad intracoalicional"
    )

    with gr.Row():
        redistribucion_activa = gr.Checkbox(
            value=REDISTRIBUCION_ACTIVA,
            label=(
                "Activar transferencias del aliado "
                "fuerte al débil"
            ),
        )

        umbral_porcentaje = gr.Slider(
            minimum=0.0,
            maximum=80.0,
            value=(
                100.0
                * UMBRAL_DIFERENCIA_COALICION
            ),
            step=1.0,
            label=(
                "Diferencia máxima tolerada "
                "entre aliados (puntos)"
            ),
        )

        tasa_porcentaje = gr.Slider(
            minimum=0.0,
            maximum=2.0,
            value=(
                100.0
                * TASA_TRANSFERENCIA_COALICION
            ),
            step=0.05,
            label=(
                "Transferencia máxima por barrido "
                "(% de la red)"
            ),
        )

        aplicar_politica_btn = gr.Button(
            "🔄 Aplicar política sin reiniciar"
        )

    with gr.Row():
        un_barrido_btn = gr.Button(
            "Ejecutar 1 barrido"
        )

        diez_barridos_btn = gr.Button(
            "Ejecutar 10 barridos"
        )

        cien_barridos_btn = gr.Button(
            "Ejecutar 100 barridos"
        )

        iniciar_btn = gr.Button(
            "▶️ Iniciar automático",
            variant="primary",
        )

        pausar_btn = gr.Button(
            "⏸️ Pausar"
        )

    estado_sistema = gr.Markdown(
        "Simulador preparado."
    )

    with gr.Row():
        mapa = gr.Plot(
            label="Mapa territorial",
            format="png",
        )

        grafico_porcentajes = gr.Plot(
            label="Control territorial",
            format="png",
        )

    with gr.Row():
        grafico_metricas = gr.Plot(
            label="Métricas normalizadas",
            format="png",
        )

        grafico_energia = gr.Plot(
            label="Energía y aceptación",
            format="png",
        )

    resumen = gr.Markdown()

    salidas_completas = [
        mapa,
        grafico_porcentajes,
        grafico_metricas,
        grafico_energia,
        resumen,
        estado_sistema,
    ]

    entradas_inicializacion = [
        tamano,
        temperatura,
        semilla,
        actores,
        proporcion_rojo,
        proporcion_verde,
        proporcion_azul,
        proporcion_amarillo,
        proporcion_negro,
        proporcion_naranja,
        proporcion_blanco,
        texto_coaliciones,
        cohesion,
        cooperacion,
        hostilidad,
        peso_presion,
        redistribucion_activa,
        umbral_porcentaje,
        tasa_porcentaje,
        barridos_por_tick,
    ]

    cargar_caso_btn.click(
        fn=cargar_caso_practico,
        inputs=[
            selector_caso,
        ],
        outputs=(
            salidas_completas
            + entradas_inicializacion
        ),
        show_progress="minimal",
    )

    inicializar_btn.click(
        fn=inicializar_simulacion,
        inputs=entradas_inicializacion,
        outputs=salidas_completas,
        show_progress="minimal",
    )

    aplicar_coaliciones_btn.click(
        fn=aplicar_coaliciones_sin_reiniciar,
        inputs=[
            texto_coaliciones
        ],
        outputs=salidas_completas,
        show_progress="minimal",
    )

    aplicar_politica_btn.click(
        fn=aplicar_politica_cohesion_sin_reiniciar,
        inputs=[
            redistribucion_activa,
            umbral_porcentaje,
            tasa_porcentaje,
        ],
        outputs=salidas_completas,
        show_progress="minimal",
    )

    un_barrido_btn.click(
        fn=lambda: ejecutar_barridos_manual(1),
        inputs=[],
        outputs=salidas_completas,
        show_progress="minimal",
    )

    diez_barridos_btn.click(
        fn=lambda: ejecutar_barridos_manual(10),
        inputs=[],
        outputs=salidas_completas,
        show_progress="minimal",
    )

    cien_barridos_btn.click(
        fn=lambda: ejecutar_barridos_manual(100),
        inputs=[],
        outputs=salidas_completas,
        show_progress="minimal",
    )

    iniciar_btn.click(
        fn=iniciar_automatico,
        inputs=[
            barridos_por_tick
        ],
        outputs=[
            estado_sistema
        ],
        show_progress="hidden",
    )

    pausar_btn.click(
        fn=pausar_automatico,
        inputs=[],
        outputs=[
            estado_sistema
        ],
        show_progress="hidden",
    )

    aplicar_temperatura_btn.click(
        fn=actualizar_temperatura,
        inputs=[
            temperatura
        ],
        outputs=[
            estado_sistema
        ],
        show_progress="hidden",
    )

    timer = gr.Timer(
        value=1.0,
        active=True,
    )

    timer.tick(
        fn=tick_automatico,
        inputs=[],
        outputs=salidas_completas,
        show_progress="hidden",
        queue=False,
    )

    demo.load(
        fn=cargar_aplicacion,
        inputs=[],
        outputs=salidas_completas,
        show_progress="hidden",
    )


demo.queue(
    default_concurrency_limit=1
)


if __name__ == "__main__":
    server_name = os.getenv(
        "POTTS_SERVER_NAME",
        "127.0.0.1",
    )

    server_port = int(
        os.getenv(
            "POTTS_SERVER_PORT",
            "7860",
        )
    )

    root_path = os.getenv(
        "POTTS_ROOT_PATH",
        "",
    ).strip()

    parametros = {
        "server_name": server_name,
        "server_port": server_port,
        "show_error": True,
    }

    if root_path:
        parametros["root_path"] = root_path

    demo.launch(
        **parametros
    )
