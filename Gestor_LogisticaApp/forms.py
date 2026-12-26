from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator


class FotoMetaForm(forms.Form):
    foto = forms.FileField(
        required=False,
        validators=[
            FileExtensionValidator(
                allowed_extensions=['jpg', 'jpeg', 'png', 'webp'],
                message='La imagen debe ser JPG, PNG o WEBP.',
            ),
        ],
        error_messages={
            'invalid': 'Selecciona un archivo de imagen válido.',
        },
    )

    def clean_foto(self):
        foto = self.cleaned_data.get('foto')
        if foto and foto.size > 5 * 1024 * 1024:
            raise ValidationError('La imagen no puede superar los 5 MB.')
        if foto:
            contenido = foto.read()
            foto.seek(0)
            extension = foto.name.rsplit('.', 1)[-1].lower()
            if extension in ('jpg', 'jpeg'):
                es_imagen = contenido.startswith(b'\xff\xd8\xff') and contenido.endswith(b'\xff\xd9')
            elif extension == 'png':
                es_imagen = (
                    contenido.startswith(b'\x89PNG\r\n\x1a\n')
                    and contenido[12:16] == b'IHDR'
                    and b'IDAT' in contenido[20:-12]
                    and contenido.endswith(b'\x00\x00\x00\x00IEND\xaeB`\x82')
                )
            else:
                es_imagen = (
                    extension == 'webp'
                    and len(contenido) >= 30
                    and contenido[:4] == b'RIFF'
                    and contenido[8:12] == b'WEBP'
                    and contenido[12:16] in (b'VP8 ', b'VP8L', b'VP8X')
                    and int.from_bytes(contenido[4:8], 'little') == len(contenido) - 8
                )
            if not es_imagen:
                raise ValidationError('El archivo seleccionado no es una imagen válida.')
        return foto
