import csv
import json

from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.ml import PipelineModel

# Configuracion de Spark

spark = SparkSession.builder \
    .appName("LigaMX_Exportacion_Metricas") \
    .config("spark.sql.shuffle.partitions", "4") \
    .config("spark.sql.session.timeZone", "UTC") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

# Rutas del proyecto

proyecto = Path(__file__).resolve().parent.parent

ruta_local = proyecto / "results" / "metricas"

ruta_hdfs = (
    "hdfs://localhost:9000/proyecto_ligaMX"
)

ruta_metricas = ruta_hdfs + "/results/metricas"

ruta_modelos = ruta_hdfs + "/models"

ruta_predicciones = ruta_hdfs + "/results/predicciones"

ruta_features = ruta_hdfs + "/processed/features"

# Validacion de resultados locales

archivos = {
    "experimentos_validacion.csv": 24,
    "mejores_modelos_validacion.csv": 4
}

for nombre, esperado in archivos.items():

    archivo = ruta_local / nombre

    assert archivo.exists(), nombre

    with archivo.open(encoding="utf-8") as f:

        registros = list(csv.DictReader(f))

    assert len(registros) == esperado

    print(
        nombre,
        "| Registros:",
        len(registros),
        "| CORRECTO"
    )

# Exportacion de metricas

for nombre, esperado in archivos.items():

    archivo = ruta_local / nombre

    tabla = spark.read \
        .option("header", True) \
        .option("inferSchema", True) \
        .csv(archivo.resolve().as_uri())

    assert tabla.count() == esperado

    destino = (
        ruta_metricas + "/" +
        nombre.replace(".csv", "")
    )

    tabla.write.mode("overwrite").parquet(destino)

    recuperado = spark.read.parquet(destino)

    assert recuperado.count() == esperado

    print(
        nombre,
        "| Exportacion a HDFS: CORRECTA"
    )

# Lectura del resumen experimental

with open(
    ruta_local / "resumen_entrenamiento.json",
    encoding="utf-8"
) as archivo:

    resumen = json.load(archivo)

assert resumen["configuraciones_entrenadas"] == 23

assert len(resumen["mejores_modelos"]) == 3

# Validacion de modelos almacenados

modelos = [
    "logistic_regression",
    "decision_tree",
    "random_forest"
]

for nombre in modelos:

    modelo = PipelineModel.load(
        ruta_modelos + "/" + nombre
    )

    assert len(modelo.stages) == 2

    assert len(
        modelo.stages[0].getInputCols()
    ) == 43

    print(
        nombre,
        "| Modelo recuperado: CORRECTO"
    )

# Lectura del conjunto de validacion

validation = spark.read.parquet(
    ruta_features + "/validation"
)

assert validation.count() == 340

# Validacion de predicciones

for nombre in ["baseline"] + modelos:

    predicciones = spark.read.parquet(
        ruta_predicciones +
        "/validation_" + nombre
    )

    assert predicciones.count() == 340

    assert predicciones.select(
        "id"
    ).distinct().count() == 340

    assert predicciones.select("id").join(
        validation.select("id"),
        "id",
        "left_anti"
    ).count() == 0

    assert predicciones.filter(
        ~predicciones["prediction"].isin(
            0.0, 1.0, 2.0
        ) |
        predicciones["prediction"].isNull()
    ).count() == 0

    print(
        nombre,
        "| Predicciones:",
        predicciones.count(),
        "| CORRECTO"
    )

# Resultados finales

ganador = resumen["mejor_algoritmo"]

print("\nResultados finales")

print(
    "Configuraciones entrenadas:",
    resumen["configuraciones_entrenadas"]
)

print(
    "Tiempo total de busqueda:",
    round(resumen["tiempo_total_busqueda"], 2),
    "segundos"
)

print("Modelos recuperados:", len(modelos))

print("Mejor algoritmo:", ganador["modelo"])

print(
    "Accuracy:",
    round(ganador["accuracy"], 4)
)

print(
    "F1 macro:",
    round(ganador["f1_macro"], 4)
)

print("Exportacion de metricas: CORRECTA")
print("Integridad de modelos: CORRECTA")
print("Integridad de predicciones: CORRECTA")
print("Conjunto de prueba: RESERVADO")
print("VALIDACION DEL ENTRENAMIENTO COMPLETADA")

spark.stop()
