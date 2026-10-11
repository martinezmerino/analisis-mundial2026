"""
Bloque 1 - Limpieza y procesamiento de datos (Mundial 2026)

Lee los CSV originales de data/, construye tres DataFrames (partidos, eventos,
jugadores) solo con las columnas que pide el enunciado, los limpia,
imputa los valores que faltan y los exporta a Excel.
"""
import pandas as pd
import numpy as np
import re
from pathlib import Path
from sklearn.linear_model import LinearRegression

# Carpeta que contiene este script + "data" -> funciona en cualquier ordenador
DATA_DIR = Path(__file__).parent / "data"

# Salida de consola más ancha para que las tablas impresas no se corten
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)

# =============================================================
# 1) CARGA Y EXPLORACIÓN INICIAL
# =============================================================
# Archivos que NO se cargan:
#   - 2001eurocopa_fem_stats.csv -> Eurocopa femenina 2001, otro torneo
#   - matches_mundial202.csv     -> Mundial 2022 (Catar), otro torneo
#   - 2026match_lineups.csv      -> alineaciones; ninguna columna pedida depende de él
#
# Los separadores cambian entre archivos (',' o ';') y algunos empiezan con
# BOM, así que todos se leen con encoding="utf-8-sig".

matches_raw = pd.read_csv(DATA_DIR / "matches_mundial2026.csv", sep=";", encoding="utf-8-sig")
stages_raw = pd.read_csv(DATA_DIR / "tournament_stages.csv", sep=",", encoding="utf-8-sig")
venues_raw = pd.read_csv(DATA_DIR / "worldcup_venues.csv", sep=";", encoding="utf-8-sig")
referees_raw = pd.read_csv(DATA_DIR / "index_referees.csv", sep=";", encoding="utf-8-sig")
teams_raw = pd.read_csv(DATA_DIR / "2026nationalteams.csv", sep=",", encoding="utf-8-sig")
squads_raw = pd.read_csv(DATA_DIR / "2026squads_and_players.csv", sep=";", encoding="utf-8-sig")
stats_raw = pd.read_csv(DATA_DIR / "2026player_stats.csv", sep=";", encoding="utf-8-sig")
register_raw = pd.read_csv(DATA_DIR / "2026match_register.csv", sep=";", encoding="utf-8-sig")

# Agrupar las tablas originales para poder explorarlas en un bucle
raw_datasets = {
    "matches": matches_raw,
    "stages": stages_raw,
    "venues": venues_raw,
    "referees": referees_raw,
    "teams": teams_raw,
    "squads": squads_raw,
    "stats": stats_raw,
    "register": register_raw,
}


def explore(df, name):
    """Imprime un resumen rápido de un DataFrame: tamaño, tipos, nulos y duplicados."""
    print("\n" + "=" * 70)
    print(f"{name.upper()}  ->  {df.shape[0]} rows x {df.shape[1]} columns")
    print("=" * 70)
    df.info()
    print("\nFirst rows:")
    print(df.head())
    print("\nNull values per column:")
    print(df.isna().sum())
    print(f"\nFully duplicated rows: {df.duplicated().sum()}")


for name, df in raw_datasets.items():
    explore(df, name)

# =============================================================
# 2-3) CONSTRUCCIÓN DE LOS DATAFRAMES
# =============================================================

# -------------------------------------------------------------
# Limpiar las tablas de consulta ANTES de los merges
# -------------------------------------------------------------
# Si una tabla de consulta tiene filas duplicadas, cada merge con ella
# duplicaría también los partidos, así que se limpian primero.

# 6 partidos aparecen dos veces -> nos quedamos con los 104 partidos reales
matches_raw = matches_raw.drop_duplicates()
# Fases duplicadas + espacios al final ("Quarter-finals ")
stages_raw = stages_raw.drop_duplicates()
stages_raw["stage_name"] = stages_raw["stage_name"].str.strip()
# Sedes duplicadas + códigos de país inconsistentes ("usa" vs "USA")
venues_raw = venues_raw.drop_duplicates()
venues_raw['country'] = venues_raw['country'].str.upper()
# Las filas sin team_id son selecciones falsas (Tíbet, Real Madrid...) -> 48 selecciones reales
teams_raw = teams_raw.dropna(subset=['team_id']).drop_duplicates()
# Árbitros duplicados + columna repetida "referee_id.1"
referees_raw = referees_raw.drop_duplicates().drop(columns=['referee_id.1'])
print(len(matches_raw), len(teams_raw))   # debería ser 104 y 48

