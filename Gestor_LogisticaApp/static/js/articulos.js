var table_companies = null;

const form = document.getElementById('form-company')
const idInput = document.getElementById('codigo')
const nameInput = document.getElementById('nombre')

$(document).ready(function () {
    $('#select-tercero, #select-placa').select2({
        placeholder: 'Seleccione una opción',
        width: '100%'
    });

    table_companies = $('#companies_table').DataTable({
        responsive: true,
        "language": {
            "url": 'https://cdn.datatables.net/plug-ins/1.11.3/i18n/es_es.json'
        },
        ajax: {
            type: "GET",
            dataType: "json",
            url: `${baseUrl}/api/articulos/`,
            dataSrc: "",
        },
        "columns": [
            { "data": "codigo" },
            { "data": "nombre" },
            {
                "data": null,
                "render": function (data, type, row, meta) {
                    var output = ``;
                    if (hasPermChange) {
                        output += `<button class='btn btn-warning rounded-circle text-gray' title='Editar' onclick="editArticulos('${data.codigo}', '${data.nombre}')"><i class="fa-regular fa-pen-to-square"></i></button>`;
                    }
                    if (hasPermDelete) {
                        output += `<button class='btn btn-danger rounded-circle ms-2' title='Eliminar' onclick="removeArticulos('${data.codigo}')"><i class="fa-regular fa-trash-can"></i></button>`;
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

    var isEdit = $('#codigo').prop('disabled');

    if (form.checkValidity()) {
        var data = {
            codigo: $('#codigo').val(),
            nombre: $('#nombre').val()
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
                    url: isEdit ? `${baseUrl}/api/articulos/${$('#codigo').val()}/` : `${baseUrl}/api/articulos/`,
                    data: JSON.stringify(data),
                }).done(function (data) {
                    table_companies.ajax.reload(null, false);
                    Swal.fire({
                        title: 'Éxito',
                        text: isEdit ? "Se han guardado los cambios satisfactoriamente" : "El artículo ha sido creado satisfactoriamente",
                        icon: 'success',
                        confirmButtonColor: '#3085d6',
                        confirmButtonText: 'Ok',
                        allowOutsideClick: false
                    }).then((result) => {
                        if (result.isConfirmed) {
                            cleanFields();
                            table_companies.ajax.reload();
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

function editArticulos(codigo, nombre) {
    $('#codigo').val(codigo);
    $('#nombre').val(nombre);

    $('#btn-save').text('Guardar cambios');
    $('#btn-discard').css('display', 'inline-block');
    $('#codigo').attr('disabled', true);
}

function cleanFields() {
    $('#codigo').val('');
    $('#nombre').val('');
    $('#btn-save').text('Crear artículo');
    $('#btn-discard').css('display', 'none');
    $('#codigo').attr('disabled', false);
}

function removeArticulos(codigo) {
    Swal.fire({
        title: '¿Está seguro que desea eliminar el artículo?',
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
                        url: `${baseUrl}/api/articulos/${codigo}/`
                    }).done(function () {
                        table_companies.ajax.reload();
                        Swal.fire({
                            title: 'Éxito',
                            text: "El artículo se ha eliminado satisfactoriamente",
                            icon: 'success',
                            confirmButtonColor: '#3085d6',
                            confirmButtonText: 'Ok',
                            allowOutsideClick: false
                        });
                    }).fail(function () {
                        Swal.fire({
                            title: 'Error',
                            text: 'No se pudo eliminar el artículo',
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
