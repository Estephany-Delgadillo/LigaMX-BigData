import json
import csv
import time

from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from pyspark.ml import PipelineModel
from pyspark.ml.functions import vector_to_array
from pyspark.ml.functions import array_to_vector
from pyspark.ml.evaluation import BinaryClassificationEvaluator

# Configuracion de Spark

spark = SparkSession.builder \
    .appName("LigaMX_Evaluacion_Modelos") \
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
ruta_metricas = ruta_hdfs + "/results/metricas"
ruta_evaluacion = ruta_hdfs + "/results/evaluation"

ruta_local = proyecto / "results" / "metricas"
ruta_local_pred = proyecto / "results" / "predicciones"
ruta_local_eval = proyecto / "results" / "evaluation"

for ruta in [
    ruta_local,
    ruta_local_pred,
    ruta_local_eval
]:
    ruta.mkdir(parents=True, exist_ok=True)

# Configuracion del aprendizaje automatico

with open(
    proyecto / "config" / "features.json",
    encoding="utf-8"
) as archivo:

    config = json.load(archivo)

variables = config["features"]

clases = {
    0: "Victoria local",
    1: "Empate",
    2: "Victoria visitante"
}

# Recuperacion del resumen de entrenamiento

with open(
    ruta_local / "resumen_entrenamiento.json",
    encoding="utf-8"
) as archivo:

    resumen_entrenamiento = json.load(archivo)

modelo_seleccionado = resumen_entrenamiento[
    "mejor_algoritmo"
]["modelo"]

# Lectura de los conjuntos

train = spark.read.parquet(
    ruta_features + "/train"
)

validation = spark.read.parquet(
    ruta_features + "/validation"
)

test = spark.read.parquet(
    ruta_features + "/test"
).cache()

n_train = train.count()
n_test = test.count()

assert n_train == 2238
assert validation.count() == 340
assert n_test == 170

assert len(variables) == 43
assert set(variables).issubset(test.columns)

assert test.select("id").distinct().count() == n_test

# Validacion cronologica

fecha_train = train.agg(
    F.max("date")
).first()[0]

fecha_validation = validation.agg(
    F.max("date")
).first()[0]

fecha_test = test.agg(
    F.min("date")
).first()[0]

assert fecha_train < fecha_test
assert fecha_validation < fecha_test

assert test.select("id").join(
    train.select("id"),
    "id",
    "inner"
).count() == 0

assert test.select("id").join(
    validation.select("id"),
    "id",
    "inner"
).count() == 0

print("Registros de prueba:", n_test)
print("Variables predictivas:", len(variables))
print("Separacion cronologica: CORRECTA")
print("Modelo seleccionado:", modelo_seleccionado)

print("\nDistribucion de clases de prueba")

test.groupBy("label") \
    .count() \
    .orderBy("label") \
    .show()

# Funcion de evaluacion

