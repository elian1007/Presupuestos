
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
            url: `${baseUrl}/api/existencia/`,
            dataSrc: "",
        },
        "columns": [
            {
                "data": "almacen"
            },
            {
                "data": "Cantidad"
            },
            {
                "data": "articulos"
            },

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
            Cantidad: parseInt($('#cantidad').val()) || null,  
            almacen_add: $('#almacen').val(),
            articulo_add: $('#articulo').val(),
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
                    url: isEdit ? `${baseUrl}/api/existencia/${$('#id').val()}/` : `${baseUrl}/api/existencia/`,
                    data: JSON.stringify(data),
                }).done(function (data) {
                    table_conductores.ajax.reload(null, false);  
                    Swal.fire({
                        title: 'Éxito',
                        text: isEdit ? "Se han guardado los cambios satisfactoriamente" : "la existencia se ha guardado satisfactoriamente",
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
    $('#almacen').val('').change();
    $('#cantidad').val('').change();
    $('#articulo').val('').prop('disabled', false);

    $('#is-default').prop( "checked", false );
    $('#btn-save').text('Crear Predio')
    $('#btn-discard').css('display', 'none')
    $('#id').attr('disabled', false)
}