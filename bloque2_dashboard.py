from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

CARPETA = Path(__file__).parent  # carpeta donde está este script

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
METRICAS = {"Goles": "goles",
            "Goles + asistencias": "goles_asistencias",
            "Asistencias": "asistencias",
            "Goles concedidos": "goles_concedidos",
            "Tarjetas amarillas": "tarjetas_amarillas",
            "Tarjetas rojas": "tarjetas_rojas"}
NEGATIVAS = ["goles_concedidos", "tarjetas_amarillas", "tarjetas_rojas"] # cuanto menos, mejor
PESOS = {"goles": 1.0, "goles_asistencias": 0.4, "asistencias": 0.6,
         "goles_concedidos": -0.5, "tarjetas_amarillas": -0.25, "tarjetas_rojas": -1.0}
PUNTOS_ARBITRO = {"Yellow Card": 1, "Red Card": 3, "VAR Review": 1, "Goal": 0.2}

def cargar_datos():
    partidos = pd.read_excel(CARPETA / "partidosWC26.xlsx")
    eventos = pd.read_excel(CARPETA / "eventosWC26.xlsx")
    jugadores = pd.read_excel(CARPETA / "jugadoresWC2026.xlsx")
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
             hover_data={"nombre_jugador": True, "seleccion_evento": True, "lado": False},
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
    
    # Gráfico comparativo por periodo: goles, amarillas y total de eventos por cada 90 minutos.
    # Respeta el filtro de ronda, pero no el de tipo (cada barra ya es un tipo de evento concreto)
    base = eventos.merge(partidos[["index_partido", "ronda", "prorroga"]], on="index_partido")
    base = base[~base["tipo_evento"].str.startswith("Penalty Shootout") & base["ronda"].isin(rondas)].copy()
    base["periodo"] = "2ª parte"   # minutos 46-90 y descuento de partidos sin prórroga
    base.loc[base["minuto_evento"] <= 45, "periodo"] = "1ª parte"
    base.loc[(base["minuto_evento"] > 90) & (base["prorroga"] == "SI"), "periodo"] = "Prórroga"

    minutos_periodo = {"1ª parte": n_partidos * 45, "2ª parte": n_partidos * 45, "Prórroga": n_prorroga * 30}
    series = {"Goles": base[base["tipo_evento"] == "Goal"],
              "Tarjetas amarillas": base[base["tipo_evento"] == "Yellow Card"],
              "Todos los eventos": base}
    filas = []
    for serie, datos in series.items():
        conteo = datos["periodo"].value_counts()
        for periodo, minutos_jugados in minutos_periodo.items():
            if minutos_jugados > 0:   # sin prórrogas en las rondas elegidas no se dibuja esa barra
                filas.append({"periodo": periodo, "serie": serie,
                              "tasa": conteo.get(periodo, 0) / minutos_jugados * 90})
    tasas = pd.DataFrame(filas)

    fig = px.bar(tasas, x="periodo", y="tasa", color="serie", barmode="group", text_auto=".2f",
                 color_discrete_map={"Goles": "#3A7D57", "Tarjetas amarillas": "#D4A02B",
                                     "Todos los eventos": "#BFB8B0"},
                 labels={"periodo": "", "tasa": "Por cada 90 minutos jugados", "serie": ""})
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(separators=",.", plot_bgcolor="white", bargap=0.15,
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5))
    st.plotly_chart(fig)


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


