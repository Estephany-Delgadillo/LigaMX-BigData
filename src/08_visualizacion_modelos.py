import json

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

# Rutas del proyecto

proyecto = Path(__file__).resolve().parent.parent

ruta_metricas = proyecto / "results/metricas"
ruta_predicciones = proyecto / "results/predicciones"
ruta_graficas = proyecto / "results/graficas/modelos"

ruta_graficas.mkdir(parents=True, exist_ok=True)

# Configuracion visual

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 14,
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

# Modelos evaluados

modelos = [
    "baseline",
    "logistic_regression",
    "decision_tree",
    "random_forest"
]

nombres = {
    "baseline": "Baseline",
    "logistic_regression": "Regresión logística",
    "decision_tree": "Árbol de decisión",
    "random_forest": "Random Forest"
}

colores = {
    "baseline": GRIS,
    "logistic_regression": AZUL,
    "decision_tree": DORADO,
    "random_forest": VERDE
}

clases = [
    "Victoria local",
    "Empate",
    "Victoria visitante"
]

# Lectura de metricas

validacion = pd.read_csv(
    ruta_metricas / "mejores_modelos_validacion.csv"
).set_index("modelo").loc[modelos]

prueba = pd.read_csv(
    ruta_metricas / "metricas_prueba.csv"
).set_index("modelo").loc[modelos]

metricas_clases = pd.read_csv(
    ruta_metricas / "metricas_clases_prueba.csv"
)

importancias = pd.read_csv(
    ruta_metricas / "importancia_variables.csv"
)

with open(
    ruta_metricas / "matrices_confusion_prueba.json",
    encoding="utf-8"
) as archivo:
    matrices = json.load(archivo)

predicciones = {
    modelo: pd.read_csv(
        ruta_predicciones / f"test_{modelo}.csv"
    )
    for modelo in modelos
}

etiquetas = [nombres[m] for m in modelos]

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


# Grafica 9: Accuracy y F1 macro

fig, ax = plt.subplots(figsize=(11, 6))

x = np.arange(len(modelos))

ancho = 0.35

barras1 = ax.bar(
    x - ancho / 2,
    prueba["accuracy"],
    ancho,
    color=AZUL,
    label="Accuracy"
)

barras2 = ax.bar(
    x + ancho / 2,
    prueba["f1_macro"],
    ancho,
    color=VERDE,
    label="F1-score macro"
)

for barras in [barras1, barras2]:

    ax.bar_label(
        barras,
        labels=[
            f"{barra.get_height():.1%}"
            for barra in barras
        ],
        padding=4
    )

ax.set_title("Comparación del rendimiento predictivo")
ax.set_ylabel("Rendimiento")
ax.set_xticks(x)
ax.set_xticklabels(etiquetas)
ax.yaxis.set_major_formatter(PercentFormatter(1))
ax.set_ylim(0, 0.65)
ax.legend(frameon=False)
ax.grid(axis="y")

guardar(fig, "grafica09_comparacion_modelos.png")


# Grafica 10: Validacion frente a prueba

fig, ejes = plt.subplots(
    1, 2,
    figsize=(15, 6)
)

for ax, metrica, titulo in zip(
    ejes,
    ["accuracy", "f1_macro"],
    ["Accuracy", "F1-score macro"]
):

    barras1 = ax.bar(
        x - ancho / 2,
        validacion[metrica],
        ancho,
        color=GRIS,
        label="Validación"
    )

    barras2 = ax.bar(
        x + ancho / 2,
        prueba[metrica],
        ancho,
        color=VERDE,
        label="Prueba"
    )

    for barras in [barras1, barras2]:

        ax.bar_label(
            barras,
            labels=[
                f"{barra.get_height():.1%}"
                for barra in barras
            ],
            padding=3,
            fontsize=9
        )

    ax.set_title(titulo)
    ax.set_xticks(x)
    ax.set_xticklabels(
        etiquetas,
        rotation=20,
        ha="right"
    )

    ax.set_ylim(0, 0.65)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(frameon=False)
    ax.grid(axis="y")

fig.suptitle(
    "Comparación entre validación y prueba",
    fontsize=16,
    fontweight="bold"
)

guardar(fig, "grafica10_validacion_vs_prueba.png")


# Grafica 11: Matrices de confusion

fig, ejes = plt.subplots(
    2, 2,
    figsize=(13, 11),
    constrained_layout=True
)

maximo = max(
    np.array(matrices[m]).max()
    for m in modelos
)

for ax, modelo in zip(
    ejes.flatten(),
    modelos
):

    matriz = np.array(matrices[modelo])

    assert matriz.shape == (3, 3)
    assert matriz.sum() == 170

    imagen = ax.imshow(
        matriz,
        cmap="Blues",
        vmin=0,
        vmax=maximo
    )

    for i in range(3):

        for j in range(3):

            valor = matriz[i, j]

            ax.text(
                j,
                i,
                str(valor),
                ha="center",
                va="center",
                fontsize=15,
                fontweight="bold",
                color=(
                    "white"
                    if valor > maximo / 2
                    else AZUL
                )
            )

    ax.set_title(nombres[modelo])

    ax.set_xticks(range(3))
    ax.set_yticks(range(3))

    ax.set_xticklabels(
        clases,
        rotation=25,
        ha="right"
    )

    ax.set_yticklabels(clases)

    ax.set_xlabel("Resultado predicho")
    ax.set_ylabel("Resultado real")

