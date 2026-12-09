USE liga_mx;

SET hive.cli.print.header=true;

-- Vista de rendimiento por equipo

CREATE VIEW IF NOT EXISTS rendimiento_equipos AS

SELECT
    id,
    `date`,
    season,
    tournament,
    phase,
    home_team AS equipo,
    away_team AS rival,
    'Local' AS condicion,
    goals_home AS goles_favor,
    goals_away AS goles_contra,
    home_points AS puntos,
    CASE WHEN label = 0 THEN 1 ELSE 0 END AS victoria,
    CASE WHEN label = 1 THEN 1 ELSE 0 END AS empate,
    CASE WHEN label = 2 THEN 1 ELSE 0 END AS derrota
FROM partidos

UNION ALL

SELECT
    id,
    `date`,
    season,
    tournament,
    phase,
    away_team AS equipo,
    home_team AS rival,
    'Visitante' AS condicion,
    goals_away AS goles_favor,
    goals_home AS goles_contra,
    away_points AS puntos,
    CASE WHEN label = 2 THEN 1 ELSE 0 END AS victoria,
    CASE WHEN label = 1 THEN 1 ELSE 0 END AS empate,
    CASE WHEN label = 0 THEN 1 ELSE 0 END AS derrota
FROM partidos;

-- Validacion de la vista

SELECT
    COUNT(*) AS registros,
    COUNT(DISTINCT equipo) AS equipos,
    SUM(victoria) AS victorias,
    SUM(empate) AS empates,
    SUM(derrota) AS derrotas
FROM rendimiento_equipos;

-- Rendimiento historico general

SELECT
    equipo,
    COUNT(*) AS partidos,
    SUM(victoria) AS victorias,
    SUM(empate) AS empates,
    SUM(derrota) AS derrotas,
    SUM(goles_favor) AS goles_favor,
    SUM(goles_contra) AS goles_contra,
    SUM(goles_favor) - SUM(goles_contra)
        AS diferencia_goles,
    SUM(puntos) AS puntos,
    ROUND(AVG(puntos), 3) AS puntos_por_partido,
    ROUND(AVG(victoria) * 100, 2)
        AS porcentaje_victorias
FROM rendimiento_equipos
GROUP BY equipo
ORDER BY puntos_por_partido DESC, equipo;

-- Rendimiento ofensivo

SELECT
    equipo,
    COUNT(*) AS partidos,
    SUM(goles_favor) AS goles_anotados,
    ROUND(AVG(goles_favor), 3)
        AS goles_por_partido
FROM rendimiento_equipos
GROUP BY equipo
ORDER BY goles_por_partido DESC, equipo;

-- Rendimiento defensivo

SELECT
    equipo,
    COUNT(*) AS partidos,
    SUM(goles_contra) AS goles_recibidos,
    ROUND(AVG(goles_contra), 3)
        AS goles_recibidos_por_partido
FROM rendimiento_equipos
GROUP BY equipo
ORDER BY goles_recibidos_por_partido ASC, equipo;

-- Rendimiento como local

SELECT
    equipo,
    COUNT(*) AS partidos,
    SUM(victoria) AS victorias,
    SUM(empate) AS empates,
    SUM(derrota) AS derrotas,
    ROUND(AVG(victoria) * 100, 2)
        AS porcentaje_victorias,
    ROUND(AVG(puntos), 3)
        AS puntos_por_partido
FROM rendimiento_equipos
WHERE condicion = 'Local'
GROUP BY equipo
ORDER BY puntos_por_partido DESC, equipo;

-- Rendimiento como visitante

SELECT
    equipo,
    COUNT(*) AS partidos,
    SUM(victoria) AS victorias,
    SUM(empate) AS empates,
    SUM(derrota) AS derrotas,
    ROUND(AVG(victoria) * 100, 2)
        AS porcentaje_victorias,
    ROUND(AVG(puntos), 3)
        AS puntos_por_partido
FROM rendimiento_equipos
WHERE condicion = 'Visitante'
GROUP BY equipo
ORDER BY puntos_por_partido DESC, equipo;

-- Diferencia de rendimiento por localia

SELECT
    equipo,
    ROUND(AVG(CASE
        WHEN condicion = 'Local'
        THEN puntos END), 3)
        AS promedio_puntos_local,

    ROUND(AVG(CASE
        WHEN condicion = 'Visitante'
        THEN puntos END), 3)
        AS promedio_puntos_visitante,

    ROUND(
        AVG(CASE
            WHEN condicion = 'Local'
            THEN puntos END)
        -
        AVG(CASE
            WHEN condicion = 'Visitante'
            THEN puntos END),
        3
    ) AS ventaja_localia

FROM rendimiento_equipos
GROUP BY equipo
ORDER BY ventaja_localia DESC, equipo;
