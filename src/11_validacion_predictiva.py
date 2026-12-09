import json

from pathlib import Path

import numpy as np
import pandas as pd

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from pyspark.ml import PipelineModel
from pyspark.ml.functions import vector_to_array

# Configuracion de Spark

spark = SparkSession.builder \
    .appName("LigaMX_Validacion_Predictiva") \
    .config("spark.sql.shuffle.partitions", "4") \
    .config("spark.sql.session.timeZone", "UTC") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

# Rutas del proyecto

proyecto = Path(__file__).resolve().parent.parent

ruta_hdfs = "hdfs://localhost:9000/proyecto_ligaMX"

ruta_features = ruta_hdfs + "/processed/features"
ruta_modelos = ruta_hdfs + "/models"
ruta_predicciones = ruta_hdfs + "/results/predicciones"
ruta_metricas_hdfs = ruta_hdfs + "/results/metricas"

ruta_metricas = proyecto / "results/metricas"
ruta_local_pred = proyecto / "results/predicciones"
ruta_validacion = proyecto / "results/validacion"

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

    print(
        nombre,
        "| Resultado:", obtenido,
        "| CORRECTO"
    )


# Configuracion de caracteristicas

with open(
    proyecto / "config/features.json",
    encoding="utf-8"
) as archivo:

    configuracion = json.load(archivo)

variables = configuracion["features"]

validar(
    "Variables predictivas",
    len(variables),
    43
)

validar(
    "Variables predictivas diferentes",
    len(set(variables)),
    43
)

# Lectura de conjuntos predictivos

completo = spark.read.parquet(
    ruta_features + "/dataset_completo"
)

train = spark.read.parquet(
    ruta_features + "/train"
).cache()

validation = spark.read.parquet(
    ruta_features + "/validation"
).cache()

test = spark.read.parquet(
    ruta_features + "/test"
).cache()

conjuntos = {
    "train": (train, 2238),
    "validation": (validation, 340),
    "test": (test, 170)
}

print("\nValidacion de conjuntos predictivos")

validar(
    "Dataset predictivo completo",
    completo.count(),
    2748
)

validar(
    "Columnas del dataset completo",
    len(completo.columns),
    99
)

for nombre, (datos, esperado) in conjuntos.items():

    validar(
        nombre + ": registros",
        datos.count(),
        esperado
    )

    validar(
        nombre + ": columnas",
        len(datos.columns),
        49
    )

    validar(
        nombre + ": identificadores diferentes",
        datos.select("id").distinct().count(),
        esperado
    )

    validar(
        nombre + ": variables disponibles",
        len(set(variables).intersection(datos.columns)),
        43
    )

    # Validacion de valores numericos

    condiciones = [
        F.col(variable).isNull() |
        F.isnan(F.col(variable)) |
        (F.abs(F.col(variable)) == float("inf"))
        for variable in variables
    ]

    condicion = condiciones[0]

    for elemento in condiciones[1:]:
        condicion = condicion | elemento

    validar(
        nombre + ": caracteristicas invalidas",
        datos.filter(condicion).count(),
        0
    )

    validar(
        nombre + ": etiquetas invalidas",
        datos.filter(
            F.col("label").isNull() |
            ~F.col("label").isin(0, 1, 2)
        ).count(),
        0
    )

# Separacion de conjuntos

print("\nValidacion de separacion cronologica")

pares = [
    ("train", train, "validation", validation),
    ("train", train, "test", test),
    ("validation", validation, "test", test)
]

for nombre1, datos1, nombre2, datos2 in pares:

    compartidos = datos1.select("id").join(
        datos2.select("id"),
        "id",
        "inner"
    ).count()

    validar(
        nombre1 + " y " + nombre2 +
        ": identificadores compartidos",
        compartidos,
        0
    )

    fecha_final = datos1.agg(
        F.max("date")
    ).first()[0]

    fecha_inicial = datos2.agg(
        F.min("date")
    ).first()[0]

    validar(
        nombre1 + " anterior a " + nombre2,
        fecha_final < fecha_inicial,
        True
    )

ids_divididos = train.select("id").union(
    validation.select("id")
).union(
    test.select("id")
)

validar(
    "Total de registros divididos",
    ids_divididos.count(),
    2748
)

validar(
    "Identificadores diferentes en particiones",
    ids_divididos.distinct().count(),
    2748
)

validar(
    "Identificadores ajenos al dataset predictivo",
    ids_divididos.join(
        completo.select("id"),
        "id",
        "left_anti"
    ).count(),
    0
)

# Distribucion de clases

distribuciones = {
    "train": {0: 989, 1: 608, 2: 641},
    "validation": {0: 154, 1: 89, 2: 97},
    "test": {0: 83, 1: 44, 2: 43}
}

