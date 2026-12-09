import json
import hashlib

from pathlib import Path
from datetime import datetime

import pandas as pd

# Rutas del proyecto

proyecto = Path(__file__).resolve().parent.parent
ruta = proyecto / "results/validacion"

# Validaciones realizadas

archivos = {
    "Procesamiento y Hive": "validacion_procesamiento_hive.json",
    "Componente predictivo": "validacion_predictiva.json",
    "Dashboard": "validacion_dashboard.json"
}

resumen = {}
comprobaciones = []

# Recuperacion de validaciones

for componente, nombre in archivos.items():

    archivo = ruta / nombre

    assert archivo.is_file()

    with archivo.open(encoding="utf-8") as f:
        datos = json.load(f)

    assert datos["estado"] == "CORRECTO"

    registros = datos["comprobaciones"]

    assert len(registros) == datos["total_comprobaciones"]

    assert all(
        registro["estado"] == "CORRECTO"
        for registro in registros
    )

    resumen[componente] = {
        "estado": "CORRECTO",
        "comprobaciones": len(registros)
    }

    for registro in registros:

        comprobaciones.append({
            "componente": componente,
            **registro
        })

    print(
        componente,
        "| Comprobaciones:",
        len(registros),
        "| CORRECTO"
    )

# Validacion de infraestructura

servicios = (
    ruta / "servicios_activos.txt"
).read_text()

servicios_requeridos = [
    "NameNode",
    "DataNode",
    "SecondaryNameNode",
    "ResourceManager",
    "NodeManager"
]

servicios_detectados = {
    linea.split()[1]
    for linea in servicios.splitlines()
    if len(linea.split()) >= 2
}

assert all(
    servicio in servicios_detectados
    for servicio in servicios_requeridos
)

integridad_hdfs = (
    ruta / "integridad_hdfs.txt"
).read_text()

assert "Status: HEALTHY" in integridad_hdfs

estado_yarn = (
    ruta / "estado_yarn.txt"
).read_text()

assert "RUNNING" in estado_yarn

print("Infraestructura Hadoop: CORRECTA")
print("Integridad HDFS: CORRECTA")
print("Estado de YARN: CORRECTO")

# Validacion del dataset original

archivo_original = (
    proyecto / "data/raw/2016-2024_liga_mx.csv"
)

hash_original = hashlib.sha256(
    archivo_original.read_bytes()
).hexdigest()

hash_esperado = (
    "3c26c4c39c5d87c25d48471c49d6f4a659"
    "d506a30b7fe02012bdeaf98ad5fe58"
)

assert hash_original == hash_esperado

integridad_dataset = (
    ruta / "integridad_dataset.txt"
).read_text()

assert "VALIDACION DEL DATASET COMPLETADA" in integridad_dataset

print("Integridad del dataset original: CORRECTA")

# Resultados del proyecto

with open(
    proyecto / "dashboard/data/dashboard_data.json",
    encoding="utf-8"
) as archivo:

    dashboard = json.load(archivo)

indicadores = dashboard["indicadores"]

# Resumen general

resultado = {
    "proyecto": (
        "Analisis y prediccion de resultados "
        "de la Liga MX"
    ),
    "fecha_validacion": datetime.now().isoformat(),
    "estado_general": "CORRECTO",
    "infraestructura": {
        "hdfs": "HEALTHY",
        "yarn": "RUNNING",
        "servicios_verificados": len(servicios_requeridos)
    },
    "dataset": {
        "sha256": hash_original,
        "integridad": "CORRECTA"
    },
    "validaciones": resumen,
    "indicadores": indicadores,
    "total_comprobaciones_componentes": len(comprobaciones),
    "comprobaciones": comprobaciones
}

# Exportacion JSON

with open(
    ruta / "validacion_general.json",
    "w",
    encoding="utf-8"
) as archivo:

    json.dump(
        resultado,
        archivo,
        indent=4,
        ensure_ascii=False
    )

# Exportacion CSV

pd.DataFrame(comprobaciones).to_csv(
    ruta / "validacion_general.csv",
    index=False
)

# Generacion del reporte de texto

lineas = [
    "PROYECTO FINAL DE BIG DATA",
    "Analisis y prediccion de resultados de la Liga MX",
    "",
    "REPORTE GENERAL DE VALIDACION",
    "",
    "Infraestructura Hadoop: CORRECTA",
    "Integridad HDFS: CORRECTA",
    "Estado de YARN: CORRECTO",
    "Integridad del dataset: CORRECTA",
    ""
]

for componente, datos in resumen.items():

    lineas.append(
        f"{componente}: {datos['estado']}"
    )

    lineas.append(
        f"Comprobaciones: {datos['comprobaciones']}"
    )

    lineas.append("")

lineas.append("INDICADORES GENERALES")
lineas.append("")

for nombre, valor in indicadores.items():
    lineas.append(f"{nombre}: {valor}")

lineas.extend([
    "",
    f"Total de comprobaciones de componentes: {len(comprobaciones)}",
    "Estado general del proyecto: CORRECTO",
    "VALIDACION INTEGRAL COMPLETADA"
])

reporte = "\n".join(lineas)

(ruta / "validacion_general.txt").write_text(
    reporte,
    encoding="utf-8"
)

print()
print(reporte)
