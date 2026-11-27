
var table_conductores = null;

const form = document.getElementById('form-company')
const idInput = document.getElementById('identificadorConductor')
const regionsSelect = document.getElementById('transportadoraConductor')

$(document).ready(function () {
    $('#select-tercero, #select-placa').select2({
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
            url: `${baseUrl}/api/conductor/`,
            dataSrc: "",
        },
        "columns": [
            {
                "data": "identificadorConductor"
            },
            {
                "data": "nombreConductor"
            },
            {
                "data": "telefono"
            },
            {
                "data": "nombreTransportadora"
            },
            {
                "data":"estado_conductor"
            },
            {
                "data": null,
                "render": function (data, type, row, meta) {
                    var output = ``;
                    if (hasPermChange) {
                        output += `<button class='btn btn-warning rounded-circle text-gray' title='Editar' onclick="editConductor('${data.id}','${data.identificadorConductor}','${data.nombreConductor}','${data.telefono}','${data.nombreTransportadora}')"><i class="fa-regular fa-pen-to-square"></i></button>`;

                    }
                    if (hasPermDelete) {
                        output += `<button class='btn btn-danger rounded-circle ms-2' title='Eliminar' onclick="removeConductor('${data.id}')"><i class="fa-regular fa-trash-can"></i></button>`;
                    }
                    return output === `` ? "No aplica" : output;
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

    var isEdit = $('#identificadorConductor').prop('disabled');

    if (form.checkValidity()) {
        var data = {
            nombreConductor: $('#nombreConductor').val(),
            identificadorConductor: $('#identificadorConductor').val(),
            telefono: $('#telefono').val(),
            transportadoraConductor: $('#transportadoraConductor').val()
        };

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
                    url: isEdit ? `${baseUrl}/api/conductor/${$('#conductorId').val()}/` : `${baseUrl}/api/conductor/`,
                    data: JSON.stringify(data),
                }).done(function (data) {
                    table_conductores.ajax.reload(null, false);  
                
                    Swal.fire({
                        title: 'Éxito',
                        text: isEdit ? "Se han guardado los cambios satisfactoriamente" : "El conductor ha sido creado satisfactoriamente",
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

function editConductor(id,nombreConductor, identificadorConductor, telefono, transportadoraConductor) {
    let transportadoraId = $('#transportadoraConductor option').filter(function () {
        return $(this).text().trim() === transportadoraConductor.trim();
    }).val();

    if (transportadoraId) {
        $('#transportadoraConductor').val(transportadoraId).change();
    }
     $('#conductorId').val(id); 
    $('#identificadorConductor').val(nombreConductor); 
    $('#nombreConductor').val(identificadorConductor); 
    $('#telefono').val(telefono);

    $('#btn-save').text('Guardar cambios');
    $('#btn-discard').css('display', 'inline-block');
    $('#identificadorConductor').prop('disabled', true);
}

function cleanFields() {
    $('#transportadoraConductor').val('').change();
    $('#identificadorConductor').val('').prop('disabled', false);
    $('#nombreConductor').val('');
    $('#telefono').val('');

    $('#btn-save').text('Crear Conductor');
    $('#btn-discard').hide();
}

function removeConductor(id) {
    Swal.fire({
        title: '¿Está seguro que desea eliminar este Conductor?',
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
                        url: `${baseUrl}/api/conductor/${id}/`
                    }).done(function () {
                        table_conductores.ajax.reload();
                        Swal.fire({
                            title: 'Éxito',
                            text: "El conductor se ha eliminado satisfactoriamente",
                            icon: 'success',
                            confirmButtonColor: '#3085d6',
                            confirmButtonText: 'Ok',
                            allowOutsideClick: false
                        });
                    }).fail(function () {
                        Swal.fire({
                            title: 'Error',
                            text: 'No se pudo eliminar el conductor',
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