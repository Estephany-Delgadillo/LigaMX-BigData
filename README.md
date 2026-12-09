# Análisis y predicción de resultados de la Liga MX

**Instituto Politécnico Nacional**  
Unidad Profesional Interdisciplinaria de Ingeniería Campus Tlaxcala  
Ingeniería en Inteligencia Artificial  
Big Data - Proyecto final

**Integrantes:**
- Elías Rivera Pedraza
- Estephany Vanessa Delgadillo Salgado

## 1. Introducción

El presente proyecto consiste en el análisis de resultados históricos de la Liga MX mediante herramientas de Big Data y aprendizaje automático.

Se utilizaron datos correspondientes al periodo 2016-2024 para analizar el rendimiento de los equipos, identificar patrones de comportamiento y evaluar distintos modelos para la predicción de resultados deportivos.

Para el desarrollo del proyecto se emplearon Hadoop, Hive y Apache Spark. Los resultados obtenidos se presentan mediante gráficas y una interfaz web interactiva.

## 2. Objetivos

### Objetivo general

Desarrollar un sistema de almacenamiento, procesamiento y análisis de datos históricos de la Liga MX que permita evaluar modelos predictivos utilizando tecnologías de Big Data.

### Objetivos específicos

- Almacenar la información original mediante Hadoop HDFS.
- Realizar la limpieza y transformación de los datos con Apache Spark.
- Analizar el rendimiento histórico de los equipos mediante Hive.
- Construir variables predictivas a partir de resultados anteriores.
- Entrenar y comparar modelos de clasificación.
- Presentar los resultados mediante un dashboard interactivo.

## 3. Tecnologías utilizadas

| Herramienta | Versión | Aplicación |
|---|---|---|
| Ubuntu | 24.04 | Sistema operativo |
| Hadoop | 3.3.6 | Almacenamiento y administración de recursos |
| Hive | 3.1.3 | Consultas y análisis de datos |
| Spark | 3.5.10 | Procesamiento y aprendizaje automático |
| Python | 3.12.3 | Desarrollo y visualización |
| HTML, CSS y JavaScript | - | Interfaz web |

Se utilizaron también las bibliotecas NumPy, Pandas, Matplotlib y SciPy.

## 4. Conjunto de datos

El dataset fue obtenido de Kaggle y contiene información histórica de partidos de la Liga MX entre 2016 y 2024.

| Característica | Cantidad |
|---|---:|
| Registros originales | 2,876 |
| Columnas originales | 23 |
| Registros procesados | 2,813 |
| Registros excluidos | 63 |
| Equipos | 22 |
| Temporadas | 9 |
| Goles registrados | 7,467 |

Durante el procesamiento se eliminaron los registros que no contaban con marcadores válidos. Se conservó el 97.81% de los datos originales.

El archivo requerido para reproducir el proyecto es:

`2016-2024_liga_mx.csv`

Debe colocarse dentro del directorio `data/raw/`.

El archivo original no se incluye mientras se verifican sus condiciones de redistribución.

## 5. Arquitectura del proyecto

El sistema se implementó mediante una arquitectura pseudodistribuida utilizando Hadoop HDFS, YARN, Hive y Apache Spark.

```mermaid
flowchart TD
    A[Dataset CSV] --> B[Hadoop HDFS]
    B --> C[Procesamiento con Spark]
    C --> D[Datos Parquet en HDFS]
    D --> E[Analisis con Hive]
    D --> F[Ingenieria de caracteristicas]
    F --> G[Entrenamiento con Spark MLlib]
    G --> H[Evaluacion de modelos]
    E --> I[Resultados y graficas]
    H --> I
    I --> J[Dashboard]
    K[Hadoop YARN] -.-> C
    K -.-> G
    K -.-> H
```

## 6. Desarrollo del proyecto

### 6.1. Almacenamiento y procesamiento

El archivo original fue almacenado en Hadoop HDFS. Posteriormente se realizó la limpieza de los registros, normalización de nombres de equipos y generación de variables relacionadas con los resultados de los partidos.

Los datos procesados se almacenaron en formato Parquet, utilizando particiones por temporada.

### 6.2. Análisis mediante Hive

Se desarrollaron consultas HiveQL para obtener información sobre el rendimiento de los equipos, distribución de goles, resultados por temporada, ventaja de localía y enfrentamientos históricos.

### 6.3. Ingeniería de características

Se construyeron 43 variables predictivas considerando información disponible antes de cada partido, como el rendimiento de los últimos cinco encuentros, goles anotados y recibidos, puntos obtenidos, enfrentamientos directos y días de descanso.

### 6.4. Entrenamiento de modelos

Los datos fueron separados cronológicamente para evitar utilizar información de temporadas posteriores durante el entrenamiento.

| Conjunto | Temporadas | Registros |
|---|---|---:|
| Entrenamiento | 2016-2022 | 2,238 |
| Validación | 2023 | 340 |
| Prueba | 2024 | 170 |
| Total | | 2,748 |

Se utilizaron tres algoritmos de clasificación:

- Regresión logística.
- Árbol de decisión.
- Random Forest.

También se implementó un modelo de referencia basado en la clase mayoritaria.

Se evaluaron 23 configuraciones de hiperparámetros. Random Forest fue seleccionado mediante F1-score macro en el conjunto de validación.

## 7. Resultados

### 7.1. Análisis histórico

