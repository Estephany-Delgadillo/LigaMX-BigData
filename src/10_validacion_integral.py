import json

from pathlib import Path

import pandas as pd

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

# Configuracion de Spark

spark = SparkSession.builder \
    .appName("LigaMX_Validacion_Integral") \
    .config("spark.sql.shuffle.partitions", "4") \
    .config("spark.sql.session.timeZone", "UTC") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

# Rutas del proyecto

proyecto = Path(__file__).resolve().parent.parent

ruta_hdfs = "hdfs://localhost:9000/proyecto_ligaMX"

ruta_analitica = proyecto / "results/analytics/exportados"

ruta_validacion = proyecto / "results/validacion"

ruta_validacion.mkdir(parents=True, exist_ok=True)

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


# Lectura del dataset original

raw = spark.read \
    .option("header", True) \
    .option("inferSchema", True) \
    .csv(
        ruta_hdfs +
        "/raw/2016-2024_liga_mx.csv"
    )

# Lectura de datos procesados

partidos = spark.read.parquet(
    ruta_hdfs + "/processed/partidos"
).cache()

excluidos = spark.read.parquet(
    ruta_hdfs + "/processed/partidos_excluidos"
)

n_raw = raw.count()
n_procesados = partidos.count()
n_excluidos = excluidos.count()

print("\nValidacion del procesamiento")

validar("Registros originales", n_raw, 2876)

validar("Columnas originales", len(raw.columns), 23)

validar("Partidos procesados", n_procesados, 2813)

validar("Columnas procesadas", len(partidos.columns), 22)

validar("Partidos excluidos", n_excluidos, 63)

validar(
    "Conservacion de registros",
    n_procesados + n_excluidos,
    n_raw
)

validar(
    "Identificadores duplicados",
    n_procesados -
    partidos.select("id").distinct().count(),
    0
)

validar(
    "Identificadores compartidos con excluidos",
    partidos.select("id").join(
        excluidos.select("id"),
        "id",
        "inner"
    ).count(),
    0
)

# Integridad de identificadores

ids_completos = partidos.select("id").union(
    excluidos.select("id")
)

validar(
    "Identificadores originales recuperados",
    ids_completos.distinct().count(),
    n_raw
)

validar(
    "Identificadores ajenos al dataset",
    ids_completos.join(
        raw.select("id"),
        "id",
        "left_anti"
    ).count(),
    0
)

# Validacion de equipos

equipos = partidos.select(
    F.col("home_team").alias("equipo")
).union(
    partidos.select(
        F.col("away_team").alias("equipo")
    )
).distinct()

validar("Equipos diferentes", equipos.count(), 22)

validar(
    "Temporadas diferentes",
    partidos.select("season").distinct().count(),
    9
)

validar(
    "Partidos contra el mismo equipo",
    partidos.filter(
        F.col("home_team") == F.col("away_team")
    ).count(),
    0
)

# Validacion de marcadores

invalidos = partidos.filter(
    F.col("goals_home").isNull() |
    F.col("goals_away").isNull() |
    F.isnan("goals_home") |
    F.isnan("goals_away") |
    (F.col("goals_home") < 0) |
    (F.col("goals_away") < 0) |
    (F.col("goals_home") != F.floor("goals_home")) |
    (F.col("goals_away") != F.floor("goals_away"))
).count()

validar("Marcadores invalidos", invalidos, 0)

validar(
    "Inconsistencias en goles totales",
    partidos.filter(
        F.col("total_goals") !=
        F.col("goals_home") + F.col("goals_away")
    ).count(),
    0
)

validar(
    "Inconsistencias en diferencia de goles",
    partidos.filter(
        F.col("goal_difference") !=
        F.col("goals_home") - F.col("goals_away")
    ).count(),
    0
)

# Validacion de etiquetas

etiqueta_esperada = F.when(
    F.col("goals_home") > F.col("goals_away"),
    0
).when(
    F.col("goals_home") == F.col("goals_away"),
    1
).otherwise(2)

validar(
    "Etiquetas inconsistentes",
    partidos.filter(
        F.col("label").isNull() |
        (F.col("label") != etiqueta_esperada)
    ).count(),
    0
)

# Estadisticas generales

estadisticas = partidos.agg(
    F.sum("goals_home").alias("goles_locales"),
    F.sum("goals_away").alias("goles_visitantes"),
    F.sum("total_goals").alias("goles_totales"),
    F.max("total_goals").alias("maximo_goles")
).first()

validar(
    "Goles locales",
    int(estadisticas["goles_locales"]),
    4236
)

validar(
    "Goles visitantes",
    int(estadisticas["goles_visitantes"]),
    3231
)

validar(
    "Goles totales",
    int(estadisticas["goles_totales"]),
    7467
)

validar(
    "Maximo de goles en un partido",
    int(estadisticas["maximo_goles"]),
    11
)

# Distribucion de resultados

distribucion = {
    int(fila["label"]): int(fila["count"])
    for fila in partidos.groupBy(
        "label"
    ).count().collect()
}

