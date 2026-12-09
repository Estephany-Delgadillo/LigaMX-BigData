import json
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Configuracion de Spark

spark = SparkSession.builder \
    .appName("LigaMX_Ingenieria_Caracteristicas") \
    .config("spark.sql.shuffle.partitions", "4") \
    .config("spark.sql.session.timeZone", "UTC") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

# Rutas del proyecto

proyecto = Path(__file__).resolve().parent.parent

ruta_entrada = (
    "hdfs://localhost:9000/proyecto_ligaMX/processed/partidos"
)

ruta_features = (
    "hdfs://localhost:9000/proyecto_ligaMX/processed/features"
)

# Lectura de datos procesados

partidos = spark.read.parquet(ruta_entrada)

total_partidos = partidos.count()

print("Partidos originales:", total_partidos)

# Historial de equipos locales

locales = partidos.select(
    "id",
    "date",
    "season",
    F.col("home_team").alias("team"),
    F.col("away_team").alias("opponent"),
    F.lit(1).alias("is_home"),
    F.col("goals_home").alias("goals_for"),
    F.col("goals_away").alias("goals_against"),
    F.col("home_points").alias("points"),
    F.when(F.col("label") == 0, 1).otherwise(0).alias("win"),
    F.when(F.col("label") == 1, 1).otherwise(0).alias("draw"),
    F.when(F.col("label") == 2, 1).otherwise(0).alias("loss")
)

# Historial de equipos visitantes

visitantes = partidos.select(
    "id",
    "date",
    "season",
    F.col("away_team").alias("team"),
    F.col("home_team").alias("opponent"),
    F.lit(0).alias("is_home"),
    F.col("goals_away").alias("goals_for"),
    F.col("goals_home").alias("goals_against"),
    F.col("away_points").alias("points"),
    F.when(F.col("label") == 2, 1).otherwise(0).alias("win"),
    F.when(F.col("label") == 1, 1).otherwise(0).alias("draw"),
    F.when(F.col("label") == 0, 1).otherwise(0).alias("loss")
)

# Integracion del historial

historial = locales.unionByName(visitantes) \
    .repartition(4, "team") \
    .cache()

assert historial.count() == total_partidos * 2

assert historial.groupBy("team", "date") \
    .count() \
    .filter(F.col("count") > 1) \
    .count() == 0

assert partidos.filter(
    F.col("home_team") == F.col("away_team")
).count() == 0

print("Registros individuales:", historial.count())
print("Equipos:", historial.select("team").distinct().count())

# Ventanas temporales

ventana_orden = Window.partitionBy(
    "team"
).orderBy("date", "id")

ventana_5 = ventana_orden.rowsBetween(-5, -1)

ventana_historica = ventana_orden.rowsBetween(
    Window.unboundedPreceding, -1
)

# Rendimiento reciente

features = historial \
    .withColumn(
        "matches_previous",
        F.count("*").over(ventana_historica)
    ).withColumn(
        "matches_last5",
        F.count("*").over(ventana_5)
    ).withColumn(
        "wins_last5",
        F.sum("win").over(ventana_5)
    ).withColumn(
        "draws_last5",
        F.sum("draw").over(ventana_5)
    ).withColumn(
        "losses_last5",
        F.sum("loss").over(ventana_5)
    ).withColumn(
        "avg_gf_last5",
        F.avg("goals_for").over(ventana_5)
    ).withColumn(
        "avg_ga_last5",
        F.avg("goals_against").over(ventana_5)
    ).withColumn(
        "avg_points_last5",
        F.avg("points").over(ventana_5)
    ).withColumn(
        "win_rate_last5",
        F.avg("win").over(ventana_5)
    ).withColumn(
        "avg_gd_last5",
        F.avg(
            F.col("goals_for") - F.col("goals_against")
        ).over(ventana_5)
    )

# Rendimiento historico

features = features \
    .withColumn(
        "historical_win_rate",
        F.avg("win").over(ventana_historica)
    ).withColumn(
        "historical_draw_rate",
        F.avg("draw").over(ventana_historica)
    ).withColumn(
        "historical_loss_rate",
        F.avg("loss").over(ventana_historica)
    ).withColumn(
        "historical_avg_gf",
        F.avg("goals_for").over(ventana_historica)
    ).withColumn(
        "historical_avg_ga",
        F.avg("goals_against").over(ventana_historica)
    ).withColumn(
        "historical_avg_points",
        F.avg("points").over(ventana_historica)
    )