| Resultado | Partidos | Porcentaje |
|---|---:|---:|
| Victoria local | 1,258 | 44.72% |
| Empate | 761 | 27.05% |
| Victoria visitante | 794 | 28.23% |

![Distribución de resultados](results/graficas/analisis/grafica01_distribucion_resultados.png)

![Rendimiento de los equipos](results/graficas/analisis/grafica05_ranking_equipos.png)

### 7.2. Evaluación de modelos

Los siguientes resultados corresponden a los 170 partidos del conjunto de prueba.

| Modelo | Accuracy | F1 macro | AUC macro | Log Loss |
|---|---:|---:|---:|---:|
| Baseline | 48.82% | 0.2187 | 0.5000 | 1.0523 |
| Regresión logística | 50.00% | 0.3791 | 0.5908 | 1.0383 |
| Árbol de decisión | 42.94% | 0.3901 | 0.5244 | 2.6150 |
| Random Forest | 44.71% | 0.3700 | 0.5414 | 1.0905 |

La regresión logística obtuvo la mayor exactitud en el conjunto de prueba, mientras que el árbol de decisión obtuvo el mayor F1-score macro.

Random Forest se mantuvo como el modelo seleccionado previamente mediante los resultados del conjunto de validación.

![Comparación de modelos](results/graficas/modelos/grafica09_comparacion_modelos.png)

![Matrices de confusión](results/graficas/modelos/grafica11_matrices_confusion.png)

### 7.3. Validación del sistema

| Componente | Comprobaciones correctas |
|---|---:|
| Procesamiento y Hive | 53 |
| Modelos predictivos | 133 |
| Dashboard | 109 |
| Total | 295 |

Se verificó la integridad de los datos, la separación cronológica, la recuperación de los modelos, la reproducción de las predicciones y la consistencia de los resultados.

## 8. Dashboard

Se desarrolló una interfaz web para consultar los resultados del proyecto.

La plataforma contiene las siguientes secciones:

- Resumen general.
- Análisis histórico.
- Análisis de equipos.
- Enfrentamientos.
- Modelos predictivos.
- Explorador de predicciones.
- Arquitectura Big Data.

El dashboard contiene 16 gráficas y 680 predicciones correspondientes a los cuatro métodos evaluados sobre 170 partidos.

Para abrir la interfaz:

```bash
xdg-open dashboard/index.html
```

También puede abrirse directamente el archivo `index.html` desde cualquier navegador compatible.

La interfaz utiliza resultados previamente generados y no requiere conexión a Internet para su consulta local.

## 9. Estructura del repositorio

| Directorio | Contenido |
|---|---|
| src | Programas desarrollados en Python y Bash |
| sql | Consultas realizadas mediante Hive |
| config | Configuración de variables predictivas |
| data | Documentación del dataset |
| models | Modelos entrenados |
| results | Métricas, predicciones y gráficas |
| dashboard | Interfaz web |
| docs | Documentación técnica |

## 10. Instrucciones de ejecución

### Requisitos

- Ubuntu 24.04.
- Hadoop 3.3.6.
- Hive 3.1.3.
- Apache Spark 3.5.10.
- Java 8 y Java 17.
- Python 3.12.

Las dependencias de Python se encuentran en el archivo `requirements.txt`.

La información del entorno se encuentra en [docs/entorno.md](docs/entorno.md).

### Inicio de servicios

```bash
start-dfs.sh
start-yarn.sh
jps
```

### Preparación de HDFS

```bash
hdfs dfs -mkdir -p /proyecto_ligaMX/raw
hdfs dfs -mkdir -p /proyecto_ligaMX/processed
hdfs dfs -mkdir -p /proyecto_ligaMX/analytics
hdfs dfs -mkdir -p /proyecto_ligaMX/models
hdfs dfs -mkdir -p /proyecto_ligaMX/results
```

### Carga del dataset

```bash
hdfs dfs -put -f data/raw/2016-2024_liga_mx.csv \
/proyecto_ligaMX/raw/
```

### Procesamiento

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

### Orden de ejecución

| Orden | Archivo |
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

Los programas de procesamiento, entrenamiento y evaluación se ejecutan mediante Spark. Los programas de visualización y validación local se ejecutan mediante Python.

Para realizar la consolidación final deben generarse previamente las evidencias de infraestructura, integridad del dataset y estado de HDFS y YARN.

Las rutas y configuraciones pueden requerir ajustes dependiendo del entorno de ejecución.

## 11. Limitaciones

El proyecto se desarrolló utilizando un único nodo físico y un conjunto de datos histórico de tamaño reducido.

Los modelos presentaron dificultades para clasificar los empates. Además, el dataset no contiene información detallada sobre lesiones, alineaciones o condiciones individuales de los jugadores.

Como trabajo futuro se propone incorporar nuevas temporadas, ampliar las variables predictivas y utilizar una infraestructura multinodo.

## 12. Conclusiones

Mediante este proyecto se logró implementar un sistema que integra almacenamiento, procesamiento, análisis de datos y aprendizaje automático utilizando tecnologías de Big Data.

Los resultados permitieron identificar patrones históricos de la Liga MX y comparar el desempeño de distintos algoritmos de clasificación.

Aunque la capacidad predictiva de los modelos fue moderada, se comprobó la consistencia de los datos y la reproducibilidad de los resultados mediante 295 comprobaciones automáticas.

La integración de los resultados en un dashboard facilitó la interpretación y consulta de la información obtenida.
