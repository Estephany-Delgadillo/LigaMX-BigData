"use strict";

// Datos del proyecto

const D = window.DASHBOARD_DATA;
const I = D.indicadores;
const A = D.analitica;
const M = D.metricas;

const nombresModelos = {
    baseline: "Baseline",
    logistic_regression: "Regresión logística",
    decision_tree: "Árbol de decisión",
    random_forest: "Random Forest"
};

const clases = [
    "Victoria local",
    "Empate",
    "Victoria visitante"
];

const titulos = {
    inicio: "Resumen general",
    historico: "Análisis histórico",
    equipos: "Análisis de equipos",
    enfrentamientos: "Enfrentamientos",
    modelos: "Modelos predictivos",
    predicciones: "Explorador de predicciones",
    arquitectura: "Arquitectura Big Data"
};

const titulosGraficas = [
    "Distribución de resultados",
    "Partidos por temporada",
    "Evolución de goles",
    "Distribución de goles",
    "Ranking histórico de equipos",
    "Rendimiento ofensivo y defensivo",
    "Ventaja de localía",
    "Evolución histórica de equipos",
    "Comparación de modelos",
    "Validación frente a prueba",
    "Matrices de confusión",
    "Curvas ROC multiclase",
    "AUC y Log Loss",
    "Importancia de características",
    "Rendimiento por clase",
    "Predicciones correctas e incorrectas"
];

const graficas = [
    ...D.graficas.analisis,
    ...D.graficas.modelos
];

const equipos = A.equipos
    .map(fila => fila.equipo)
    .sort((a, b) => a.localeCompare(b, "es"));

// Funciones generales

const el = id => document.getElementById(id);

const numero = valor =>
    Number(valor).toLocaleString("es-MX");

const decimal = (valor, digitos = 3) =>
    Number(valor).toFixed(digitos);

const porcentaje = valor =>
    (Number(valor) * 100).toFixed(2) + "%";

