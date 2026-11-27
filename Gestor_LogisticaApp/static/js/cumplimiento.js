 document.addEventListener('DOMContentLoaded', function () {
    const pathParts = window.location.pathname.split('/');
    const respuestaId = pathParts[pathParts.length - 2];

    const inputRespuesta = document.getElementById('numeroRespuesta');
    if (inputRespuesta && !isNaN(respuestaId)) {
        inputRespuesta.value = respuestaId;
        inputRespuesta.readOnly = true;  
        inputRespuesta.classList.add('readonly-style');  
    }
});

var table_conductores = null;

const form = document.getElementById('form-company')
const idInput = document.getElementById('#id');

$(document).ready(function () {
    $('#select-tercero, #select-codigo').select2({
        placeholder: 'Seleccione una opción',
        width: '100%'
    });

    table_conductores = $('#companies_table').DataTable({
        responsive: true,
        "language": {
            "url": 'https://cdn.datatables.net/plug-ins/1.11.3/i18n/es_es.json'
        },
        ajax: {
            type: "GET",
            dataType: "json",
            url: `${baseUrl}/api/cumplimiento/`,
            dataSrc: "",
        },
        "columns": [
            {
                "data": "id"
            },
                        {
                "data": "respuesta"
            },

            {
                "data": "fechaLlegada"
            },
                        {
                "data": "horaLlegada"
            },
            {
                "data": "motivoCumplimiento"
            },
                        {
                "data": "cantidadCanastillas"
            },
            {
                "data": "cantidadCanastillasAveriadas"
            },
                        {
                "data": "observaciones"
            },
            {
                "data": null,
                "render": function (data, type, row, meta) {
                    let output = '';

                    if (hasPermResponder && !row.cumplido) {
                        output += `<a href="" class='btn btn-primary rounded-circle ms-2' title='Cumplimiento'>
                                        <i class="fa-solid fa-pencil text-dark"></i>
                                    </a>`;
                    } else if (row.cumplido) {
                        output += `<span class="badge bg-success">Cumplido</span>`;
                    }

                    if (hasPermRechazar) {
                        output += `<button class='btn btn-danger rounded-circle ms-2' title='Rechazar Respuesta' onclick="rechazarRespuesta('${data.id}')">
                                        <i class="fa-solid fa-xmark text-dark"></i>
                                    </button>`;
                    }
                    
                    return output === '' ? 'No aplica' : output;
                }
            }
        ],
        "pageLength": 10,
        "order": [[0, "asc"]],
    });
});

form.addEventListener('submit', event => {
    event.preventDefault();
    event.stopPropagation();

    var isEdit = $('#id').prop('disabled');

    if (form.checkValidity()) {
    var data = {
        respuesta: parseInt($('#numeroRespuesta').val()),
        cantidadCanastillas: parseInt($('#cantidadCanastillas').val()),
        cantidadCanastillasAveriadas: parseInt($('#cantidadCanastillasAveriadas').val()),
        observaciones: $('#observaciones').val(),
        fechaLlegada: $('#fecha').val(),
        horaLlegada: $('#hora').val(),
    };

console.log(data)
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
                    url: isEdit ? `${baseUrl}/api/cumplimiento/${$('#id').val()}/` : `${baseUrl}/api/cumplimiento/`,
                    data: JSON.stringify(data),
                }).done(function (data) {
                    table_conductores.ajax.reload(null, false);  
                
                    Swal.fire({
                        title: 'Éxito',
                        text: isEdit ? "Se han guardado los cambios satisfactoriamente" : "La respuesta ha sido creado satisfactoriamente",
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
    const numeroSolicitud = $('#numeroSolicitud');

    if (numeroSolicitud.prop('readOnly')) {
        numeroSolicitud.prop('readOnly', false); 
        numeroSolicitud.val(''); 
        numeroSolicitud.prop('readOnly', true); 
    }
    $('#transportadora').val('').change();
    $('#conductor').val('').change();
    $('#vehiculos').val('').change();
    $('#predio').val('').change();
    $('#fechaCanastillas').val('').change();
    $('#horaCanastilla').val('').change();
    $('#tipoVehiculo').val('').change();
    $('#cantidadCanastillas').val('');

    $('#btn-save').text('Crear Respuesta');
    $('#btn-discard').hide();
}

function removeRespuesta(id) {
    Swal.fire({
        title: '¿Está seguro que desea eliminar esta respuesta?',
        showDenyButton: true,
        showCancelButton: true,
        confirmButtonText: 'SÍ',
        icon: 'question',
        denyButtonText: `NO`,
        cancelButtonText: "Cancelar"
    }).then((result) => {
        if (result.isConfirmed) {
            Swal.fire({
                title: 'Eliminando...',
                timerProgressBar: true,
                backdrop: true,
                allowOutsideClick: () => !Swal.isLoading(),
                didOpen: () => {
                    Swal.showLoading();
                    $.ajax({
                        type: "DELETE",
                        contentType: 'application/json',
                        dataType: 'json',
                        headers: { "X-CSRFToken": getCookie('csrftoken') },
                        url: `${baseUrl}/api/respuesta/${id}/`
                    }).done(function () {
                        table_conductores.ajax.reload();
                        Swal.fire({
                            title: 'Éxito',
                            text: "La respuesta se ha eliminado satisfactoriamente",
                            icon: 'success',
                            confirmButtonColor: '#3085d6',
                            confirmButtonText: 'Ok',
                            allowOutsideClick: false
                        });
                    }).fail(function () {
                        Swal.fire({
                            title: 'Error',
                            text: 'No se pudo eliminar la respuesta',
                            icon: 'error',
                            confirmButtonColor: '#3085d6',
                            confirmButtonText: 'Ok',
                        });
                    }).always(function () {
                        Swal.hideLoading();
                    });
                }
            });
        }
    });
}