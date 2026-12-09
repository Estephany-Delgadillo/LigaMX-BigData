import json
import shutil

from pathlib import Path

import pandas as pd
import numpy as np

# Rutas del proyecto

proyecto = Path(__file__).resolve().parent.parent

ruta_analitica = proyecto / "results/analytics/exportados"
ruta_metricas = proyecto / "results/metricas"
ruta_predicciones = proyecto / "results/predicciones"
ruta_graficas = proyecto / "results/graficas"

ruta_dashboard = proyecto / "dashboard"
ruta_data = ruta_dashboard / "data"
ruta_assets = ruta_dashboard / "assets"

ruta_data.mkdir(parents=True, exist_ok=True)
ruta_assets.mkdir(parents=True, exist_ok=True)

# Funcion para cargar archivos tabulares

def cargar_tabla(archivo, separador=","):

    datos = pd.read_csv(
        archivo,
        sep=separador
    )

    assert not datos.empty

    assert not datos.isna().any().any()

    return json.loads(
        datos.to_json(
            orient="records",
            force_ascii=False
        )
    )


# Funcion para cargar archivos JSON

def cargar_json(archivo):

    with archivo.open(
        encoding="utf-8"
    ) as f:

        return json.load(f)


# Datos analiticos de Hive

analitica = {}

for archivo in sorted(
    ruta_analitica.glob("*.tsv")
):

    analitica[archivo.stem] = cargar_tabla(
        archivo,
        "\t"
    )

    print(
        "Analitica:",
        archivo.stem,
        "| Registros:",
        len(analitica[archivo.stem])
    )

assert len(analitica) == 9

# Metricas de los modelos

archivos_metricas = [
    "experimentos_validacion",
    "mejores_modelos_validacion",
    "metricas_prueba",
    "metricas_clases_prueba",
    "importancia_variables"
]

metricas = {}

for nombre in archivos_metricas:

    metricas[nombre] = cargar_tabla(
        ruta_metricas / f"{nombre}.csv"
    )

    print(
        "Metricas:",
        nombre,
        "| Registros:",
        len(metricas[nombre])
    )

# Resumen del entrenamiento

resumen_entrenamiento = cargar_json(
    ruta_metricas /
    "resumen_entrenamiento.json"
)

# Resumen de la evaluacion

resumen_evaluacion = cargar_json(
    ruta_metricas /
    "resumen_evaluacion.json"
)

# Matrices de confusion

matrices = cargar_json(
    ruta_metricas /
    "matrices_confusion_prueba.json"
)

# Predicciones de los modelos

modelos = [
    "baseline",
    "logistic_regression",
    "decision_tree",
    "random_forest"
]

predicciones = {}

for modelo in modelos:

    archivo = (
        ruta_predicciones /
        f"test_{modelo}.csv"
    )

    predicciones[modelo] = cargar_tabla(
        archivo
    )

    assert len(predicciones[modelo]) == 170

    print(
        "Predicciones:",
        modelo,
        "| Registros:",
        len(predicciones[modelo])
    )

# Configuracion de caracteristicas

configuracion = cargar_json(
    proyecto / "config/features.json"
)

# Validacion de predicciones

ids_referencia = None

for modelo in modelos:

    datos = pd.DataFrame(
        predicciones[modelo]
    )

    assert datos["id"].nunique() == 170

    assert datos["label"].isin(
        [0, 1, 2]
    ).all()

    assert datos["prediction"].isin(
        [0, 1, 2]
    ).all()

    ids = set(datos["id"])

    if ids_referencia is None:

        ids_referencia = ids

    else:

        assert ids == ids_referencia

    probabilidades = datos[
        [
            "prob_local",
            "prob_empate",
            "prob_visitante"
        ]
    ]

    assert np.allclose(
        probabilidades.sum(axis=1),
        1.0,
        atol=1e-6
    )

# Copia de graficas al dashboard

graficas = {
    "analisis": [],
    "modelos": []
}

for categoria in [
    "analisis",
    "modelos"
]:

    origen = ruta_graficas / categoria

    destino = ruta_assets / categoria

    destino.mkdir(
        parents=True,
        exist_ok=True
    )

    for archivo in sorted(
        origen.glob("*.png")
    ):

        shutil.copy2(
            archivo,
            destino / archivo.name
        )

        graficas[categoria].append({
            "archivo": archivo.name,
            "ruta": (
                f"assets/{categoria}/"
                f"{archivo.name}"
            )
        })

        print(
            "Grafica integrada:",
            archivo.name
        )

