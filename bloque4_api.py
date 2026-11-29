"""
Bloque 4 - Complementar los datasets con información obtenida vía API.

- API de fútbol: https://www.football-data.org/ (v4)
- API geográfica: OpenStreetMap (Nominatim)

Ejecutar con:  streamlit run bloque4_api.py

El token de football-data se lee del archivo .env (ver .env.example),
que está en el .gitignore para que nunca llegue al repositorio.
Las respuestas de la API se guardan en Excel (caché): si esos Excel existen,
el script funciona sin token y sin gastar llamadas.
"""

import os
import re
import time

import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from dotenv import load_dotenv

# =============================================================================
# CONFIGURACIÓN DE LA API DE FOOTBALL-DATA
# =============================================================================

# Carpeta del script: así el .env se encuentra aunque se ejecute desde otra ruta
CARPETA = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(CARPETA, ".env"))  # carga las variables del archivo .env

TOKEN = os.getenv("FOOTBALL_DATA_TOKEN")
BASE_URL = "https://api.football-data.org/v4"
HEADERS = {"X-Auth-Token": TOKEN}  # football-data se autentica con esta cabecera


# =============================================================================
# FUNCIONES DE ACCESO A LA API
# =============================================================================

def llamar_api(endpoint):
    """Hace una petición GET a football-data y devuelve el JSON como diccionario."""
    if not TOKEN or TOKEN == "pega_aqui_tu_token":
        raise SystemExit("Falta el token: pon tu FOOTBALL_DATA_TOKEN en el archivo .env")
    resp = requests.get(f"{BASE_URL}{endpoint}", headers=HEADERS)
    resp.raise_for_status()  # si la API devuelve un error (403, 429...), se para aquí
    return resp.json()


# =============================================================================
# EJERCICIO 3 - FECHAS DE NACIMIENTO DE LOS JUGADORES DEL MUNDIAL
# =============================================================================

ARCHIVO_PLANTILLAS = os.path.join(CARPETA, "plantillas_WC26_api.xlsx")

def obtener_plantillas_mundial():
    """Devuelve un DataFrame con todos los jugadores del Mundial 2026.
    La primera vez hace 1 llamada a la API y guarda la respuesta en un Excel (caché);
    las siguientes lee ese Excel para no gastar llamadas."""
    if os.path.exists(ARCHIVO_PLANTILLAS):
        df = pd.read_excel(ARCHIVO_PLANTILLAS)
    else:
        datos = llamar_api("/competitions/WC/teams")

        filas = []
        for equipo in datos["teams"]:            # bucle 1: cada selección
            for jugador in equipo["squad"]:      # bucle 2: cada jugador de esa selección
                filas.append({
                    "id_jugador": jugador["id"],
                    "nombre_jugador": jugador["name"],
                    "seleccion": equipo["name"],
                    "posicion": jugador["position"],
                    "fecha_nacimiento": jugador.get("dateOfBirth"),  # None si no está disponible
                })

        df = pd.DataFrame(filas)
        df["fecha_nacimiento"] = pd.to_datetime(df["fecha_nacimiento"])
        df.to_excel(ARCHIVO_PLANTILLAS, index=False)  # la caché guarda la respuesta tal cual

    # Limpieza: la API incluye algún entrenador en la plantilla (posición "Coach"), que no es jugador
    return df[df["posicion"] != "Coach"]


MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
DIAS_MES = [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]  # 28.25: febrero contando bisiestos


def analizar_nacimientos(plantillas):
    """Tabla con el % de jugadores nacidos en cada mes y el % esperado si la fecha de
    nacimiento no influyera (proporcional a los días de cada mes)."""
    meses = plantillas["fecha_nacimiento"].dropna().dt.month  # se excluye a quien no tiene fecha

    tabla = pd.DataFrame({
        "mes": MESES,
        "trimestre": ["T1"] * 3 + ["T2"] * 3 + ["T3"] * 3 + ["T4"] * 3,
        # reindex: los 12 meses en orden, con 0 si algún mes no tuviera jugadores
        "jugadores": meses.value_counts().reindex(range(1, 13), fill_value=0).values,
    })
    tabla["pct_real"] = tabla["jugadores"] / tabla["jugadores"].sum() * 100
    tabla["pct_esperado"] = [dias / 365.25 * 100 for dias in DIAS_MES]
    return tabla


