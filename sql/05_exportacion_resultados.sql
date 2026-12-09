USE liga_mx;

-- Estadisticas generales

INSERT OVERWRITE DIRECTORY
'/proyecto_ligaMX/analytics/general'
ROW FORMAT DELIMITED
FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE

SELECT
    COUNT(*),
    SUM(goals_home),
    SUM(goals_away),
    SUM(total_goals),
    ROUND(AVG(total_goals), 3),
    MAX(total_goals)
FROM partidos;

-- Distribucion de resultados

INSERT OVERWRITE DIRECTORY
'/proyecto_ligaMX/analytics/resultados'
ROW FORMAT DELIMITED
FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE

SELECT
    label,
    result,
    COUNT(*)
FROM partidos
GROUP BY label, result
ORDER BY label;

-- Estadisticas por temporada

INSERT OVERWRITE DIRECTORY
'/proyecto_ligaMX/analytics/temporadas'
ROW FORMAT DELIMITED
FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE

SELECT
    season,
    COUNT(*),
    SUM(total_goals),
    ROUND(AVG(total_goals), 3),
    SUM(CASE WHEN label = 0 THEN 1 ELSE 0 END),
    SUM(CASE WHEN label = 1 THEN 1 ELSE 0 END),
    SUM(CASE WHEN label = 2 THEN 1 ELSE 0 END)
FROM partidos
GROUP BY season
ORDER BY season;

-- Distribucion de goles

INSERT OVERWRITE DIRECTORY
'/proyecto_ligaMX/analytics/goles'
ROW FORMAT DELIMITED
FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE

SELECT
    total_goals,
    COUNT(*)
FROM partidos
GROUP BY total_goals
ORDER BY total_goals;

-- Rendimiento general de equipos

INSERT OVERWRITE DIRECTORY
'/proyecto_ligaMX/analytics/equipos'
ROW FORMAT DELIMITED
FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE

SELECT
    equipo,
    COUNT(*),
    SUM(victoria),
    SUM(empate),
    SUM(derrota),
    SUM(goles_favor),
    SUM(goles_contra),
    SUM(goles_favor) - SUM(goles_contra),
    SUM(puntos),
    ROUND(AVG(puntos), 3),
    ROUND(AVG(victoria) * 100, 2)
FROM rendimiento_equipos
GROUP BY equipo
ORDER BY AVG(puntos) DESC, equipo;

-- Ventaja de localia por equipo

INSERT OVERWRITE DIRECTORY
'/proyecto_ligaMX/analytics/localia'
ROW FORMAT DELIMITED
FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE

SELECT
    equipo,

    ROUND(AVG(CASE
        WHEN condicion = 'Local'
        THEN puntos END), 3),

    ROUND(AVG(CASE
        WHEN condicion = 'Visitante'
        THEN puntos END), 3),

    ROUND(
        AVG(CASE
            WHEN condicion = 'Local'
            THEN puntos END)
        -
        AVG(CASE
            WHEN condicion = 'Visitante'
            THEN puntos END),
        3
    )

FROM rendimiento_equipos
GROUP BY equipo
ORDER BY equipo;

-- Rendimiento historico por temporada

INSERT OVERWRITE DIRECTORY
'/proyecto_ligaMX/analytics/historico'
ROW FORMAT DELIMITED
FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE

SELECT
    season,
    equipo,
    COUNT(*),
    SUM(victoria),
    SUM(empate),
    SUM(derrota),
    SUM(goles_favor),
    SUM(goles_contra),
    SUM(puntos),
    ROUND(AVG(puntos), 3)
FROM rendimiento_equipos
GROUP BY season, equipo
ORDER BY season, equipo;

-- Estadisticas por fase

INSERT OVERWRITE DIRECTORY
'/proyecto_ligaMX/analytics/fases'
ROW FORMAT DELIMITED
FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE

SELECT
    phase,
    COUNT(*),
    SUM(total_goals),
    ROUND(AVG(total_goals), 3)
FROM partidos
GROUP BY phase
ORDER BY COUNT(*) DESC, phase;

-- Enfrentamientos entre equipos

INSERT OVERWRITE DIRECTORY
'/proyecto_ligaMX/analytics/enfrentamientos'
ROW FORMAT DELIMITED
FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE

SELECT
    equipo,
    rival,
    COUNT(*),
    SUM(victoria),
    SUM(empate),
    SUM(derrota),
    SUM(goles_favor),
    SUM(goles_contra)
FROM rendimiento_equipos
GROUP BY equipo, rival
ORDER BY equipo, rival;