validar("Victorias locales", distribucion[0], 1258)
validar("Empates", distribucion[1], 761)
validar("Victorias visitantes", distribucion[2], 794)

print("\nConsistencia entre Hive y Spark")

# Lectura de resultados exportados de Hive

general = pd.read_csv(
    ruta_analitica / "general.tsv",
    sep="\t"
).iloc[0]

resultados = pd.read_csv(
    ruta_analitica / "resultados.tsv",
    sep="\t"
)

temporadas = pd.read_csv(
    ruta_analitica / "temporadas.tsv",
    sep="\t"
)

goles = pd.read_csv(
    ruta_analitica / "goles.tsv",
    sep="\t"
)

equipos_hive = pd.read_csv(
    ruta_analitica / "equipos.tsv",
    sep="\t"
)

historico = pd.read_csv(
    ruta_analitica / "historico.tsv",
    sep="\t"
)

fases = pd.read_csv(
    ruta_analitica / "fases.tsv",
    sep="\t"
)

enfrentamientos = pd.read_csv(
    ruta_analitica / "enfrentamientos.tsv",
    sep="\t"
)

localia = pd.read_csv(
    ruta_analitica / "localia.tsv",
    sep="\t"
)

# Consistencia de resultados generales

validar(
    "Hive: partidos totales",
    int(general["total_partidos"]),
    n_procesados
)

validar(
    "Hive: goles totales",
    int(general["total_goles"]),
    int(estadisticas["goles_totales"])
)

validar(
    "Hive: goles locales",
    int(general["goles_locales"]),
    int(estadisticas["goles_locales"])
)

validar(
    "Hive: goles visitantes",
    int(general["goles_visitantes"]),
    int(estadisticas["goles_visitantes"])
)

# Consistencia de clases

for fila in resultados.itertuples():

    validar(
        f"Hive: resultado {fila.resultado}",
        int(fila.partidos),
        distribucion[int(fila.label)]
    )

# Consistencia por temporada

conteos_spark = {
    int(fila["season"]): int(fila["count"])
    for fila in partidos.groupBy(
        "season"
    ).count().collect()
}

for fila in temporadas.itertuples():

    validar(
        f"Temporada {fila.temporada}",
        int(fila.partidos),
        conteos_spark[int(fila.temporada)]
    )

# Distribucion de goles

validar(
    "Hive: partidos en distribucion de goles",
    int(goles["partidos"].sum()),
    n_procesados
)

validar(
    "Hive: suma de goles por frecuencia",
    int((goles["goles"] * goles["partidos"]).sum()),
    7467
)

# Consistencia de equipos

validar(
    "Hive: equipos registrados",
    len(equipos_hive),
    22
)

validar(
    "Hive: participaciones de equipos",
    int(equipos_hive["partidos"].sum()),
    n_procesados * 2
)

validar(
    "Hive: goles a favor",
    int(equipos_hive["goles_favor"].sum()),
    7467
)

validar(
    "Hive: goles en contra",
    int(equipos_hive["goles_contra"].sum()),
    7467
)

validar(
    "Hive: victorias y derrotas",
    int(equipos_hive["victorias"].sum()),
    int(equipos_hive["derrotas"].sum())
)

validar(
    "Hive: participaciones en empates",
    int(equipos_hive["empates"].sum()),
    distribucion[1] * 2
)

# Consistencia de fases e historico

validar(
    "Hive: partidos por fase",
    int(fases["partidos"].sum()),
    n_procesados
)

validar(
    "Hive: goles por fase",
    int(fases["goles"].sum()),
    7467
)

validar(
    "Hive: participaciones historicas",
    int(historico["partidos"].sum()),
    n_procesados * 2
)

validar(
    "Hive: participaciones en enfrentamientos",
    int(enfrentamientos["partidos"].sum()),
    n_procesados * 2
)

validar(
    "Hive: equipos con estadisticas de localia",
    len(localia),
    22
)

# Resumen de validacion

resumen = {
    "estado": "CORRECTO",
    "registros_originales": n_raw,
    "registros_procesados": n_procesados,
    "registros_excluidos": n_excluidos,
    "porcentaje_conservado": (
        n_procesados / n_raw * 100
    ),
    "total_comprobaciones": len(comprobaciones),
    "comprobaciones": comprobaciones
}

archivo_json = (
    ruta_validacion /
    "validacion_procesamiento_hive.json"
)

archivo_json.write_text(
    json.dumps(
        resumen,
        indent=4,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

pd.DataFrame(comprobaciones).to_csv(
    ruta_validacion /
    "validacion_procesamiento_hive.csv",
    index=False
)

print("\nResultados finales")

print("Registros originales:", n_raw)
print("Registros procesados:", n_procesados)
print("Registros excluidos:", n_excluidos)

print(
    "Porcentaje conservado:",
    round(n_procesados / n_raw * 100, 2)
)

print(
    "Comprobaciones superadas:",
    len(comprobaciones)
)

print("Integridad del procesamiento: CORRECTA")
print("Consistencia Hive y Spark: CORRECTA")
print("VALIDACION DE PROCESAMIENTO Y HIVE COMPLETADA")

partidos.unpersist()

spark.stop()