def grafico_nacimientos(tabla):
    """Barras con el % real de nacidos en cada mes (color = trimestre) y una línea
    discontinua con el % esperado si la fecha de nacimiento no influyera."""
    fig = px.bar(
        tabla, x="mes", y="pct_real", color="trimestre", text_auto=".1f",
        color_discrete_map={"T1": "#1B5E20", "T2": "#66BB6A", "T3": "#FFA726", "T4": "#E65100"},
        hover_data=["jugadores"],
        labels={"mes": "Mes de nacimiento", "pct_real": "% de jugadores", "trimestre": "Trimestre"},
        title="Mes de nacimiento de los jugadores del Mundial 2026",
    )
    fig.update_traces(insidetextanchor="middle")  # números en el centro: no los tapa la línea
    fig.add_scatter(x=tabla["mes"], y=tabla["pct_esperado"], name="Esperado sin efecto",
                    mode="lines", line=dict(color="black", dash="dash"))
    return fig


# =============================================================================
# EJERCICIO 4 - JUGADORES DEL MUNDIAL EN LAS 5 GRANDES LIGAS
# =============================================================================

LIGAS = {"PD": "LaLiga", "PL": "Premier League", "BL1": "Bundesliga", "SA": "Serie A", "FL1": "Ligue 1"}
ORDEN_LIGAS = list(LIGAS.values()) + ["Otras ligas"]
COLORES_LIGAS = {"LaLiga": "#EF553B", "Premier League": "#636EFA", "Bundesliga": "#00CC96",
                 "Serie A": "#AB63FA", "Ligue 1": "#FFA15A", "Otras ligas": "lightgrey"}
ARCHIVO_LIGAS = os.path.join(CARPETA, "jugadores_5ligas_api.xlsx")

# Datos de Mundiales anteriores (dados en el enunciado)
HISTORICO = pd.DataFrame({"mundial": ["Rusia 2018", "Catar 2022"], "selecciones": [32, 32],
                          "jugadores": [736, 831], "en_5_ligas": [385, 417]})


def obtener_jugadores_ligas():
    """Devuelve los jugadores de las 5 grandes ligas con su club y su liga.
    Son 5 llamadas a la API (una por liga: cada una trae todos los equipos con sus plantillas),
    con la misma caché en Excel que el ejercicio 3."""
    if os.path.exists(ARCHIVO_LIGAS):
        df = pd.read_excel(ARCHIVO_LIGAS)
    else:
        filas = []
        for codigo, liga in LIGAS.items():
            datos = llamar_api(f"/competitions/{codigo}/teams")
            for equipo in datos["teams"]:
                for jugador in equipo["squad"]:
                    filas.append({
                        "id_jugador": jugador["id"],
                        "nombre_jugador": jugador["name"],
                        "posicion": jugador.get("position"),
                        "club": equipo["name"],
                        "liga": liga,
                    })
        df = pd.DataFrame(filas)
        df.to_excel(ARCHIVO_LIGAS, index=False)

    # Limpieza: sin entrenadores y cada jugador una sola vez (por si aparece en dos plantillas)
    return df[df["posicion"] != "Coach"].drop_duplicates("id_jugador")


def asignar_liga(plantillas, jugadores_ligas):
    """Añade a cada jugador del Mundial su club y su liga cruzando por el id de la API
    (es el mismo id en todas las competiciones). Si no está en las 5 ligas -> 'Otras ligas'."""
    df = plantillas.merge(jugadores_ligas[["id_jugador", "club", "liga"]], on="id_jugador", how="left")
    df["liga"] = df["liga"].fillna("Otras ligas")
    return df


def grafico_evolucion(mundial):
    """% de jugadores de las 5 grandes ligas en los Mundiales 2018, 2022 y 2026."""
    actual = pd.DataFrame({"mundial": ["Norteamérica 2026"], "selecciones": [48], "jugadores": [len(mundial)],
                           "en_5_ligas": [(mundial["liga"] != "Otras ligas").sum()]})
    df = pd.concat([HISTORICO, actual])
    df["pct"] = df["en_5_ligas"] / df["jugadores"] * 100
    return px.bar(df, x="mundial", y="pct", text_auto=".1f", hover_data=["selecciones", "jugadores", "en_5_ligas"],
                  color_discrete_sequence=["#636EFA"],
                  labels={"mundial": "Mundial", "pct": "% de jugadores en las 5 grandes ligas"},
                  title="Jugadores de las 5 grandes ligas por Mundial (2026: 48 selecciones)")