for nombre, (datos, esperado) in conjuntos.items():

    distribucion = {
        int(fila["label"]): int(fila["count"])
        for fila in datos.groupBy("label").count().collect()
    }

    for clase in range(3):

        validar(
            nombre + ": clase " + str(clase),
            distribucion[clase],
            distribuciones[nombre][clase]
        )

# Recuperacion de modelos

print("\nValidacion de modelos almacenados")

modelos = [
    "logistic_regression",
    "decision_tree",
    "random_forest"
]

for nombre in modelos:

    modelo = PipelineModel.load(
        ruta_modelos + "/" + nombre
    )

    validar(
        nombre + ": etapas del pipeline",
        len(modelo.stages),
        2
    )

    validar(
        nombre + ": orden de caracteristicas",
        modelo.stages[0].getInputCols() == variables,
        True
    )

    validar(
        nombre + ": numero de clases",
        modelo.stages[-1].numClasses,
        3
    )

    # Comprobacion de inferencia

    nuevas = modelo.transform(test).select(
        "id",
        F.col("prediction").alias("nueva_prediccion"),
        vector_to_array("probability").alias("nueva_probabilidad")
    )

    anteriores = spark.read.parquet(
        ruta_predicciones + "/test_" + nombre
    ).select(
        "id",
        F.col("prediction").alias("prediccion_guardada"),
        vector_to_array("probability").alias("prob_guardada")
    )

    comparacion = nuevas.join(
        anteriores,
        "id",
        "inner"
    ).cache()

    validar(
        nombre + ": predicciones reproducidas",
        comparacion.count(),
        170
    )

    validar(
        nombre + ": diferencias de prediccion",
        comparacion.filter(
            F.col("nueva_prediccion") !=
            F.col("prediccion_guardada")
        ).count(),
        0
    )

    diferencias_prob = comparacion.filter(
        F.expr("""
            exists(
                zip_with(
                    nueva_probabilidad,
                    prob_guardada,
                    (a, b) -> abs(a - b)
                ),
                x -> x > 1e-6
            )
        """)
    ).count()

    validar(
        nombre + ": diferencias de probabilidades",
        diferencias_prob,
        0
    )

    comparacion.unpersist()

# Lectura de metricas

metricas = pd.read_csv(
    ruta_metricas / "metricas_prueba.csv"
).set_index("modelo")

with open(
    ruta_metricas / "matrices_confusion_prueba.json",
    encoding="utf-8"
) as archivo:

    matrices = json.load(archivo)

with open(
    ruta_metricas / "resumen_evaluacion.json",
    encoding="utf-8"
) as archivo:

    resumen_evaluacion = json.load(archivo)

validar(
    "Modelo seleccionado en validacion",
    resumen_evaluacion[
        "modelo_seleccionado_en_validacion"
    ],
    "random_forest"
)

# Validacion de predicciones

print("\nValidacion de metricas y predicciones")

todos_modelos = ["baseline"] + modelos

total_predicciones = 0

