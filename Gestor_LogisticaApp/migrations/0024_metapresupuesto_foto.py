from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('Gestor_LogisticaApp', '0023_abonometa_fuente'),
    ]

    operations = [
        migrations.AddField(
            model_name='metapresupuesto',
            name='foto',
            field=models.FileField(blank=True, upload_to='metas/'),
        ),
    ]