def grafico_ligas(mundial):
    """Número de jugadores del Mundial que juega en cada una de las 5 grandes ligas."""
    conteo = mundial[mundial["liga"] != "Otras ligas"]["liga"].value_counts().reset_index()
    return px.bar(conteo, x="liga", y="count", text_auto=True, color="liga", color_discrete_map=COLORES_LIGAS,
                  labels={"liga": "Liga", "count": "Jugadores del Mundial"},
                  title="Ligas más representadas en el Mundial 2026").update_layout(showlegend=False)


def grafico_selecciones(mundial):
    """Para cada selección, % de sus jugadores en cada gran liga y en otras ligas.
    Ordenado de más a menos jugadores en las 5 grandes ligas."""
    pct_5_ligas = (mundial["liga"] != "Otras ligas").groupby(mundial["seleccion"]).mean().sort_values()
    return px.histogram(
        mundial, y="seleccion", color="liga", barnorm="percent", height=1200,
        category_orders={"seleccion": list(pct_5_ligas.index), "liga": ORDEN_LIGAS},
        color_discrete_map=COLORES_LIGAS,
        labels={"liga": "Liga"},
        title="Distribución de los jugadores de cada selección por liga",
    ).update_layout(xaxis_title="% de jugadores de la selección", yaxis_title=None)


# =============================================================================
# EJERCICIO 6 - COORDENADAS DE LOS ESTADIOS (OpenStreetMap)
# =============================================================================
# La API v0.6 de OpenStreetMap sirve para editar el mapa, no para buscar lugares por nombre.
# Para pasar de un nombre a coordenadas se usa Nominatim, el buscador oficial de OpenStreetMap.
# Sus normas de uso: como máximo 1 petición por segundo y un User-Agent que identifique la aplicación.

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
NOMINATIM_HEADERS = {"User-Agent": "analisis-mundial2026/1.0 (proyecto universitario)"}
ARCHIVO_PARTIDOS = os.path.join(CARPETA, "partidosWC26.xlsx")
ARCHIVO_ESTADIOS = os.path.join(CARPETA, "estadiosWC26.xlsx")
ARCHIVO_COORDENADAS = os.path.join(CARPETA, "estadiosWC26_coordenadas.xlsx")


def crear_excel_estadios(partidos):
    """Crea el Excel de entrada: un estadio por fila, con su ciudad."""
    estadios = partidos[["estadio", "ciudad_partido"]].drop_duplicates()
    estadios.to_excel(ARCHIVO_ESTADIOS, index=False)


def obtener_coordenadas(archivo_estadios):
    """Lee un Excel con nombres de estadios (columnas 'estadio' y 'ciudad_partido'), consulta
    Nominatim y añade las columnas 'latitud' y 'longitud'. El resultado se guarda en Excel (caché)."""
    if os.path.exists(ARCHIVO_COORDENADAS):
        return pd.read_excel(ARCHIVO_COORDENADAS)

    estadios = pd.read_excel(archivo_estadios)
    latitudes, longitudes = [], []
    for _, fila in estadios.iterrows():
        # Los nombres FIFA ("Dallas Stadium (AT&T Stadium)") no existen en el mapa:
        # con una expresión regular se extrae el nombre real, el que va entre paréntesis
        entre_parentesis = re.search(r"\((.+)\)", fila["estadio"])
        nombre = entre_parentesis.group(1) if entre_parentesis else fila["estadio"]

        resp = requests.get(NOMINATIM_URL, headers=NOMINATIM_HEADERS, params={
            "q": f"{nombre}, {fila['ciudad_partido']}", "format": "json", "limit": 1})
        resp.raise_for_status()
        resultado = resp.json()  # lista de lugares encontrados (vacía si no hay ninguno)

        latitudes.append(float(resultado[0]["lat"]) if resultado else None)   # None = no encontrado
        longitudes.append(float(resultado[0]["lon"]) if resultado else None)
        time.sleep(1)  # norma de Nominatim: como máximo 1 petición por segundo

    estadios["latitud"] = latitudes
    estadios["longitud"] = longitudes
    estadios.to_excel(ARCHIVO_COORDENADAS, index=False)
    return estadios


