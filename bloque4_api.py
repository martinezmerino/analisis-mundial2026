"""
Bloque 4 - Complementar los datasets con información obtenida vía API.

- API de fútbol: https://www.football-data.org/ (v4)
- API geográfica: OpenStreetMap (Nominatim)

El token de football-data se lee del archivo .env (ver .env.example),
que está en el .gitignore para que nunca llegue al repositorio.
"""

import os

import pandas as pd
import plotly.express as px
import requests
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
# EJECUCIÓN (provisional: al final esto irá dentro del dashboard de Streamlit)
# =============================================================================

plantillas = obtener_plantillas_mundial()
sin_fecha = plantillas[plantillas["fecha_nacimiento"].isna()]
print("Jugadores del Mundial 2026:", len(plantillas))
print("Sin fecha de nacimiento en la API:", list(sin_fecha["nombre_jugador"]))

tabla_meses = analizar_nacimientos(plantillas)
print("\nPor mes:\n", tabla_meses.round(1).to_string(index=False))
print("\nPor trimestre:\n", tabla_meses.groupby("trimestre")[["pct_real", "pct_esperado"]].sum().round(1))

grafico_nacimientos(tabla_meses).show()  # se abre en el navegador