def evaluar(predicciones):

    matriz = [
        [0, 0, 0],
        [0, 0, 0],
        [0, 0, 0]
    ]

    grupos = predicciones.groupBy(
        "label", "prediction"
    ).count().collect()

    for fila in grupos:

        real = int(fila["label"])
        predicho = int(fila["prediction"])

        matriz[real][predicho] = fila["count"]

    total = sum(sum(fila) for fila in matriz)

    assert total == n_test

    metricas_clases = []

    for clase in range(3):

        tp = matriz[clase][clase]

        fp = sum(
            matriz[i][clase]
            for i in range(3)
            if i != clase
        )

        fn = sum(
            matriz[clase][i]
            for i in range(3)
            if i != clase
        )

        precision = (
            tp / (tp + fp)
            if tp + fp > 0 else 0.0
        )

        recall = (
            tp / (tp + fn)
            if tp + fn > 0 else 0.0
        )

        f1 = (
            2 * precision * recall /
            (precision + recall)
            if precision + recall > 0 else 0.0
        )

        soporte = sum(matriz[clase])

        metricas_clases.append({
            "clase": clase,
            "resultado": clases[clase],
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "soporte": soporte
        })

    correctas = sum(
        matriz[i][i] for i in range(3)
    )

    accuracy = correctas / total

    precision_macro = sum(
        m["precision"] for m in metricas_clases
    ) / 3

    recall_macro = sum(
        m["recall"] for m in metricas_clases
    ) / 3

    f1_macro = sum(
        m["f1"] for m in metricas_clases
    ) / 3

    f1_weighted = sum(
        m["f1"] * m["soporte"]
        for m in metricas_clases
    ) / total

    probabilidades = predicciones.withColumn(
        "prob_array",
        vector_to_array("probability")
    )

    probabilidades = probabilidades.withColumn(
        "prob_real",
        F.element_at(
            F.col("prob_array"),
            F.col("label").cast("int") + 1
        )
    )

    log_loss = probabilidades.select(
        F.avg(
            -F.log(
                F.greatest(
                    F.lit(1e-15),
                    F.least(
                        F.lit(1.0 - 1e-15),
                        F.col("prob_real")
                    )
                )
            )
        )
    ).first()[0]

    # AUC multiclase One-vs-Rest

    auc_clases = []

    for clase in range(3):

        datos_auc = probabilidades.select(
            F.when(
                F.col("label") == clase, 1.0
            ).otherwise(0.0).alias("binary_label"),

            F.col("prob_array")[clase].alias("score")
        )

        evaluador = BinaryClassificationEvaluator(
            labelCol="binary_label",
            rawPredictionCol="score",
            metricName="areaUnderROC",
            numBins=0
        )

        auc = evaluador.evaluate(datos_auc)

        auc_clases.append(auc)

        metricas_clases[clase]["auc_roc"] = auc

    auc_macro = sum(auc_clases) / 3

    return {
        "accuracy": accuracy,
        "precision_macro": precision_macro,
        "recall_macro": recall_macro,
        "f1_macro": f1_macro,
        "f1_weighted": f1_weighted,
        "log_loss": log_loss,
        "auc_macro": auc_macro,
        "predicciones_correctas": correctas,
        "predicciones_incorrectas": total - correctas,
        "matriz_confusion": matriz,
        "metricas_clases": metricas_clases
    }

# Funcion de exportacion de predicciones

def exportar_predicciones(nombre, predicciones):

    destino = ruta_predicciones + "/test_" + nombre

    predicciones.write.mode("overwrite").parquet(
        destino
    )

    tabla = predicciones.withColumn(
        "prob_array",
        vector_to_array("probability")
    ).withColumn(
        "prob_local",
        F.col("prob_array")[0]
    ).withColumn(
        "prob_empate",
        F.col("prob_array")[1]
    ).withColumn(
        "prob_visitante",
        F.col("prob_array")[2]
    ).withColumn(
        "correcta",
        F.when(
            F.col("label") == F.col("prediction"),
            1
        ).otherwise(0)
    ).drop(
        "probability",
        "prob_array"
    )

    filas = tabla.orderBy(
        "date", "id"
    ).collect()

    archivo = ruta_local_pred / (
        "test_" + nombre + ".csv"
    )

    with archivo.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as f:

        escritor = csv.DictWriter(
            f,
            fieldnames=tabla.columns
        )

        escritor.writeheader()

        for fila in filas:
            escritor.writerow(fila.asDict())

    print("Predicciones almacenadas:", nombre)

# Funcion para mostrar resultados

def mostrar_resultados(nombre, metricas):

    print("\nModelo:", nombre)

    for clave in [
        "accuracy",
        "precision_macro",
        "recall_macro",
        "f1_macro",
        "f1_weighted",
        "log_loss",
        "auc_macro"
    ]:

        print(
            clave + ":",
            round(metricas[clave], 4)
        )

    print(
        "Predicciones correctas:",
        metricas["predicciones_correctas"]
    )

    print(
        "Predicciones incorrectas:",
        metricas["predicciones_incorrectas"]
    )

    print("Matriz de confusion:")

    for fila in metricas["matriz_confusion"]:
        print(fila)

# Columnas descriptivas

columnas_prediccion = [
    "id",
    "date",
    "season",
    "home_team",
    "away_team",
    "label",
    "prediction",
    "probability"
]

