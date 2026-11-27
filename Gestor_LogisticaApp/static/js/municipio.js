
var table_municipios = null;

const form = document.getElementById('form-company')
const idInput = document.getElementById('codigo')
const regionsSelect = document.getElementById('departamento')

$(document).ready(function () {
    $('#select-tercero, #select-placa').select2({
        placeholder: 'Seleccione una opción',
        width: '100%'
    });

    table_municipios = $('#companies_table').DataTable({
        responsive: true,
        "language": {
            "url": 'https://cdn.datatables.net/plug-ins/1.11.3/i18n/es_es.json'
        },
        ajax: {
            type: "GET",
            dataType: "json",
            url: `${baseUrl}/api/municipio/`,
            dataSrc: "",
        },
        "columns": [
            {
                "data": "codigo"
            },
            {
                "data": "nombreMunicipio"
            },

            {
                "data": "nombreDepartamento"
            },
            {
                "data": null,
                "render": function (data, type, row, meta) {
                    var output = ``;
                    if (hasPermChange) {
                        output += `<button class='btn btn-warning rounded-circle text-gray' title='Editar' onclick="editMunicipio('${data.id}','${data.codigo}','${data.nombreMunicipio}','${data.nombreDepartamento}')"><i class="fa-regular fa-pen-to-square"></i></button>`;

                    }
                    if (hasPermDelete) {
                        output += `<button class='btn btn-danger rounded-circle ms-2' title='Eliminar' onclick="removeMunicipio('${data.id}')"><i class="fa-regular fa-trash-can"></i></button>`;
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
            departamento: $('#departamento').val(),
            codigo: $('#codigo').val(),
            nombreMunicipio: $('#municipio').val()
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
                    url: isEdit ? `${baseUrl}/api/municipio/${$('#municipioId').val()}/` : `${baseUrl}/api/municipio/`,
                    data: JSON.stringify(data),
                }).done(function (data) {
                    table_municipios.ajax.reload(null, false);  
                
                    Swal.fire({
                        title: 'Éxito',
                        text: isEdit ? "Se han guardado los cambios satisfactoriamente" : "El municipio ha sido creado satisfactoriamente",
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

function editMunicipio(id,codigo, nombreMunicipio, nombreDepartamento) {

    let departamentoCodigo = $('#departamento option').filter(function () {
        return $(this).text().trim() === nombreDepartamento.trim();
    }).val();


    if (departamentoCodigo) {
        $('#departamento').val(departamentoCodigo).change(); 
    } else {
    }

    $('#municipioId').val(id);
    $('#codigo').val(codigo);
    $('#municipio').val(nombreMunicipio);

    $('#btn-save').text('Guardar cambios');
    $('#btn-discard').css('display', 'inline-block');
    $('#codigo').attr('disabled', true);
}

function cleanFields() {
    $('#departamento').val('').change(); 
    $('#codigo').val('').prop('disabled', false);  
    $('#municipio').val('');  

    $('#btn-save').text('Crear Municipio');  
    $('#btn-discard').hide();  
}


function removeMunicipio(id) {
    Swal.fire({
        title: '¿Está seguro que desea eliminar este municipio?',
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
                        url: `${baseUrl}/api/municipio/${id}/`
                    }).done(function () {
                        table_municipios.ajax.reload();
                        Swal.fire({
                            title: 'Éxito',
                            text: "El municipio se ha eliminado satisfactoriamente",
                            icon: 'success',
                            confirmButtonColor: '#3085d6',
                            confirmButtonText: 'Ok',
                            allowOutsideClick: false
                        });
                    }).fail(function (data) {

                        var status = data.status
                        var text = 'Ha ocurrido un error'

                        if (status === 500) {
                            text = 'Ha ocurrido un error inesperado, por favor contactar a soporte'
                        } else if (status === 403 || status === 401) {
                            text = "Usted no se encuentra autorizado para realizar esta operación";
                        }
                        else if (status === 400){
                            text = "No se puede eliminar el municipio porque tiene un predio asociados."
                        }

                        Swal.fire({
                            title: 'Error',
                            text: text,
                            icon: 'error',
                            confirmButtonColor: '#3085d6',
                            confirmButtonText: 'Ok',
                        })

                    }).always(function () {
                        Swal.hideLoading()
                    });
                }
            })
        }
    })
}

