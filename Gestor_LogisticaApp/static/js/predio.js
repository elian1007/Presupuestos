
var table_conductores = null;

const form = document.getElementById('form-company')
const idInput = document.getElementById('#codigo')
const regionsSelect = document.getElementById('municipio')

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
            url: `${baseUrl}/api/predio/`,
            dataSrc: "",
        },
        "columns": [
            {
                "data": "codigoPredio"
            },

            {
                "data": "nombrePredio"
            },
            {
                "data": "departamento_nombre"
            },
            {
                "data": "municipio_nombre"
            },

            {
                "data": null,
                "render": function (data, type, row, meta) {
                    var output = ``;
                    if (hasPermChange) {
                        output += `<button class='btn btn-warning rounded-circle text-gray' title='Editar' onclick="editPredio('${data.id}','${data.codigoPredio}','${data.nombrePredio}','${data.municipio_nombre} - ${data.departamento_nombre}')"><i class="fa-regular fa-pen-to-square"></i></button>`;

                    }
                    if (hasPermDelete) {
                        output += `<button class='btn btn-danger rounded-circle ms-2' title='Eliminar' onclick="removePredio('${data.id}')"><i class="fa-regular fa-trash-can"></i></button>`;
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
            codigoPredio: $('#codigo').val(),
            nombrePredio: $('#nombre').val(),
            municipio: $('#municipio').val(),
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
                    url: isEdit ? `${baseUrl}/api/predio/${$('#predioId').val()}/` : `${baseUrl}/api/predio/`,
                    data: JSON.stringify(data),
                }).done(function (data) {
                    table_conductores.ajax.reload(null, false);  
                
                    Swal.fire({
                        title: 'Éxito',
                        text: isEdit ? "Se han guardado los cambios satisfactoriamente" : "El predio ha sido creado satisfactoriamente",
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

function editPredio(id, codigoPredio, nombrePredio, municipio_texto) {
    $('#predioId').val(id); 
    $('#codigo').val(codigoPredio);    
    $('#nombre').val(nombrePredio);

    let municipio_id = $('#municipio option').filter(function () {
        return $(this).text().trim() === municipio_texto.trim();
    }).val();

    if (municipio_id) {
        $('#municipio').val(municipio_id).change();
    }
console.log(municipio_id);

    $('#btn-save').text('Guardar cambios');
    $('#btn-discard').css('display', 'inline-block');
    $('#codigo').prop('disabled', true);
}

function cleanFields() {
    $('#codigo').val('').change();
    $('#nombre').val('').change();
    $('#municipio').val('').prop('disabled', false);

    $('#is-default').prop( "checked", false );
    $('#btn-save').text('Crear Predio')
    $('#btn-discard').css('display', 'none')
    $('#codigo').attr('disabled', false)
}

function removePredio(id) {
    Swal.fire({
        title: '¿Está seguro que desea eliminar este Predio?',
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
                        url: `${baseUrl}/api/predio/${id}/`
                    }).done(function () {
                        table_conductores.ajax.reload();
                        Swal.fire({
                            title: 'Éxito',
                            text: "El predio se ha eliminado satisfactoriamente",
                            icon: 'success',
                            confirmButtonColor: '#3085d6',
                            confirmButtonText: 'Ok',
                            allowOutsideClick: false
                        });
                    }).fail(function () {
                        Swal.fire({
                            title: 'Error',
                            text: 'No se pudo eliminar el vehiculo',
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