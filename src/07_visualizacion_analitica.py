from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

# Rutas del proyecto

proyecto = Path(__file__).resolve().parent.parent

ruta_datos = proyecto / "results/analytics/exportados"
ruta_graficas = proyecto / "results/graficas/analisis"

ruta_graficas.mkdir(parents=True, exist_ok=True)

# Configuracion visual

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 15,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.axisbelow": True,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
    "grid.alpha": 0.2,
    "savefig.dpi": 300
})

AZUL = "#243B53"
VERDE = "#287D65"
GRIS = "#8795A1"
ROJO = "#B85450"
DORADO = "#C69C45"

# Lectura de resultados de Hive

general = pd.read_csv(
    ruta_datos / "general.tsv", sep="\t"
)

resultados = pd.read_csv(
    ruta_datos / "resultados.tsv", sep="\t"
)

temporadas = pd.read_csv(
    ruta_datos / "temporadas.tsv", sep="\t"
)

goles = pd.read_csv(
    ruta_datos / "goles.tsv", sep="\t"
)

equipos = pd.read_csv(
    ruta_datos / "equipos.tsv", sep="\t"
)

localia = pd.read_csv(
    ruta_datos / "localia.tsv", sep="\t"
)

historico = pd.read_csv(
    ruta_datos / "historico.tsv", sep="\t"
)

temporadas = temporadas.sort_values("temporada")
resultados = resultados.sort_values("label")
goles = goles.sort_values("goles")

archivos_generados = []

# Funcion para guardar graficas

