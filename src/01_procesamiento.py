from pyspark.sql import SparkSession
from pyspark.sql import functions as F

# Configuracion de Spark

spark = SparkSession.builder \
    .appName("LigaMX_Procesamiento") \
    .config("spark.sql.shuffle.partitions", "4") \
    .config("spark.sql.session.timeZone", "UTC") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

# Rutas de almacenamiento

ruta_entrada = (
    "hdfs://localhost:9000/proyecto_ligaMX/raw/"
    "2016-2024_liga_mx.csv"
)

ruta_salida = (
    "hdfs://localhost:9000/proyecto_ligaMX/processed/partidos"
)

ruta_excluidos = (
    "hdfs://localhost:9000/proyecto_ligaMX/processed/"
    "partidos_excluidos"
)

# Lectura del dataset

df = spark.read \
    .option("header", True) \
    .option("inferSchema", True) \
    .csv(ruta_entrada)

total_original = df.count()

print("\nDataset original")
print("Registros:", total_original)
print("Columnas:", len(df.columns))

# Validacion de marcadores

marcador_valido = (
    F.col("home_goals_fulltime").isNotNull()
    & F.col("away_goals_fulltime").isNotNull()
    & ~F.isnan("home_goals_fulltime")
    & ~F.isnan("away_goals_fulltime")
    & (F.col("home_goals_fulltime") >= 0)
    & (F.col("away_goals_fulltime") >= 0)
    & (F.col("home_goals_fulltime") % 1 == 0)
    & (F.col("away_goals_fulltime") % 1 == 0)
)

df_excluidos = df.filter(
    ~F.coalesce(marcador_valido, F.lit(False))
)

df_limpio = df.filter(marcador_valido)

total_excluidos = df_excluidos.count()

# Normalizacion de nombres

normalizacion = {
    "Atletico San Luis": "Atlético San Luis",
    "Leon": "León",
    "Club America": "Club América",
    "Club Queretaro": "Club Querétaro",
    "FC Juarez": "FC Juárez",
    "Lobos Buap": "Lobos BUAP"
}

df_limpio = df_limpio.withColumn(
    "home_team",
    F.trim(F.col("home_team"))
)

df_limpio = df_limpio.withColumn(
    "away_team",
    F.trim(F.col("away_team"))
)

df_limpio = df_limpio.replace(
    normalizacion,
    subset=["home_team", "away_team"]
)

# Tratamiento de valores faltantes

df_limpio = df_limpio.fillna({
    "referee": "Desconocido",
    "venue_city": "Desconocida"
})

# Normalizacion de variables temporales

df_limpio = df_limpio.withColumn(
    "year",
    F.year("date")
).withColumn(
    "month",
    F.month("date")
).withColumn(
    "tournament",
    F.trim(F.split(F.col("round"), " - ").getItem(0))
)

# Identificacion de jornadas y fases

df_limpio = df_limpio.withColumn(
    "round_number",
    F.when(
        F.col("round").rlike(r" - [0-9]+$"),
        F.regexp_extract(
            "round",
            r" - ([0-9]+)$",
            1
        ).cast("int")
    )
)

df_limpio = df_limpio.withColumn(
    "phase",
    F.when(
        F.col("round_number").isNotNull(),
        "Jornada regular"
    ).when(
        F.col("round").rlike(r" - Finals?$"),
        "Final"
    ).when(
        F.col("round").contains("Quarter-finals"),
        "Cuartos de final"
    ).when(
        F.col("round").contains("Semi-finals"),
        "Semifinal"
    ).when(
        F.col("round").rlike("Reclasificaci[oó]n"),
        "Reclasificación"
    ).when(
        F.col("round").contains("Play-offs"),
        "Play-offs"
    ).otherwise("Otra fase")
)

# Marcadores en tiempo reglamentario

df_limpio = df_limpio.withColumn(
    "goals_home",
    F.col("home_goals_fulltime").cast("int")
).withColumn(
    "goals_away",
    F.col("away_goals_fulltime").cast("int")
)