assert len(graficas["analisis"]) == 8

assert len(graficas["modelos"]) == 8

# Indicadores generales

indicadores = {
    "partidos_originales": 2876,
    "partidos_procesados": int(
        analitica["general"][0]["total_partidos"]
    ),
    "partidos_predictivos": (
        resumen_entrenamiento[
            "registros_entrenamiento"
        ] +
        resumen_entrenamiento[
            "registros_validacion"
        ] +
        resumen_evaluacion[
            "registros_prueba"
        ]
    ),
    "equipos": len(
        analitica["equipos"]
    ),
    "temporadas": len(
        analitica["temporadas"]
    ),
    "goles": int(
        analitica["general"][0]["total_goles"]
    ),
    "variables_predictivas": configuracion[
        "num_features"
    ],
    "entrenamiento": resumen_entrenamiento[
        "registros_entrenamiento"
    ],
    "validacion": resumen_entrenamiento[
        "registros_validacion"
    ],
    "prueba": resumen_evaluacion[
        "registros_prueba"
    ],
    "configuraciones_entrenadas": (
        resumen_entrenamiento[
            "configuraciones_entrenadas"
        ]
    ),
    "tiempo_entrenamiento": (
        resumen_entrenamiento[
            "tiempo_total_busqueda"
        ]
    ),
    "modelo_seleccionado": (
        resumen_evaluacion[
            "modelo_seleccionado_en_validacion"
        ]
    ),
    "total_predicciones": sum(
        len(datos)
        for datos in predicciones.values()
    ),
    "total_graficas": sum(
        len(datos)
        for datos in graficas.values()
    )
}

# Integracion de datos

dashboard = {
    "proyecto": {
        "titulo": "Liga MX — Big Data & Analytics",
        "periodo": "2016-2024",
        "tecnologias": [
            "Hadoop HDFS",
            "Apache Hive",
            "Apache Spark",
            "Spark ML"
        ]
    },
    "indicadores": indicadores,
    "analitica": analitica,
    "metricas": metricas,
    "predicciones": predicciones,
    "matrices_confusion": matrices,
    "graficas": graficas,
    "configuracion": configuracion,
    "resumen_entrenamiento": resumen_entrenamiento,
    "resumen_evaluacion": resumen_evaluacion
}

# Exportacion JSON

archivo_json = ruta_data / "dashboard_data.json"

archivo_json.write_text(
    json.dumps(
        dashboard,
        indent=2,
        ensure_ascii=False,
        allow_nan=False
    ),
    encoding="utf-8"
)

# Exportacion JavaScript

archivo_js = ruta_data / "dashboard_data.js"

archivo_js.write_text(
    "window.DASHBOARD_DATA = " +
    json.dumps(
        dashboard,
        ensure_ascii=False,
        allow_nan=False
    ) +
    ";\n",
    encoding="utf-8"
)

# Validacion final

assert indicadores["partidos_procesados"] == 2813

assert indicadores["partidos_predictivos"] == 2748

assert indicadores["equipos"] == 22

assert indicadores["variables_predictivas"] == 43

assert indicadores["total_predicciones"] == 680

assert indicadores["total_graficas"] == 16

assert archivo_json.exists()

assert archivo_js.exists()

assert len(
    list(ruta_assets.rglob("*.png"))
) == 16

# Resultados

print("\nIndicadores del dashboard")

for nombre, valor in indicadores.items():

    print(f"{nombre}: {valor}")

print("\nArchivos generados")

print(
    archivo_json.name,
    "| Bytes:",
    archivo_json.stat().st_size
)

print(
    archivo_js.name,
    "| Bytes:",
    archivo_js.stat().st_size
)

print("Archivos analiticos:", len(analitica))
print("Tablas de metricas:", len(metricas))
print("Modelos disponibles:", len(modelos))
print("Graficas integradas:", 16)
print("Predicciones integradas:", 680)
print("Integridad de los datos: CORRECTA")
print("PREPARACION DEL DASHBOARD COMPLETADA")
