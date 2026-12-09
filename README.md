# Análisis y predicción de resultados de la Liga MX

**Instituto Politécnico Nacional**  
Unidad Profesional Interdisciplinaria de Ingeniería Campus Tlaxcala  
Ingeniería en Inteligencia Artificial  
Proyecto final de Big Data

**Integrantes**

Elías Rivera Pedraza  
Estephany Vanessa Delgadillo Salgado

## Sobre el proyecto

Este proyecto tiene como objetivo analizar los resultados históricos de la Liga MX y utilizar esta información para predecir posibles resultados de partidos de fútbol.

Para realizar el proyecto utilizamos Hadoop, Hive y Apache Spark, desde el almacenamiento y procesamiento de los datos hasta el entrenamiento de modelos de aprendizaje automático.

También desarrollamos una página web donde se pueden consultar las estadísticas de los equipos, los resultados históricos y las predicciones obtenidas por los diferentes modelos.

## Tecnologías utilizadas

| Herramienta | Versión |
|---|---|
| Ubuntu | 24.04 |
| Hadoop | 3.3.6 |
| Apache Hive | 3.1.3 |
| Apache Spark | 3.5.10 |
| Python | 3.12.3 |

Para la generación de gráficas y el manejo de datos utilizamos NumPy, Pandas, Matplotlib y SciPy. La página web fue desarrollada con HTML, CSS y JavaScript.

## Dataset

Trabajamos con un conjunto de datos obtenido de Kaggle que contiene información de partidos de la Liga MX entre 2016 y 2024.

El archivo incluye información sobre los equipos, fechas de los partidos, temporadas, estadios, árbitros y marcadores.

| Información | Cantidad |
|---|---:|
| Partidos originales | 2,876 |
| Partidos procesados | 2,813 |
| Registros eliminados | 63 |
| Columnas originales | 23 |
| Equipos | 22 |
| Temporadas | 9 |
| Goles registrados | 7,467 |

Durante la limpieza de los datos eliminamos los partidos que no contaban con marcadores válidos y corregimos algunas inconsistencias en los nombres de los equipos.

El archivo original se encuentra en la carpeta `data/raw/` y está disponible bajo la licencia CC0 (dominio público).