def ejercicio_4(jugadores):
    st.subheader("4. Valor de mercado vs Calificación media")
    # Solo jugadores con al menos 180 minutos 
    df = jugadores[jugadores["minutos_jugados"] >= 180]

    col1, col2, col3 = st.columns(3)
    with col1:
        # Con 48 selecciones, marcarlas todas por defecto llena la pantalla de etiquetas
        # Por ello, aqui usamos (vacio = todas)
        opciones_sel = sorted(df["seleccion_nacional"].unique())
        selecciones = st.multiselect("Selección (vacío = todas)", opciones_sel, key="sel_ej4") # por vacio = todas, no usamos default
    with col2:
        pmin = int(df["partidos_jugados"].min())
        pmax = int(df["partidos_jugados"].max())
        rango = st.slider("Partidos_jugados", pmin, pmax, (pmin, pmax), key="partidos_ej4")
    with col3:
        opciones_pos = sorted(df["posicion"].unique())
        posiciones = st.multiselect("Posición", opciones_pos, default=opciones_pos, key="pos_ej4") # default son posiciones ya marcadas

    # FILTROS
    if selecciones:
        df = df[df["seleccion_nacional"].isin(selecciones)]
    df = df[df["partidos_jugados"].between(rango[0], rango[1]) & df["posicion"].isin(posiciones)]
    if len(df) < 3:
        st.warning("No hay suficientes jugadores con esos filtros")
        return 

    # El valor de mercado está muy desequilibrado: unos pocos jugadores valen 100 - 180M, y la mayoría valen 1-20M
    # He añadido la opción de escala logarítmica para que los jugadores se desplieguen y la nube de puntos se vea entera
    escala_log = st.checkbox("Escala logaritmica en el valor de mercado", key="log_ej4") 
    fig = px.scatter(df, x="valor_mercado", y="calificacion_media", color="posicion", 
                     hover_name="nombre_jugador", 
                     hover_data={"seleccion_nacional": True, "club_jugador": True,
                                 "partidos_jugados": True, "minutos_jugados": True},
                    log_x=escala_log, 
                    title="Valor de mercado vs Calificación media (≥ 180 min jugados)",
                    labels={"valor_mercado": "Valor de mercado (M€)",
                             "calificacion_media": "Calificación media",
                             "posicion": "Posición",
                             "seleccion_nacional": "Selección",
                             "club_jugador": "Club",
                             "partidos_jugados": "Partidos",
                             "minutos_jugados": "Minutos"})
    st.plotly_chart(fig)
    # Correlación entre ambas variables con los filtros aplicados
    pearson = df["valor_mercado"].corr(df["calificacion_media"])
    spearman = df["valor_mercado"].corr(df["calificacion_media"], method="spearman")
    m1, m2, m3 = st.columns(3)
    m1.metric("Jugadores", len(df))
    m2.metric("Correlación de Pearson", f"{pearson:.2f}")
    m3.metric("Correlación de Spearman", f"{spearman:.2f}")
    st.caption("Pearson mide relación lineal; Spearman mide si a más valor de mercado tiende a haber más nota, "
               "sin importar la diferencia entre unos y otros.")

