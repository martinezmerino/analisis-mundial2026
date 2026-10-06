"""
Bloque 1 - Data cleaning and processing (World Cup 2026)

Reads the raw CSV files in data/, builds three DataFrames (partidos, eventos,
jugadores) with only the columns required by the assignment, cleans and
imputes them, and exports them to Excel.
"""
import pandas as pd
import numpy as np
import re
from pathlib import Path
from sklearn.linear_model import LinearRegression

# Folder that contains this script + "data" -> works on any computer
DATA_DIR = Path(__file__).parent / "data"

# Wider console output so printed tables are not cut
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)

# =============================================================
# 1) LOAD AND INITIAL EXPLORATION
# =============================================================
# Files NOT loaded:
#   - 2001eurocopa_fem_stats.csv -> Women's Euro 2001, different tournament
#   - matches_mundial202.csv     -> World Cup 2022 (Qatar), different tournament
#   - 2026match_lineups.csv      -> lineups; no required column depends on it
#
# Separators differ between files (',' or ';') and some files start with a
# BOM, so every file is read with encoding="utf-8-sig".

matches_raw = pd.read_csv(DATA_DIR / "matches_mundial2026.csv", sep=";", encoding="utf-8-sig")
stages_raw = pd.read_csv(DATA_DIR / "tournament_stages.csv", sep=",", encoding="utf-8-sig")
venues_raw = pd.read_csv(DATA_DIR / "worldcup_venues.csv", sep=";", encoding="utf-8-sig")
referees_raw = pd.read_csv(DATA_DIR / "index_referees.csv", sep=";", encoding="utf-8-sig")
teams_raw = pd.read_csv(DATA_DIR / "2026nationalteams.csv", sep=",", encoding="utf-8-sig")
squads_raw = pd.read_csv(DATA_DIR / "2026squads_and_players.csv", sep=";", encoding="utf-8-sig")
stats_raw = pd.read_csv(DATA_DIR / "2026player_stats.csv", sep=";", encoding="utf-8-sig")
register_raw = pd.read_csv(DATA_DIR / "2026match_register.csv", sep=";", encoding="utf-8-sig")

# Group the raw tables so they can be explored in a loop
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
    """Print a quick overview of a DataFrame: size, types, nulls, duplicates."""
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
# 2-3) BUILD DATAFRAMES
# =============================================================

# -------------------------------------------------------------
# Clean the lookup tables BEFORE merging
# -------------------------------------------------------------
# If a lookup table has duplicated rows, every merge with it would
# duplicate the matches too, so they are cleaned first.

# 6 matches appear twice -> keep the 104 real matches
matches_raw = matches_raw.drop_duplicates()
# Duplicated stages + trailing spaces ("Quarter-finals ")
stages_raw = stages_raw.drop_duplicates()
stages_raw["stage_name"] = stages_raw["stage_name"].str.strip()
# Duplicated venues + inconsistent country codes ("usa" vs "USA")
venues_raw = venues_raw.drop_duplicates()
venues_raw['country'] = venues_raw['country'].str.upper()
# Rows without team_id are fake teams (Tibet, Real Madrid...) -> 48 real teams
teams_raw = teams_raw.dropna(subset=['team_id']).drop_duplicates()
# Duplicated referees + repeated column "referee_id.1"
referees_raw = referees_raw.drop_duplicates().drop(columns=['referee_id.1'])
print(len(matches_raw), len(teams_raw))   # should be 104 and 48

# -------------------------------------------------------------
# PARTIDOS
# -------------------------------------------------------------
# matches_raw only contains ids (stage, venue, referee, teams), so each id
# is replaced by its name by merging with the corresponding lookup table.

# Round name (Group Stage, Round of 32...)
partidos = matches_raw.merge(stages_raw[["stage_id", "stage_name"]], on="stage_id", how="left")
# Stadium, city and country
partidos = partidos.merge(venues_raw[["venue_id", "stadium_name", "city", "country"]], on="venue_id", how="left")
# Referee name
partidos = partidos.merge(referees_raw[["referee_id","name"]],on="referee_id", how="left")
# Team names: merged twice (home and away). Each time the name is renamed
# and the helper team_id column dropped, to avoid team_name_x / team_name_y
partidos = partidos.merge(teams_raw[["team_id","team_name"]],left_on="home_team_id", right_on="team_id", how="left")
partidos = partidos.rename(columns={"team_name":"seleccion_local"}).drop(columns=["team_id"])
partidos = partidos.merge(teams_raw[["team_id","team_name"]],left_on="away_team_id",right_on="team_id",how="left")
partidos = partidos.rename(columns={"team_name":"seleccion_visitante"}).drop(columns=["team_id"])

