
var table_conductores = null;
const form = document.getElementById('form-company')
const idInput = document.getElementById('placa')
document.getElementById("placa").addEventListener("input", function() {
    this.value = this.value.toUpperCase();
});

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
            url: `${baseUrl}/api/vehiculo/`,
            dataSrc: "",
        },
        "columns": [
            {
                "data": "placa"
            },
            {
                "data": "tipoVehiculo_nombre"
            },
            {
                "data": "capacidad"
            },
            {
                "data": "transportadora_nombre"
            },
            {
                "data": "estado_nombre"
            },
            {
                "data": null,
                "render": function (data, type, row, meta) {
                    var output = ``;
                    if (hasPermChange) {
                        output += `<button class='btn btn-warning rounded-circle text-gray' title='Editar' onclick="editVehiculo('${data.id}','${data.placa}','${data.tipoVehiculo_nombre}','${data.transportadora_nombre}','${data.estado_nombre}')"><i class="fa-regular fa-pen-to-square"></i></button>`;
                    }
                    if (hasPermDelete) {
                        output += `<button class='btn btn-danger rounded-circle ms-2' title='Inactivar' onclick="cambiarEstadoVehiculo('${data.id}', 'Inactivo')"><i class="fa-solid fa-lock"></i></button>`;
                    }
                    if (hasPermDelete) {
                        output += `<button class='btn btn-primary rounded-circle ms-2' title='Activar' onclick="cambiarEstadoVehiculo('${data.id}', 'Disponible')"><i class="fa-solid fa-lock-open"></i></button>`;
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

    var isEdit = $('#placa').prop('disabled');

    if (form.checkValidity()) {
        var data = {
            placa: $('#placa').val(),
            tipoVehiculo: $('#tipoVehiculo').val(),
            transportadora: $('#transportadora').val(),
            estado: $('#estado').val()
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
                    url: isEdit ? `${baseUrl}/api/vehiculo/${$('#vehiculoId').val()}/` : `${baseUrl}/api/vehiculo/`,
                    data: JSON.stringify(data),
                }).done(function (data) {
                    table_conductores.ajax.reload(null, false);  
                
                    Swal.fire({
                        title: 'Éxito',
                        text: isEdit ? "Se han guardado los cambios satisfactoriamente" : "El vehiculo ha sido creado satisfactoriamente",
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

function editVehiculo(id,placa, tipoVehiculo, transportadora, estado) {
    $('#placa').val(placa);
    $('#vehiculoId').val(id);

    let tipoVehiculoId = $('#tipoVehiculo option').filter(function () {
        return $(this).text().trim() === tipoVehiculo.trim();
    }).val();
    if (tipoVehiculoId) {
        $('#tipoVehiculo').val(tipoVehiculoId).change();
    }

    let transportadoraId = $('#transportadora option').filter(function () {
        return $(this).text().trim() === transportadora.trim();
    }).val();
    if (transportadoraId) {
        $('#transportadora').val(transportadoraId).change();
    }
    let estadoId = $('#estado option').filter(function () {
        return $(this).text().trim() === estado.trim();
    }).val();
    if (estadoId) {
        $('#estado').val(estadoId).change();
    }
    $('#btn-save').text('Guardar cambios');
    $('#btn-discard').css('display', 'inline-block');
    $('#placa').prop('disabled', true);
}

function cleanFields() {
    $('#placa').val('').change();
    $('#tipoVehiculo').val('').prop('disabled', false);
    $('#transportadora').val('').prop('disabled', false);
    $('#estado').val('').prop('disabled', false);

    $('#is-default').prop( "checked", false );
    $('#btn-save').text('Crear Vehiculo')
    $('#btn-discard').css('display', 'none')
    $('#placa').attr('disabled', false)
}

function cambiarEstadoVehiculo(id, estado_nombre) {
    Swal.fire({
        title: `¿Está seguro que desea cambiar el estado a "${estado_nombre}"?`,
        icon: 'question',
        showCancelButton: true,
        confirmButtonText: 'Sí',
        cancelButtonText: 'Cancelar'
    }).then((result) => {
        if (result.isConfirmed) {
            Swal.showLoading();
            $.ajax({
                type: "PATCH",
                url: `${baseUrl}/api/vehiculo/${id}/`,
                contentType: "application/json",
                headers: { "X-CSRFToken": getCookie('csrftoken') },
                data: JSON.stringify({ estado: estado_nombre }),
                success: function () {
                    table_conductores.ajax.reload(null, false);
                    Swal.fire("Éxito", "Estado cambiado correctamente", "success");
                },
                error: function () {
                    Swal.fire("Error", "No se pudo cambiar el estado", "error");
                }
            });
        }
    });
}
