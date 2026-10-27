import pandas as pd
import plotly.express as px
import streamlit as st


def cargar_datos():
    partidos = pd.read_excel("partidosWC26.xlsx")
    eventos = pd.read_excel("eventosWC26.xlsx")
    jugadores = pd.read_excel("jugadoresWC2026.xlsx")
    return partidos, eventos, jugadores