for nombre in todos_modelos:

    datos = pd.read_csv(
        ruta_local_pred / f"test_{nombre}.csv"
    ).sort_values("id").reset_index(drop=True)

    validar(
        nombre + ": predicciones locales",
        len(datos),
        170
    )

    validar(
        nombre + ": identificadores diferentes",
        datos["id"].nunique(),
        170
    )

    validar(
        nombre + ": etiquetas validas",
        bool(datos["label"].isin([0, 1, 2]).all()),
        True
    )

    validar(
        nombre + ": predicciones validas",
        bool(datos["prediction"].isin([0, 1, 2]).all()),
        True
    )

    probabilidades = datos[
        ["prob_local", "prob_empate", "prob_visitante"]
    ].to_numpy(dtype=float)

    validar(
        nombre + ": probabilidades validas",
        bool(
            np.isfinite(probabilidades).all() and
            (probabilidades >= 0).all() and
            (probabilidades <= 1).all()
        ),
        True
    )

    validar(
        nombre + ": suma de probabilidades",
        bool(
            np.allclose(
                probabilidades.sum(axis=1),
                1.0,
                atol=1e-6,
                rtol=0
            )
        ),
        True
    )

    # Recalculo de matriz de confusion

    matriz = np.zeros((3, 3), dtype=int)

    for real, predicha in zip(
        datos["label"],
        datos["prediction"]
    ):

        matriz[int(real), int(predicha)] += 1

    validar(
        nombre + ": matriz de confusion",
        bool(
            np.array_equal(
                matriz,
                np.array(matrices[nombre])
            )
        ),
        True
    )

    correctas = int(np.trace(matriz))

    accuracy = correctas / len(datos)

    validar(
        nombre + ": aciertos",
        correctas,
        int(
            metricas.loc[
                nombre,
                "predicciones_correctas"
            ]
        )
    )

    validar(
        nombre + ": errores",
        len(datos) - correctas,
        int(
            metricas.loc[
                nombre,
                "predicciones_incorrectas"
            ]
        )
    )

    validar(
        nombre + ": accuracy reproducido",
        bool(
            np.isclose(
                accuracy,
                metricas.loc[nombre, "accuracy"],
                atol=1e-8
            )
        ),
        True
    )

    # Recalculo de F1 macro

    f1_clases = []

    for clase in range(3):

        tp = matriz[clase, clase]

        fp = matriz[:, clase].sum() - tp
        fn = matriz[clase, :].sum() - tp

        denominador = 2 * tp + fp + fn

        f1 = (
            2 * tp / denominador
            if denominador > 0 else 0.0
        )

        f1_clases.append(f1)

    f1_macro = np.mean(f1_clases)

    validar(
        nombre + ": F1 macro reproducido",
        bool(
            np.isclose(
                f1_macro,
                metricas.loc[nombre, "f1_macro"],
                atol=1e-8
            )
        ),
        True
    )

    # Recalculo de Log Loss

    etiquetas = datos["label"].to_numpy(dtype=int)

    prob_real = probabilidades[
        np.arange(len(datos)),
        etiquetas
    ]

    log_loss = -np.mean(
        np.log(
            np.clip(
                prob_real,
                1e-15,
                1 - 1e-15
            )
        )
    )

    validar(
        nombre + ": Log Loss reproducido",
        bool(
            np.isclose(
                log_loss,
                metricas.loc[nombre, "log_loss"],
                atol=1e-8
            )
        ),
        True
    )

    # Comparacion entre CSV local y HDFS

    hdfs = spark.read.parquet(
        ruta_predicciones + "/test_" + nombre
    )

    validar(
        nombre + ": predicciones HDFS",
        hdfs.count(),
        170
    )

    hdfs = hdfs.withColumn(
        "prob_array",
        vector_to_array("probability")
    )

    hdfs = hdfs.select(
        "id",
        "label",
        "prediction",
        F.col("prob_array")[0].alias("prob_local"),
        F.col("prob_array")[1].alias("prob_empate"),
        F.col("prob_array")[2].alias("prob_visitante")
    ).toPandas().sort_values(
        "id"
    ).reset_index(drop=True)

    for columna in ["id", "label", "prediction"]:

        validar(
            nombre + ": coincidencia " + columna,
            bool(
                np.array_equal(
                    datos[columna].to_numpy(),
                    hdfs[columna].to_numpy()
                )
            ),
            True
        )

    validar(
        nombre + ": probabilidades local y HDFS",
        bool(
            np.allclose(
                probabilidades,
                hdfs[
                    [
                        "prob_local",
                        "prob_empate",
                        "prob_visitante"
                    ]
                ].to_numpy(),
                atol=1e-8
            )
        ),
        True
    )

    total_predicciones += len(datos)

validar(
    "Total de predicciones verificadas",
    total_predicciones,
    680
)

# Validacion de metricas almacenadas en HDFS

tablas = {
    "experimentos_validacion": 24,
    "mejores_modelos_validacion": 4,
    "metricas_prueba": 4,
    "metricas_clases_prueba": 12,
    "importancia_variables": 86
}

for nombre, esperado in tablas.items():

    datos = spark.read.parquet(
        ruta_metricas_hdfs + "/" + nombre
    )

    validar(
        nombre + ": registros HDFS",
        datos.count(),
        esperado
    )

# Exportacion de comprobaciones

resumen = {
    "estado": "CORRECTO",
    "modelos_recuperados": 3,
    "modelos_evaluados": 4,
    "registros_predictivos": 2748,
    "variables_predictivas": 43,
    "predicciones_verificadas": total_predicciones,
    "total_comprobaciones": len(comprobaciones),
    "comprobaciones": comprobaciones
}

with open(
    ruta_validacion / "validacion_predictiva.json",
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
    ruta_validacion / "validacion_predictiva.csv",
    index=False
)

# Resultados finales

print("\nResultados finales")

print("Dataset predictivo:", 2748)
print("Variables predictivas:", 43)
print("Modelos recuperados:", 3)
print("Predicciones verificadas:", total_predicciones)

print(
    "Comprobaciones superadas:",
    len(comprobaciones)
)

print("Separacion cronologica: CORRECTA")
print("Integridad de caracteristicas: CORRECTA")
print("Reproducibilidad de modelos: CORRECTA")
print("Consistencia de metricas: CORRECTA")
print("Consistencia entre archivos locales y HDFS: CORRECTA")
print("VALIDACION PREDICTIVA COMPLETADA")

train.unpersist()
validation.unpersist()
test.unpersist()

spark.stop()