# Tiempo entre partidos

features = features \
    .withColumn(
        "previous_date",
        F.lag("date", 1).over(ventana_orden)
    ).withColumn(
        "days_rest",
        (
            F.col("date").cast("long") -
            F.col("previous_date").cast("long")
        ) / 86400.0
    )

# Validacion temporal

assert features.filter(
    F.col("previous_date") >= F.col("date")
).count() == 0

assert features.filter(
    F.col("days_rest") < 3.0 / 24.0
).count() == 0

assert features.filter(
    (F.col("matches_last5") > 0) &
    (
        F.col("wins_last5") +
        F.col("draws_last5") +
        F.col("losses_last5") != F.col("matches_last5")
    )
).count() == 0

# Caracteristicas por condicion

ventana_condicion = Window.partitionBy(
    "team", "is_home"
).orderBy("date", "id")

condicion_historica = ventana_condicion.rowsBetween(
    Window.unboundedPreceding, -1
)

condicion_5 = ventana_condicion.rowsBetween(-5, -1)

# Enfrentamientos directos

ventana_rival = Window.partitionBy(
    "team", "opponent"
).orderBy("date", "id")

rival_historica = ventana_rival.rowsBetween(
    Window.unboundedPreceding, -1
)

rival_5 = ventana_rival.rowsBetween(-5, -1)

# Generacion de caracteristicas de contexto

for prefijo, ventana_hist, ventana_reciente in [
    ("venue_", condicion_historica, condicion_5),
    ("h2h_", rival_historica, rival_5)
]:

    features = features \
        .withColumn(
            prefijo + "matches_previous",
            F.count("*").over(ventana_hist)
        ).withColumn(
            prefijo + "win_rate",
            F.avg("win").over(ventana_hist)
        ).withColumn(
            prefijo + "draw_rate",
            F.avg("draw").over(ventana_hist)
        ).withColumn(
            prefijo + "avg_gf",
            F.avg("goals_for").over(ventana_hist)
        ).withColumn(
            prefijo + "avg_ga",
            F.avg("goals_against").over(ventana_hist)
        ).withColumn(
            prefijo + "avg_points",
            F.avg("points").over(ventana_hist)
        ).withColumn(
            prefijo + "matches_last5",
            F.count("*").over(ventana_reciente)
        ).withColumn(
            prefijo + "win_rate_last5",
            F.avg("win").over(ventana_reciente)
        ).withColumn(
            prefijo + "avg_gf_last5",
            F.avg("goals_for").over(ventana_reciente)
        ).withColumn(
            prefijo + "avg_ga_last5",
            F.avg("goals_against").over(ventana_reciente)
        ).withColumn(
            prefijo + "avg_points_last5",
            F.avg("points").over(ventana_reciente)
        )

features = features.cache()

print("Registros con caracteristicas:", features.count())
print("Columnas del historial:", len(features.columns))

assert len(features.columns) == 52

# Seleccion de caracteristicas historicas

columnas_features = [
    c for c in features.columns
    if c not in historial.columns
    and c != "previous_date"
]

assert len(columnas_features) == 39

# Caracteristicas locales

features_local = features.filter(
    F.col("is_home") == 1
).select(
    "id",
    *[
        F.col(c).alias("home_" + c)
        for c in columnas_features
    ]
)

# Caracteristicas visitantes

features_visitante = features.filter(
    F.col("is_home") == 0
).select(
    "id",
    *[
        F.col(c).alias("away_" + c)
        for c in columnas_features
    ]
)

# Informacion del encuentro

base_partidos = partidos.select(
    "id",
    "date",
    "season",
    "month",
    "tournament",
    "phase",
    "round_number",
    "home_team",
    "away_team",
    "label"
)

# Integracion por partido

dataset = base_partidos \
    .join(features_local, "id", "inner") \
    .join(features_visitante, "id", "inner")

assert dataset.count() == total_partidos

# Seleccion de partidos con historial suficiente

dataset = dataset.filter(
    (F.col("home_matches_last5") == 5) &
    (F.col("away_matches_last5") == 5)
)

