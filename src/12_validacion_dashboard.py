import json
import hashlib
from pathlib import Path

import pandas as pd
import numpy as np

# Rutas del proyecto

proyecto = Path(__file__).resolve().parent.parent

dashboard = proyecto / "dashboard"
resultados = proyecto / "results"
validacion = resultados / "validacion"

comprobaciones = []

# Funcion de validacion

def validar(nombre, obtenido, esperado):

    assert obtenido == esperado, (
        f"{nombre}: obtenido={obtenido}, "
        f"esperado={esperado}"
    )

    comprobaciones.append({
        "comprobacion": nombre,
        "obtenido": obtenido,
        "esperado": esperado,
        "estado": "CORRECTO"
    })

    print(nombre, "|", obtenido, "| CORRECTO")


# Validacion de archivos principales

archivos = [
    "index.html",
    "css/styles.css",
    "js/app.js",
    "data/dashboard_data.json",
    "data/dashboard_data.js"
]

for nombre in archivos:

    archivo = dashboard / nombre

    validar(
        nombre + ": disponible",
        archivo.is_file(),
        True
    )

    validar(
        nombre + ": contenido",
        archivo.stat().st_size > 0,
        True
    )


# Lectura de datos integrados

with open(
    dashboard / "data/dashboard_data.json",
    encoding="utf-8"
) as archivo:

    datos = json.load(archivo)

codigo_js = (
    dashboard / "data/dashboard_data.js"
).read_text(encoding="utf-8").strip()

prefijo = "window.DASHBOARD_DATA = "

assert codigo_js.startswith(prefijo)
assert codigo_js.endswith(";")

datos_js = json.loads(
    codigo_js[len(prefijo):-1]
)

validar(
    "Coincidencia entre JSON y JavaScript",
    datos == datos_js,
    True
)


# Validacion de indicadores generales

indicadores = datos["indicadores"]

esperados = {
    "partidos_originales": 2876,
    "partidos_procesados": 2813,
    "partidos_predictivos": 2748,
    "equipos": 22,
    "temporadas": 9,
    "goles": 7467,
    "variables_predictivas": 43,
    "entrenamiento": 2238,
    "validacion": 340,
    "prueba": 170,
    "configuraciones_entrenadas": 23,
    "modelo_seleccionado": "random_forest",
    "total_predicciones": 680,
    "total_graficas": 16
}

for nombre, esperado in esperados.items():

    validar(
        nombre,
        indicadores[nombre],
        esperado
    )


# Comparacion de tablas originales

def comparar_tablas(nombre, archivo, integrado, separador=","):

    original = pd.read_csv(
        archivo,
        sep=separador
    )

    original = json.loads(
        original.to_json(
            orient="records",
            force_ascii=False
        )
    )

    validar(
        nombre + ": registros",
        len(integrado),
        len(original)
    )

    validar(
        nombre + ": contenido",
        integrado == original,
        True
    )


# Validacion de resultados analiticos

validar(
    "Tablas analiticas integradas",
    len(datos["analitica"]),
    9
)

for nombre, registros in datos["analitica"].items():

    comparar_tablas(
        nombre,
        resultados / "analytics/exportados" / f"{nombre}.tsv",
        registros,
        "\t"
    )


# Validacion de metricas

validar(
    "Tablas de metricas integradas",
    len(datos["metricas"]),
    5
)

for nombre, registros in datos["metricas"].items():

    comparar_tablas(
        nombre,
        resultados / "metricas" / f"{nombre}.csv",
        registros
    )


# Validacion de predicciones

modelos = [
    "baseline",
    "logistic_regression",
    "decision_tree",
    "random_forest"
]

total_predicciones = 0

for modelo in modelos:

    registros = datos["predicciones"][modelo]

    comparar_tablas(
        modelo,
        resultados / "predicciones" / f"test_{modelo}.csv",
        registros
    )

    tabla = pd.DataFrame(registros)

    validar(
        modelo + ": partidos diferentes",
        tabla["id"].nunique(),
        170
    )

    probabilidades = tabla[
        ["prob_local", "prob_empate", "prob_visitante"]
    ].to_numpy()

    validar(
        modelo + ": probabilidades correctas",
        bool(
            np.isfinite(probabilidades).all() and
            (probabilidades >= 0).all() and
            (probabilidades <= 1).all() and
            np.allclose(
                probabilidades.sum(axis=1),
                1.0,
                atol=1e-6,
                rtol=0
            )
        ),
        True
    )

    correctas = int(
        (tabla["label"] == tabla["prediction"]).sum()
    )

    metrica = next(
        fila
        for fila in datos["metricas"]["metricas_prueba"]
        if fila["modelo"] == modelo
    )

    validar(
        modelo + ": aciertos",
        correctas,
        metrica["predicciones_correctas"]
    )

    total_predicciones += len(tabla)

validar(
    "Total de predicciones integradas",
    total_predicciones,
    680
)


# Validacion de graficas

total_graficas = 0

for categoria in ["analisis", "modelos"]:

    for grafica in datos["graficas"][categoria]:

        original = (
            resultados /
            "graficas" /
            categoria /
            grafica["archivo"]
        )

        integrada = dashboard / grafica["ruta"]

        validar(
            grafica["archivo"] + ": disponible",
            integrada.is_file(),
            True
        )

        hash_original = hashlib.sha256(
            original.read_bytes()
        ).hexdigest()

        hash_integrada = hashlib.sha256(
            integrada.read_bytes()
        ).hexdigest()

        validar(
            grafica["archivo"] + ": integridad",
            hash_original == hash_integrada,
            True
        )

        total_graficas += 1

validar(
    "Total de graficas integradas",
    total_graficas,
    16
)


# Exportacion del resultado

resumen = {
    "estado": "CORRECTO",
    "archivos_principales": len(archivos),
    "tablas_analiticas": len(datos["analitica"]),
    "tablas_metricas": len(datos["metricas"]),
    "predicciones_verificadas": total_predicciones,
    "graficas_verificadas": total_graficas,
    "total_comprobaciones": len(comprobaciones),
    "comprobaciones": comprobaciones
}

with open(
    validacion / "validacion_dashboard.json",
    "w",
    encoding="utf-8"
) as archivo:

    json.dump(
        resumen,
        archivo,
        indent=4,
        ensure_ascii=False
    )

pd.DataFrame(comprobaciones).to_csv(
    validacion / "validacion_dashboard.csv",
    index=False
)

print("\nResultados finales")

print("Archivos principales:", len(archivos))
print("Tablas analiticas:", len(datos["analitica"]))
print("Tablas de metricas:", len(datos["metricas"]))
print("Predicciones verificadas:", total_predicciones)
print("Graficas verificadas:", total_graficas)
print("Comprobaciones superadas:", len(comprobaciones))
print("Integridad de archivos: CORRECTA")
print("Consistencia de datos: CORRECTA")
print("VALIDACION DEL DASHBOARD COMPLETADA")