def ejercicio_5(jugadores):
    st.subheader("5. Top 15 de jugadores por métrica de rendimiento")
    df = jugadores.copy()
    # Ranking de valor de mercado sobre TODOS los jugadores del mundial (De mayor a menor)
    df = df.sort_values("valor_mercado", ascending=False)
    df["ranking_valor"] = range(1, len(df) + 1)


    opciones = list(METRICAS) + ["Métrica agregada"]
    eleccion = st.selectbox("Métrica", opciones, key="metrica_ej5")
    # Aplico el mismo criterio que en el ejercicio 4, mínimo 180 minutos jugados, para evitar que jugadores
    # con muy pocos minutos disparen las métricas por minuto con un solo evento
    df = df[df["minutos_jugados"] >= 180].copy()

    # Métricas por cada 90 minutos 
    df["goles_asistencias"] = df["goles"] + df["asistencias"]

    # El enunciado pide metricas por minuto. Las expreso por 90 minutos, 
    # ya que es el estándar al expresar estos datos en el fútbol 
    # El ranking es idéntico pero con valores más legibles
    for col in PESOS:
        df[col + "_90"] = 90 * df[col] / df["minutos_jugados"]

    # Métrica agregada: suma ponderada de las métricas por 90'. Todas están en la misma
    # unidad (eventos por partido), así que se pueden sumar; las negativas restan (peso < 0)
    df["metrica_agregada"] = 0.0
    for col, peso in PESOS.items():
        valores = df[col + "_90"].fillna(0)
        if col == "goles_concedidos":
            # Los goles concedidos solo se imputan a los porteros; al resto se les pone 0
            valores = valores.where(df["posicion"] == "GK", 0) # mantiene el valor original donde la condicion es True y pone 0 donde es False
        df["metrica_agregada"] += peso * valores
    df["metrica_agregada"] = df["metrica_agregada"].round(2)

    # Columna a ordenar segun la eleccion
    if eleccion == "Métrica agregada":
        columna, mejor_bajo = "metrica_agregada", False
        titulo_x = "Métrica agregada (puntos por 90 min)"
    else:
        # Versión anterior:
        # base = METRICAS[eleccion]
        # columna, mejor_bajo = base + "_90", base in NEGATIVAS
        # titulo_x = f"{eleccion} por 90 min"
        # if base == "goles_concedidos":
        #     df = df[df["posicion"] == "GK"]
        base = METRICAS[eleccion]
        columna = base + "_90"
        mejor_bajo = base == "goles_concedidos" # en tarjetas muestro a los que más reciben
        titulo_x = f"{eleccion} por 90 min"
        if base in ["tarjetas_amarillas", "tarjetas_rojas"]:
            titulo_x += " (más amonestados)"
        if base == "goles_concedidos":
            df = df[df["posicion"] == "GK"]
    if df.empty:
        st.warning("No hay jugadores con esos filtros")
        return 

    # TOP 15; en empates va primero quien haya jugado mas minutos
    top = df.sort_values([columna, "minutos_jugados"], ascending=[mejor_bajo, False]).head(15).copy()
    top["etiqueta_valor"] = top["ranking_valor"].astype(str) + "º en valor"

    fig = px.bar(top, x=columna, y="nombre_jugador", orientation="h", color="posicion", text="etiqueta_valor",
                 category_orders={"nombre_jugador": list(top["nombre_jugador"])},
                 hover_data={"seleccion_nacional": True, "club_jugador": True,
                             "minutos_jugados": True, "valor_mercado": True, "goles": True, "asistencias": True},
                 title=f"Top 15 - {eleccion}", 
                 labels={columna: titulo_x, "nombre_jugador": "Jugador", "posicion": "Posición",
                         "seleccion_nacional": "Selección", "club_jugador": "Club",
                         "minutos_jugados": "Minutos", "valor_mercado": "Valor (M€)"})
    
    fig.update_traces(textposition="outside", cliponaxis=False) # texto del ranking fuera de la barra y sin recortar
    fig.update_layout(height=550)
    st.plotly_chart(fig)

    en_top50 = (top["ranking_valor"] <= 50).sum()
    st.metric("Jugadores de este top 15 que están entre los 50 más valiosos", f"{en_top50} de {len(top)}")
    st.caption("Estas métricas solo recogen los siguientes eventos: goles, asistencias, tarjetas, goles concedidos. "
               "Por tanto son representativas para jugadores ofensivos (aunque intervien tambien muchas otras variables)."
               "No son representativas del nivel mostrado por porteros, defensas y centrocampistas, cuya aportación (paradas, "
               "recuperaciones, pases…) no aparece aquí.")


def ejercicio_6(jugadores):
    st.subheader("6. Minutos jugados, calificación media y valor de mercado")
    df = jugadores.copy()

    col1, col2 = st.columns(2)
    with col1:
        opciones_sel = sorted(df["seleccion_nacional"].unique())
        selecciones = st.multiselect("Selección (vacío = todas)", opciones_sel, key="sel_ej6")
    with col2:
        opciones_pos = sorted(df["posicion"].unique())
        posiciones = st.multiselect("Posición", opciones_pos, default=opciones_pos, key="pos_ej6")

    # FILTROS
    if selecciones:
        df = df[df["seleccion_nacional"].isin(selecciones)]
    df = df[df["posicion"].isin(posiciones)].copy()
    if df.empty:
        st.warning("No hay jugadores con esos filtros")
        return

    # Columna para colorear: jugadores que han marcado al menos un gol
    df["ha_marcado"] = (df["goles"] > 0).map({True: "Ha marcado", False: "No ha marcado"})

    fig = px.scatter(df, x="minutos_jugados", y="calificacion_media", size="valor_mercado",
                     color="ha_marcado",
                     color_discrete_map={"Ha marcado": "green", "No ha marcado": "grey"},
                     size_max=40, opacity=0.6,
                     hover_name="nombre_jugador",
                     hover_data={"seleccion_nacional": True, "posicion": True,
                                 "goles": True, "valor_mercado": True},
                     title="Minutos jugados vs Calificación media (tamaño = valor de mercado)",
                     labels={"minutos_jugados": "Minutos jugados",
                             "calificacion_media": "Calificación media",
                             "valor_mercado": "Valor de mercado (M€)",
                             "ha_marcado": "",
                             "seleccion_nacional": "Selección",
                             "posicion": "Posición",
                             "goles": "Goles"})
    # Línea de referencia: calificación media de los jugadores mostrados
    media = df["calificacion_media"].mean()
    fig.add_hline(y=media, line_dash="dash", annotation_text=f"Media: {media:.2f}")
    st.plotly_chart(fig)