fig.suptitle(
    "Matrices de confusión del conjunto de prueba",
    fontsize=16,
    fontweight="bold"
)

fig.colorbar(
    imagen,
    ax=ejes.ravel().tolist(),
    shrink=0.75,
    label="Número de partidos"
)

archivo = ruta_graficas / "grafica11_matrices_confusion.png"

fig.savefig(
    archivo,
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

archivos_generados.append(archivo)

print("Grafica generada:", archivo.name)


# Funcion para calcular curvas ROC

def calcular_roc(y_real, probabilidades):

    y_real = np.asarray(y_real, dtype=int)

    probabilidades = np.asarray(
        probabilidades,
        dtype=float
    )

    orden = np.argsort(
        -probabilidades,
        kind="mergesort"
    )

    y_real = y_real[orden]

    probabilidades = probabilidades[orden]

    positivos = y_real.sum()

    negativos = len(y_real) - positivos

    assert positivos > 0
    assert negativos > 0

    indices = np.r_[
        np.where(
            np.diff(probabilidades) != 0
        )[0],
        len(probabilidades) - 1
    ]

    tp = np.cumsum(y_real)[indices]

    fp = (
        np.cumsum(1 - y_real)[indices]
    )

    tpr = np.r_[0, tp / positivos]

    fpr = np.r_[0, fp / negativos]

    auc = np.trapz(tpr, fpr)

    return fpr, tpr, auc


# Grafica 12: Curvas ROC multiclase

columnas_probabilidad = [
    "prob_local",
    "prob_empate",
    "prob_visitante"
]

fig, ejes = plt.subplots(
    1, 3,
    figsize=(16, 5.5)
)

for clase, ax in enumerate(ejes):

    for modelo in modelos:

        datos = predicciones[modelo]

        y_real = (
            datos["label"] == clase
        ).astype(int)

        probabilidades = datos[
            columnas_probabilidad[clase]
        ]

        fpr, tpr, auc = calcular_roc(
            y_real,
            probabilidades
        )

        auc_spark = metricas_clases.loc[
            (
                metricas_clases["modelo"] == modelo
            ) &
            (
                metricas_clases["clase"] == clase
            ),
            "auc_roc"
        ].iloc[0]

        assert np.isclose(
            auc,
            auc_spark,
            atol=1e-6
        )

        ax.plot(
            fpr,
            tpr,
            color=colores[modelo],
            linewidth=2,
            label=f"{nombres[modelo]} ({auc:.3f})"
        )

    ax.plot(
        [0, 1],
        [0, 1],
        linestyle="--",
        color="#BBBBBB",
        linewidth=1
    )

    ax.set_title(clases[clase])
    ax.set_xlabel("Tasa de falsos positivos")
    ax.set_ylabel("Tasa de verdaderos positivos")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.legend(
        frameon=False,
        fontsize=8,
        loc="lower right"
    )

    ax.grid(alpha=0.2)

fig.suptitle(
    "Curvas ROC multiclase: estrategia One-vs-Rest",
    fontsize=16,
    fontweight="bold"
)

guardar(fig, "grafica12_curvas_roc.png")


# Grafica 13: AUC y Log Loss

fig, ejes = plt.subplots(
    1, 2,
    figsize=(14, 6)
)

for ax, metrica, titulo in zip(
    ejes,
    ["auc_macro", "log_loss"],
    [
        "AUC-ROC macro (mayor es mejor)",
        "Log Loss (menor es mejor)"
    ]
):

    barras = ax.bar(
        etiquetas,
        prueba[metrica],
        color=[
            colores[m] for m in modelos
        ]
    )

    ax.bar_label(
        barras,
        fmt="%.3f",
        padding=4
    )

    ax.set_title(titulo)
    ax.tick_params(axis="x", rotation=20)
    ax.set_ylim(
        0,
        prueba[metrica].max() * 1.2
    )

    ax.grid(axis="y")

    if metrica == "auc_macro":

        ax.set_ylim(0, 1)

        ax.axhline(
            0.5,
            linestyle="--",
            color=ROJO,
            label="Referencia aleatoria"
        )

        ax.legend(frameon=False)

guardar(fig, "grafica13_auc_logloss.png")


# Traduccion de nombres de variables

def traducir_variable(variable):

    traducciones = {
        "wins_last5": "Victorias recientes",
        "draws_last5": "Empates recientes",
        "avg_gf_last5": "Goles anotados recientes",
        "avg_ga_last5": "Goles recibidos recientes",
        "avg_points_last5": "Puntos recientes",
        "avg_gd_last5": "Diferencia de goles reciente",
        "historical_win_rate": "Victorias históricas",
        "historical_avg_gf": "Goles anotados históricos",
        "historical_avg_ga": "Goles recibidos históricos",
        "historical_avg_points": "Puntos históricos",
        "venue_matches_previous": "Partidos por condición",
        "venue_win_rate": "Victorias por condición",
        "venue_avg_gf": "Goles anotados por condición",
        "venue_avg_ga": "Goles recibidos por condición",
        "venue_avg_points": "Puntos por condición",
        "h2h_matches_previous": "Enfrentamientos previos",
        "h2h_win_rate": "Victorias contra el rival",
        "h2h_avg_points": "Puntos contra el rival",
        "days_rest": "Tiempo entre partidos",
        "is_playoff": "Fase eliminatoria"
    }

    for prefijo, etiqueta in [
        ("home_", "Local"),
        ("away_", "Visitante"),
        ("diff_", "Diferencia")
    ]:

        if variable.startswith(prefijo):

            base = variable[len(prefijo):]

            return (
                etiqueta + ": " +
                traducciones.get(base, base)
            )

    return traducciones.get(variable, variable)


# Grafica 14: Importancia de caracteristicas

fig, ejes = plt.subplots(
    1, 2,
    figsize=(17, 8)
)

for ax, modelo in zip(
    ejes,
    ["decision_tree", "random_forest"]
):

    datos = importancias[
        importancias["modelo"] == modelo
    ].nlargest(
        12,
        "importancia"
    ).sort_values(
        "importancia"
    ).copy()

    datos["etiqueta"] = datos[
        "variable"
    ].apply(traducir_variable)

    barras = ax.barh(
        datos["etiqueta"],
        datos["importancia"],
        color=colores[modelo]
    )

    ax.bar_label(
        barras,
        fmt="%.3f",
        padding=4,
        fontsize=9
    )

    ax.set_title(nombres[modelo])
    ax.set_xlabel("Importancia relativa")
    ax.set_xlim(
        0,
        datos["importancia"].max() * 1.2
    )

    ax.grid(axis="x")

fig.suptitle(
    "Características de mayor importancia predictiva",
    fontsize=16,
    fontweight="bold"
)

guardar(fig, "grafica14_importancia_variables.png")


# Grafica 15: Rendimiento por clase

fig, ax = plt.subplots(
    figsize=(12, 6)
)

x_clases = np.arange(3)

ancho_clase = 0.19

for i, modelo in enumerate(modelos):

    datos = metricas_clases[
        metricas_clases["modelo"] == modelo
    ].sort_values("clase")

    desplazamiento = (
        i - 1.5
    ) * ancho_clase

    barras = ax.bar(
        x_clases + desplazamiento,
        datos["recall"],
        ancho_clase,
        color=colores[modelo],
        label=nombres[modelo]
    )

    ax.bar_label(
        barras,
        labels=[
            f"{barra.get_height():.0%}"
            for barra in barras
        ],
        padding=3,
        fontsize=9
    )

ax.set_title("Capacidad de identificación por resultado")
ax.set_xlabel("Resultado real")
ax.set_ylabel("Recall")
ax.set_xticks(x_clases)
ax.set_xticklabels(clases)
ax.yaxis.set_major_formatter(PercentFormatter(1))
ax.set_ylim(0, 1.15)
ax.legend(frameon=False, ncol=2)
ax.grid(axis="y")

guardar(fig, "grafica15_rendimiento_por_clase.png")


# Grafica 16: Aciertos y errores

fig, ax = plt.subplots(
    figsize=(10, 6)
)

correctas = prueba[
    "predicciones_correctas"
].to_numpy()

incorrectas = prueba[
    "predicciones_incorrectas"
].to_numpy()

assert np.all(
    correctas + incorrectas == 170
)

barras1 = ax.barh(
    etiquetas,
    correctas,
    color=VERDE,
    label="Correctas"
)

barras2 = ax.barh(
    etiquetas,
    incorrectas,
    left=correctas,
    color=ROJO,
    label="Incorrectas"
)

ax.bar_label(
    barras1,
    label_type="center",
    color="white",
    fontweight="bold"
)

ax.bar_label(
    barras2,
    label_type="center",
    color="white",
    fontweight="bold"
)

ax.set_title("Predicciones correctas e incorrectas")
ax.set_xlabel("Número de partidos")
ax.set_xlim(0, 170)
ax.invert_yaxis()
ax.legend(frameon=False)
ax.grid(axis="x")

guardar(fig, "grafica16_aciertos_errores.png")


# Validacion final

assert len(archivos_generados) == 8

for archivo in archivos_generados:

    assert archivo.exists()

    assert archivo.stat().st_size > 0

print("\nTotal de graficas:", len(archivos_generados))
print("Formato de imagen: PNG")
print("Resolucion: 300 DPI")
print("Curvas ROC verificadas contra Spark: CORRECTO")
print("Directorio:", ruta_graficas)
print("VISUALIZACION DE MODELOS COMPLETADA")