def prorroga(resultado):
    """Return "SI" if the match went to extra time (AET or penalties), "NO" otherwise."""
    if resultado == "AET" or resultado == "Penalties":
        return "SI"
    else:
        return "NO"
partidos["prorroga"] = partidos["result_type"].apply(prorroga)

# Penalty shootout scores come multiplied by 10 (20, 30, 40) -> divide by 10.
# Matches without a shootout are NaN -> 0, as required ("0 si no aplica")
partidos["home_penalty_score"] = partidos["home_penalty_score"].apply(lambda x: x/10).fillna(0).astype(int)
partidos["away_penalty_score"] = (partidos["away_penalty_score"]/10).fillna(0).astype(int)

# Rename to the column names required by the assignment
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
# index_partido as index + keep only the 13 required columns, in order
partidos = partidos.set_index("index_partido")
partidos = partidos[["fecha_partido", "ronda","estadio","ciudad_partido","pais_partido","seleccion_local",
                    "seleccion_visitante","marcador_local","marcador_visitante","prorroga",
                    "penalty_local","penalty_visitante","arbitro_partido"]] 

# Check: should be (104, 13). fecha_partido is still mixed -> fixed in step 6
print(partidos.shape)
print(partidos.head())

# -------------------------------------------------------------
# Fix player names (used as key in eventos and as index in jugadores)
# -------------------------------------------------------------
# Fix player names: "Mc" and repeated footbal player names
# 7 players appear truncated as "Mc" in squads. stats_raw has the full name
# and both files list the players in the same order (same player_id per row)
mc = squads_raw["player_name"] == "Mc"
squads_raw.loc[mc,"player_name"] = stats_raw.loc[mc,"player_name"]

# Add the national team name to each player (needed for seleccion_evento
# and seleccion_nacional)
squads_raw = squads_raw.merge(teams_raw[["team_id", "team_name"]],on="team_id",how="left")
# Two different players are called "Ali Ahmed" (Canada and Saudi Arabia).
# Since nombre_jugador must be a unique index, the team is appended:
# "Ali Ahmed (Canada)". This is done AFTER fixing "Mc" so those 7 rows
# are not detected as duplicates.
mask_duplicated_players = squads_raw["player_name"].duplicated(keep=False)
squads_raw.loc[mask_duplicated_players, "player_name"] = (
    squads_raw.loc[mask_duplicated_players, "player_name"]
    + " (" + squads_raw.loc[mask_duplicated_players, "team_name"] + ")"
)
print(squads_raw[squads_raw["player_name"].str.contains("Ali Ahmed")][["player_name", "team_name"]])

# -------------------------------------------------------------
# EVENTOS
# -------------------------------------------------------------
# register_raw only has player_id -> merge with squads to get the player name
# and his national team. The team is taken from the PLAYER and not from the
# register's team_id, because in own goals that team_id is the rival's.
eventos = register_raw.merge(squads_raw[["player_id","player_name","team_name"]],on="player_id",how="left")
# Rename to the column names required by the assignment
eventos = eventos.rename(columns={
    "event_id": "index_evento",
    "minute": "minuto_evento",
    "match_id": "index_partido",
    "player_name": "nombre_jugador",
    "event_type": "tipo_evento",
    "team_name": "seleccion_evento",
})
# index_evento as index + keep only the 5 required columns, in order
eventos = eventos.set_index("index_evento")
eventos = eventos[["minuto_evento", "index_partido", "nombre_jugador",
                    "tipo_evento", "seleccion_evento"]]

# Check: (864, 5) before cleaning. Empty rows, impossible minutes and
# duplicates are still here -> treated in the cleaning steps (4-5)
print(eventos.shape)    # (864, 5)
print(eventos.head())

# -------------------------------------------------------------
# JUGADORES
# -------------------------------------------------------------
# Personal data comes from squads_raw (names already fixed, team, club,
# caps, position, market value). Tournament stats come from stats_raw.
# From stats_raw we do NOT take:
#   - player_name -> corrupted encoding ("JosŽ")
#   - position    -> already in squads (would create position_x / position_y)
#   - matches_started, shots_on_target, penalty_goals, own_goals,
#     clean_sheets, "Unnamed: 18" -> not required by the assignment
jugadores =squads_raw[["player_id", "player_name", "team_name", 
                       "club_team", "caps", "position", "market_value_eur"]].merge(
    stats_raw[["player_id", "matches_played", "minutes_played", "goals", "assists", "shots",
    "yellow_cards", "red_cards", "saves", "goals_conceded", "average_rating"]],
    on="player_id", how="left"
    )