Fuente: [Dataset LigaMX en Kaggle](https://www.kaggle.com/datasets/gerardojaimeescareo/ligamx-matches-2016-2022).

## Desarrollo

Comenzamos almacenando el dataset original en Hadoop HDFS. Después utilizamos Apache Spark para limpiar y transformar los datos, almacenando los resultados en formato Parquet.

Con Apache Hive realizamos diferentes consultas para conocer el rendimiento de los equipos, la cantidad de goles por temporada, la ventaja de jugar como local y los resultados de enfrentamientos anteriores.

Para la parte predictiva generamos 43 variables utilizando información histórica de cada equipo, como los resultados de sus últimos cinco partidos, el promedio de goles, los puntos obtenidos y los días de descanso.

Dividimos los datos cronológicamente para trabajar con información de temporadas anteriores durante el entrenamiento.

| Conjunto | Registros |
|---|---:|
| Entrenamiento | 2,238 |
| Validación | 340 |
| Prueba | 170 |
| Total | 2,748 |

Utilizamos regresión logística, árbol de decisión y Random Forest. En total entrenamos 23 configuraciones diferentes y seleccionamos Random Forest a partir de los resultados del conjunto de validación.

También utilizamos un modelo de referencia para comparar el rendimiento de los algoritmos.

## Resultados del análisis

Uno de los resultados que encontramos fue que los equipos locales presentan una mayor cantidad de victorias en comparación con los equipos visitantes.

| Resultado | Partidos | Porcentaje |
|---|---:|---:|
| Victoria local | 1,258 | 44.72% |
| Empate | 761 | 27.05% |
| Victoria visitante | 794 | 28.23% |

![Distribución de resultados](results/graficas/analisis/grafica01_distribucion_resultados.png)

También analizamos el rendimiento histórico de los equipos considerando sus puntos, victorias, derrotas y goles.

![Rendimiento de los equipos](results/graficas/analisis/grafica05_ranking_equipos.png)

## Resultados de los modelos

Después del entrenamiento evaluamos los modelos utilizando los 170 partidos reservados para la prueba.

| Modelo | Accuracy | F1 macro | AUC macro |
|---|---:|---:|---:|
| Baseline | 48.82% | 0.2187 | 0.5000 |
| Regresión logística | 50.00% | 0.3791 | 0.5908 |
| Árbol de decisión | 42.94% | 0.3901 | 0.5244 |
| Random Forest | 44.71% | 0.3700 | 0.5414 |

La regresión logística obtuvo el mayor porcentaje de aciertos en la prueba, mientras que el árbol de decisión obtuvo el mayor F1 macro.

Random Forest fue el modelo seleccionado previamente durante la validación. En general, los modelos presentaron dificultades para predecir los empates y mostraron una capacidad predictiva moderada.

![Comparación de modelos](results/graficas/modelos/grafica09_comparacion_modelos.png)

![Matrices de confusión](results/graficas/modelos/grafica11_matrices_confusion.png)

## Dashboard

Desarrollamos una página web interactiva para presentar los resultados de una manera más sencilla.

Desde esta página se pueden consultar las estadísticas históricas, comparar equipos, revisar enfrentamientos y observar las predicciones de cada modelo.

El dashboard contiene 16 gráficas y 680 predicciones correspondientes a los cuatro métodos evaluados.

Para abrirlo solamente es necesario ejecutar el archivo `dashboard/index.html` desde un navegador. No requiere conexión a Internet para consultar los resultados que ya fueron generados.

## Validación del proyecto

Al finalizar el desarrollo realizamos diferentes comprobaciones para verificar que los datos, modelos y resultados fueran consistentes.

| Componente | Comprobaciones correctas |
|---|---:|
| Procesamiento y Hive | 53 |
| Modelos predictivos | 133 |
| Dashboard | 109 |
| Total | 295 |

También recuperamos los modelos almacenados en Hadoop y comprobamos que podían reproducir sus predicciones sin volver a entrenarlos.

## Archivos del proyecto

| Carpeta | Contenido |
|---|---|
| src | Código fuente |
| sql | Consultas de Hive |
| config | Configuración del proyecto |
| data | Información del dataset |
| models | Modelos entrenados |
| results | Resultados y gráficas |
| dashboard | Página web |
| docs | Documentación |

## Ejecución

Para ejecutar el proyecto es necesario contar con Hadoop, Hive, Apache Spark, Java y Python.

Las versiones de las bibliotecas utilizadas se encuentran en `requirements.txt`. La configuración del entorno se encuentra en [docs/entorno.md](docs/entorno.md).

Primero se deben iniciar los servicios de Hadoop.

```bash
start-dfs.sh
start-yarn.sh
jps
```

Después se prepara el almacenamiento y se carga el dataset original.

```bash
hdfs dfs -mkdir -p /proyecto_ligaMX/raw
hdfs dfs -mkdir -p /proyecto_ligaMX/processed
hdfs dfs -mkdir -p /proyecto_ligaMX/analytics
hdfs dfs -mkdir -p /proyecto_ligaMX/models
hdfs dfs -mkdir -p /proyecto_ligaMX/results

hdfs dfs -put -f data/raw/2016-2024_liga_mx.csv /proyecto_ligaMX/raw/
```

Para comenzar el procesamiento se utiliza el siguiente comando.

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

Después del procesamiento se ejecutan las consultas SQL del 01 al 05 y se continúa con los programas de la carpeta `src`, siguiendo su orden numérico.

Los programas de procesamiento, entrenamiento y evaluación utilizan Spark, mientras que las visualizaciones y el dashboard se generan mediante Python.

La validación final requiere generar previamente las evidencias de infraestructura y del dataset original. Algunas rutas pueden necesitar ajustes dependiendo de la computadora utilizada.

## Conclusiones

Con este proyecto pudimos aplicar los conocimientos adquiridos durante el curso de Big Data utilizando información relacionada con el fútbol mexicano.

Aprendimos a trabajar con Hadoop, Hive y Apache Spark dentro de un mismo proyecto, desde el almacenamiento de los datos hasta la generación de predicciones y visualizaciones.

Aunque los modelos no tuvieron una precisión demasiado elevada, conseguimos identificar patrones históricos y comprobar el funcionamiento de todo el sistema.

Una de las principales limitaciones fue trabajar con un único nodo físico y una cantidad reducida de datos. En un futuro se podrían incorporar nuevas temporadas, estadísticas de jugadores, alineaciones y otras variables que ayuden a mejorar las predicciones.
