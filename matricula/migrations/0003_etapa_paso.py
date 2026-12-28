from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("matricula", "0002_admision_y_nominas"),
    ]

    operations = [
        migrations.AddField(
            model_name="etapa",
            name="paso",
            field=models.CharField(
                blank=True,
                choices=[
                    ("cupos", "Cupos"),
                    ("postulacion", "Postulación"),
                    ("matricula", "Matrícula"),
                    ("anotate", "Anótate en la Lista"),
                    ("retorno", "Retorno de pendientes"),
                ],
                help_text="Dónde va en la línea de tiempo. Vacío si solo aparece en el calendario.",
                max_length=12,
            ),
        ),
    ]