def guardar(figura, nombre):

    archivo = ruta_graficas / nombre

    figura.tight_layout()

    figura.savefig(
        archivo,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(figura)

    archivos_generados.append(archivo)

    print("Grafica generada:", nombre)


# Grafica 1: Distribucion de resultados

fig, ax = plt.subplots(figsize=(9, 5))

valores = resultados["partidos"]
etiquetas = resultados["resultado"]

total = valores.sum()

barras = ax.bar(
    etiquetas,
    valores,
    color=[VERDE, GRIS, AZUL],
    width=0.6
)

for barra, cantidad in zip(barras, valores):

    porcentaje = cantidad / total * 100

    ax.text(
        barra.get_x() + barra.get_width() / 2,
        cantidad + 25,
        f"{cantidad:,}\n({porcentaje:.2f}%)",
        ha="center",
        fontsize=11
    )

ax.set_title("Distribución de resultados de la Liga MX")
ax.set_ylabel("Número de partidos")
ax.set_ylim(0, max(valores) * 1.2)
ax.grid(axis="y")

guardar(fig, "grafica01_distribucion_resultados.png")


# Grafica 2: Partidos por temporada

fig, ax = plt.subplots(figsize=(10, 5))

barras = ax.bar(
    temporadas["temporada"].astype(str),
    temporadas["partidos"],
    color=AZUL,
    width=0.65
)

ax.bar_label(
    barras,
    padding=4,
    fontsize=10
)

ax.set_title("Partidos registrados por temporada")
ax.set_xlabel("Temporada de inicio")
ax.set_ylabel("Número de partidos")
ax.set_ylim(0, temporadas["partidos"].max() * 1.15)
ax.grid(axis="y")

guardar(fig, "grafica02_partidos_temporada.png")


# Grafica 3: Promedio de goles por temporada

fig, ax = plt.subplots(figsize=(10, 5))

ax.plot(
    temporadas["temporada"],
    temporadas["promedio_goles"],
    color=VERDE,
    marker="o",
    linewidth=2.5,
    markersize=7,
    label="Promedio por temporada"
)

promedio_general = float(
    general["promedio_goles"].iloc[0]
)

ax.axhline(
    promedio_general,
    color=GRIS,
    linestyle="--",
    linewidth=1.5,
    label=f"Promedio general: {promedio_general:.2f}"
)

for temporada, promedio in zip(
    temporadas["temporada"],
    temporadas["promedio_goles"]
):

    ax.annotate(
        f"{promedio:.2f}",
        (temporada, promedio),
        xytext=(0, 10),
        textcoords="offset points",
        ha="center",
        fontsize=10
    )

ax.set_title("Evolución del promedio de goles por partido")
ax.set_xlabel("Temporada de inicio")
ax.set_ylabel("Promedio de goles")
ax.set_xticks(temporadas["temporada"])
ax.set_ylim(0, temporadas["promedio_goles"].max() + 0.5)
ax.grid(axis="y")
ax.legend(frameon=False)

guardar(fig, "grafica03_evolucion_goles.png")


# Grafica 4: Distribucion de goles por partido

fig, ax = plt.subplots(figsize=(10, 5))

frecuencias = goles.set_index("goles")["partidos"]

frecuencias = frecuencias.reindex(
    range(int(goles["goles"].max()) + 1),
    fill_value=0
)

barras = ax.bar(
    frecuencias.index,
    frecuencias.values,
    color=AZUL,
    width=0.75
)

ax.bar_label(
    barras,
    padding=3,
    fontsize=9
)

ax.set_title("Distribución de goles totales por partido")
ax.set_xlabel("Goles anotados en el encuentro")
ax.set_ylabel("Frecuencia")
ax.set_xticks(frecuencias.index)
ax.set_ylim(0, frecuencias.max() * 1.15)
ax.grid(axis="y")

guardar(fig, "grafica04_distribucion_goles.png")


# Grafica 5: Ranking historico de equipos

ranking = equipos.sort_values(
    "puntos_por_partido",
    ascending=False
).head(15).sort_values(
    "puntos_por_partido"
)

fig, ax = plt.subplots(figsize=(10, 8))

barras = ax.barh(
    ranking["equipo"],
    ranking["puntos_por_partido"],
    color=AZUL
)

ax.bar_label(
    barras,
    fmt="%.3f",
    padding=5,
    fontsize=10
)

ax.set_title("Ranking histórico de rendimiento por equipo")
ax.set_xlabel("Promedio de puntos por partido")
ax.set_xlim(0, ranking["puntos_por_partido"].max() * 1.17)
ax.grid(axis="x")

guardar(fig, "grafica05_ranking_equipos.png")


# Grafica 6: Rendimiento ofensivo y defensivo

rendimiento = equipos.copy()

rendimiento["promedio_gf"] = (
    rendimiento["goles_favor"] /
    rendimiento["partidos"]
)

rendimiento["promedio_ga"] = (
    rendimiento["goles_contra"] /
    rendimiento["partidos"]
)

rendimiento = rendimiento.sort_values(
    "puntos_por_partido",
    ascending=False
).head(10)

rendimiento = rendimiento.iloc[::-1]

posiciones = np.arange(len(rendimiento))

fig, ax = plt.subplots(figsize=(11, 7))

ax.barh(
    posiciones - 0.18,
    rendimiento["promedio_gf"],
    height=0.34,
    color=VERDE,
    label="Goles anotados"
)

ax.barh(
    posiciones + 0.18,
    rendimiento["promedio_ga"],
    height=0.34,
    color=ROJO,
    label="Goles recibidos"
)

ax.set_yticks(posiciones)
ax.set_yticklabels(rendimiento["equipo"])
ax.set_title("Rendimiento ofensivo y defensivo")
ax.set_xlabel("Promedio de goles por partido")
ax.grid(axis="x")
ax.legend(frameon=False)

guardar(fig, "grafica06_rendimiento_ofensivo_defensivo.png")


# Grafica 7: Ventaja de localia

ventaja = localia.sort_values(
    "ventaja_localia"
)

colores = [
    VERDE if valor >= 0 else ROJO
    for valor in ventaja["ventaja_localia"]
]

fig, ax = plt.subplots(figsize=(11, 9))

barras = ax.barh(
    ventaja["equipo"],
    ventaja["ventaja_localia"],
    color=colores
)

ax.bar_label(
    barras,
    fmt="%.3f",
    padding=4,
    fontsize=9
)

ax.axvline(
    0,
    color=AZUL,
    linewidth=1
)

ax.set_title("Ventaja histórica de jugar como local")
ax.set_xlabel("Diferencia de puntos por partido: local - visitante")
ax.margins(x=0.15)
ax.grid(axis="x")

guardar(fig, "grafica07_ventaja_localia.png")


# Grafica 8: Evolucion historica de equipos

principales = equipos.sort_values(
    "puntos_por_partido",
    ascending=False
).head(5)["equipo"].tolist()

fig, ax = plt.subplots(figsize=(11, 6))

colores = [
    AZUL,
    VERDE,
    ROJO,
    DORADO,
    GRIS
]

for equipo, color in zip(principales, colores):

    datos = historico[
        historico["equipo"] == equipo
    ].sort_values("temporada")

    ax.plot(
        datos["temporada"],
        datos["puntos_por_partido"],
        marker="o",
        linewidth=2,
        color=color,
        label=equipo
    )

ax.set_title("Evolución histórica de los cinco equipos mejor clasificados")
ax.set_xlabel("Temporada de inicio")
ax.set_ylabel("Promedio de puntos por partido")
ax.set_xticks(temporadas["temporada"])
ax.set_ylim(0, 3)
ax.grid(axis="y")
ax.legend(frameon=False, loc="best")

guardar(fig, "grafica08_evolucion_equipos.png")


# Validacion final

assert len(archivos_generados) == 8

for archivo in archivos_generados:

    assert archivo.exists()
    assert archivo.stat().st_size > 0

print("\nTotal de graficas:", len(archivos_generados))
print("Formato de imagen: PNG")
print("Resolucion: 300 DPI")
print("Directorio:", ruta_graficas)
print("VISUALIZACION ANALITICA COMPLETADA")
