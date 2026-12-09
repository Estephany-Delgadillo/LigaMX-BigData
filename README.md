# Liga MX | Big Data & Machine Learning

## Análisis y predicción de resultados de la Liga MX mediante Hadoop, Hive y Apache Spark

![Hadoop](https://img.shields.io/badge/Hadoop-3.3.6-yellow)
![Hive](https://img.shields.io/badge/Hive-3.1.3-orange)
![Spark](https://img.shields.io/badge/Spark-3.5.10-red)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04-orange)
![Estado](https://img.shields.io/badge/Estado-Validado-success)

## Información académica

**Instituto Politécnico Nacional**

Unidad Profesional Interdisciplinaria de Ingeniería Campus Tlaxcala

Ingeniería en Inteligencia Artificial

Proyecto final de Big Data

### Integrantes

- Elías Rivera Pedraza
- Estephany Vanessa Delgadillo Salgado

## Descripción del proyecto

Este proyecto implementa una arquitectura Big Data orientada al
almacenamiento, procesamiento, análisis histórico y clasificación
predictiva de resultados de partidos de la Liga MX.

Se utilizaron registros históricos correspondientes al periodo
2016-2024 para identificar patrones de rendimiento deportivo,
comportamiento de los equipos, ventaja de localía y distribución
de resultados.

Mediante Apache Spark y Spark MLlib se desarrollaron modelos
de clasificación capaces de estimar tres posibles resultados:

- Victoria del equipo local.
- Empate.
- Victoria del equipo visitante.

Los resultados se integraron en un dashboard interactivo
desarrollado con HTML, CSS y JavaScript.

## Objetivo general

Diseñar e implementar un pipeline Big Data que permita almacenar,
procesar y analizar información histórica de la Liga MX, además de
evaluar modelos de aprendizaje automático para la clasificación
de resultados deportivos.

## Arquitectura del sistema

```mermaid
flowchart TD
    A[Dataset Liga MX 2016-2024] --> B[Hadoop HDFS: datos originales]
    B --> C[Apache Spark: limpieza y procesamiento]
    C --> D[HDFS: datos Parquet]
    D --> E[Apache Hive: analisis historico]
    D --> F[PySpark: ingenieria de caracteristicas]
    F --> G[Spark MLlib: entrenamiento]
    G --> H[Evaluacion de modelos]
    E --> I[Resultados analiticos]
    H --> J[Metricas y predicciones]
    I --> K[Python: visualizaciones]
    J --> K
    K --> L[Dashboard interactivo]
    M[Hadoop YARN: administracion de recursos] -.-> C
    M -.-> G
    M -.-> H
```

## Tecnologías utilizadas

| Tecnología | Función |
|---|---|
| Hadoop HDFS | Almacenamiento de datos y modelos |
| Hadoop YARN | Administración de recursos |
| Apache Hive | Consultas y análisis histórico |
| Apache Spark | Procesamiento de datos |
| PySpark | Ingeniería de características |
| Spark MLlib | Entrenamiento y evaluación |
| Apache Parquet | Almacenamiento columnar |
| Python | Validación y visualización |
| HTML5 | Estructura del dashboard |
| CSS3 | Diseño visual |
| JavaScript | Interactividad |

## Dataset

El conjunto de datos contiene información histórica de partidos
de la Liga MX correspondiente al periodo 2016-2024.

| Indicador | Valor |
|---|---:|
| Registros originales | 2,876 |
| Variables originales | 23 |
| Registros procesados | 2,813 |
| Registros excluidos | 63 |
| Porcentaje conservado | 97.81% |
| Equipos | 22 |
| Temporadas | 9 |
| Goles registrados | 7,467 |

El archivo original debe colocarse en:

`data/raw/2016-2024_liga_mx.csv`

El dataset original no se incluye hasta confirmar sus condiciones
de redistribución.

## Metodología

### 1. Ingesta de datos

Almacenamiento del archivo CSV original en Hadoop HDFS y
verificación de integridad mediante SHA-256.

### 2. Procesamiento

Limpieza, transformación y normalización de los registros
mediante Apache Spark.

Los resultados fueron almacenados en formato Parquet,
particionados por temporada.

### 3. Análisis histórico

Mediante consultas HiveQL se calcularon indicadores de:

- Rendimiento histórico.
- Distribución de resultados.
- Goles por temporada.
- Rendimiento ofensivo y defensivo.
- Ventaja de localía.
- Enfrentamientos entre equipos.
- Comportamiento por fase del torneo.

### 4. Ingeniería de características

Se construyeron 43 variables predictivas considerando
información histórica disponible antes de cada partido.

Entre las características utilizadas se encuentran:

- Rendimiento de los últimos cinco partidos.
- Promedio de goles anotados y recibidos.
- Puntos históricos.
- Porcentaje de victorias.
- Rendimiento como local y visitante.
- Historial de enfrentamientos directos.
- Días de descanso.
- Diferencias de rendimiento entre equipos.

### 5. División cronológica

| Conjunto | Temporadas | Registros |
|---|---|---:|
| Entrenamiento | 2016-2022 | 2,238 |
| Validación | 2023 | 340 |
| Prueba | 2024 | 170 |
| Total | 2016-2024 | 2,748 |

Los conjuntos fueron separados cronológicamente y se verificó
que no existieran identificadores compartidos.

La evaluación utiliza información de encuentros anteriores
disponible conforme transcurre la temporada.

### 6. Entrenamiento de modelos

Se evaluaron los siguientes algoritmos:

- Regresión logística multinomial.
- Árbol de decisión.
- Random Forest.

También se implementó un modelo de referencia basado en
la clase mayoritaria del conjunto de entrenamiento.

Se entrenaron 23 configuraciones de hiperparámetros.

El modelo seleccionado mediante F1-score macro en el conjunto
de validación fue Random Forest.

## Resultados del análisis histórico

| Resultado | Partidos | Porcentaje |
|---|---:|---:|
| Victoria local | 1,258 | 44.72% |
| Empate | 761 | 27.05% |
| Victoria visitante | 794 | 28.23% |

![Distribución de resultados](results/graficas/analisis/grafica01_distribucion_resultados.png)

![Ranking de equipos](results/graficas/analisis/grafica05_ranking_equipos.png)

## Resultados de aprendizaje automático

Resultados obtenidos sobre los 170 partidos del conjunto de prueba.

| Modelo | Accuracy | F1 macro | AUC macro | Log Loss |
|---|---:|---:|---:|---:|
| Baseline | 48.82% | 0.2187 | 0.5000 | 1.0523 |
| Regresión logística | 50.00% | 0.3791 | 0.5908 | 1.0383 |
| Árbol de decisión | 42.94% | 0.3901 | 0.5244 | 2.6150 |
| Random Forest | 44.71% | 0.3700 | 0.5414 | 1.0905 |

Random Forest fue seleccionado utilizando exclusivamente el
conjunto de validación.

En el conjunto de prueba, la regresión logística obtuvo la
mayor exactitud, mientras que el árbol de decisión presentó
el mayor F1-score macro.

Los resultados muestran una capacidad predictiva moderada
y dificultades particulares para clasificar los empates.

![Comparación de modelos](results/graficas/modelos/grafica09_comparacion_modelos.png)

![Matrices de confusión](results/graficas/modelos/grafica11_matrices_confusion.png)

## Dashboard interactivo

El dashboard permite consultar los resultados del proyecto
mediante siete secciones:

1. Inicio.
2. Análisis histórico.
3. Equipos.
4. Enfrentamientos.
5. Modelos predictivos.
6. Explorador de predicciones.
7. Arquitectura Big Data.

Incluye 16 gráficas y 680 predicciones correspondientes
a cuatro métodos evaluados sobre 170 partidos.

Para abrir el dashboard localmente:

```bash
xdg-open dashboard/index.html
```

También es posible abrir directamente el archivo index.html
desde un navegador.

No requiere conexión a Internet para consultar los datos
previamente generados.

## Validación integral

Se implementaron programas de validación automática para
comprobar la consistencia de los componentes del sistema.

| Componente | Comprobaciones superadas |
|---|---:|
| Procesamiento y Hive | 53 |
| Componente predictivo | 133 |
| Dashboard | 109 |
| Total | 295 |

Los tres modelos entrenados fueron recuperados desde HDFS
y reprodujeron sus predicciones sin necesidad de un nuevo
entrenamiento.

El sistema de archivos HDFS presentó un estado HEALTHY,
sin bloques corruptos ni perdidos.

## Estructura del repositorio

```text
LigaMX-BigData/
├── config/
├── dashboard/
├── data/
├── docs/
├── models/
├── results/
├── sql/
├── src/
├── .gitignore
├── requirements.txt
└── README.md
```

## Requisitos de ejecución

- Ubuntu 24.04 LTS.
- Hadoop 3.3.6.
- Hive 3.1.3.
- Spark 3.5.10.
- Java 8 y Java 17.
- Python 3.12.
- NumPy, Pandas, Matplotlib y SciPy.

Las versiones de las bibliotecas se encuentran documentadas
en requirements.txt.

La configuración detallada del entorno se encuentra en:

[Documentación del entorno](docs/entorno.md)

## Ejecución del pipeline

### Iniciar servicios

```bash
start-dfs.sh
start-yarn.sh
jps
```

### Preparar almacenamiento

```bash
hdfs dfs -mkdir -p /proyecto_ligaMX/raw
hdfs dfs -mkdir -p /proyecto_ligaMX/processed
hdfs dfs -mkdir -p /proyecto_ligaMX/analytics
hdfs dfs -mkdir -p /proyecto_ligaMX/models
hdfs dfs -mkdir -p /proyecto_ligaMX/results
```

### Ingestar el dataset

```bash
hdfs dfs -put -f data/raw/2016-2024_liga_mx.csv \
/proyecto_ligaMX/raw/
```

### Ejecutar el procesamiento

```bash
spark-submit \
--master yarn \
--deploy-mode client \
--num-executors 2 \
--executor-cores 2 \
--executor-memory 2g \
--driver-memory 2g \
--conf spark.dynamicAllocation.enabled=false \
--conf spark.executorEnv.JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 \
src/01_procesamiento.py
```

Las rutas de Java y las configuraciones de Hadoop deben
adaptarse al entorno donde se ejecute el proyecto.

### Orden de ejecución

| Orden | Programa |
|---:|---|
| 1 | 01_procesamiento.py |
| 2 | Consultas SQL 01 a 05 |
| 3 | 02_exportar_analitica.sh |
| 4 | 03_ingenieria_caracteristicas.py |
| 5 | 04_entrenamiento_modelos.py |
| 6 | 05_exportar_metricas.py |
| 7 | 06_evaluacion_modelos.py |
| 8 | 07_visualizacion_analitica.py |
| 9 | 08_visualizacion_modelos.py |
| 10 | 09_preparar_dashboard.py |
| 11 | 10_validacion_integral.py |
| 12 | 11_validacion_predictiva.py |
| 13 | 12_validacion_dashboard.py |
| 14 | 13_consolidar_validacion.py |

Los programas de procesamiento y aprendizaje automático
se ejecutan mediante Spark. Las visualizaciones y las
validaciones locales utilizan Python.

La consolidación final requiere generar previamente los
registros de diagnóstico de HDFS, YARN y del dataset original.

## Limitaciones

- Infraestructura pseudodistribuida de un nodo físico.
- Factor de replicación HDFS igual a uno.
- Volumen reducido de datos históricos.
- Ausencia de información detallada sobre lesiones,
  alineaciones y condiciones de los jugadores.
- Dificultad para predecir empates.
- Capacidad predictiva moderada.
- Dashboard basado en resultados previamente generados,
  no en predicciones deportivas en tiempo real.

## Trabajo futuro

- Incorporar nuevas temporadas de la Liga MX.
- Integrar información sobre jugadores y alineaciones.
- Evaluar nuevas técnicas de aprendizaje automático.
- Mejorar la clasificación de empates.
- Implementar una infraestructura multinodo.
- Automatizar la actualización del dashboard.

## Conclusiones

El proyecto demuestra la integración de tecnologías Big Data
para construir un pipeline de almacenamiento, procesamiento,
análisis y aprendizaje automático aplicado al fútbol mexicano.

La arquitectura implementada permitió transformar los datos
originales en información analítica y predictiva, cuyos
resultados fueron integrados en una plataforma interactiva.

Las 295 comprobaciones automáticas respaldan la integridad
y consistencia de los componentes desarrollados.

## Autores

Elías Rivera Pedraza

Estephany Vanessa Delgadillo Salgado

Instituto Politécnico Nacional | Ingeniería en Inteligencia Artificial