def ejercicio_7(partidos, eventos):
    st.subheader("7. Tarjetas por partido según la ronda")
    # Nº de tarjetas (amarillas + rojas) de cada partido
    tarjetas = eventos[eventos["tipo_evento"].isin(["Yellow Card", "Red Card"])]
    conteo = tarjetas.groupby("index_partido").size().reset_index(name="n_tarjetas")

    # how="left" para conservar también los partidos sin ninguna tarjeta
    df = partidos.merge(conteo, on="index_partido", how="left")
    df["n_tarjetas"] = df["n_tarjetas"].fillna(0).astype(int)
    df["partido"] = (df["seleccion_local"] + " - " + df["seleccion_visitante"]
                     + " (" + df["ronda"] + ")")

    fig = px.box(df, x="ronda", y="n_tarjetas", points="all",
                 hover_name="partido", hover_data={"arbitro_partido": True},
                 category_orders={"ronda": ORDEN_RONDAS},
                 title="Distribución de tarjetas por partido según la ronda",
                 labels={"ronda": "Ronda", "n_tarjetas": "Tarjetas por partido",
                         "arbitro_partido": "Árbitro"})
    st.plotly_chart(fig)

def ejercicio_8(partidos, eventos):
    st.subheader("8. Índice de Intervención Arbitral")
    # Puntos de cada evento; los que no puntúan (asistencias, tanda de penaltis) quedan como NaN
    ev = eventos.copy()
    ev["puntos"] = ev["tipo_evento"].map(PUNTOS_ARBITRO)
    indice = ev.groupby("index_partido")["puntos"].sum().reset_index(name="indice")
    df = partidos.merge(indice, on="index_partido", how="left")
    df["indice"] = df["indice"].fillna(0)
    df["partido"] = (df["seleccion_local"] + " - " + df["seleccion_visitante"]
                     + " (" + df["ronda"] + ")")

    col1, col2 = st.columns(2)
    with col1:
        rondas = st.multiselect("Ronda", ORDEN_RONDAS, default=ORDEN_RONDAS, key="rondas_ej8")
    with col2:
        equipos = sorted(pd.concat([partidos["seleccion_local"], partidos["seleccion_visitante"]]).unique())
        seleccion = st.selectbox("Selección", ["Todas"] + equipos, key="sel_ej8")

    # FILTROS
    df = df[df["ronda"].isin(rondas)]
    if seleccion != "Todas":
        mask = (df["seleccion_local"] == seleccion) | (df["seleccion_visitante"] == seleccion)
        df = df[mask]
    if df.empty:
        st.warning("No hay partidos con esos filtros")
        return

    # Media del índice por árbitro, de menor a mayor (en el gráfico, el más severo queda arriba)
    medias = df.groupby("arbitro_partido")["indice"].mean().sort_values().reset_index()

    fig = px.scatter(df, x="indice", y="arbitro_partido", hover_name="partido",
                     category_orders={"arbitro_partido": list(medias["arbitro_partido"])},
                     title="Índice de Intervención Arbitral por árbitro",
                     labels={"indice": "Índice de Intervención Arbitral", "arbitro_partido": "Árbitro"})
    # Rombo rojo con la media de cada árbitro
    fig.add_scatter(x=medias["indice"], y=medias["arbitro_partido"], mode="markers",
                    marker=dict(symbol="diamond", size=12, color="red"), name="Media del árbitro")
    fig.add_vline(x=df["indice"].mean(), line_dash="dash", annotation_text="Media global")
    fig.update_layout(height=max(400, 25 * len(medias)))   # más alto cuantos más árbitros haya
    st.plotly_chart(fig)


def main():
    partidos, eventos, jugadores = cargar_datos()
    tab1, tab2, tab3 = st.tabs(["Análisis 1: Ventanas de partido", "Análisis 2: Jugadores", "Análisis 3: Árbitros"])
    with tab1:
        ejercicio_1(partidos, eventos)
        ejercicio_2(partidos, eventos)
        ejercicio_3(partidos, eventos)
    with tab2:
        ejercicio_4(jugadores)
        ejercicio_5(jugadores)
        ejercicio_6(jugadores)
    with tab3:
        ejercicio_7(partidos, eventos)
        ejercicio_8(partidos, eventos)
        
if __name__ == "__main__":
    main()