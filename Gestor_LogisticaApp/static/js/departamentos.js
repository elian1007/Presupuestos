var departamento_table = null;

const form = document.getElementById('form-departamento')
const nitInput = document.getElementById('codigo')
const regionsSelect = document.getElementById('pais')
$(document).ready(function () {

    departamento_table = $('#departamento_table').DataTable({
        responsive: true,
        "language": {
            "url": 'https://cdn.datatables.net/plug-ins/1.11.3/i18n/es_es.json'
        },
        ajax: {
            type: "GET",
            dataType: "json",
            url: `${baseUrl}/api/departamentos/`,
            dataSrc: "",
        },
        "columns": [
            
            {
                "data": "codigo",
                
            },
            {
                "data": "nombreDepartamento",

            },
            {
                "data": "nombrePais",

            },
            {
                "data": null,
                "render": function (data, type, row, meta) {
                    
                    var output = ``;
                    
                    if (hasPermChange) {
                        output += `<button class='btn btn-warning rounded-circle text-gray' title='editar' onclick="editDepartamento('${data.id}','${data.codigo}','${data.nombreDepartamento}','${data.nombrePais}')"><i class="fa-regular fa-pen-to-square"></i></button>`
                    }
                    if (hasPermDelete) {
                        output += `<button class='btn btn-danger rounded-circle ms-2'title='eliminar'  onclick="removeDepartamento('${data.id}')"><i class="fa-regular fa-trash-can"></i></button>`
                    }
                    return output === `` ? "No aplica" : output;
                }
            },
        ],
        "pageLength": 10,
        "order": [[0, "asc"]],
    });

});


var isNumber = (evt) => {
    let iKeyCode = (evt.which) ? evt.which : evt.keyCode
    if (iKeyCode != 46 && iKeyCode > 31 && (iKeyCode < 48 || iKeyCode > 57))
        return false;

    return true;
}

form.addEventListener('submit', event => {

    event.preventDefault()
    event.stopPropagation()
    var isEdit = $('#codigo').prop('disabled');

    if (form.checkValidity()) {
        var data = {
            
            pais: $('#pais').val(),
            codigo: $('#codigo').val(),
            nombreDepartamento: $('#nombreDepartamento').val(), 
        }

        if (!isEdit) {
            data['codigo'] = $('#codigo').val();
        }
        Swal.fire({
            title: 'Guardando...',
            backdrop: true,
            timerProgressBar: true,
            allowOutsideClick: () => !Swal.isLoading(),
            didOpen: () => {
                Swal.showLoading()
                $.ajax({
                    type: isEdit ? "PUT" : "POST",
                    contentType: 'application/json',
                    dataType: 'json',
                    headers: { "Accepts": "text/plain; charset=utf-8", "X-CSRFToken": getCookie('csrftoken') },
                    url: isEdit ? `${baseUrl}/api/departamentos/${$('#departamentoId').val()}/` : `${baseUrl}/api/departamentos/`,
                    data: JSON.stringify(data),
                }).done(function (data) {
                    departamento_table.ajax.reload(null, false)
                    Swal.fire({
                        title: 'Éxito',
                        text: isEdit ? "Se han guardado los cambios satisfactoriamente" : "el Departamento ha sido creada satisfactoriamente",
                        icon: 'success',
                        confirmButtonColor: '#3085d6',
                        confirmButtonText: 'Ok',
                        allowOutsideClick: false
                    }).then((result) => {
                        if (result.isConfirmed) {
                            cleanFields()
                            departamento_table.ajax.reload()
                        }
                    })
                }).fail(function (data) {

                    var res = data.responseJSON;
                    var status = data.status
                    var text = 'Ha ocurrido un error'

                    if (status === 500) {
                        text = 'Ha ocurrido un error inesperado, por favor contactar a soporte'
                    } else if (status === 403 || status === 401) {
                        text = "Usted no se encuentra autorizado para realizar esta operación";
                    } else if (status === 400) {
                        if(res['codigo']){
                            text = "Ya existe un departamentos registrado con este codigo";
                        }else{
                            text = res[0]['error'];
                        }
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
            },
        })
    }

}, false)

function editDepartamento(id,codigo, nombreDepartamento, nombrePais) {


    let paisCodigo = $('#pais option').filter(function () {
        return $(this).text().trim() === nombrePais.trim();
    }).val();


    if (paisCodigo) {
        $('#pais').val(paisCodigo).change(); 
    } else {
    }
    $('#departamentoId').val(id); 
    $('#codigo').val(codigo);
    $('#nombreDepartamento').val(nombreDepartamento);

    $('#btn-save').text('Guardar cambios');
    $('#btn-discard').css('display', 'inline-block');
    $('#codigo').attr('disabled', true);
}

function cleanFields() {
    $('#codigo').val('')
    $('#nombreDepartamento').val('')
    $('#pais').val('');

    $('#is-default').prop( "checked", false );
    $('#btn-save').text('Crear Departamento')
    $('#btn-discard').css('display', 'none')
    $('#codigo').attr('disabled', false)
}

if (form.checkValidity()) {
    var data = {
        pais: $('#pais').val(),
        codigo: $('#codigo').val(),
        nombreDepartamento: $('#nombreDepartamento').val(),
    }

    if (!isEdit) {
        data['codigo'] = $('#codigo').val();
    }
}

function removeDepartamento(id) {
    Swal.fire({
        title: '¿Está seguro que desea eliminar el Departamento?',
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
                    Swal.showLoading()
                    $.ajax({
                        type: "DELETE",
                        contentType: 'application/json',
                        dataType: 'json',
                        headers: { "X-CSRFToken": getCookie('csrftoken') },
                        url: `${baseUrl}/api/departamentos/${id}/`
                    }).done(function (data) {
                        departamento_table.ajax.reload()
                        Swal.fire({
                            title: 'Éxito',
                            text: "el Departamento se ha eliminado satisfactoriamente",
                            icon: 'success',
                            confirmButtonColor: '#3085d6',
                            confirmButtonText: 'Ok',
                            allowOutsideClick: false
                        })
                    }).fail(function (data) {

                        var status = data.status
                        var text = 'Ha ocurrido un error'

                        if (status === 500) {
                            text = 'Ha ocurrido un error inesperado, por favor contactar a soporte'
                        } else if (status === 403 || status === 401) {
                            text = "Usted no se encuentra autorizado para realizar esta operación";
                        }
                        
                        else if (status === 400){
                            text = "No se puede eliminar el departamento porque tiene municipios asociados."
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