resultados = []

# Evaluacion del Baseline

frecuencias = train.groupBy(
    "label"
).count().orderBy(
    F.desc("count"),
    F.asc("label")
).collect()

clase_mayoritaria = int(
    frecuencias[0]["label"]
)

probabilidades_base = [0.0, 0.0, 0.0]

for fila in frecuencias:

    probabilidades_base[int(fila["label"])] = (
        fila["count"] / n_train
    )

inicio = time.perf_counter()

baseline = test.withColumn(
    "prediction",
    F.lit(float(clase_mayoritaria))
).withColumn(
    "probability",
    array_to_vector(
        F.array(*[
            F.lit(p) for p in probabilidades_base
        ])
    )
).select(*columnas_prediccion).cache()

assert baseline.count() == n_test

tiempo_prediccion = time.perf_counter() - inicio

metricas = evaluar(baseline)

resultados.append({
    "modelo": "baseline",
    "tiempo_prediccion": tiempo_prediccion,
    **metricas
})

mostrar_resultados("baseline", metricas)

exportar_predicciones("baseline", baseline)

baseline.unpersist()

# Evaluacion de modelos entrenados

modelos = [
    "logistic_regression",
    "decision_tree",
    "random_forest"
]

importancias = []

for nombre in modelos:

    print("\nRecuperando modelo:", nombre)

    modelo = PipelineModel.load(
        ruta_modelos + "/" + nombre
    )

    assert modelo.stages[0].getInputCols() == variables

    inicio = time.perf_counter()

    predicciones = modelo.transform(
        test
    ).select(
        *columnas_prediccion
    ).cache()

    assert predicciones.count() == n_test

    tiempo_prediccion = (
        time.perf_counter() - inicio
    )

    assert predicciones.select(
        "id"
    ).distinct().count() == n_test

    assert predicciones.filter(
        F.col("prediction").isNull() |
        ~F.col("prediction").isin(0.0, 1.0, 2.0)
    ).count() == 0

    # Validacion de probabilidades

    validacion_prob = predicciones.withColumn(
        "prob_array",
        vector_to_array("probability")
    )

    invalidas = validacion_prob.filter(
        (F.size("prob_array") != 3) |
        F.expr("""
            exists(
                prob_array,
                x -> x is null or
                     isnan(x) or
                     x < 0 or
                     x > 1
            )
        """) |
        (
            F.abs(
                F.expr("""
                    aggregate(
                        prob_array,
                        cast(0 as double),
                        (a, x) -> a + x
                    )
                """) - 1.0
            ) > 1e-6
        )
    ).count()

    assert invalidas == 0

    metricas = evaluar(predicciones)

    resultados.append({
        "modelo": nombre,
        "tiempo_prediccion": tiempo_prediccion,
        **metricas
    })

    mostrar_resultados(nombre, metricas)

    exportar_predicciones(nombre, predicciones)

    # Importancia de variables

    if nombre in ["decision_tree", "random_forest"]:

        estimador = modelo.stages[-1]

        valores = estimador.featureImportances.toArray()

        assert len(valores) == len(variables)

        for variable, importancia in zip(
            variables, valores
        ):

            importancias.append({
                "modelo": nombre,
                "variable": variable,
                "importancia": float(importancia)
            })

    predicciones.unpersist()

# Exportacion de metricas generales

columnas_metricas = [
    "modelo",
    "accuracy",
    "precision_macro",
    "recall_macro",
    "f1_macro",
    "f1_weighted",
    "log_loss",
    "auc_macro",
    "predicciones_correctas",
    "predicciones_incorrectas",
    "tiempo_prediccion"
]

with open(
    ruta_local / "metricas_prueba.csv",
    "w",
    newline="",
    encoding="utf-8"
) as archivo:

    escritor = csv.DictWriter(
        archivo,
        fieldnames=columnas_metricas,
        extrasaction="ignore"
    )

    escritor.writeheader()
    escritor.writerows(resultados)

# Exportacion de metricas por clase