# -------------------------------------------------------------
# PARTIDOS
# -------------------------------------------------------------
# matches_raw solo contiene ids (fase, sede, árbitro, selecciones), así que cada
# id se sustituye por su nombre haciendo merge con su tabla de consulta.

# Nombre de la ronda (Group Stage, Round of 32...)
partidos = matches_raw.merge(stages_raw[["stage_id", "stage_name"]], on="stage_id", how="left")
# Estadio, ciudad y país
partidos = partidos.merge(venues_raw[["venue_id", "stadium_name", "city", "country"]], on="venue_id", how="left")
# Nombre del árbitro
partidos = partidos.merge(referees_raw[["referee_id","name"]],on="referee_id", how="left")
# Nombres de las selecciones: se hace merge dos veces (local y visitante). Cada vez
# se renombra el nombre y se elimina la columna auxiliar team_id, para evitar team_name_x / team_name_y
partidos = partidos.merge(teams_raw[["team_id","team_name"]],left_on="home_team_id", right_on="team_id", how="left")
partidos = partidos.rename(columns={"team_name":"seleccion_local"}).drop(columns=["team_id"])
partidos = partidos.merge(teams_raw[["team_id","team_name"]],left_on="away_team_id",right_on="team_id",how="left")
partidos = partidos.rename(columns={"team_name":"seleccion_visitante"}).drop(columns=["team_id"])

def prorroga(resultado):
    """Devuelve "SI" si el partido llegó a la prórroga (AET o penaltis), "NO" en otro caso."""
    if resultado == "AET" or resultado == "Penalties":
        return "SI"
    else:
        return "NO"
partidos["prorroga"] = partidos["result_type"].apply(prorroga)

# Los marcadores de la tanda de penaltis vienen multiplicados por 10 (20, 30, 40) -> dividir entre 10.
# Los partidos sin tanda son NaN -> 0, como pide el enunciado ("0 si no aplica")
partidos["home_penalty_score"] = partidos["home_penalty_score"].apply(lambda x: x/10).fillna(0).astype(int)
partidos["away_penalty_score"] = (partidos["away_penalty_score"]/10).fillna(0).astype(int)

# Renombrar a los nombres de columna que pide el enunciado
partidos = partidos.rename(columns={
    "match_id":"index_partido",
    "date":"fecha_partido",
    "stage_name":"ronda",
    "stadium_name":"estadio",
    "city":"ciudad_partido",
    "country":"pais_partido",
    "home_score":"marcador_local",
    "away_score":"marcador_visitante",
    "home_penalty_score":"penalty_local",
    "away_penalty_score":"penalty_visitante",
    "name":"arbitro_partido"
})
# index_partido como índice + quedarse solo con las 13 columnas pedidas, en orden
partidos = partidos.set_index("index_partido")
partidos = partidos[["fecha_partido", "ronda","estadio","ciudad_partido","pais_partido","seleccion_local",
                    "seleccion_visitante","marcador_local","marcador_visitante","prorroga",
                    "penalty_local","penalty_visitante","arbitro_partido"]]

# Comprobación: debería ser (104, 13). fecha_partido sigue mezclada -> se arregla en el paso 6
print(partidos.shape)
print(partidos.head())

# -------------------------------------------------------------
# Arreglar los nombres de jugadores (clave en eventos e índice en jugadores)
# -------------------------------------------------------------
# Arreglar nombres de jugadores: "Mc" y nombres de futbolistas repetidos
# 7 jugadores aparecen truncados como "Mc" en squads. stats_raw tiene el nombre
# completo y ambos archivos listan a los jugadores en el mismo orden (mismo player_id por fila)
mc = squads_raw["player_name"] == "Mc"
squads_raw.loc[mc,"player_name"] = stats_raw.loc[mc,"player_name"]