# Variables estadisticas

df_limpio = df_limpio.withColumn(
    "total_goals",
    F.col("goals_home") + F.col("goals_away")
).withColumn(
    "goal_difference",
    F.col("goals_home") - F.col("goals_away")
)

# Variable objetivo

df_limpio = df_limpio.withColumn(
    "label",
    F.when(
        F.col("goals_home") > F.col("goals_away"),
        0
    ).when(
        F.col("goals_home") == F.col("goals_away"),
        1
    ).otherwise(2)
)

df_limpio = df_limpio.withColumn(
    "result",
    F.when(
        F.col("label") == 0,
        "Victoria local"
    ).when(
        F.col("label") == 1,
        "Empate"
    ).otherwise("Victoria visitante")
)

# Puntos obtenidos en tiempo reglamentario

df_limpio = df_limpio.withColumn(
    "home_points",
    F.when(F.col("label") == 0, 3)
    .when(F.col("label") == 1, 1)
    .otherwise(0)
).withColumn(
    "away_points",
    F.when(F.col("label") == 2, 3)
    .when(F.col("label") == 1, 1)
    .otherwise(0)
)

# Seleccion de columnas

df_limpio = df_limpio.select(
    "id",
    "date",
    "year",
    "month",
    "season",
    "tournament",
    "round",
    "round_number",
    "phase",
    "referee",
    "venue_name",
    "venue_city",
    "home_team",
    "away_team",
    "goals_home",
    "goals_away",
    "total_goals",
    "goal_difference",
    "home_points",
    "away_points",
    "result",
    "label"
)

# Validacion de datos procesados

total_limpio = df_limpio.count()

equipos = df_limpio.select(
    F.col("home_team").alias("team")
).union(
    df_limpio.select(
        F.col("away_team").alias("team")
    )
).distinct()

total_equipos = equipos.count()

duplicados_id = df_limpio.groupBy("id") \
    .count() \
    .filter(F.col("count") > 1) \
    .count()

assert total_original == total_limpio + total_excluidos
assert duplicados_id == 0

print("\nResultados del procesamiento")
print("Registros originales:", total_original)
print("Registros excluidos:", total_excluidos)
print("Registros conservados:", total_limpio)
print("Columnas finales:", len(df_limpio.columns))
print("Equipos distintos:", total_equipos)
print("Identificadores duplicados:", duplicados_id)

print(
    "Porcentaje conservado:",
    round(total_limpio / total_original * 100, 2)
)

# Distribucion de resultados

print("\nDistribucion de resultados")

df_limpio.groupBy("label", "result") \
    .count() \
    .orderBy("label") \
    .show(truncate=False)

# Distribucion por temporada

print("\nPartidos por temporada")

df_limpio.groupBy("season") \
    .count() \
    .orderBy("season") \
    .show()

# Equipos normalizados

print("\nEquipos registrados")

equipos.orderBy("team").show(50, truncate=False)

# Muestra del dataset procesado

print("\nMuestra de datos procesados")

df_limpio.select(
    "date",
    "home_team",
    "away_team",
    "goals_home",
    "goals_away",
    "result",
    "label"
).orderBy("date").show(10, truncate=False)

# Almacenamiento en Hadoop HDFS

df_limpio.repartition(4, "season") \
    .write \
    .mode("overwrite") \
    .partitionBy("season") \
    .parquet(ruta_salida)

df_excluidos.write \
    .mode("overwrite") \
    .parquet(ruta_excluidos)

# Validacion del almacenamiento

df_guardado = spark.read.parquet(ruta_salida)

total_guardado = df_guardado.count()

assert total_guardado == total_limpio

print("\nValidacion del almacenamiento")
print("Formato: Parquet")
print("Registros almacenados:", total_guardado)
print("Particionamiento: Temporada")
print("Ruta:", ruta_salida)
print("Procesamiento completado correctamente")

spark.stop()