# Rename to the column names required by the assignment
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

# nombre_jugador as index + keep only the 15 required columns, in order
jugadores = jugadores.set_index("nombre_jugador")
jugadores = jugadores[["seleccion_nacional", "club_jugador", "partidos_seleccion", "posicion",
                       "valor_mercado", "partidos_jugados", "minutos_jugados", "goles",
                       "asistencias", "tiros", "tarjetas_amarillas", "tarjetas_rojas",
                       "paradas", "goles_concedidos", "calificacion_media"]]

# Check: should be (1248, 15). Nulls in valor_mercado and calificacion_media
# are imputed in step 7; nulls in stats are handled in the cleaning step
print(jugadores.shape)
print(jugadores.head())

# =============================================================
# 4-5) CLEANING: DUPLICATES, NULLS AND ANOMALIES
# =============================================================

# -------------------------------------------------------------
# EVENTOS
# -------------------------------------------------------------
# 15 empty rows (negative event_id, every other value NaN) -> no information, remove
eventos = eventos.dropna(subset=["index_partido"])
# 15 exact duplicates. duplicated() ignores the index, so index_evento is
# turned back into a column first so it is also compared
eventos = eventos.reset_index().drop_duplicates().set_index("index_evento")

# Minutes > 121 are copies of existing events (e.g. Haaland 43' and 420') -> delete
mask_too_high = eventos["minuto_evento"] > 121
eventos = eventos[~mask_too_high]

# Negative minutes: the event is real but the minute is wrong -> NaN, imputed later
mask_negative = eventos["minuto_evento"] < 0
eventos.loc[mask_negative, "minuto_evento"] = np.nan

# Event type consistency: "Review VAR" and "VAR Review" are the same event -> unify
eventos["tipo_evento"] = eventos["tipo_evento"].replace("Review VAR", "VAR Review")

# Penalty shootout events are always recorded at minute 121 in this dataset.
# The 5 without minute are set to 121 instead of being interpolated, since
# interpolation would give them a regular-time minute
eventos_mask_penalties1 = eventos["tipo_evento"].str.contains("Shootout")
eventos_mask_penalties2 = eventos["minuto_evento"].isna()
eventos.loc[eventos_mask_penalties1 & eventos_mask_penalties2,"minuto_evento"] = 121

# Check: 829 events, unique index, minutes between 1 and 121.
# The remaining 38 NaN minutes are imputed by interpolation in step 7
print(eventos.shape)                 # (829, 5)
print(eventos.index.is_unique)       # True -> no repeated index_evento
print(eventos["tipo_evento"].value_counts())
print(eventos["minuto_evento"].describe())   # min >= 1, max <= 121


# -------------------------------------------------------------
# JUGADORES
# -------------------------------------------------------------
# A value of 0 here means "missing", not a real value:
#   - calificacion_media = 0 -> 18 players with 1-2 minutes; a 0/10 rating
#     is impossible. Imputed later by regression (step 7)
#   - valor_mercado = 0 -> 1 player; an international player is never worth 0.
#     Imputed later with the team mean (step 7)
mask_jugadores_1 = jugadores['calificacion_media'] == 0
mask_jugadores_2 =  jugadores['valor_mercado'] == 0
jugadores.loc[mask_jugadores_1,'calificacion_media'] = np.nan
jugadores.loc[mask_jugadores_2,'valor_mercado'] = np.nan

# 107 players who DID play have no shots recorded -> filled with the median
# shots of their position (a forward shoots more than a defender). Median is
# used instead of mean because shots are very skewed (max 41).
# This is done BEFORE setting non-players to 0: at this point only players
# who played have shots, so the median is not lowered by the 213 zeros
jugadores['tiros'] = jugadores['tiros'].fillna(
    jugadores.groupby('posicion')['tiros'].transform("median"))

# 213 players with 0 minutes have NaN stats -> if they did not play,
# their goals, assists, shots and cards are 0 (overwrites the median above)
mask_no_jugaron = jugadores['minutos_jugados'] == 0
cols = ["goles", "asistencias", "tiros", "tarjetas_amarillas", "tarjetas_rojas"]
jugadores.loc[mask_no_jugaron, cols] = 0

