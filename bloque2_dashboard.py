import pandas as pd
import plotly.express as px
import streamlit as st

ORDEN_RONDAS = ["Group Stage", "Round of 32", "Round of 16",
                "Quarter-finals", "Semi-finals", "Third-place match", "Final"]
COLORES_EVENTO = {"Yellow Card": "gold",
                 "Red Card": "red",
                 "Goal": "green",
                 "Assist": "blue",
                 "VAR Review": "pink",
                 "Penalty Shootout Goal": "yellow",
                 "Penalty Shootout Miss": "grey"
                 }

def cargar_datos():
    partidos = pd.read_excel("partidosWC26.xlsx")
    eventos = pd.read_excel("eventosWC26.xlsx")
    jugadores = pd.read_excel("jugadoresWC2026.xlsx")
    return partidos, eventos, jugadores

def ejercicio_1(partidos,eventos):
    st.subheader("1. Eventos de un partido")
    partidos["etiqueta"] = (partidos["seleccion_local"] + " "
                        + partidos["marcador_local"].astype(str) + "-"
                        + partidos["marcador_visitante"].astype(str) + " "
                        + partidos["seleccion_visitante"] + " ("
                        + partidos["ronda"] + ")")
    elegido = st.selectbox("Elige un partido", partidos["etiqueta"])
    mask = partidos["etiqueta"] == elegido
    partido = partidos[mask].iloc[0]
    local = partido["seleccion_local"]
    visitante = partido["seleccion_visitante"]
    ev = eventos[eventos["index_partido"] == partido["index_partido"]]
    ev["lado"] = (ev["seleccion_evento"] == local).map({True: 1, False: -1}).copy()
    fig = px.bar(ev, x="minuto_evento", y="lado", color="tipo_evento",
             color_discrete_map=COLORES_EVENTO,
             hover_data={"nombre_jugador": True, "seleccion_evento": True, "lado": False}
,
             title=elegido,
             labels={"tipo_evento": "Tipo de evento", 
                     "minuto_evento": "Minuto",
                       "nombre_jugador": "Jugador", 
                       "seleccion_evento": "Selección"})
    fig.update_traces(width=1)
    fig.update_xaxes(range=[0, 122])
    fig.add_vline(x=45, line_dash="dash", annotation_text="Descanso")
    fig.add_vline(x=90, line_dash="dash", annotation_text="90'")
    fig.add_hline(y=0)
    fig.update_yaxes(showticklabels=False, title=f"↓ {visitante}   |   {local} ↑")

    st.plotly_chart(fig)

def main():
    partidos, eventos, jugadores = cargar_datos()
    tab1, tab2, tab3 = st.tabs(["Análisis 1: Ventanas de partido", "Análisis 2: Jugadores", "Análisis 3: Árbitros"])
    with tab1:
        ejercicio_1(partidos, eventos)
        # ejercicio_2(partidos, eventos)
        # ejercicio_3(partidos, eventos)

if __name__ == "__main__":
    main()