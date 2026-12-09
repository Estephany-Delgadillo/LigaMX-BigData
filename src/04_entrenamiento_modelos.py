import json
import csv
import math
import time

from pathlib import Path
from itertools import product

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from pyspark.ml import Pipeline
from pyspark.ml.feature import VectorAssembler
from pyspark.ml.classification import (
    LogisticRegression,
    DecisionTreeClassifier,
    RandomForestClassifier
)
from pyspark.ml.functions import vector_to_array

# Configuracion de Spark

spark = SparkSession.builder \
    .appName("LigaMX_Entrenamiento_Modelos") \
    .config("spark.sql.shuffle.partitions", "4") \
    .config("spark.sql.session.timeZone", "UTC") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

# Rutas del proyecto

proyecto = Path(__file__).resolve().parent.parent

ruta_features = (
    "hdfs://localhost:9000/proyecto_ligaMX/processed/features"
)

ruta_modelos = (
    "hdfs://localhost:9000/proyecto_ligaMX/models"
)

ruta_predicciones = (
    "hdfs://localhost:9000/proyecto_ligaMX/results/predicciones"
)

ruta_metricas = (
    "hdfs://localhost:9000/proyecto_ligaMX/results/metricas"
)

ruta_local = proyecto / "results" / "metricas"

ruta_local.mkdir(parents=True, exist_ok=True)

# Lectura de configuracion

with open(
    proyecto / "config" / "features.json",
    encoding="utf-8"
) as archivo:

    configuracion = json.load(archivo)

variables = configuracion["features"]
semilla = configuracion["seed"]

assert len(variables) == 43
assert len(set(variables)) == 43
assert "label" not in variables

# Lectura de conjuntos

train = spark.read.parquet(
    ruta_features + "/train"
).cache()

validation = spark.read.parquet(
    ruta_features + "/validation"
).cache()

n_train = train.count()
n_validation = validation.count()

assert n_train == 2238
assert n_validation == 340

assert set(variables).issubset(train.columns)
assert set(variables).issubset(validation.columns)

assert train.agg(F.max("date")).first()[0] < \
    validation.agg(F.min("date")).first()[0]

print("Registros de entrenamiento:", n_train)
print("Registros de validacion:", n_validation)
print("Variables predictivas:", len(variables))
print("Semilla:", semilla)

# Vector de caracteristicas

assembler = VectorAssembler(
    inputCols=variables,
    outputCol="features",
    handleInvalid="error"
)

train_vector = assembler.transform(train).select(
    "id", "label", "features"
).cache()

validation_vector = assembler.transform(validation).select(
    "id", "label", "features"
).cache()

assert train_vector.count() == n_train
assert validation_vector.count() == n_validation

print(
    "Dimension del vector:",
    train_vector.first()["features"].size
)

# Funcion de evaluacion

