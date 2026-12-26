from django.core.validators import MinValueValidator
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('Gestor_LogisticaApp', '0021_metapresupuesto_fuentepresupuesto'),
    ]

    operations = [
        migrations.RenameField(
            model_name='metapresupuesto',
            old_name='valor_abonado',
            new_name='abono_inicial',
        ),
        migrations.CreateModel(
            name='AbonoMeta',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('monto', models.DecimalField(decimal_places=2, max_digits=14, validators=[MinValueValidator(0)])),
                ('fecha', models.DateField()),
                ('nota', models.CharField(blank=True, max_length=255)),
                ('presupuesto', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='abonos', to='Gestor_LogisticaApp.metapresupuesto')),
            ],
            options={
                'ordering': ['-fecha', '-id'],
            },
        ),
    ]