dataset = dataset.fillna({
    "round_number": 0
})

# Tratamiento de valores faltantes

sustituciones = {
    "venue_win_rate": "historical_win_rate",
    "venue_draw_rate": "historical_draw_rate",
    "venue_avg_gf": "historical_avg_gf",
    "venue_avg_ga": "historical_avg_ga",
    "venue_avg_points": "historical_avg_points",
    "venue_win_rate_last5": "win_rate_last5",
    "venue_avg_gf_last5": "avg_gf_last5",
    "venue_avg_ga_last5": "avg_ga_last5",
    "venue_avg_points_last5": "avg_points_last5",
    "h2h_win_rate": "historical_win_rate",
    "h2h_draw_rate": "historical_draw_rate",
    "h2h_avg_gf": "historical_avg_gf",
    "h2h_avg_ga": "historical_avg_ga",
    "h2h_avg_points": "historical_avg_points",
    "h2h_win_rate_last5": "win_rate_last5",
    "h2h_avg_gf_last5": "avg_gf_last5",
    "h2h_avg_ga_last5": "avg_ga_last5",
    "h2h_avg_points_last5": "avg_points_last5"
}

for prefijo in ["home_", "away_"]:

    for destino, origen in sustituciones.items():

        dataset = dataset.withColumn(
            prefijo + destino,
            F.coalesce(
                F.col(prefijo + destino),
                F.col(prefijo + origen)
            )
        )

# Diferencias entre equipos

variables_diferencia = [
    "avg_points_last5",
    "win_rate_last5",
    "avg_gf_last5",
    "avg_ga_last5",
    "avg_gd_last5",
    "historical_win_rate",
    "historical_avg_points",
    "venue_avg_points",
    "h2h_avg_points",
    "days_rest"
]

for variable in variables_diferencia:

    dataset = dataset.withColumn(
        "diff_" + variable,
        F.col("home_" + variable) -
        F.col("away_" + variable)
    )

# Contexto del encuentro

dataset = dataset.withColumn(
    "is_playoff",
    F.when(
        F.col("phase") == "Jornada regular", 0
    ).otherwise(1)
)

dataset = dataset.cache()

total_final = dataset.count()

print("\nDataset predictivo")
print("Partidos conservados:", total_final)
print("Partidos excluidos:", total_partidos - total_final)
print("Columnas:", len(dataset.columns))

# Seleccion de variables predictivas

variables_equipo = [
    "wins_last5",
    "draws_last5",
    "avg_gf_last5",
    "avg_ga_last5",
    "avg_points_last5",
    "historical_win_rate",
    "historical_avg_gf",
    "historical_avg_ga",
    "historical_avg_points",
    "venue_matches_previous",
    "venue_win_rate",
    "venue_avg_gf",
    "venue_avg_ga",
    "venue_avg_points",
    "h2h_matches_previous",
    "h2h_win_rate",
    "h2h_avg_points",
    "days_rest"
]

variables_predictivas = [
    prefijo + variable
    for prefijo in ["home_", "away_"]
    for variable in variables_equipo
]

variables_predictivas += [
    "diff_avg_points_last5",
    "diff_avg_gd_last5",
    "diff_historical_avg_points",
    "diff_venue_avg_points",
    "diff_h2h_avg_points",
    "diff_days_rest",
    "is_playoff"
]

assert len(variables_predictivas) == 43
assert len(dataset.columns) == 99

# Validacion de variables

variables_prohibidas = {
    "id",
    "label",
    "result",
    "goals_home",
    "goals_away",
    "total_goals",
    "goal_difference",
    "home_points",
    "away_points",
    "win",
    "draw",
    "loss"
}

assert set(variables_predictivas).issubset(dataset.columns)

assert not (
    set(variables_predictivas) & variables_prohibidas
)

invalidos = dataset.select([
    F.count(
        F.when(
            F.col(c).isNull() |
            F.isnan(F.col(c).cast("double")) |
            (
                F.abs(F.col(c).cast("double")) ==
                float("inf")
            ),
            1
        )
    ).alias(c)
    for c in variables_predictivas
])

total_invalidos = sum(invalidos.first())

duplicados = dataset.groupBy("id") \
    .count() \
    .filter(F.col("count") > 1) \
    .count()

assert total_invalidos == 0
assert duplicados == 0

