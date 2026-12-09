USE liga_mx;

SET hive.cli.print.header=true;

-- Estadisticas generales

SELECT
    COUNT(*) AS total_partidos,
    SUM(goals_home) AS goles_locales,
    SUM(goals_away) AS goles_visitantes,
    SUM(total_goals) AS total_goles,
    ROUND(AVG(total_goals), 2) AS promedio_goles,
    MAX(total_goals) AS maximo_goles_partido
FROM partidos;

-- Distribucion de resultados

SELECT
    result AS resultado,
    COUNT(*) AS partidos,
    ROUND(COUNT(*) * 100.0 / 2813, 2) AS porcentaje
FROM partidos
GROUP BY result
ORDER BY partidos DESC;

-- Ventaja de localia

SELECT
    ROUND(AVG(goals_home), 3) AS promedio_goles_local,
    ROUND(AVG(goals_away), 3) AS promedio_goles_visitante,
    ROUND(AVG(goal_difference), 3) AS diferencia_promedio,
    ROUND(AVG(home_points), 3) AS promedio_puntos_local,
    ROUND(AVG(away_points), 3) AS promedio_puntos_visitante
FROM partidos;

-- Estadisticas por temporada

SELECT
    season AS temporada,
    COUNT(*) AS partidos,
    SUM(total_goals) AS goles,
    ROUND(AVG(total_goals), 2) AS promedio_goles,
    SUM(CASE WHEN label = 0 THEN 1 ELSE 0 END)
        AS victorias_locales,
    SUM(CASE WHEN label = 1 THEN 1 ELSE 0 END)
        AS empates,
    SUM(CASE WHEN label = 2 THEN 1 ELSE 0 END)
        AS victorias_visitantes
FROM partidos
GROUP BY season
ORDER BY season;

-- Estadisticas por torneo

SELECT
    tournament AS torneo,
    COUNT(*) AS partidos,
    SUM(total_goals) AS goles,
    ROUND(AVG(total_goals), 2) AS promedio_goles
FROM partidos
GROUP BY tournament
ORDER BY partidos DESC;

-- Distribucion de goles por partido

SELECT
    total_goals AS goles,
    COUNT(*) AS partidos
FROM partidos
GROUP BY total_goals
ORDER BY total_goals;

-- Partidos con mayor cantidad de goles

SELECT
    `date` AS fecha,
    home_team AS equipo_local,
    away_team AS equipo_visitante,
    goals_home AS goles_local,
    goals_away AS goles_visitante,
    total_goals AS goles_totales
FROM partidos
ORDER BY total_goals DESC, `date` ASC
LIMIT 10;

-- Estadisticas por fase

SELECT
    phase AS fase,
    COUNT(*) AS partidos,
    SUM(total_goals) AS goles,
    ROUND(AVG(total_goals), 2) AS promedio_goles
FROM partidos
GROUP BY phase
ORDER BY partidos DESC;
