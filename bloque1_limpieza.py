"""
Bloque 1 - Data cleaning and processing (World Cup 2026)
"""
import pandas as pd
import numpy as np
import re
from pathlib import Path

# Folder that contains this script + "data" -> works on any computer
DATA_DIR = Path(__file__).parent / "data"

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