# Añadir el nombre de la selección a cada jugador (necesario para seleccion_evento
# y seleccion_nacional)
squads_raw = squads_raw.merge(teams_raw[["team_id", "team_name"]],on="team_id",how="left")
# Dos jugadores distintos se llaman "Ali Ahmed" (Canadá y Arabia Saudí).
# Como nombre_jugador debe ser un índice único, se añade la selección:
# "Ali Ahmed (Canada)". Esto se hace DESPUÉS de arreglar "Mc" para que esas 7 filas
# no se detecten como duplicadas.
mask_duplicated_players = squads_raw["player_name"].duplicated(keep=False)
squads_raw.loc[mask_duplicated_players, "player_name"] = (
    squads_raw.loc[mask_duplicated_players, "player_name"]
    + " (" + squads_raw.loc[mask_duplicated_players, "team_name"] + ")"
)
print(squads_raw[squads_raw["player_name"].str.contains("Ali Ahmed")][["player_name", "team_name"]])

# -------------------------------------------------------------
# EVENTOS
# -------------------------------------------------------------
# register_raw solo tiene player_id -> merge con squads para obtener el nombre del
# jugador y su selección. La selección se toma del JUGADOR y no del team_id del
# registro, porque en los autogoles ese team_id es el del rival.
eventos = register_raw.merge(squads_raw[["player_id","player_name","team_name"]],on="player_id",how="left")
# Renombrar a los nombres de columna que pide el enunciado
eventos = eventos.rename(columns={
    "event_id": "index_evento",
    "minute": "minuto_evento",
    "match_id": "index_partido",
    "player_name": "nombre_jugador",
    "event_type": "tipo_evento",
    "team_name": "seleccion_evento",
})
# index_evento como índice + quedarse solo con las 5 columnas pedidas, en orden
eventos = eventos.set_index("index_evento")
eventos = eventos[["minuto_evento", "index_partido", "nombre_jugador",
                    "tipo_evento", "seleccion_evento"]]

# Comprobación: (864, 5) antes de limpiar. Las filas vacías, minutos imposibles y
# duplicados siguen aquí -> se tratan en los pasos de limpieza (4-5)
print(eventos.shape)    # (864, 5)
print(eventos.head())

# -------------------------------------------------------------
# JUGADORES
# -------------------------------------------------------------
# Los datos personales vienen de squads_raw (nombres ya arreglados, selección, club,
# internacionalidades, posición, valor de mercado). Las estadísticas del torneo vienen de stats_raw.
# De stats_raw NO se toman:
#   - player_name -> codificación corrupta ("JosŽ")
#   - position    -> ya está en squads (crearía position_x / position_y)
#   - matches_started, shots_on_target, penalty_goals, own_goals,
#     clean_sheets, "Unnamed: 18" -> no los pide el enunciado
jugadores =squads_raw[["player_id", "player_name", "team_name",
                       "club_team", "caps", "position", "market_value_eur"]].merge(
    stats_raw[["player_id", "matches_played", "minutes_played", "goals", "assists", "shots",
    "yellow_cards", "red_cards", "saves", "goals_conceded", "average_rating"]],
    on="player_id", how="left"
    )
# Renombrar a los nombres de columna que pide el enunciado
jugadores = jugadores.rename(columns={
    "player_name": "nombre_jugador",
    "team_name": "seleccion_nacional",
    "club_team": "club_jugador",
    "caps": "partidos_seleccion",
    "position": "posicion",
    "market_value_eur": "valor_mercado",
    "matches_played": "partidos_jugados",
    "minutes_played": "minutos_jugados",
    "goals": "goles",
    "assists": "asistencias",
    "shots": "tiros",
    "yellow_cards": "tarjetas_amarillas",
    "red_cards": "tarjetas_rojas",
    "saves": "paradas",
    "goals_conceded": "goles_concedidos",
    "average_rating": "calificacion_media",
})

