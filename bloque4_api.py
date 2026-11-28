"""
Bloque 4 - Complementar los datasets con información obtenida vía API.

- API de fútbol: https://www.football-data.org/ (v4)
- API geográfica: OpenStreetMap (Nominatim)

El token de football-data se lee del archivo .env (ver .env.example),
que está en el .gitignore para que nunca llegue al repositorio.
"""

import os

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

if not TOKEN or TOKEN == "pega_aqui_tu_token":
    raise SystemExit("Falta el token: pon tu FOOTBALL_DATA_TOKEN en el archivo .env")


# =============================================================================
# EXPLORACIÓN INICIAL: ¿tiene la API las plantillas del Mundial 2026?
# =============================================================================

resp = requests.get(f"{BASE_URL}/competitions/WC/teams", headers=HEADERS)
print("Código de respuesta:", resp.status_code)
print("Llamadas restantes este minuto:", resp.headers.get("X-Requests-Available-Minute"))

if resp.status_code == 200:
    datos = resp.json()  # convierte la respuesta JSON en un diccionario de Python
    print("Claves de la respuesta:", list(datos.keys()))
    print("Temporada:", datos["season"])
    print(len(datos["teams"]), "selecciones")

    equipo = datos["teams"][0]
    print(equipo["name"], "-", len(equipo["squad"]), "jugadores")
    for jugador in equipo["squad"][:3]:  # los 3 primeros jugadores
        print(jugador)
else:
    print(resp.text)  # el mensaje de error de la API explica qué ha fallado