# =============================================================================
# EJERCICIO 7 - MAPA DE ESTADIOS: PARTIDOS Y GOLES
# =============================================================================

def resumen_estadios(partidos, coordenadas, ronda):
    """Partidos jugados y goles marcados en cada estadio (en una ronda o en todas),
    junto a sus coordenadas. Los goles son los del marcador (sin tandas de penaltis)."""
    if ronda != "Todas":
        partidos = partidos[partidos["ronda"] == ronda]
    resumen = (partidos.assign(goles=partidos["marcador_local"] + partidos["marcador_visitante"])
               .groupby("estadio")
               .agg(partidos=("estadio", "size"), goles=("goles", "sum"))
               .reset_index())
    return resumen.merge(coordenadas, on="estadio")


def mapa_estadios(resumen, ronda):
    """Mapa de Norteamérica con una burbuja por estadio:
    tamaño = partidos jugados, color = goles marcados."""
    fig = px.scatter_geo(
        resumen, lat="latitud", lon="longitud", size="partidos", color="goles",
        scope="north america", size_max=25, color_continuous_scale="YlOrRd",
        hover_name="estadio", hover_data={"ciudad_partido": True, "latitud": False, "longitud": False},
        labels={"partidos": "Partidos", "goles": "Goles", "ciudad_partido": "Ciudad"},
        title=f"Partidos y goles por estadio ({ronda})", height=600,
    )
    # Fronteras visibles y vista fija sobre la zona de las sedes (México, EE. UU. y sur de Canadá)
    fig.update_geos(showcountries=True, lataxis_range=[15, 55], lonaxis_range=[-130, -65])
    return fig


# =============================================================================
# DASHBOARD (ejecutar con: streamlit run bloque4_api.py)
# =============================================================================

st.set_page_config(page_title="Bloque 4 - Mundial 2026", layout="wide")
st.title("Bloque 4 - Mundial 2026: datos obtenidos vía API")

plantillas = obtener_plantillas_mundial()
mundial = asignar_liga(plantillas, obtener_jugadores_ligas())

tab3, tab4, tab7 = st.tabs(["Ej. 3 - Fecha de nacimiento", "Ej. 4 - 5 Grandes Ligas",
                            "Ej. 6 y 7 - Estadios"])

with tab3:
    tabla_meses = analizar_nacimientos(plantillas)
    st.plotly_chart(grafico_nacimientos(tabla_meses))
    st.write("**% de jugadores por trimestre de nacimiento**")
    st.dataframe(tabla_meses.groupby("trimestre")[["pct_real", "pct_esperado"]].sum().round(1))
    sin_fecha = plantillas[plantillas["fecha_nacimiento"].isna()]
    st.caption(f"{len(plantillas)} jugadores. Sin fecha de nacimiento en la API "
               f"(excluidos): {', '.join(sin_fecha['nombre_jugador']) or 'ninguno'}.")

with tab4:
    en_5_ligas = mundial[mundial["liga"] != "Otras ligas"]
    col1, col2 = st.columns(2)
    col1.metric("Jugadores del Mundial en las 5 grandes ligas", f"{len(en_5_ligas)} de {len(mundial)}")
    col2.metric("Porcentaje", f"{len(en_5_ligas) / len(mundial):.1%}")
    st.plotly_chart(grafico_evolucion(mundial))
    st.plotly_chart(grafico_ligas(mundial))
    st.plotly_chart(grafico_selecciones(mundial))

with tab7:
    partidos = pd.read_excel(ARCHIVO_PARTIDOS)
    if not os.path.exists(ARCHIVO_ESTADIOS):
        crear_excel_estadios(partidos)
    coordenadas = obtener_coordenadas(ARCHIVO_ESTADIOS)

    # Rondas en el orden en que se jugaron (el de los partidos), para que sirva con otros torneos
    ronda = st.selectbox("Ronda", ["Todas"] + list(partidos["ronda"].unique()))
    st.plotly_chart(mapa_estadios(resumen_estadios(partidos, coordenadas, ronda), ronda))

    with st.expander("Coordenadas de los estadios obtenidas de OpenStreetMap (ej. 6)"):
        st.dataframe(coordenadas, hide_index=True)