# nombre_jugador como índice + quedarse solo con las 15 columnas pedidas, en orden
jugadores = jugadores.set_index("nombre_jugador")
jugadores = jugadores[["seleccion_nacional", "club_jugador", "partidos_seleccion", "posicion",
                       "valor_mercado", "partidos_jugados", "minutos_jugados", "goles",
                       "asistencias", "tiros", "tarjetas_amarillas", "tarjetas_rojas",
                       "paradas", "goles_concedidos", "calificacion_media"]]

# Comprobación: debería ser (1248, 15). Los nulos de valor_mercado y calificacion_media
# se imputan en el paso 7; los nulos de las estadísticas se tratan en la limpieza
print(jugadores.shape)
print(jugadores.head())

# =============================================================
# 4-5) LIMPIEZA: DUPLICADOS, NULOS Y ANOMALÍAS
# =============================================================

# -------------------------------------------------------------
# EVENTOS
# -------------------------------------------------------------
# 15 filas vacías (event_id negativo, el resto de valores NaN) -> sin información, se eliminan
eventos = eventos.dropna(subset=["index_partido"])
# 15 duplicados exactos. duplicated() ignora el índice, así que index_evento se
# vuelve a convertir en columna primero para que también se compare
eventos = eventos.reset_index().drop_duplicates().set_index("index_evento")

# Minutos > 121 son copias de eventos existentes (p. ej. Haaland 43' y 420') -> eliminar
mask_too_high = eventos["minuto_evento"] > 121
eventos = eventos[~mask_too_high]

# Minutos negativos: el evento es real pero el minuto está mal -> NaN, se imputa después
mask_negative = eventos["minuto_evento"] < 0
eventos.loc[mask_negative, "minuto_evento"] = np.nan

# Consistencia del tipo de evento: "Review VAR" y "VAR Review" son el mismo evento -> unificar
eventos["tipo_evento"] = eventos["tipo_evento"].replace("Review VAR", "VAR Review")

# Los eventos de la tanda de penaltis siempre se registran en el minuto 121 en este dataset.
# A los 5 que no tienen minuto se les pone 121 en lugar de interpolar, ya que
# la interpolación les daría un minuto del tiempo reglamentario
eventos_mask_penalties1 = eventos["tipo_evento"].str.contains("Shootout")
eventos_mask_penalties2 = eventos["minuto_evento"].isna()
eventos.loc[eventos_mask_penalties1 & eventos_mask_penalties2,"minuto_evento"] = 121

# Comprobación: 829 eventos, índice único, minutos entre 1 y 121.
# Los 38 minutos NaN restantes se imputan por interpolación en el paso 7
print(eventos.shape)                 # (829, 5)
print(eventos.index.is_unique)       # True -> no hay index_evento repetidos
print(eventos["tipo_evento"].value_counts())
print(eventos["minuto_evento"].describe())   # min >= 1, max <= 121


# -------------------------------------------------------------
# JUGADORES
# -------------------------------------------------------------
# Aquí un valor 0 significa "falta el dato", no un valor real:
#   - calificacion_media = 0 -> 18 jugadores con 1-2 minutos; una nota de 0/10
#     es imposible. Se imputa después por regresión (paso 7)
#   - valor_mercado = 0 -> 1 jugador; un internacional nunca vale 0.
#     Se imputa después con la media de su selección (paso 7)
mask_jugadores_1 = jugadores['calificacion_media'] == 0
mask_jugadores_2 =  jugadores['valor_mercado'] == 0
jugadores.loc[mask_jugadores_1,'calificacion_media'] = np.nan
jugadores.loc[mask_jugadores_2,'valor_mercado'] = np.nan

# 107 jugadores que SÍ jugaron no tienen tiros registrados -> se rellenan con la mediana
# de tiros de su posición (un delantero tira más que un defensa). Se usa la mediana
# en lugar de la media porque los tiros están muy sesgados (máx. 41).
# Esto se hace ANTES de poner a 0 a los que no jugaron: en este punto solo los jugadores
# que jugaron tienen tiros, así que los 213 ceros no bajan la mediana
jugadores['tiros'] = jugadores['tiros'].fillna(
    jugadores.groupby('posicion')['tiros'].transform("median"))

