USE liga_mx;

CREATE EXTERNAL TABLE IF NOT EXISTS partidos (
    id INT,
    `date` TIMESTAMP,
    `year` INT,
    `month` INT,
    tournament STRING,
    `round` STRING,
    round_number INT,
    phase STRING,
    referee STRING,
    venue_name STRING,
    venue_city STRING,
    home_team STRING,
    away_team STRING,
    goals_home INT,
    goals_away INT,
    total_goals INT,
    goal_difference INT,
    home_points INT,
    away_points INT,
    result STRING,
    label INT
)
PARTITIONED BY (
    season INT
)
STORED AS PARQUET
LOCATION '/proyecto_ligaMX/processed/partidos';

MSCK REPAIR TABLE partidos;

SHOW TABLES;

SHOW PARTITIONS partidos;

DESCRIBE partidos;

SELECT COUNT(*) AS total_partidos
FROM partidos;

SELECT
    season,
    COUNT(*) AS total_partidos
FROM partidos
GROUP BY season
ORDER BY season;
