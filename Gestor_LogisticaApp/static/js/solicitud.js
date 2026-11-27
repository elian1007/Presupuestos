document.addEventListener("DOMContentLoaded", function () {
    // Manejo de Tipo Vehículo y Capacidad
    let tipoVehiculoSelect = document.getElementById("tipoVehiculo");
    let capacidadVehiculoInput = document.getElementById("capacidadVehiculo");
    
    function actualizarCapacidad() {
        let selectedOption = tipoVehiculoSelect.options[tipoVehiculoSelect.selectedIndex];
        let capacidad = selectedOption ? selectedOption.getAttribute("data-capacidad") : "";
        capacidadVehiculoInput.value = capacidad && capacidad !== "null" ? capacidad : "";
    }
    tipoVehiculoSelect.addEventListener("change", actualizarCapacidad);
    actualizarCapacidad();

    // Manejo de Canastillas
    let selectCanastillas = document.getElementById("llevaCanastillas");
    let cantidadContainer = document.getElementById("cantidadCanastillasContainer");
    let cantidadInput = document.getElementById("cantidadCanastillas");

    function toggleCantidadField() {
        let isVisible = selectCanastillas.value === "true";
        cantidadContainer.style.display = isVisible ? "block" : "none";
        cantidadInput.required = isVisible;
        if (!isVisible) cantidadInput.value = "";
    }
    selectCanastillas.addEventListener("change", toggleCantidadField);
    toggleCantidadField();
});

// Inicialización de DataTable y Select2
var table_conductores = null;

const form = document.getElementById('form-company')
const idInput = document.getElementById('#codigo')

$(document).ready(function () {
    $('#select-tercero, #select-placa').select2({
        placeholder: 'Seleccione una opción',
        width: '100%'
    });

    table_conductores = $('#companies_table').DataTable({
        responsive: true,
        language: { url: 'https://cdn.datatables.net/plug-ins/1.11.3/i18n/es_es.json' },
        ajax: {
            type: "GET",
            dataType: "json",
            url: `${baseUrl}/api/solicitud/`,
            dataSrc: ""
        },
        columns: [
            {
            data:"id"

            },
                        { 
                data: "predio_nombre" 
            },
            {
                data: null,
                render: function (data, type, row) {
                    const hora = row.horaSolicitud ? row.horaSolicitud.split('.')[0] : '';
                    return `${row.fechaSolicitud} - ${hora}`;
                }
            },
            {
                data: "estado_nombre",
                render: function (data) {
                    let estado = data.trim().toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
                    let clase = "";

                    switch (estado) {
                        case "nuevo":
                            clase = "success";
                            break;
                        case "rechazada":
                            clase = "danger";
                            break;
                        case "gestionandose":
                            clase = "warning";
                            break;
                        case "cumplimiento":
                            clase = "primary";
                            break;
                        default:
                            clase = "secondary";
                    }
                    return `<span class="badge bg-${clase} fw-bold text-uppercase">${data}</span>`;
                }
            },
            {
            data: "usuario"
            },
            {
                data: null,
                render: function (data, type, row) {
                    return `${row.fechaNecesidad} - ${row.horaNecesidad}`;
                }
            },
            {
            data: null,
            render: function (data, type, row) {
                return `${row.fechaEstimadaDesp} - ${row.horaEstimadaDesp}`;
            }
            },
            { data: "cantidadCanastillas" 
                
            },
            { 
                data: "tipoVehiculo_descripcion" 
            },
            { 
                data: "capacidadDeCarga" 
            },
            { 
                data: "ubicacion" 
            },
            {
                data: null,
                render: function (data, type, row) {
                    if (row.estado_nombre !== "Rechazada") {
                        return '<span style="display: none;"></span>';
                    }
                    return row.motivo || "Sin motivo";
                }
            },
            {
                data: null,
                render: function (data) {
                    let output = "";
                    let estado = data.estado_nombre ? data.estado_nombre.toLowerCase().trim() : "";

                    if (estado !== 'rechazada' && estado !== 'gestionandose' && estado !== 'cumplimiento') {

                        if (hasPermResponder) {
                            output += `<a href="/respuesta/${data.id}/" class='btn btn-primary rounded-circle ms-2' title='Responder Solicitud'>
                                            <i class="fa-solid fa-pencil text-dark"></i>
                                        </a>`;
                        }

                        if (hasPermRechazar) {
                            output += `<button class='btn btn-danger rounded-circle ms-2' title='Rechazar Solicitud' onclick="rechazarSolicitud('${data.id}')">
                                            <i class="fa-solid fa-xmark text-dark"></i>
                                        </button>`;
                        }

                    } else if (estado === 'rechazada') {
                        output = `<span class="badge bg-danger">Rechazada</span>`;
                    } else if (estado === 'gestionandose') {
                        output = `<span class="badge bg-warning text-dark">Gestionándose</span>`;
                    }
                    else if (estado === 'cumplimiento'){
                        output = `<span class="badge bg-primary">cumplimiento</span>`;
                    }

                    return output || "No aplica";
                }
            }

        ],
        pageLength: 10,
        order: [[0, "asc"]]
    });
});

