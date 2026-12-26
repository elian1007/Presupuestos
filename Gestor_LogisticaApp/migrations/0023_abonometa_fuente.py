import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('Gestor_LogisticaApp', '0022_abonometa_rename_valor_abonado'),
    ]

    operations = [
        migrations.AddField(
            model_name='abonometa',
            name='fuente',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='abonos',
                to='Gestor_LogisticaApp.fuentepresupuesto',
            ),
        ),
    ]