with open(
    ruta_local / "metricas_clases_prueba.csv",
    "w",
    newline="",
    encoding="utf-8"
) as archivo:

    escritor = csv.DictWriter(
        archivo,
        fieldnames=[
            "modelo",
            "clase",
            "resultado",
            "precision",
            "recall",
            "f1",
            "soporte",
            "auc_roc"
        ]
    )

    escritor.writeheader()

    for resultado in resultados:

        for metrica in resultado["metricas_clases"]:

            escritor.writerow({
                "modelo": resultado["modelo"],
                **metrica
            })

# Exportacion de matrices de confusion

matrices = {
    r["modelo"]: r["matriz_confusion"]
    for r in resultados
}

with open(
    ruta_local / "matrices_confusion_prueba.json",
    "w",
    encoding="utf-8"
) as archivo:

    json.dump(
        matrices,
        archivo,
        indent=4
    )

# Exportacion de importancia de caracteristicas

importancias.sort(
    key=lambda x: (
        x["modelo"],
        -x["importancia"]
    )
)

with open(
    ruta_local / "importancia_variables.csv",
    "w",
    newline="",
    encoding="utf-8"
) as archivo:

    escritor = csv.DictWriter(
        archivo,
        fieldnames=[
            "modelo",
            "variable",
            "importancia"
        ]
    )

    escritor.writeheader()
    escritor.writerows(importancias)

# Resumen definitivo

resumen = {
    "modelo_seleccionado_en_validacion": modelo_seleccionado,
    "registros_prueba": n_test,
    "variables_predictivas": len(variables),
    "resultados": resultados
}

with open(
    ruta_local / "resumen_evaluacion.json",
    "w",
    encoding="utf-8"
) as archivo:

    json.dump(
        resumen,
        archivo,
        indent=4,
        ensure_ascii=False
    )

# Exportacion de metricas a HDFS

archivos = {
    "metricas_prueba.csv": 4,
    "metricas_clases_prueba.csv": 12,
    "importancia_variables.csv": 86
}

for nombre, esperado in archivos.items():

    archivo = ruta_local / nombre

    tabla = spark.read \
        .option("header", True) \
        .option("inferSchema", True) \
        .csv(archivo.resolve().as_uri())

    assert tabla.count() == esperado

    destino = ruta_metricas + "/" + nombre.replace(
        ".csv", ""
    )

    tabla.write.mode("overwrite").parquet(destino)

    assert spark.read.parquet(
        destino
    ).count() == esperado

    print("Metricas almacenadas:", nombre)

# Exportacion del resumen a HDFS

spark.read.option(
    "multiLine", True
).json(
    (ruta_local / "resumen_evaluacion.json")
    .resolve()
    .as_uri()
).write.mode("overwrite").json(
    ruta_evaluacion + "/resumen_evaluacion"
)

# Validacion final de predicciones

for nombre in ["baseline"] + modelos:

    recuperado = spark.read.parquet(
        ruta_predicciones + "/test_" + nombre
    )

    assert recuperado.count() == n_test

    assert recuperado.select(
        "id"
    ).distinct().count() == n_test

    assert recuperado.select("id").join(
        test.select("id"),
        "id",
        "left_anti"
    ).count() == 0

# Comparacion definitiva

print("\nRESULTADOS DEFINITIVOS DE PRUEBA")

for resultado in resultados:

    print(
        resultado["modelo"],
        "| Accuracy:",
        round(resultado["accuracy"], 4),
        "| F1 macro:",
        round(resultado["f1_macro"], 4),
        "| AUC macro:",
        round(resultado["auc_macro"], 4),
        "| Log Loss:",
        round(resultado["log_loss"], 4)
    )

print(
    "\nModelo seleccionado en validacion:",
    modelo_seleccionado
)

print("Modelos evaluados:", len(resultados))
print("Partidos evaluados por modelo:", n_test)
print("Predicciones generadas:", n_test * len(resultados))
print("Matrices de confusion:", len(matrices))
print("Importancias calculadas:", len(importancias))
print("Metricas almacenadas en HDFS: CORRECTO")
print("EVALUACION COMPLETADA CORRECTAMENTE")

test.unpersist()

spark.stop()