# 213 jugadores con 0 minutos tienen estadísticas NaN -> si no jugaron,
# sus goles, asistencias, tiros y tarjetas son 0 (sobrescribe la mediana de arriba)
mask_no_jugaron = jugadores['minutos_jugados'] == 0
cols = ["goles", "asistencias", "tiros", "tarjetas_amarillas", "tarjetas_rojas"]
jugadores.loc[mask_no_jugaron, cols] = 0

# Paradas y goles concedidos solo existen para porteros -> 0 para los jugadores de campo
mask_no_portero = jugadores['posicion'] != "GK"
jugadores.loc[mask_no_portero,"paradas"] = 0
jugadores.loc[mask_no_portero,"goles_concedidos"] = 0

# Las columnas de conteo eran float solo por los NaN -> tipo entero
# (valor_mercado y calificacion_media siguen en float: decimales + imputación pendiente)
cols_int = ["goles", "asistencias", "tiros", "tarjetas_amarillas",
            "tarjetas_rojas", "paradas", "goles_concedidos"]
jugadores[cols_int] = jugadores[cols_int].astype(int)

# -------------------------------------------------------------
# PARTIDOS
# -------------------------------------------------------------
# No quedan duplicados (se eliminaron antes de los merges). El partido 53 no tiene referee_id
# en los datos originales y no se puede deducir -> "Unknown"
partidos["arbitro_partido"] = partidos["arbitro_partido"].fillna("Unknown")

# =============================================================
# 6) NORMALIZACIÓN DE LAS FECHAS DE LOS PARTIDOS
# =============================================================

# Las fechas vienen en muchos formatos -> se reconstruyen como DD/MM/AAAA

# Encontrar los formatos: dígitos -> 9 y palabras -> A, así los formatos iguales se ven iguales.
# 11 formas = 10 formatos ("3 de julio" y "14 de junio" son el mismo)
formas = (partidos["fecha_partido"]
          .str.replace(r"\d", "9", regex=True)
          .str.replace(r"[A-Za-z]+", "A", regex=True))
print(formas.value_counts())

# Nombres de meses -> números, para que las regex solo trabajen con dígitos.
# Solo hacen falta junio y julio (Mundial del 11/06 al 19/07)
def limpiar_fecha(texto):
    texto = re.sub(r"\b(junio|jun|june)\b", "06", texto, flags=re.IGNORECASE)
    texto = re.sub(r"\b(julio|jul|july)\b", "07", texto, flags=re.IGNORECASE)
    return texto

# Después de eso, "12 June 2026" y "Jun 14 2026" se ven iguales -> 9 patrones
format_1 = r"(\d{2})-(\d{2})-(\d{4})"
format_2 = r"(\d{2})[.](\d{2})[.](\d{4})"
format_3 = r"(\d{2})\s(\d{2})\s(\d{4})"
format_4 = r"(\d{1,2})\sde\s(\d{2})\sde\s(\d{4})"
format_5 = r"(\d{4})(\d{2})(\d{2})"
format_6 = r"(\d{4})-(\d{2})-(\d{2})T.*"
format_7 = r"(\d{2})\s(\d{2}),\s(\d{4})"
format_8 = r"(\d{2})-(\d{2})-(\d{2})"
format_9 = r"(\d{2})/(\d{2})/(\d{4})"

# Cada patrón + el orden de sus partes (d = día, m = mes, a = año).
# "ambiguo" -> algunas filas son dd/mm y otras mm/dd
formatos = [
    (format_1, "mda"),      # 06-15-2026
    (format_2, "dma"),      # 14.06.2026
    (format_3, "ambiguo"),  # 12 06 2026 / 06 14 2026
    (format_4, "dma"),      # 14 de 06 de 2026
    (format_5, "amd"),      # 20260614
    (format_6, "amd"),      # 2026-06-13T19:00:00Z
    (format_7, "mda"),      # 06 13, 2026
    (format_8, "dma"),      # 13-06-26
    (format_9, "ambiguo"),  # 11/06/2026 / 06/12/2026
]

