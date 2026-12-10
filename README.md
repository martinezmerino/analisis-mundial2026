# Análisis Resumen del Mundial 2026

Proyecto colaborativo de **Adquisición y Visualización de Datos** (Grado IMAT, Comillas ICAI, curso 2026/27).

**Autores:** Pablo Martínez y Santiago Quemada.

El proyecto analiza los partidos, eventos y jugadores del Mundial 2026 en cuatro bloques:

| Bloque | Contenido | Archivo principal |
|---|---|---|
| 1 | Limpieza, tratamiento e imputación de los datasets originales con pandas | `bloque1_limpieza.py` |
| 2 | Tres análisis visuales (ventanas de partido, rendimiento de jugadores e impacto arbitral) con Plotly y Streamlit | `bloque2_dashboard.py` |
| 3 | Cuadro de mando por selección en Power BI | `Bloque3_CuadroMando_Mundial2026.pbix` |
| 4 | Datos obtenidos vía API (football-data.org y OpenStreetMap) y dashboard con Plotly y Streamlit | `bloque4_api.py` |

## Estructura del repositorio

```
├── data/                                   # CSV originales del enunciado (entrada del bloque 1)
├── bloque1_limpieza.py                     # Bloque 1: limpieza e imputación
├── partidosWC26.xlsx                       # ┐
├── eventosWC26.xlsx                        # ├ Salida del bloque 1 (entrada de los bloques 2, 3 y 4)
├── jugadoresWC2026.xlsx                    # ┘
├── bloque2_dashboard.py                    # Bloque 2: dashboard de análisis
├── Bloque2_Analisis_..._Quemada.pptx       # Bloque 2: presentación con gráficos y conclusiones
├── Bloque3_CuadroMando_Mundial2026.pbix    # Bloque 3: cuadro de mando de Power BI
├── bloque4_api.py                          # Bloque 4: consultas a las APIs y dashboard
├── plantillas_WC26_api.xlsx                # ┐
├── jugadores_5ligas_api.xlsx               # ├ Bloque 4: respuestas de las APIs guardadas (caché)
├── estadiosWC26.xlsx                       # │  (estadiosWC26.xlsx es el Excel de entrada del ej. 6)
├── estadiosWC26_coordenadas.xlsx           # ┘
├── requirements.txt                        # Librerías de Python necesarias
├── .env.example                            # Plantilla para el token de la API (bloque 4)
└── .gitignore
```

## Instalación

Se necesita **Python 3.11 o superior** (el proyecto se ha probado con Python 3.13).

```bash
git clone https://github.com/martinezmerino/analisis-mundial2026.git
cd analisis-mundial2026
pip install -r requirements.txt
```

## Ejecución

Todos los scripts localizan sus archivos a partir de la carpeta en la que están, así que se pueden ejecutar desde cualquier directorio.

### Bloque 1: limpieza de datos

```bash
python bloque1_limpieza.py
```

Lee los CSV de `data/` y genera `partidosWC26.xlsx`, `eventosWC26.xlsx` y `jugadoresWC2026.xlsx`. Estos Excel ya están en el repositorio, así que no hace falta ejecutar este bloque para usar los demás.

### Bloque 2: dashboard de análisis

```bash
streamlit run bloque2_dashboard.py
```

Se abre en el navegador. Tiene los tres análisis pedidos: ventanas de partidos, rendimiento de jugadores clave e impacto arbitral. Las conclusiones están en la presentación `.pptx`.

### Bloque 3: cuadro de mando

Abrir `Bloque3_CuadroMando_Mundial2026.pbix` con **Power BI Desktop**. El modelo usa los tres Excel del bloque 1.

Si Power BI no encuentra los Excel (por ejemplo, al abrirlo en otro ordenador), hay que actualizar la ruta en **Transformar datos → Configuración de origen de datos → Cambiar origen**, indicar la carpeta del repositorio y pulsar **Actualizar**.

### Bloque 4: APIs y dashboard

```bash
streamlit run bloque4_api.py
```

El dashboard tiene una pestaña por ejercicio:

| Pestaña | Ejercicio | Fuente de datos |
|---|---|---|
| Ej. 3 - Fecha de nacimiento | Distribución del mes de nacimiento de los jugadores del Mundial (efecto de la edad relativa) | football-data.org |
| Ej. 4 - 5 Grandes Ligas | Mundialistas que juegan en LaLiga, Premier League, Bundesliga, Serie A y Ligue 1, y comparación con los Mundiales 2018 y 2022 | football-data.org |
| Ej. 6 y 7 - Estadios | Coordenadas de los estadios y mapa de Norteamérica con partidos y goles por estadio, filtrable por ronda | OpenStreetMap (Nominatim) |

**No hace falta token para ejecutarlo.** Las respuestas de las APIs están guardadas en los Excel de caché del repositorio, y el script solo consulta una API cuando falta su Excel.

Para volver a descargar los datos:

1. Registrarse en [football-data.org](https://www.football-data.org/) (el token llega por correo).
2. Copiar `.env.example` como `.env` y poner el token en `FOOTBALL_DATA_TOKEN`. El `.env` está en el `.gitignore`, así que el token nunca se sube al repositorio.
3. Borrar el Excel de caché que se quiera actualizar y volver a ejecutar el dashboard.

#### APIs utilizadas

- **football-data.org (v4).** Se eligió frente a api-football porque permite obtener plantillas completas con muy pocas llamadas, y el plan gratuito permite 10 llamadas por minuto:
  - `/competitions/WC/teams`: las 48 selecciones del Mundial con sus plantillas y fechas de nacimiento (1 llamada).
  - `/competitions/{PD, PL, BL1, SA, FL1}/teams`: todos los equipos de las 5 grandes ligas con sus plantillas (5 llamadas).

  Los jugadores del Mundial y los de las ligas se cruzan por el identificador de la API, que es el mismo en todas las competiciones.
- **OpenStreetMap: Nominatim.** La API v0.6 de OpenStreetMap sirve para editar el mapa y no busca lugares por nombre. Para pasar del nombre de un estadio a sus coordenadas se usa Nominatim, el buscador oficial de OpenStreetMap. Se respetan sus normas de uso: como máximo 1 petición por segundo y un `User-Agent` que identifica la aplicación. Los nombres FIFA de los estadios (por ejemplo "Dallas Stadium (AT&T Stadium)") no existen en el mapa, así que con una expresión regular se extrae el nombre real, el que va entre paréntesis.

#### Conclusiones del Bloque 4

**Ej. 3: fecha de nacimiento**

- *Representatividad:* hay fecha para 1.247 de 1.248 jugadores, así que la muestra es prácticamente completa.
- *Resultado:* el 28,8 % nació en el primer trimestre (24,7 % esperado) y solo el 20,4 % en el cuarto (25,2 % esperado). La diferencia es significativa (χ², p ≈ 0,0001).
- *Conclusión:* se confirma el **efecto de la edad relativa**. En categorías inferiores, los nacidos a principios de año son más maduros físicamente, se les selecciona más y esa ventaja llega hasta la élite.

**Ej. 4: 5 grandes ligas**

- *Representatividad:* los datos de las ligas están completos (96 clubes con plantillas completas), pero son de la temporada actual (2026-27). Por eso miden dónde juegan *hoy* los mundialistas, no dónde jugaban durante el Mundial.
- *Ligas:* 463 de 1.248 jugadores (37,1 %) juegan en las 5 grandes ligas. Por número de jugadores, el orden es Premier League (161), Bundesliga (91), Serie A (77), LaLiga (73) y Ligue 1 (61).
- *Selecciones:* la desigualdad es enorme. España (96 %), Francia, Alemania e Inglaterra (92 %) tienen casi toda su plantilla en estas ligas, mientras que Catar, Irán, Irak, Sudáfrica, Panamá y Curazao no tienen ningún jugador.
- *Impacto de la ampliación:* el número absoluto de jugadores de las 5 grandes ligas sube (385 → 417 → 463), pero su proporción cae del 52,3 % (2018) y el 50,2 % (2022) al 37,1 %. Las 16 selecciones nuevas juegan sobre todo en otras ligas y diluyen su peso.

## Flujo de trabajo con Git

Cada bloque se ha desarrollado en su propia rama (`bloque1`, `bloque2`, `bloque3`, `bloque4`), con commits por ejercicio. Al terminar cada bloque, su rama se ha integrado en `main` con un merge.
