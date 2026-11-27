
var table_empresa = null;

const form = document.getElementById('form-company')
const idInput = document.getElementById('codigo')

$(document).ready(function () {
    $('#select-tercero, #select-placa').select2({
        placeholder: 'Seleccione una opción',
        width: '100%'
    });

    table_empresa = $('#companies_table').DataTable({
        responsive: true,
        "language": {
            "url": 'https://cdn.datatables.net/plug-ins/1.11.3/i18n/es_es.json'
        },
        ajax: {
            type: "GET",
            dataType: "json",
            url: `${baseUrl}/api/empresa/`,
            dataSrc: "",
        },
        "columns": [
            {
                "data": "codigo"
            },
            {
                "data": "nombreEmpresa"
            },

            {
                "data": "identificador"
            },
            {
                "data": null,
                "render": function (data, type, row, meta) {
                    var output = ``;
                    if (hasPermChange) {
                        output += `<button class='btn btn-warning rounded-circle text-gray' title='Editar' onclick="editempresa('${data.codigo}','${data.nombreEmpresa}','${data.identificador}')"><i class="fa-regular fa-pen-to-square"></i></button>`;

                    }
                    if (hasPermDelete) {
                        output += `<button class='btn btn-danger rounded-circle ms-2' title='Eliminar' onclick="removeempresa('${data.codigo}')"><i class="fa-regular fa-trash-can"></i></button>`;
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
            nombreEmpresa: $('#nombreEmpresa').val(),
            identificador: $('#identificador').val()
            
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
                    url: isEdit ? `${baseUrl}/api/empresa/${$('#codigo').val()}/` : `${baseUrl}/api/empresa/`,
                    data: JSON.stringify(data),
                }).done(function (data) {
                    table_empresa.ajax.reload(null, false);
                    Swal.fire({
                        title: 'Éxito',
                        text: isEdit ? "Se han guardado los cambios satisfactoriamente" : "La empresa  ha sido creado satisfactoriamente",
                        icon: 'success',
                        confirmButtonColor: '#3085d6',
                        confirmButtonText: 'Ok',
                        allowOutsideClick: false
                    }).then((result) => {
                        if (result.isConfirmed) {
                            cleanFields();
                            table_empresa.ajax.reload();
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

function editempresa(codigo, nombreEmpresa, identificador) {

        $('#codigo').val(codigo);
        $('#nombreEmpresa').val(nombreEmpresa);
        $('#identificador').val(identificador);
    
        $('#btn-save').text('Guardar cambios');
        $('#btn-discard').css('display', 'inline-block');
        $('#codigo').attr('disabled', true);
    }

    function cleanFields() {
        $('#codigo').val('').prop('disabled', false); 
        $('#nombreEmpresa').val('').prop('disabled', false);  
        $('#identificador').val('');  
    
        $('#btn-save').text('Crear Empresa');  
        $('#btn-discard').hide();  
    }


function removeempresa(codigo) {
    Swal.fire({
        title: '¿Está seguro que desea eliminar esta Empresa?',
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
                        url: `${baseUrl}/api/empresa/${codigo}/`
                    }).done(function () {
                        table_empresa.ajax.reload();
                        Swal.fire({
                            title: 'Éxito',
                            text: "La empresa se ha eliminado satisfactoriamente",
                            icon: 'success',
                            confirmButtonColor: '#3085d6',
                            confirmButtonText: 'Ok',
                            allowOutsideClick: false
                        });
                    }).fail(function (data) {
                        var status = data.status;
                        var text = 'Ha ocurrido un error';
                    
                        if (status === 500) {
                            text = 'Ha ocurrido un error inesperado, por favor contactar a soporte';
                        } else if (status === 403 || status === 401) {
                            text = "Usted no se encuentra autorizado para realizar esta operación";
                        } else if (status === 400) {
                            if (data.responseJSON && data.responseJSON.error) {
                                text = data.responseJSON.error;
                            } else {
                                text = "No se pudo realizar la operación (Error 400)";
                            }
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
                    
                }
            })
        }
    })
}