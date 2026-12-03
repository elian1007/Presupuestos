function fechaLocalISO() {
    const hoy = new Date();
    const mes = String(hoy.getMonth() + 1).padStart(2, "0");
    const dia = String(hoy.getDate()).padStart(2, "0");
    return `${hoy.getFullYear()}-${mes}-${dia}`;
}

function fechaEnUTC(fecha) {
    const [año, mes, dia] = fecha.split("-").map(Number);
    const fechaUtc = new Date(0);
    fechaUtc.setUTCFullYear(año, mes - 1, dia);
    return fechaUtc.getTime();
}

function diferenciaEnDias(fecha, hoy) {
    const milisegundosPorDia = 24 * 60 * 60 * 1000;
    return Math.round((fechaEnUTC(fecha) - fechaEnUTC(hoy)) / milisegundosPorDia);
}

function actualizarConteoDias(formulario) {
    const entrada = formulario.elements.fecha_conteo;
    const resultado = formulario.querySelector(".contador-resultado");
    const fechaSeleccionada = entrada.value;

    if (!fechaSeleccionada) {
        resultado.textContent = "Selecciona una fecha para ver el conteo.";
        return;
    }

    const fechaHoy = formulario.closest(".calendario-herramientas").dataset.hoy;
    const diferencia = diferenciaEnDias(fechaSeleccionada, fechaHoy);

    if (diferencia < 0) {
        const dias = Math.abs(diferencia);
        const unidad = dias === 1 ? "día" : "días";
        resultado.textContent = `Han pasado ${dias} ${unidad} desde esa fecha.`;
    } else if (diferencia > 0) {
        const unidad = diferencia === 1 ? "día" : "días";
        const verbo = diferencia === 1 ? "Falta" : "Faltan";
        resultado.textContent = `${verbo} ${diferencia} ${unidad} para esa fecha.`;
    } else {
        resultado.textContent = "La fecha es hoy.";
    }
}

function actualizarContadoresEventos() {
    const hoy = fechaLocalISO();
    document.querySelectorAll(".calendario-herramientas").forEach(function (herramientas) {
        herramientas.dataset.hoy = hoy;
    });

    document.querySelectorAll(".evento-conteo").forEach(function (contador) {
        const diferencia = diferenciaEnDias(contador.dataset.fecha, hoy);
        const dias = Math.abs(diferencia);
        if (diferencia < 0) {
            contador.textContent = `Hace ${dias} ${dias === 1 ? "día" : "días"}`;
        } else if (diferencia > 0) {
            contador.textContent = `Faltan ${dias} ${dias === 1 ? "día" : "días"}`;
        } else {
            contador.textContent = "Hoy";
        }
    });

    document.querySelectorAll(".contador-form").forEach(function (formulario) {
        if (formulario.elements.fecha_conteo.value) {
            actualizarConteoDias(formulario);
        }
    });
}

actualizarContadoresEventos();
window.setInterval(actualizarContadoresEventos, 60000);

document.addEventListener("input", function (event) {
    if (event.target.matches('.contador-form input[name="fecha_conteo"]')) {
        actualizarConteoDias(event.target.form);
    }
});

document.addEventListener("submit", async function (event) {
    const formulario = event.target;
    const modal = document.getElementById("modal-calendario");
    if (!formulario.matches(".evento-form") || !modal || !modal.contains(formulario)) {
        return;
    }

    event.preventDefault();
    const contenido = modal.querySelector("#contenido-calendario");
    contenido.setAttribute("aria-busy", "true");

    try {
        const respuesta = await fetch(formulario.action, {
            method: "POST",
            body: new FormData(formulario),
            headers: { "X-Requested-With": "XMLHttpRequest" }
        });
        const html = await respuesta.text();
        const documento = new DOMParser().parseFromString(html, "text/html");
        const nuevoContenido = documento.querySelector("#contenido-calendario");
        if (!nuevoContenido) {
            throw new Error("La respuesta no contiene el calendario.");
        }

        contenido.replaceWith(nuevoContenido);
        actualizarContadoresEventos();
    } catch (error) {
        contenido.removeAttribute("aria-busy");
        let aviso = contenido.querySelector(".calendario-error");
        if (!aviso) {
            aviso = document.createElement("p");
            aviso.className = "calendario-error";
            aviso.setAttribute("role", "alert");
            contenido.querySelector(".calendario-herramientas").prepend(aviso);
        }
        aviso.textContent = "No se pudo guardar el evento. Intenta de nuevo.";
    }
});