function rechazarSolicitud(id) {
    Swal.fire({
        title: '¿Estás Seguro?',
        text: 'Esta solicitud será marcada como rechazada y no podrá modificarse.',
        icon: 'warning',
        showCancelButton: true,
        confirmButtonColor: '#d33',
        cancelButtonColor: '#aaa',
        confirmButtonText: 'Sí, Rechazar',
        cancelButtonText: 'Cancelar'
    }).then((result) => {
        if (result.isConfirmed) {
            
            Swal.fire({
                title: 'Motivo del Rechazo',
                input: 'textarea',
                inputLabel: 'Por favor, indique el motivo del rechazo',
                inputPlaceholder: 'Escribe el motivo aquí...',
                inputAttributes: {
                    'aria-label': 'Motivo del Rechazo'
                },
                inputValidator: (value) => {
                    if (!value) {
                        return 'El motivo es obligatorio';
                    }
                },
                showCancelButton: true,
                confirmButtonText: 'Enviar',
                cancelButtonText: 'Cancelar'
            }).then((result) => {
                if (result.isConfirmed) {
                    const motivo = result.value;
                    Swal.showLoading();
                    $.ajax({
                        type: "PUT",
                        url: `${baseUrl}/api/solicitud/${id}/`,
                        contentType: 'application/json',
                        dataType: 'json',
                        headers: {
                            "X-CSRFToken": getCookie('csrftoken')
                        },
                        data: JSON.stringify({
                            estadoSolicitud: 2, 
                            motivo: motivo      
                        })
                    }).done(function () {
                        Swal.fire({
                            title: 'Solicitud Rechazada',
                            icon: 'success',
                            confirmButtonText: 'OK'
                        });
                        table_conductores.ajax.reload(null, false);
                    }).fail(function () {
                        Swal.fire({
                            title: 'Error',
                            text: 'No se pudo rechazar la solicitud',
                            icon: 'error'
                        });
                    });
                }
            });
        }
    });
}


form.addEventListener('submit', event => {
    event.preventDefault();
    event.stopPropagation();
    var isEdit = $('#id').prop('disabled');
    if (form.checkValidity()) {
    var data = {
    fechaNecesidad: $('#fechaNecesidad').val(),
    horaNecesidad: $('#horaNecesidad').val(),
    fechaEstimadaDesp: $('#fechaEstimadaDesp').val(),
    horaEstimadaDesp: $('#horaEstimadaDesp').val(),
    predio: parseInt($('#predio').val()) || null,
    llevaCanastillas: String($('#llevaCanastillas').val()).toLowerCase() === "true",
    cantidadCanastillas: $('#llevaCanastillas').val() === "true" ? $('#cantidadCanastillas').val() : 0,
    tipoVehiculo: parseInt($('#tipoVehiculo').val()) || null,  
    capacidadDeCarga: $('#capacidadVehiculo').val()
};


console.log("Datos a enviar:", data); 

        Swal.fire({
            title: 'Guardando...',
            backdrop: true,
            timerProgressBar: true,
            allowOutsideClick: () => !Swal.isLoading(),
            didOpen: () => {
                Swal.showLoading();
                $.ajax({
                    type: isEdit ? "PUT" : "POST",
                    contentType: 'application/json',
                    dataType: 'json',
                    headers: { "Accepts": "text/plain; charset=utf-8", "X-CSRFToken": getCookie('csrftoken') },
                    url: isEdit ? `${baseUrl}/api/solicitud/${$('#id').val()}/` : `${baseUrl}/api/solicitud/`,
                    data: JSON.stringify(data),
                }).done(function (data) {
                    table_conductores.ajax.reload(null, false);  
                
                    Swal.fire({
                        title: 'Éxito',
                        text: isEdit ? "Se han guardado los cambios satisfactoriamente" : "La solicitud ha sido creado satisfactoriamente",
                        icon: 'success',
                        confirmButtonColor: '#3085d6',
                        confirmButtonText: 'Ok',
                        allowOutsideClick: false
                    }).then((result) => {
                        if (result.isConfirmed) {
                            cleanFields();  
                        }
                    });
                }).fail(function (data) {
                    var status = data.status;
                    var text = 'Ha ocurrido un error';

                    if (status === 500) {
                        text = 'Ha ocurrido un error inesperado, por favor contactar a soporte';
                    } else if (status === 403 || status === 401) {
                        text = "Usted no está autorizado para realizar esta operación";
                    }

                    Swal.fire({
                        title: 'Error',
                        text: text,
                        icon: 'error',
                        confirmButtonColor: '#3085d6',
                        confirmButtonText: 'Ok',
                    });
                }).always(function () {
                    Swal.hideLoading();
                });
            },
        });
    }
}, false);

function cleanFields() {
    $('#fechaNecesidad').val('').change();
    $('#horaNecesidad').val('').change();
    $('#fechaEstimadaDesp').val('').change();
    $('#horaEstimadaDesp').val('').change();
    $('#predio').val('').change();
    $('#llevaCanastillas').val('').change();
    $('#cantidadCanastillas').val('').change();
    $('#tipoVehiculo').val('').change();
    $('#capacidadVehiculo').val('').prop('disabled', false);
    $('#is-default').prop( "checked", false );
    $('#btn-save').text('Crear Solicitud')
    $('#btn-discard').css('display', 'none')
    $('#codigo').attr('disabled', false)
}