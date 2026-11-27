// Inputs con clase "moneda": muestran puntos de miles (1.356.000) y coma decimal.
// Al enviar el formulario se convierten a formato numérico estándar (1356000.50).
(function () {
    function formatear(texto, entero) {
        var limpio = texto.replace(entero ? /[^\d]/g : /[^\d,]/g, '');
        var partes = limpio.split(',');
        var entera = partes[0].replace(/^0+(?=\d)/, '').replace(/\B(?=(\d{3})+(?!\d))/g, '.');
        if (partes.length > 1) {
            return entera + ',' + partes.slice(1).join('').slice(0, 2);
        }
        return entera;
    }

    function desdeServidor(valor) {
        // "1356000.00" -> "1356000"; "10.5" -> "10,5"
        if (/^\d+(\.\d+)?$/.test(valor)) {
            var n = valor.split('.');
            var dec = (n[1] || '').replace(/0+$/, '');
            return n[0] + (dec ? ',' + dec : '');
        }
        return valor;
    }

    function alEscribir(e) {
        var el = e.target;
        var pos = el.selectionStart;
        var antes = el.value.length;
        el.value = formatear(el.value, el.classList.contains('entero'));
        var nueva = pos + (el.value.length - antes);
        el.setSelectionRange(nueva, nueva);
    }

    function iniciar(el) {
        el.setAttribute('inputmode', 'decimal');
        el.setAttribute('autocomplete', 'off');
        var entero = el.classList.contains('entero');
        var v = desdeServidor(el.value);
        el.value = formatear(entero ? v.split(',')[0] : v, entero);
        el.addEventListener('input', alEscribir);
    }

    document.addEventListener('DOMContentLoaded', function () {
        document.querySelectorAll('input.moneda').forEach(iniciar);
        document.querySelectorAll('form').forEach(function (form) {
            form.addEventListener('submit', function () {
                form.querySelectorAll('input.moneda').forEach(function (el) {
                    el.value = el.value.replace(/\./g, '').replace(',', '.');
                });
            });
        });
    });
})();
