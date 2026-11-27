
var table_conductores = null;

const form = document.getElementById('form-company')
const idInput = document.getElementById('#id')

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
            url: `${baseUrl}/api/almacen/`,
            dataSrc: "",
        },
        "columns": [
            {
                "data": "Codigo"
            },

            {
                "data": "nombreAlmacen"
            },

            {
                "data": "predio_nombre"
            },

            {
                "data": null,
                "render": function (data, type, row, meta) {
                    var output = ``;
                    if (hasPermChange) {
                        output += `<button class='btn btn-warning rounded-circle text-gray' title='Editar' onclick="editAlmacen('${data.id}','${data.Codigo}','${data.nombreAlmacen}','${data.predio}')"><i class="fa-regular fa-pen-to-square"></i></button>`;

                    }
                    if (hasPermDelete) {
                        output += `<button class='btn btn-danger rounded-circle ms-2' title='Eliminar' onclick="removeAlmacen('${data.id}')"><i class="fa-regular fa-trash-can"></i></button>`;
                    }
                    return output === `` ? "No aplica" : output;
                }
            }
        ],
        "pageLength": 10,
        "order": [[0, "asc"]],
    });
});

function editAlmacen(id, Codigo, nombreAlmacen, predio) {
    $('#almacenId').val(id); 
    $('#codigo').val(Codigo);
    $('#nombreAlmacen').val(nombreAlmacen);
    $('#predio').val(predio).change();

    $('#btn-save').text('Guardar cambios');
    $('#btn-discard').css('display', 'inline-block');
    $('#codigo').prop('disabled', true);
}

form.addEventListener('submit', event => {
    event.preventDefault();
    event.stopPropagation();

    var isEdit = $('#codigo').prop('disabled');

    if (form.checkValidity()) {
        var data = {
        Codigo: $('#codigo').val(),
        nombreAlmacen: $('#nombreAlmacen').val(),
        predio: parseInt($('#predio').val()) || null,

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
                    url: isEdit ? `${baseUrl}/api/almacen/${$('#almacenId').val()}/` : `${baseUrl}/api/almacen/`,
                    data: JSON.stringify(data),
                }).done(function (data) {
                    table_conductores.ajax.reload(null, false);  
                
                    Swal.fire({
                        title: 'Éxito',
                        text: isEdit ? "Se han guardado los cambios satisfactoriamente" : "El Almacen ha sido creado satisfactoriamente",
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
    $('#codigo').val('').change();
    $('#nombreAlmacen').val('').change();
    $('#predio').val('').prop('disabled', false);

    $('#is-default').prop( "checked", false );
    $('#btn-save').text('Crear Predio')
    $('#btn-discard').css('display', 'none')
    $('#codigo').attr('disabled', false)
}

function removeAlmacen(id) {
    Swal.fire({
        title: '¿Está seguro que desea eliminar este Almacen?',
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
                        url: `${baseUrl}/api/almacen/${id}/`
                    }).done(function () {
                        table_conductores.ajax.reload();
                        Swal.fire({
                            title: 'Éxito',
                            text: "El Almacen se ha eliminado satisfactoriamente",
                            icon: 'success',
                            confirmButtonColor: '#3085d6',
                            confirmButtonText: 'Ok',
                            allowOutsideClick: false
                        });
                    }).fail(function () {
                        Swal.fire({
                            title: 'Error',
                            text: 'No se pudo eliminar el Almacen',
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