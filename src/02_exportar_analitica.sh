#!/bin/bash

set -euo pipefail

ORIGEN="/proyecto_ligaMX/analytics"
DESTINO="results/analytics/exportados"

mkdir -p "$DESTINO"

exportar() {
    nombre="$1"
    encabezado="$2"

    {
        printf '%b\n' "$encabezado"
        hdfs dfs -cat "$ORIGEN/$nombre/*"
    } > "$DESTINO/$nombre.tsv.tmp"

    mv "$DESTINO/$nombre.tsv.tmp" "$DESTINO/$nombre.tsv"

    echo "Archivo generado: $nombre.tsv"
}

# Estadisticas generales

exportar general \
'total_partidos\tgoles_locales\tgoles_visitantes\ttotal_goles\tpromedio_goles\tmaximo_goles_partido'

# Distribucion de resultados

exportar resultados \
'label\tresultado\tpartidos'

# Estadisticas por temporada

exportar temporadas \
'temporada\tpartidos\tgoles\tpromedio_goles\tvictorias_locales\tempates\tvictorias_visitantes'

# Distribucion de goles

exportar goles \
'goles\tpartidos'

# Rendimiento de equipos

exportar equipos \
'equipo\tpartidos\tvictorias\tempates\tderrotas\tgoles_favor\tgoles_contra\tdiferencia_goles\tpuntos\tpuntos_por_partido\tporcentaje_victorias'

# Ventaja de localia

exportar localia \
'equipo\tpromedio_puntos_local\tpromedio_puntos_visitante\tventaja_localia'

# Rendimiento historico

exportar historico \
'temporada\tequipo\tpartidos\tvictorias\tempates\tderrotas\tgoles_favor\tgoles_contra\tpuntos\tpuntos_por_partido'

# Estadisticas por fase

exportar fases \
'fase\tpartidos\tgoles\tpromedio_goles'

# Enfrentamientos historicos

exportar enfrentamientos \
'equipo\trival\tpartidos\tvictorias\tempates\tderrotas\tgoles_favor\tgoles_contra'

echo ""
echo "Exportacion local completada correctamente"
