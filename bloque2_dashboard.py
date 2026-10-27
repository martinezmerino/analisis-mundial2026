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
    ev = eventos[eventos["index_partido"] == partido["index_partido"]].copy()
    ev["lado"] = (ev["seleccion_evento"] == local).map({True: 1, False: -1})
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

def ejercicio_2(partidos,eventos):
    st.subheader("2. Densidad de eventos a lo largo del partido")
    df = eventos.merge(partidos[["index_partido", "ronda", "prorroga"]], on="index_partido")
    df = df[~df["tipo_evento"].str.startswith("Penalty Shootout")]
    col1, col2 = st.columns(2)
    with col1:
        opciones_tipo = sorted(df["tipo_evento"].unique())
        tipos = st.multiselect("Tipo de evento", opciones_tipo, default=opciones_tipo, key="tipos_ej2")
    with col2:
        rondas = st.multiselect("Selecciona la ronda",ORDEN_RONDAS,default=ORDEN_RONDAS,key="rondas_ej2")
    df = df[df["tipo_evento"].isin(tipos) & df["ronda"].isin(rondas)]
    if df.empty:
        st.warning("No hay eventos con esos filtros")
        return
    etiquetas = [f"{i+1}-{i+5}" for i in range(0, 120, 5)]
    tramo = pd.cut(df["minuto_evento"], bins=range(0, 121, 5), labels=etiquetas)
    conteos = tramo.value_counts(sort=False)
    fig = px.imshow([conteos.values], x=list(conteos.index), y=["Eventos"],
                    text_auto=True, aspect="auto", color_continuous_scale="YlOrRd",
                    labels={"x": "Minuto", "color": "Nº eventos"})
    fig.update_layout(height=250)
    st.plotly_chart(fig)

    # Clasificamos cada evento en su periodo de juego
    minuto = df["minuto_evento"]
    primera = minuto <= 45
    segunda = ((minuto > 45) & (minuto <= 90)) | ((minuto > 90) & (df["prorroga"] == "NO"))
    prorroga = (minuto > 90) & (df["prorroga"] == "SI")

    # Partidos jugados en las rondas seleccionadas (para normalizar)
    partidos_sel = partidos[partidos["ronda"].isin(rondas)]
    n_partidos = len(partidos_sel)
    n_prorroga = (partidos_sel["prorroga"] == "SI").sum()

    # Eventos por cada 90 minutos jugados en cada periodo
    tasa1 = primera.sum() / (n_partidos * 45) * 90
    tasa2 = segunda.sum() / (n_partidos * 45) * 90

    m1, m2, m3 = st.columns(3)
    m1.metric("1ª parte", f"{tasa1:.2f}")
    m2.metric("2ª parte", f"{tasa2:.2f}")
    if n_prorroga > 0:
        tasa3 = prorroga.sum() / (n_prorroga * 30) * 90
        m3.metric("Prórroga", f"{tasa3:.2f}")
    else:
        m3.metric("Prórroga", "—")
    st.caption("Eventos por cada 90 minutos jugados en cada periodo")

def donut(df_eventos, titulo):
    # Cuenta cuántos eventos hay de cada tipo y los dibuja en un gráfico de donut
    conteo = df_eventos["tipo_evento"].value_counts().reset_index()
    fig = px.pie(conteo, names="tipo_evento", values="count", hole=0.4,
                 color="tipo_evento", color_discrete_map=COLORES_EVENTO,
                 title=titulo, labels={"tipo_evento": "Tipo de evento", "count": "Nº eventos"})
    fig.update_traces(textinfo="label+value")
    return fig

def ejercicio_3(partidos, eventos):
    st.subheader("3. Eventos a favor y en contra de una selección")
    equipos = sorted(pd.concat([partidos["seleccion_local"], partidos["seleccion_visitante"]]).unique())
    equipo = st.selectbox("Equipo a elegir", equipos, key="equipo_ej3")
    mask = (partidos["seleccion_local"] == equipo) | (partidos["seleccion_visitante"] == equipo)
    ids = partidos.loc[mask,"index_partido"]
    ev = eventos[eventos["index_partido"].isin(ids)].copy()
    # A favor: eventos protagonizados por la selección. En contra: eventos del rival en sus partidos
    a_favor = ev[ev["seleccion_evento"] == equipo] 
    en_contra = ev[ev["seleccion_evento"] != equipo] 
    st.caption(f"{equipo} disputó {len(ids)} partidos en el Mundial")
    col1, col2 = st.columns(2)
    with col1:
        if a_favor.empty:
            st.info("No hay eventos a favor")
        else:
            st.plotly_chart(donut(a_favor, f"A favor ({len(a_favor)} eventos)"))
    with col2:
        if en_contra.empty:
            st.info("No hay eventos en contra")
        else:
            st.plotly_chart(donut(en_contra, f"En contra ({len(en_contra)} eventos)"))


def main():
    partidos, eventos, jugadores = cargar_datos()
    tab1, tab2, tab3 = st.tabs(["Análisis 1: Ventanas de partido", "Análisis 2: Jugadores", "Análisis 3: Árbitros"])
    with tab1:
        ejercicio_1(partidos, eventos)
        ejercicio_2(partidos, eventos)
        ejercicio_3(partidos, eventos)

if __name__ == "__main__":
    main()