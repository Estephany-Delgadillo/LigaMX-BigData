USE liga_mx;

SET hive.cli.print.header=true;

-- Rendimiento de los equipos por temporada

SELECT
    season AS temporada,
    equipo,
    COUNT(*) AS partidos,
    SUM(victoria) AS victorias,
    SUM(empate) AS empates,
    SUM(derrota) AS derrotas,
    SUM(goles_favor) AS goles_favor,
    SUM(goles_contra) AS goles_contra,
    SUM(puntos) AS puntos,
    ROUND(AVG(puntos), 3) AS puntos_por_partido
FROM rendimiento_equipos
GROUP BY season, equipo
ORDER BY temporada, puntos_por_partido DESC, equipo;

-- Equipo con mejor rendimiento por temporada

WITH estadisticas AS (
    SELECT
        season,
        equipo,
        COUNT(*) AS partidos,
        SUM(victoria) AS victorias,
        SUM(puntos) AS puntos,
        AVG(puntos) AS promedio_puntos
    FROM rendimiento_equipos
    GROUP BY season, equipo
),

clasificacion AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY season
            ORDER BY promedio_puntos DESC, equipo
        ) AS posicion
    FROM estadisticas
)

SELECT
    season AS temporada,
    equipo,
    partidos,
    victorias,
    puntos,
    ROUND(promedio_puntos, 3) AS puntos_por_partido
FROM clasificacion
WHERE posicion = 1
ORDER BY temporada;

-- Evolucion de la ventaja de localia

SELECT
    season AS temporada,
    COUNT(*) AS partidos,

    SUM(CASE WHEN label = 0 THEN 1 ELSE 0 END)
        AS victorias_locales,

    SUM(CASE WHEN label = 1 THEN 1 ELSE 0 END)
        AS empates,

    SUM(CASE WHEN label = 2 THEN 1 ELSE 0 END)
        AS victorias_visitantes,

    ROUND(
        CAST(SUM(CASE WHEN label = 0 THEN 1 ELSE 0 END) AS DOUBLE)
        / CAST(COUNT(*) AS DOUBLE) * 100,
        2
    ) AS porcentaje_victorias_locales,

    ROUND(
        CAST(SUM(CASE WHEN label = 2 THEN 1 ELSE 0 END) AS DOUBLE)
        / CAST(COUNT(*) AS DOUBLE) * 100,
        2
    ) AS porcentaje_victorias_visitantes

FROM partidos
GROUP BY season
ORDER BY season;
-- Enfrentamientos historicos entre equipos

SELECT
    equipo,
    rival,
    COUNT(*) AS enfrentamientos,
    SUM(victoria) AS victorias,
    SUM(empate) AS empates,
    SUM(derrota) AS derrotas,
    SUM(goles_favor) AS goles_favor,
    SUM(goles_contra) AS goles_contra,
    ROUND(AVG(puntos), 3) AS puntos_por_partido
FROM rendimiento_equipos
GROUP BY equipo, rival
HAVING COUNT(*) >= 10
ORDER BY enfrentamientos DESC, equipo, rival
LIMIT 30;

-- Clasicos y enfrentamientos destacados

SELECT
    equipo,
    rival,
    COUNT(*) AS partidos,
    SUM(victoria) AS victorias,
    SUM(empate) AS empates,
    SUM(derrota) AS derrotas,
    SUM(goles_favor) AS goles_favor,
    SUM(goles_contra) AS goles_contra
FROM rendimiento_equipos
WHERE
    (equipo = 'Club América'
        AND rival = 'Guadalajara Chivas')
    OR
    (equipo = 'Guadalajara Chivas'
        AND rival = 'Club América')
    OR
    (equipo = 'Tigres UANL'
        AND rival = 'Monterrey')
    OR
    (equipo = 'Monterrey'
        AND rival = 'Tigres UANL')
    OR
    (equipo = 'Club América'
        AND rival = 'Cruz Azul')
    OR
    (equipo = 'Cruz Azul'
        AND rival = 'Club América')
GROUP BY equipo, rival
ORDER BY equipo, rival;

-- Estadios con mayor actividad

SELECT
    venue_name AS estadio,
    COUNT(*) AS partidos,
    SUM(total_goals) AS goles,
    ROUND(AVG(total_goals), 3) AS promedio_goles
FROM partidos
WHERE venue_name IS NOT NULL
GROUP BY venue_name
HAVING COUNT(*) >= 20
ORDER BY partidos DESC
LIMIT 15;
