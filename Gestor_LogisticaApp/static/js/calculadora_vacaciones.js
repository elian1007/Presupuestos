(function () {
    const formulario = document.querySelector(".vacaciones-form");
    const calendario = document.getElementById("calendario-vacaciones");
    if (!formulario || !calendario) {
        return;
    }

    const fechaInicio = formulario.elements.fecha_inicio;
    const diasVacaciones = formulario.elements.dias_vacaciones;
    const vistaPrevia = document.getElementById("vacaciones-fecha-fin-previa");
    const aviso = document.getElementById("vacaciones-seleccion-error");
    const formatoFecha = function (fecha) {
        const partes = fecha.split("-");
        return `${partes[2]}/${partes[1]}/${partes[0]}`;
    };

    function obtenerDiasTomados() {
        const cantidad = Number(diasVacaciones.value);
        if (
            !fechaInicio.value
            || !Number.isInteger(cantidad)
            || cantidad < 1
            || cantidad > 360
        ) {
            return [];
        }

        return Array.from(calendario.querySelectorAll('button[data-habil="true"]'))
            .filter(function (dia) {
                return dia.dataset.fecha >= fechaInicio.value;
            })
            .sort(function (primero, segundo) {
                return primero.dataset.fecha.localeCompare(segundo.dataset.fecha);
            })
            .slice(0, cantidad);
    }

    function actualizarSeleccion() {
        const botones = Array.from(calendario.querySelectorAll("button[data-fecha]"));
        const diaInicio = botones.find(function (dia) {
            return dia.dataset.fecha === fechaInicio.value;
        });
        if (diaInicio && diaInicio.dataset.habil !== "true") {
            botones.forEach(function (dia) {
                dia.classList.remove(
                    "vacaciones-dia-tomado",
                    "vacaciones-dia-inicio",
                    "vacaciones-dia-fin",
                    "vacaciones-dia-unico",
                );
                dia.setAttribute("aria-pressed", "false");
            });
            aviso.textContent = "La fecha Desde debe ser un día hábil, no fin de semana ni festivo.";
            aviso.hidden = false;
            if (vistaPrevia) {
                vistaPrevia.hidden = true;
            }
            return;
        }

        const diasTomados = obtenerDiasTomados();
        const fechasTomadas = new Set(diasTomados.map(function (dia) {
            return dia.dataset.fecha;
        }));
        const fechaFin = diasTomados.length > 0
            && diasTomados.length === Number(diasVacaciones.value)
            ? diasTomados[diasTomados.length - 1].dataset.fecha
            : "";

        botones.forEach(function (dia) {
            const esInicio = dia.dataset.fecha === fechaInicio.value;
            const esFin = Boolean(fechaFin && dia.dataset.fecha === fechaFin);
            dia.classList.toggle(
                "vacaciones-dia-tomado",
                fechasTomadas.has(dia.dataset.fecha),
            );
            dia.classList.toggle("vacaciones-dia-inicio", esInicio);
            dia.classList.toggle("vacaciones-dia-fin", esFin);
            dia.classList.toggle(
                "vacaciones-dia-unico",
                esInicio && esFin,
            );
            dia.setAttribute(
                "aria-pressed",
                String(fechasTomadas.has(dia.dataset.fecha)),
            );
        });

        if (!vistaPrevia || !fechaInicio.value || !diasTomados.length) {
            if (vistaPrevia) {
                vistaPrevia.hidden = true;
            }
            return;
        }
        vistaPrevia.hidden = false;
        if (!fechaFin) {
            vistaPrevia.textContent = (
                "El rango supera el calendario mostrado; al calcular se incluirá el año siguiente."
            );
            return;
        }
        vistaPrevia.textContent = (
            `Desde ${formatoFecha(fechaInicio.value)} hasta ${formatoFecha(fechaFin)} · `
            + `${diasTomados.length} días hábiles`
        );
    }

    calendario.addEventListener("click", function (event) {
        const dia = event.target.closest("button[data-fecha]");
        if (!dia || !calendario.contains(dia)) {
            return;
        }
        if (dia.dataset.habil !== "true") {
            aviso.textContent = "Selecciona un día hábil; los fines de semana y festivos no cuentan.";
            aviso.hidden = false;
            return;
        }

        fechaInicio.value = dia.dataset.fecha;
        aviso.hidden = true;
        actualizarSeleccion();
    });

    fechaInicio.addEventListener("input", function () {
        aviso.hidden = true;
        actualizarSeleccion();
    });
    diasVacaciones.addEventListener("input", actualizarSeleccion);
    actualizarSeleccion();
})();