print("Variables predictivas:", len(variables_predictivas))
print("Valores invalidos:", total_invalidos)
print("Identificadores duplicados:", duplicados)

# Separacion cronologica

columnas_ml = [
    "id",
    "date",
    "season",
    "home_team",
    "away_team",
    "label"
] + variables_predictivas

train = dataset.filter(
    F.col("season") <= 2022
).select(*columnas_ml)

validation = dataset.filter(
    F.col("season") == 2023
).select(*columnas_ml)

test = dataset.filter(
    F.col("season") == 2024
).select(*columnas_ml)

# Validacion de conjuntos

n_train = train.count()
n_validation = validation.count()
n_test = test.count()

assert n_train + n_validation + n_test == total_final

assert len(train.columns) == 49
assert len(validation.columns) == 49
assert len(test.columns) == 49

limites_train = train.agg(
    F.min("date"), F.max("date")
).first()

limites_validation = validation.agg(
    F.min("date"), F.max("date")
).first()

limites_test = test.agg(
    F.min("date"), F.max("date")
).first()

assert limites_train[1] < limites_validation[0]
assert limites_validation[1] < limites_test[0]

print("\nSeparacion cronologica")

print("Entrenamiento:", n_train)
print("Validacion:", n_validation)
print("Prueba:", n_test)

print("Periodo entrenamiento:", limites_train)
print("Periodo validacion:", limites_validation)
print("Periodo prueba:", limites_test)

# Distribucion de clases

for nombre, conjunto in [
    ("Entrenamiento", train),
    ("Validacion", validation),
    ("Prueba", test)
]:

    print("\n" + nombre)

    conjunto.groupBy("label") \
        .count() \
        .orderBy("label") \
        .show()

# Almacenamiento en HDFS

dataset.repartition(4, "season") \
    .write \
    .mode("overwrite") \
    .partitionBy("season") \
    .parquet(ruta_features + "/dataset_completo")

train.repartition(4) \
    .write \
    .mode("overwrite") \
    .parquet(ruta_features + "/train")

validation.repartition(2) \
    .write \
    .mode("overwrite") \
    .parquet(ruta_features + "/validation")

test.repartition(2) \
    .write \
    .mode("overwrite") \
    .parquet(ruta_features + "/test")

# Configuracion del aprendizaje automatico

configuracion = {
    "target": "label",
    "features": variables_predictivas,
    "num_features": len(variables_predictivas),
    "classes": {
        "0": "Victoria local",
        "1": "Empate",
        "2": "Victoria visitante"
    },
    "seed": 42,
    "train_seasons": [
        2016, 2017, 2018, 2019,
        2020, 2021, 2022
    ],
    "validation_season": 2023,
    "test_season": 2024
}

ruta_config = proyecto / "config" / "features.json"

ruta_config.parent.mkdir(
    parents=True,
    exist_ok=True
)

ruta_config.write_text(
    json.dumps(
        configuracion,
        indent=4,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

# Validacion del almacenamiento

completo_guardado = spark.read.parquet(
    ruta_features + "/dataset_completo"
)

train_guardado = spark.read.parquet(
    ruta_features + "/train"
)

validation_guardado = spark.read.parquet(
    ruta_features + "/validation"
)

test_guardado = spark.read.parquet(
    ruta_features + "/test"
)

assert completo_guardado.count() == total_final
assert train_guardado.count() == n_train
assert validation_guardado.count() == n_validation
assert test_guardado.count() == n_test

assert train_guardado.select("id").join(
    validation_guardado.select("id"), "id"
).count() == 0

assert train_guardado.select("id").join(
    test_guardado.select("id"), "id"
).count() == 0

assert validation_guardado.select("id").join(
    test_guardado.select("id"), "id"
).count() == 0

# Resultados finales

print("\nValidacion final")

print("Dataset completo:", completo_guardado.count())
print("Entrenamiento:", train_guardado.count())
print("Validacion:", validation_guardado.count())
print("Prueba:", test_guardado.count())

print("Integridad de los conjuntos: CORRECTA")
print("Separacion cronologica: CORRECTA")
print("Almacenamiento en HDFS: CORRECTO")
print("Configuracion JSON: CORRECTA")
print("INGENIERIA DE CARACTERISTICAS COMPLETADA")

spark.stop()
