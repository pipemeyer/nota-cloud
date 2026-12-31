import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def dejar_a_admision(apps, schema_editor):
    """El seguimiento es de admisión: cambia el nombre del grupo y toma los casos del profesor jefe."""
    Group = apps.get_model("auth", "Group")
    anterior = Group.objects.filter(name="Encargado de admisión y matrícula").first()
    nuevo = Group.objects.filter(name="Encargado de admisión").first()
    if anterior and nuevo:
        # Ya existían los dos: las personas pasan al nuevo, para que nadie pierda el acceso.
        nuevo.user_set.add(*anterior.user_set.all())
        anterior.delete()
    elif anterior:
        anterior.name = "Encargado de admisión"
        anterior.save()
    apps.get_model("matricula", "Registro").objects.filter(responsable="profesor").update(responsable="admision")


class Migration(migrations.Migration):

    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
        ("matricula", "0001_inicial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="colegio",
            name="rbd",
            field=models.PositiveIntegerField(
                blank=True,
                help_text="Rol Base de Datos, sin dígito verificador. Se usa para reconocer el colegio al cargar una nómina.",
                null=True,
                unique=True,
                verbose_name="RBD",
            ),
        ),
        migrations.AlterField(
            model_name="registro",
            name="apoderado",
            field=models.CharField(blank=True, max_length=160),
        ),
        migrations.AlterField(
            model_name="registro",
            name="responsable",
            field=models.CharField(
                choices=[
                    ("admision", "Admisión"),
                    ("direccion", "Dirección"),
                    ("central", "Nivel central"),
                ],
                default="admision",
                editable=False,
                max_length=10,
            ),
        ),
        migrations.CreateModel(
            name="Carga",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("fecha", models.DateTimeField(auto_now_add=True)),
                ("anio", models.PositiveSmallIntegerField(verbose_name="año")),
                ("colegios", models.TextField()),
                (
                    "personas",
                    models.PositiveIntegerField(verbose_name="estudiantes incluidos"),
                ),
                (
                    "usuario",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "verbose_name": "carga de nómina",
                "verbose_name_plural": "cargas de nóminas",
                "ordering": ["-fecha"],
                "abstract": False,
            },
        ),
        migrations.RunPython(dejar_a_admision, migrations.RunPython.noop),
    ]