# Saves and goals conceded only exist for goalkeepers -> 0 for outfield players
mask_no_portero = jugadores['posicion'] != "GK"
jugadores.loc[mask_no_portero,"paradas"] = 0
jugadores.loc[mask_no_portero,"goles_concedidos"] = 0

# Count columns were float only because of the NaN -> integer type
# (valor_mercado and calificacion_media stay float: decimals + pending imputation)
cols_int = ["goles", "asistencias", "tiros", "tarjetas_amarillas",
            "tarjetas_rojas", "paradas", "goles_concedidos"]
jugadores[cols_int] = jugadores[cols_int].astype(int)

# -------------------------------------------------------------
# PARTIDOS
# -------------------------------------------------------------
# No duplicates left (removed before the merges). Match 53 has no referee_id
# in the source data and it cannot be deduced -> "Unknown"
partidos["arbitro_partido"] = partidos["arbitro_partido"].fillna("Unknown")

# =============================================================
# 6) MATCH DATES NORMALIZATION
# =============================================================

# Dates come in many formats -> rebuilt as DD/MM/AAAA

# Find the formats: digits -> 9 and words -> A, so equal formats look the same.
# 11 shapes = 10 formats ("3 de julio" and "14 de junio" are the same one)
formas = (partidos["fecha_partido"]
          .str.replace(r"\d", "9", regex=True)
          .str.replace(r"[A-Za-z]+", "A", regex=True))
print(formas.value_counts())

# Month names -> numbers, so the regex only deal with digits.
# Only June and July needed (World Cup from 11/06 to 19/07)
def limpiar_fecha(texto):
    texto = re.sub(r"\b(junio|jun|june)\b", "06", texto, flags=re.IGNORECASE)
    texto = re.sub(r"\b(julio|jul|july)\b", "07", texto, flags=re.IGNORECASE)
    return texto

# After that, "12 June 2026" and "Jun 14 2026" look the same -> 9 patterns
format_1 = r"(\d{2})-(\d{2})-(\d{4})"
format_2 = r"(\d{2})[.](\d{2})[.](\d{4})"
format_3 = r"(\d{2})\s(\d{2})\s(\d{4})"
format_4 = r"(\d{1,2})\sde\s(\d{2})\sde\s(\d{4})"
format_5 = r"(\d{4})(\d{2})(\d{2})"
format_6 = r"(\d{4})-(\d{2})-(\d{2})T.*"
format_7 = r"(\d{2})\s(\d{2}),\s(\d{4})"
format_8 = r"(\d{2})-(\d{2})-(\d{2})"
format_9 = r"(\d{2})/(\d{2})/(\d{4})"

# Each pattern + the order of its parts (d = day, m = month, a = year).
# "ambiguo" -> some rows are dd/mm and others mm/dd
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
    """Find the pattern of a date and return it as DD/MM/AAAA."""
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
            # The month can only be 06 or 07. If the 2nd part isn't, it's mm/dd
            if g2 in (6, 7):
                d, mes, a = g1, g2, g3
            else:
                d, mes, a = g2, g1, g3
        if a < 100:   # 26 -> 2026
            a += 2000
        return f"{d:02d}/{mes:02d}/{a}"
    return None   # unknown format

partidos["fecha_partido"] = partidos["fecha_partido"].apply(fechas_homog)

# Check: 0 nulls. Match 65 is 26/06 among matches of the 27th, but that's
# what the source data says
print(partidos["fecha_partido"].isna().sum())  # 0
print(partidos["fecha_partido"].head(15))


# =============================================================
# 7) IMPUTATION
# =============================================================

# valor_mercado -> mean of the player's team (4 decimals, like the originals)
medias_seleccion = jugadores.groupby("seleccion_nacional")["valor_mercado"].transform("mean")
jugadores["valor_mercado"] = jugadores["valor_mercado"].fillna(medias_seleccion).round(4)

print("Nulos en valor_mercado:", jugadores["valor_mercado"].isna().sum())  # 0

# calificacion_media -> regression, one model for GK and one for the rest.
# Players with 0 minutes are not imputed: they didn't play, nothing to rate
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

# minuto_evento -> interpolation between the previous and next event of the
# same match. "both" -> first/last events take their only neighbour's minute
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
# 8) EXPORT TO EXCEL
# =============================================================
# The index (index_partido, index_evento, nombre_jugador) is exported as the first column
partidos.to_excel(Path(__file__).parent / "partidosWC26.xlsx")
eventos.to_excel(Path(__file__).parent / "eventosWC26.xlsx")
jugadores.to_excel(Path(__file__).parent / "jugadoresWC2026.xlsx")