def fechas_homog(original):
    """Identifica el patrón de una fecha y la devuelve como DD/MM/AAAA."""
    texto = limpiar_fecha(original.strip())
    for patron,orden in formatos:
        m = re.fullmatch(patron, texto)
        if m is None:
            continue
        g1, g2, g3 = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if orden == "dma":
            d, mes, a = g1, g2, g3
        elif orden == "mda":
            d, mes, a = g2, g1, g3
        elif orden == "amd":
            d, mes, a = g3, g2, g1
        else:
            # El mes solo puede ser 06 o 07. Si la 2ª parte no lo es, es mm/dd
            if g2 in (6, 7):
                d, mes, a = g1, g2, g3
            else:
                d, mes, a = g2, g1, g3
        if a < 100:   # 26 -> 2026
            a += 2000
        return f"{d:02d}/{mes:02d}/{a}"
    return None   # formato desconocido

partidos["fecha_partido"] = partidos["fecha_partido"].apply(fechas_homog)

# Comprobación: 0 nulos. El partido 65 es del 26/06 entre partidos del día 27, pero eso es
# lo que dicen los datos originales
print(partidos["fecha_partido"].isna().sum())  # 0
print(partidos["fecha_partido"].head(15))


# =============================================================
# 7) IMPUTACIÓN
# =============================================================

# valor_mercado -> media de la selección del jugador (4 decimales, como los originales)
medias_seleccion = jugadores.groupby("seleccion_nacional")["valor_mercado"].transform("mean")
jugadores["valor_mercado"] = jugadores["valor_mercado"].fillna(medias_seleccion).round(4)

print("Nulos en valor_mercado:", jugadores["valor_mercado"].isna().sum())  # 0

# calificacion_media -> regresión, un modelo para porteros y otro para el resto.
# Los jugadores con 0 minutos no se imputan: no jugaron, no hay nada que puntuar
portero = jugadores["posicion"] == "GK"
grupos = [
    (portero, ["paradas", "goles_concedidos"]),
    (~portero, ["goles", "asistencias", "tarjetas_amarillas", "tarjetas_rojas"])
]

for mask, cols in grupos:
    conocidos = jugadores[mask & jugadores["calificacion_media"].notna()]
    a_imputar = mask & jugadores["calificacion_media"].isna() & (jugadores["minutos_jugados"] > 0)
    modelo = LinearRegression().fit(conocidos[cols], conocidos["calificacion_media"])
    print("R2:", round(modelo.score(conocidos[cols], conocidos["calificacion_media"]), 2))
    jugadores.loc[a_imputar, "calificacion_media"] = modelo.predict(jugadores.loc[a_imputar, cols]).round(2)

print("Solo los jugadores con 0 minutos jugados tienen calificacion nula: ", (jugadores["calificacion_media"].isna() == (jugadores["minutos_jugados"] == 0)).all())

# minuto_evento -> interpolación entre el evento anterior y el siguiente del
# mismo partido. "both" -> el primer/último evento toma el minuto de su único vecino
def interpolar(s):
    return s.interpolate(limit_direction="both")

eventos = eventos.sort_index()
eventos["minuto_evento"] = (
    eventos.groupby("index_partido")["minuto_evento"]
    .transform(interpolar)
    .round()
    .astype(int)
)

print("Nulos en minuto_evento:", eventos["minuto_evento"].isna().sum())  # 0


# =============================================================
# 8) EXPORTAR A EXCEL
# =============================================================
# El índice (index_partido, index_evento, nombre_jugador) se exporta como primera columna
partidos.to_excel(Path(__file__).parent / "partidosWC26.xlsx")
eventos.to_excel(Path(__file__).parent / "eventosWC26.xlsx")
jugadores.to_excel(Path(__file__).parent / "jugadoresWC2026.xlsx")