def evaluar(predicciones):

    matriz = [
        [0, 0, 0],
        [0, 0, 0],
        [0, 0, 0]
    ]

    registros = predicciones.groupBy(
        "label", "prediction"
    ).count().collect()

    for fila in registros:

        real = int(fila["label"])
        predicho = int(fila["prediction"])

        matriz[real][predicho] = fila["count"]

    total = sum(sum(fila) for fila in matriz)

    precisiones = []
    recalls = []
    f1_scores = []
    soportes = []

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
            2 * precision * recall / (precision + recall)
            if precision + recall > 0 else 0.0
        )

        precisiones.append(precision)
        recalls.append(recall)
        f1_scores.append(f1)
        soportes.append(sum(matriz[clase]))

    accuracy = sum(
        matriz[i][i] for i in range(3)
    ) / total

    f1_ponderado = sum(
        f1_scores[i] * soportes[i]
        for i in range(3)
    ) / total

    probabilidades = predicciones.withColumn(
        "prob_array",
        vector_to_array("probability")
    ).withColumn(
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

    return {
        "accuracy": accuracy,
        "precision_macro": sum(precisiones) / 3,
        "recall_macro": sum(recalls) / 3,
        "f1_macro": sum(f1_scores) / 3,
        "f1_weighted": f1_ponderado,
        "log_loss": log_loss,
        "matriz_confusion": matriz
    }

# Resultados experimentales

resultados = []
mejores_modelos = {}
mejores_resultados = {}

# Modelo de referencia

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

from pyspark.ml.functions import array_to_vector

inicio = time.perf_counter()

baseline = validation.withColumn(
    "prediction",
    F.lit(float(clase_mayoritaria))
).withColumn(
    "probability",
    array_to_vector(
        F.array(*[
            F.lit(p) for p in probabilidades_base
        ])
    )
).select(
    "id",
    "label",
    "prediction",
    "probability"
).cache()

baseline.count()

tiempo_base = time.perf_counter() - inicio

metricas_base = evaluar(baseline)

resultado_base = {
    "modelo": "baseline",
    "configuracion": {},
    "tiempo_entrenamiento": 0.0,
    "tiempo_prediccion": tiempo_base,
    **metricas_base
}

resultados.append(resultado_base)

print("\nModelo Baseline")

print("Clase mayoritaria:", clase_mayoritaria)

print(
    "Accuracy:",
    round(metricas_base["accuracy"], 4)
)

print(
    "F1 macro:",
    round(metricas_base["f1_macro"], 4)
)

baseline.write.mode("overwrite").parquet(
    ruta_predicciones + "/validation_baseline"
)

baseline.unpersist()

# Configuraciones experimentales

experimentos = []

for reg, elastic in product(
    [0.001, 0.01, 0.1],
    [0.0, 0.5]
):

    parametros = {
        "regParam": reg,
        "elasticNetParam": elastic,
        "maxIter": 100
    }

    modelo = LogisticRegression(
        featuresCol="features",
        labelCol="label",
        family="multinomial",
        standardization=True,
        **parametros
    )

    experimentos.append(
        ("logistic_regression", parametros, modelo)
    )

for profundidad, minimo in product(
    [3, 5, 8, 12],
    [5, 10]
):

    parametros = {
        "maxDepth": profundidad,
        "minInstancesPerNode": minimo
    }

    modelo = DecisionTreeClassifier(
        featuresCol="features",
        labelCol="label",
        seed=semilla,
        **parametros
    )

    experimentos.append(
        ("decision_tree", parametros, modelo)
    )

for arboles, profundidad in product(
    [50, 100, 150],
    [5, 8, 12]
):

    parametros = {
        "numTrees": arboles,
        "maxDepth": profundidad
    }

    modelo = RandomForestClassifier(
        featuresCol="features",
        labelCol="label",
        seed=semilla,
        **parametros
    )

    experimentos.append(
        ("random_forest", parametros, modelo)
    )

# Entrenamiento de configuraciones

total_experimentos = len(experimentos)

assert total_experimentos == 23

print(
    "\nConfiguraciones por entrenar:",
    total_experimentos
)

inicio_total = time.perf_counter()

for numero, experimento in enumerate(
    experimentos, 1
):

    nombre, parametros, estimador = experimento

    print(
        f"\nExperimento {numero}/{total_experimentos}",
        flush=True
    )

    print("Modelo:", nombre, flush=True)
    print("Parametros:", parametros, flush=True)

    # Entrenamiento

    inicio = time.perf_counter()

    modelo = estimador.fit(train_vector)

    tiempo_entrenamiento = (
        time.perf_counter() - inicio
    )

    # Prediccion sobre validacion

    inicio = time.perf_counter()

    predicciones = modelo.transform(
        validation_vector
    ).select(
        "id",
        "label",
        "prediction",
        "probability"
    ).cache()

    predicciones.count()

    tiempo_prediccion = (
        time.perf_counter() - inicio
    )

    # Evaluacion

    metricas = evaluar(predicciones)

    resultado = {
        "modelo": nombre,
        "configuracion": parametros,
        "tiempo_entrenamiento": tiempo_entrenamiento,
        "tiempo_prediccion": tiempo_prediccion,
        **metricas
    }

    resultados.append(resultado)

    print(
        "Accuracy:",
        round(metricas["accuracy"], 4)
    )

    print(
        "Precision macro:",
        round(metricas["precision_macro"], 4)
    )

    print(
        "Recall macro:",
        round(metricas["recall_macro"], 4)
    )

    print(
        "F1 macro:",
        round(metricas["f1_macro"], 4)
    )

    print(
        "Log Loss:",
        round(metricas["log_loss"], 4)
    )

    print(
        "Tiempo de entrenamiento:",
        round(tiempo_entrenamiento, 4),
        "segundos"
    )

    # Seleccion del mejor modelo

    anterior = mejores_resultados.get(nombre)

    criterio_actual = (
        metricas["f1_macro"],
        -metricas["log_loss"]
    )

    criterio_anterior = (
        anterior["f1_macro"],
        -anterior["log_loss"]
    ) if anterior is not None else (
        -1.0,
        -float("inf")
    )

    if criterio_actual > criterio_anterior:

        mejores_modelos[nombre] = modelo
        mejores_resultados[nombre] = resultado

        print("Nuevo mejor modelo:", nombre)

    predicciones.unpersist()

    # Respaldo de resultados parciales

    with open(
        ruta_local / "experimentos_parciales.json",
        "w",
        encoding="utf-8"
    ) as archivo:

        json.dump(
            resultados,
            archivo,
            indent=4,
            ensure_ascii=False
        )

# Tiempo total de busqueda

tiempo_total = time.perf_counter() - inicio_total

# Almacenamiento de mejores modelos

from pyspark.ml import PipelineModel

for nombre, modelo in mejores_modelos.items():

    pipeline = PipelineModel(
        stages=[assembler, modelo]
    )

    pipeline.write().overwrite().save(
        ruta_modelos + "/" + nombre
    )

    predicciones = pipeline.transform(
        validation
    ).select(
        "id",
        "label",
        "prediction",
        "probability"
    )

    predicciones.write.mode("overwrite").parquet(
        ruta_predicciones + "/validation_" + nombre
    )

    print("Modelo almacenado:", nombre)

# Seleccion del mejor algoritmo

ranking = sorted(
    mejores_resultados.values(),
    key=lambda r: (
        r["f1_macro"],
        -r["log_loss"]
    ),
    reverse=True
)

ganador = ranking[0]

# Exportacion de resultados JSON

resumen = {
    "semilla": semilla,
    "variables_predictivas": len(variables),
    "registros_entrenamiento": n_train,
    "registros_validacion": n_validation,
    "configuraciones_entrenadas": total_experimentos,
    "tiempo_total_busqueda": tiempo_total,
    "baseline": resultado_base,
    "mejores_modelos": ranking,
    "mejor_algoritmo": ganador
}

with open(
    ruta_local / "resumen_entrenamiento.json",
    "w",
    encoding="utf-8"
) as archivo:

    json.dump(
        resumen,
        archivo,
        indent=4,
        ensure_ascii=False
    )

# Exportacion de resultados CSV

columnas_csv = [
    "modelo",
    "configuracion",
    "accuracy",
    "precision_macro",
    "recall_macro",
    "f1_macro",
    "f1_weighted",
    "log_loss",
    "tiempo_entrenamiento",
    "tiempo_prediccion"
]

for nombre_archivo, datos in [
    ("experimentos_validacion.csv", resultados),
    ("mejores_modelos_validacion.csv", [resultado_base] + ranking)
]:

    with open(
        ruta_local / nombre_archivo,
        "w",
        newline="",
        encoding="utf-8"
    ) as archivo:

        escritor = csv.DictWriter(
            archivo,
            fieldnames=columnas_csv,
            extrasaction="ignore"
        )

        escritor.writeheader()

        for resultado in datos:

            fila = resultado.copy()

            fila["configuracion"] = json.dumps(
                fila["configuracion"]
            )

            escritor.writerow(fila)

# Almacenamiento de metricas en HDFS

for nombre_archivo in [
    "experimentos_validacion.csv",
    "mejores_modelos_validacion.csv"
]:

    tabla = spark.read.option(
        "header", True
    ).option(
        "inferSchema", True
    ).csv(
        (ruta_local / nombre_archivo).resolve().as_uri()
    )

    tabla.write.mode("overwrite").parquet(
        ruta_metricas + "/" +
        nombre_archivo.replace(".csv", "")
    )

# Resultados finales

print("\nResultados finales de validacion")

for resultado in [resultado_base] + ranking:

    print(
        resultado["modelo"],
        "| Accuracy:",
        round(resultado["accuracy"], 4),
        "| F1 macro:",
        round(resultado["f1_macro"], 4),
        "| Log Loss:",
        round(resultado["log_loss"], 4)
    )

print("\nMejor algoritmo:", ganador["modelo"])

print(
    "Mejores parametros:",
    ganador["configuracion"]
)

print(
    "Mejor F1 macro:",
    round(ganador["f1_macro"], 4)
)

print(
    "Tiempo total de busqueda:",
    round(tiempo_total, 2),
    "segundos"
)

print("Configuraciones entrenadas:", total_experimentos)
print("Modelos almacenados:", len(mejores_modelos))
print("Conjunto de prueba: RESERVADO")
print("ENTRENAMIENTO COMPLETADO CORRECTAMENTE")

train_vector.unpersist()
validation_vector.unpersist()
train.unpersist()
validation.unpersist()

spark.stop()
