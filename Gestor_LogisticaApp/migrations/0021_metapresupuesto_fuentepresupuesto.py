from django.core.validators import MinValueValidator
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('Gestor_LogisticaApp', '0020_eventocalendario'),
    ]

    operations = [
        migrations.CreateModel(
            name='MetaPresupuesto',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=255)),
                ('valor_objetivo', models.DecimalField(decimal_places=2, max_digits=14, validators=[MinValueValidator(0)])),
                ('valor_abonado', models.DecimalField(decimal_places=2, default=0, max_digits=14, validators=[MinValueValidator(0)])),
                ('creado', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['-creado', '-id'],
            },
        ),
        migrations.CreateModel(
            name='FuentePresupuesto',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('origen', models.CharField(max_length=120)),
                ('valor_presupuestado', models.DecimalField(decimal_places=2, max_digits=14, validators=[MinValueValidator(0)])),
                ('valor_conseguido', models.DecimalField(decimal_places=2, max_digits=14, validators=[MinValueValidator(0)])),
                ('destino', models.CharField(blank=True, max_length=120)),
                ('presupuesto', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='fuentes', to='Gestor_LogisticaApp.metapresupuesto')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
    ]