function escapar(valor) {
    return String(valor ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");
}

function tarjeta(titulo, valor, detalle = "") {
    return `
        <article class="kpi-card">
            <span class="kpi-label">
                ${escapar(titulo)}
            </span>

            <strong class="kpi-value">
                ${escapar(valor)}
            </strong>

            <span class="kpi-detail">
                ${escapar(detalle)}
            </span>
        </article>
    `;
}

function mostrarTarjetas(id, tarjetas) {
    el(id).innerHTML = tarjetas
        .map(t => tarjeta(...t))
        .join("");
}

function tabla(id, encabezados, filas) {
    el(id).innerHTML = `
        <table>
            <thead>
                <tr>
                    ${encabezados.map(
                        h => `<th>${escapar(h)}</th>`
                    ).join("")}
                </tr>
            </thead>

            <tbody>
                ${filas.map(fila => `
                    <tr>
                        ${fila.map(
                            dato => `<td>${escapar(dato)}</td>`
                        ).join("")}
                    </tr>
                `).join("")}
            </tbody>
        </table>
    `;
}

function mostrarGraficas(id, indices) {
    el(id).innerHTML = indices.map(indice => {

        const grafica = graficas[indice];

        return `
            <article class="chart-card">

                <h3>
                    ${escapar(titulosGraficas[indice])}
                </h3>

                <img
                    src="${escapar(grafica.ruta)}"
                    alt="${escapar(titulosGraficas[indice])}"
                    loading="lazy"
                >

                <a
                    href="${escapar(grafica.ruta)}"
                    target="_blank"
                    rel="noopener"
                >
                    Ver imagen completa
                </a>

            </article>
        `;

    }).join("");
}

function cargarOpciones(id, opciones, todos = false) {

    const selector = el(id);

    selector.innerHTML = "";

    if (todos) {
        selector.add(new Option("Todos", "all"));
    }

    opciones.forEach(opcion => {

        if (Array.isArray(opcion)) {
            selector.add(new Option(opcion[1], opcion[0]));
        } else {
            selector.add(new Option(opcion, opcion));
        }

    });
}

// Navegacion

document.querySelectorAll(".nav-btn").forEach(boton => {

    boton.addEventListener("click", () => {

        document.querySelectorAll(".nav-btn")
            .forEach(b => b.classList.remove("active"));

        document.querySelectorAll(".section")
            .forEach(s => s.classList.remove("active"));

        boton.classList.add("active");

        const destino = boton.dataset.section;

        el(destino).classList.add("active");

        el("page-title").textContent = titulos[destino];

        window.scrollTo(0, 0);

    });

});

// Inicio

mostrarTarjetas("general-kpis", [
    ["Partidos originales", numero(I.partidos_originales)],
    ["Partidos procesados", numero(I.partidos_procesados)],
    ["Equipos analizados", numero(I.equipos)],
    ["Temporadas", numero(I.temporadas), "2016-2024"],
    ["Goles registrados", numero(I.goles)],
    [
        "Goles por partido",
        decimal(A.general[0].promedio_goles, 2)
    ]
]);

mostrarTarjetas(
    "result-summary",

    A.resultados.map(fila => [
        fila.resultado,
        numero(fila.partidos),
        porcentaje(fila.partidos / I.partidos_procesados)
    ])
);

mostrarGraficas("home-charts", [0, 2]);

mostrarTarjetas("ml-summary", [
    ["Dataset predictivo", numero(I.partidos_predictivos)],
    ["Características", numero(I.variables_predictivas)],
    ["Entrenamiento", numero(I.entrenamiento)],
    ["Validación", numero(I.validacion)],
    ["Prueba", numero(I.prueba)],
    ["Experimentos", numero(I.configuraciones_entrenadas)],
    ["Predicciones", numero(I.total_predicciones)],
    ["Modelo seleccionado", nombresModelos[I.modelo_seleccionado]]
]);

// Analisis historico

mostrarGraficas("historical-charts", [0, 1, 2, 3]);

tabla(
    "season-table",

    [
        "Temporada",
        "Partidos",
        "Goles",
        "Promedio",
        "Victorias locales",
        "Empates",
        "Victorias visitantes"
    ],

    [...A.temporadas]
        .sort((a, b) => a.temporada - b.temporada)
        .map(f => [
            f.temporada,
            f.partidos,
            f.goles,
            decimal(f.promedio_goles, 2),
            f.victorias_locales,
            f.empates,
            f.victorias_visitantes
        ])
);

tabla(
    "phase-table",

    ["Fase", "Partidos", "Goles", "Promedio de goles"],

    A.fases.map(f => [
        f.fase,
        f.partidos,
        f.goles,
        decimal(f.promedio_goles, 2)
    ])
);

// Analisis de equipos

cargarOpciones("team-select", equipos);

mostrarGraficas("team-charts", [4, 5, 6, 7]);

function actualizarEquipo() {

    const equipo = el("team-select").value;

    const f = A.equipos.find(
        dato => dato.equipo === equipo
    );

    const localia = A.localia.find(
        dato => dato.equipo === equipo
    );

    if (!f) return;

    mostrarTarjetas("team-kpis", [
        ["Equipo", f.equipo],
        ["Partidos", numero(f.partidos)],
        ["Victorias", numero(f.victorias)],
        ["Empates", numero(f.empates)],
        ["Derrotas", numero(f.derrotas)],
        ["Goles anotados", numero(f.goles_favor)],
        ["Goles recibidos", numero(f.goles_contra)],
        ["Puntos por partido", decimal(f.puntos_por_partido)],
        [
            "Puntos como local",
            localia
                ? decimal(localia.promedio_puntos_local)
                : "N/D"
        ],
        [
            "Puntos como visitante",
            localia
                ? decimal(localia.promedio_puntos_visitante)
                : "N/D"
        ]
    ]);
}

el("team-select").addEventListener(
    "change", actualizarEquipo
);

if (equipos.includes("Club América")) {
    el("team-select").value = "Club América";
}

actualizarEquipo();

tabla(
    "ranking-table",

    [
        "Posición",
        "Equipo",
        "PJ",
        "V",
        "E",
        "D",
        "GF",
        "GC",
        "DG",
        "PTS",
        "PTS/PJ"
    ],

    [...A.equipos]
        .sort(
            (a, b) =>
                b.puntos_por_partido - a.puntos_por_partido
        )
        .map((f, i) => [
            i + 1,
            f.equipo,
            f.partidos,
            f.victorias,
            f.empates,
            f.derrotas,
            f.goles_favor,
            f.goles_contra,
            f.diferencia_goles,
            f.puntos,
            decimal(f.puntos_por_partido)
        ])
);

// Enfrentamientos

cargarOpciones("team-one", equipos);
cargarOpciones("team-two", equipos);

el("team-one").selectedIndex = 0;
el("team-two").selectedIndex = 1;

function actualizarEnfrentamientos() {

    const uno = el("team-one").value;
    const dos = el("team-two").value;

    if (uno === dos) {

        el("head-to-head").innerHTML = `
            <div class="notice">
                Selecciona dos equipos diferentes.
            </div>
        `;

        return;
    }

    const dato = A.enfrentamientos.find(
        f => f.equipo === uno && f.rival === dos
    );

    if (!dato) {

        el("head-to-head").innerHTML = `
            <div class="notice">
                No existen enfrentamientos registrados
                entre los equipos seleccionados.
            </div>
        `;

        return;
    }

    el("head-to-head").innerHTML = `
        <h2>${escapar(uno)} vs. ${escapar(dos)}</h2>

        <div class="kpi-grid">

            ${tarjeta("Partidos disputados", dato.partidos)}

            ${tarjeta(
                "Victorias de " + uno,
                dato.victorias,
                porcentaje(dato.victorias / dato.partidos)
            )}

            ${tarjeta(
                "Empates",
                dato.empates,
                porcentaje(dato.empates / dato.partidos)
            )}

            ${tarjeta(
                "Victorias de " + dos,
                dato.derrotas,
                porcentaje(dato.derrotas / dato.partidos)
            )}

            ${tarjeta("Goles de " + uno, dato.goles_favor)}

            ${tarjeta("Goles de " + dos, dato.goles_contra)}

        </div>
    `;
}

el("team-one").addEventListener(
    "change", actualizarEnfrentamientos
);

el("team-two").addEventListener(
    "change", actualizarEnfrentamientos
);

actualizarEnfrentamientos();

// Modelos predictivos

const prueba = M.metricas_prueba;

const seleccionado = prueba.find(
    f => f.modelo === I.modelo_seleccionado
);

mostrarTarjetas("model-kpis", [
    ["Modelo seleccionado", nombresModelos[seleccionado.modelo]],
    ["Accuracy de prueba", porcentaje(seleccionado.accuracy)],
    ["F1 macro de prueba", porcentaje(seleccionado.f1_macro)],
    ["AUC macro de prueba", decimal(seleccionado.auc_macro, 4)],
    ["Predicciones correctas", seleccionado.predicciones_correctas],
    ["Partidos evaluados", I.prueba]
]);

tabla(
    "model-table",

    [
        "Modelo",
        "Accuracy",
        "Precision macro",
        "Recall macro",
        "F1 macro",
        "F1 ponderado",
        "AUC",
        "Log Loss"
    ],

    prueba.map(f => [
        nombresModelos[f.modelo],
        porcentaje(f.accuracy),
        porcentaje(f.precision_macro),
        porcentaje(f.recall_macro),
        porcentaje(f.f1_macro),
        porcentaje(f.f1_weighted),
        decimal(f.auc_macro, 4),
        decimal(f.log_loss, 4)
    ])
);

mostrarGraficas(
    "model-charts",
    [8, 9, 10, 11, 12, 13, 14, 15]
);

tabla(
    "class-table",

    [
        "Modelo",
        "Resultado",
        "Precision",
        "Recall",
        "F1-score",
        "Soporte",
        "AUC"
    ],

    M.metricas_clases_prueba.map(f => [
        nombresModelos[f.modelo],
        f.resultado,
        porcentaje(f.precision),
        porcentaje(f.recall),
        porcentaje(f.f1),
        f.soporte,
        decimal(f.auc_roc, 4)
    ])
);

// Explorador de predicciones

cargarOpciones(
    "prediction-model",
    Object.entries(nombresModelos)
);

cargarOpciones(
    "prediction-team",
    equipos,
    true
);

el("prediction-model").value = I.modelo_seleccionado;

function actualizarPredicciones() {

    const modelo = el("prediction-model").value;
    const equipo = el("prediction-team").value;
    const resultado = el("prediction-result").value;
    const estado = el("prediction-status").value;

    const datos = D.predicciones[modelo].filter(f => {

        const coincideEquipo =
            equipo === "all" ||
            f.home_team === equipo ||
            f.away_team === equipo;

        const coincideResultado =
            resultado === "all" ||
            Number(f.label) === Number(resultado);

        const coincideEstado =
            estado === "all" ||
            Number(f.correcta) === Number(estado);

        return (
            coincideEquipo &&
            coincideResultado &&
            coincideEstado
        );
    });

    const correctas = datos.filter(
        f => Number(f.correcta) === 1
    ).length;

    mostrarTarjetas("prediction-kpis", [
        ["Partidos filtrados", datos.length],
        ["Predicciones correctas", correctas],
        ["Predicciones incorrectas", datos.length - correctas],
        [
            "Accuracy de la selección",
            datos.length
                ? porcentaje(correctas / datos.length)
                : "N/D"
        ]
    ]);

    el("prediction-count").textContent =
        `${datos.length} partidos encontrados`;

    if (!datos.length) {

        el("prediction-table").innerHTML = `
            <div class="notice">
                No existen partidos que coincidan con los filtros.
            </div>
        `;

        return;
    }

    tabla(
        "prediction-table",

        [
            "Fecha",
            "Local",
            "Visitante",
            "Resultado real",
            "Predicción",
            "P. Local",
            "P. Empate",
            "P. Visitante",
            "Evaluación"
        ],

        datos.map(f => [
            String(f.date).slice(0, 10),
            f.home_team,
            f.away_team,
            clases[Number(f.label)],
            clases[Number(f.prediction)],
            porcentaje(f.prob_local),
            porcentaje(f.prob_empate),
            porcentaje(f.prob_visitante),
            Number(f.correcta) === 1
                ? "Correcta"
                : "Incorrecta"
        ])
    );

    el("prediction-table")
        .querySelectorAll("tbody tr")
        .forEach((fila, i) => {

            const correcta =
                Number(datos[i].correcta) === 1;

            fila.lastElementChild.innerHTML = `
                <span class="badge ${
                    correcta
                        ? "badge-success"
                        : "badge-error"
                }">
                    ${correcta ? "Correcta" : "Incorrecta"}
                </span>
            `;

        });
}

[
    "prediction-model",
    "prediction-team",
    "prediction-result",
    "prediction-status"
].forEach(id => {

    el(id).addEventListener(
        "change", actualizarPredicciones
    );

});

el("reset-filters").addEventListener("click", () => {

    el("prediction-model").value =
        I.modelo_seleccionado;

    el("prediction-team").value = "all";
    el("prediction-result").value = "all";
    el("prediction-status").value = "all";

    actualizarPredicciones();

});

actualizarPredicciones();

// Arquitectura

tabla(
    "architecture-table",

    ["Tecnología", "Función"],

    [
        ["Ubuntu", "Sistema operativo"],
        ["Hadoop HDFS", "Almacenamiento de datos"],
        ["Hadoop YARN", "Administración de recursos"],
        ["Apache Hive", "Consultas y análisis SQL"],
        ["Apache Spark", "Procesamiento de datos"],
        ["Spark ML", "Aprendizaje automático"],
        ["Apache Parquet", "Almacenamiento columnar"],
        ["Python", "Integración de resultados"],
        ["Matplotlib", "Generación de visualizaciones"],
        ["HTML, CSS y JavaScript", "Dashboard interactivo"]
    ]
);

console.log("Dashboard inicializado correctamente");
console.log("Equipos:", I.equipos);
console.log("Partidos procesados:", I.partidos_procesados);
console.log("Predicciones disponibles:", I.total_predicciones);
console.log("Gráficas disponibles:", I.total_graficas);

