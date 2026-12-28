from datetime import timedelta
from io import BytesIO, StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import ValidationError
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook

from .models import Colegio, Curso, Descarga, Etapa, Gestion, Registro
from .permisos import asegurar_roles

T, V, E = Registro.Tipo, Registro.Via, Registro.Estado


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        asegurar_roles()
        cls.norte, cls.sur = (Colegio.objects.create(nombre=n) for n in ("Norte", "Sur"))
        cls.curso = Curso.objects.create(colegio=cls.norte, anio=2027, nivel=3, letra="A", vacantes=4)
        cls.curso_sur = Curso.objects.create(colegio=cls.sur, anio=2027, nivel=3, letra="A")
        cls.encargado = cls.cuenta("encargado", "Encargado de admisión y matrícula", cls.norte)
        cls.direccion = cls.cuenta("direccion", "Dirección de colegio", cls.norte)
        cls.central = cls.cuenta("central", "Matrícula nivel central")
        cls.antiguo = cls.registro("Antiguo Uno", T.CONTINUIDAD, V.VIGENTE)
        cls.sae = cls.registro("Asignado Dos", T.NUEVO, V.SAE)
        cls.interesado = cls.registro("Interesado Tres", T.NUEVO, V.WEB)
        cls.ajeno = cls.registro("Ajeno Cuatro", T.CONTINUIDAD, V.VIGENTE, cls.curso_sur)

    @staticmethod
    def cuenta(nombre, grupo, *colegios):
        cuenta = get_user_model().objects.create_user(nombre, password="x")
        cuenta.groups.add(Group.objects.get(name=grupo))
        cuenta.colegios.set(colegios)
        return cuenta

    @classmethod
    def registro(cls, estudiante, tipo, via, curso=None):
        return Registro.objects.create(
            estudiante=estudiante, tipo=tipo, via=via, curso=curso or cls.curso,
            apoderado="Apoderado Ficticio", correo="a@ejemplo.invalid",
        )

    def anotar(self, registro, estado, usuario=None, **extra):
        hoy = timezone.localdate()
        datos = {
            "fecha": hoy, "medio": "telefono", "nota": "Conversado", "proxima_accion": "Volver a llamar",
            "compromiso": hoy, "respaldo": "MAT-1", **extra,
        }
        return registro.anotar(usuario=usuario or self.direccion, estado=estado, **datos)


class SeguimientoTests(Base):
    def test_anotar_cambia_el_estado_y_deja_historial(self):
        self.anotar(self.antiguo, E.INDECISION, self.encargado, proxima_accion="Agendar entrevista")
        self.antiguo.refresh_from_db()
        self.assertEqual((self.antiguo.estado, self.antiguo.proxima_accion), (E.INDECISION, "Agendar entrevista"))
        self.assertEqual(self.antiguo.gestiones.get().usuario, self.encargado)

    def test_si_no_sigue_exige_destino_y_causa(self):
        with self.assertRaises(ValidationError):
            self.anotar(self.antiguo, E.NO_CONTINUA, destino="otro_colegio")
        self.assertFalse(Gestion.objects.exists())
        self.anotar(self.antiguo, E.NO_CONTINUA, destino="examenes_libres", causa="modalidad")
        # Si la familia cambia de opinión, el motivo deja de contar.
        self.anotar(self.antiguo, E.RESERVA)
        self.assertEqual((self.antiguo.destino, self.antiguo.causa), ("", ""))

    def test_abierto_exige_proxima_accion_con_fecha_y_matricula_exige_respaldo(self):
        ayer = timezone.localdate() - timedelta(days=1)
        for estado, extra in (
            (E.RESERVA, {"proxima_accion": ""}), (E.RESERVA, {"compromiso": None}), (E.RESERVA, {"compromiso": ayer}),
            (E.RENOVADO, {"respaldo": " "}),
        ):
            with self.subTest(estado=estado, extra=extra), self.assertRaises(ValidationError):
                self.anotar(self.antiguo, estado, **extra)
        self.anotar(self.antiguo, E.RENOVADO, respaldo="MAT-7")
        self.assertEqual((self.antiguo.respaldo, self.antiguo.fecha_matricula), ("MAT-7", timezone.localdate()))
        self.assertIsNone(self.antiguo.compromiso)

    def test_solo_direccion_cierra_y_los_demas_lo_solicitan(self):
        motivo = {"destino": "otro_colegio", "causa": "domicilio"}
        with self.assertRaises(ValidationError):
            self.anotar(self.antiguo, E.NO_CONTINUA, self.encargado, **motivo)
        self.anotar(self.antiguo, E.CIERRE_SOLICITADO, self.encargado, **motivo)
        self.assertEqual(self.antiguo.responsable, Registro.Responsable.DIRECCION)
        self.assertFalse(self.antiguo.esta_cerrado)  # sigue pendiente hasta que se valide
        self.anotar(self.antiguo, E.NO_CONTINUA, self.direccion, **motivo)
        self.assertTrue(self.antiguo.se_fue)

    def test_deriva_caso_borde_y_segunda_indecision(self):
        self.anotar(self.antiguo, E.INDECISION, self.encargado, responsable="admision")
        self.assertEqual(self.antiguo.responsable, "admision")
        self.anotar(self.antiguo, E.INDECISION, self.encargado, responsable="admision")
        self.assertEqual(self.antiguo.responsable, "direccion")
        self.anotar(self.antiguo, E.RESERVA, self.direccion, responsable="admision")  # Dirección lo devuelve
        self.assertEqual(self.antiguo.responsable, "admision")
        self.anotar(self.sae, E.CASO_BORDE, self.encargado, responsable="admision")
        self.assertEqual(self.sae.responsable, "direccion")

    def test_estado_de_otro_tipo_fecha_futura_y_nota_vacia_no_se_aceptan(self):
        for estado, extra in (
            (E.MATRICULADO, {}), (E.INDECISION, {"fecha": timezone.localdate() + timedelta(days=1)}), (E.INDECISION, {"nota": " "}),
        ):
            with self.subTest(estado=estado, extra=extra), self.assertRaises(ValidationError):
                self.anotar(self.antiguo, estado, **extra)

    def test_solo_se_retira_quien_estaba_matriculado(self):
        motivo = {"destino": "otro_colegio", "causa": "domicilio"}
        with self.assertRaises(ValidationError):
            self.anotar(self.antiguo, E.RETIRADO, **motivo)
        self.anotar(self.antiguo, E.RENOVADO, respaldo="MAT-7")
        self.anotar(self.antiguo, E.RETIRADO, **motivo)
        self.assertEqual((self.antiguo.respaldo, self.antiguo.fecha_matricula), ("MAT-7", timezone.localdate()))

    def test_el_historial_conserva_folio_y_motivo_aunque_el_caso_se_reabra(self):
        self.anotar(self.antiguo, E.RENOVADO, respaldo="MAT-7")
        self.anotar(self.antiguo, E.NO_CONTINUA, destino="otro_colegio", causa="domicilio")
        self.anotar(self.antiguo, E.RESERVA)
        self.assertEqual(
            [g.detalle for g in self.antiguo.gestiones.all()],
            ["", "Otro colegio: cambio de domicilio", "Respaldo: MAT-7"],
        )

    def test_via_y_tipo_deben_calzar(self):
        self.sae.via = V.VIGENTE
        with self.assertRaises(ValidationError):
            self.sae.full_clean()


class AccesoTests(Base):
    def test_cada_quien_ve_solo_sus_colegios(self):
        self.client.force_login(self.encargado)
        self.assertNotContains(self.client.get(reverse("matricula:registros")), "Ajeno Cuatro")
        cursos = self.client.get(reverse("matricula:tablas"), {"colegio": self.sur.pk}).context["cursos"]
        self.assertEqual([c.colegio for c in cursos], [self.norte])
        # Pedir el otro colegio por la dirección tampoco lo muestra.
        self.assertNotContains(
            self.client.get(reverse("matricula:registros"), {"colegio": self.sur.pk}), "Ajeno Cuatro",
        )
        for ruta in ("registro_detalle", "registro_editar"):
            self.assertEqual(self.client.get(reverse(f"matricula:{ruta}", args=[self.ajeno.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("matricula:vacantes", args=[self.curso_sur.pk])).status_code, 404)
        self.client.force_login(self.central)
        self.assertContains(self.client.get(reverse("matricula:registros")), "Ajeno Cuatro")

    def test_no_se_ingresa_ni_se_mueve_a_un_colegio_ajeno(self):
        self.client.force_login(self.encargado)
        datos = {"tipo": "nuevo", "via": "web", "curso": self.curso_sur.pk, "estudiante": "X", "apoderado": "Y", "telefono": "1"}
        self.assertEqual(self.client.post(reverse("matricula:registro_nuevo"), datos).status_code, 200)
        self.assertEqual(self.client.post(reverse("matricula:registro_editar", args=[self.sae.pk]), datos).status_code, 200)
        self.assertFalse(Registro.objects.filter(estudiante="X").exists())

    def test_central_da_seguimiento_pero_no_edita_ni_cierra(self):
        self.client.force_login(self.central)
        self.assertEqual(self.client.get(reverse("matricula:registro_nuevo")).status_code, 403)
        self.assertEqual(self.client.get(reverse("matricula:registro_editar", args=[self.antiguo.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("matricula:vacantes", args=[self.curso.pk])).status_code, 403)
        hoy = timezone.localdate()
        datos = {"fecha": hoy, "medio": "telefono", "nota": "n", "proxima_accion": "Llamar", "compromiso": hoy}
        cierre = {**datos, "estado": "no_continua", "destino": "otro_colegio", "causa": "domicilio"}
        self.assertEqual(self.client.post(self.antiguo.get_absolute_url(), cierre).status_code, 200)
        self.assertFalse(Gestion.objects.exists())
        self.client.post(self.antiguo.get_absolute_url(), {**datos, "estado": "reserva"})
        self.assertEqual(Gestion.objects.get().usuario, self.central)

    def test_solo_ver_no_permite_anotar(self):
        consulta = get_user_model().objects.create_user("consulta", password="x")
        consulta.user_permissions.add(Permission.objects.get(codename="view_registro"))
        consulta.colegios.add(self.norte)
        self.client.force_login(consulta)
        self.assertNotContains(self.client.get(self.antiguo.get_absolute_url()), "Guardar contacto")
        self.assertEqual(self.client.post(self.antiguo.get_absolute_url(), {}).status_code, 403)

    def test_caso_borde_lo_leen_direccion_y_quien_lo_anoto(self):
        self.anotar(self.antiguo, E.CASO_BORDE, self.encargado, nota="Detalle delicado")
        for cuenta, lo_lee in ((self.encargado, True), (self.direccion, True), (self.central, False)):
            self.client.force_login(cuenta)
            contenido = self.client.get(self.antiguo.get_absolute_url()).content.decode()
            self.assertEqual("Detalle delicado" in contenido, lo_lee, cuenta)

    def test_sin_permiso_no_entra(self):
        self.client.force_login(get_user_model().objects.create_user("otra", password="x"))
        for ruta in ("resumen", "registros", "tablas"):
            self.assertEqual(self.client.get(reverse(f"matricula:{ruta}")).status_code, 403)
        self.assertEqual(self.client.post(reverse("matricula:descargar")).status_code, 403)
        self.assertNotContains(self.client.get(reverse("inicio"), follow=True), "Registro y seguimiento")

    def test_inicio_lleva_a_matricula(self):
        self.client.force_login(self.encargado)
        respuesta = self.client.get(reverse("inicio"), follow=True)
        self.assertRedirects(respuesta, reverse("matricula:resumen"))
        self.assertNotContains(respuesta, "Privacidad de datos")


class PantallasTests(Base):
    def setUp(self):
        self.client.force_login(self.encargado)

    def test_resumen_cuenta_por_curso(self):
        self.anotar(self.sae, E.MATRICULADO)
        contexto = self.client.get(reverse("matricula:resumen")).context
        curso = self.client.get(reverse("matricula:tablas")).context["cursos"][0]
        self.assertEqual((curso.matriculados, curso.pendientes, curso.en_captacion), (1, 1, 1))
        self.assertEqual((contexto["totales"]["antiguos"], contexto["totales"]["sae"]), (1, 0))
        self.assertEqual(contexto["totales"]["sin_consultas"], 2)

    def test_planilla_por_nivel_separa_situaciones_y_compara_con_el_ano_anterior(self):
        Curso.objects.create(colegio=self.norte, anio=2026, nivel=3, letra="A", matricula_total=5)
        self.anotar(self.antiguo, E.RESERVA)
        self.anotar(self.sae, E.DESISTIO, destino="otro_colegio", causa="distancia")
        self.anotar(self.interesado, E.MATRICULADO)
        fila, = self.client.get(reverse("matricula:tablas")).context["niveles"]
        cifras = {c: fila[c] for c in ("potenciales", "matriculados", "pendientes", "no_siguen", "avance", "diferencia")}
        self.assertEqual(cifras, {
            "potenciales": 3, "matriculados": 1, "pendientes": 1, "no_siguen": 1, "avance": 33, "diferencia": -4,
        })
        self.assertEqual(fila["clases_antiguos"], [1, 1, 0, 0, 0])

    def test_vencidos_y_derivados(self):
        ayer = timezone.localdate() - timedelta(days=1)
        self.anotar(self.antiguo, E.RESERVA, fecha=ayer, compromiso=ayer)
        self.anotar(self.sae, E.CASO_BORDE, self.encargado)
        url = reverse("matricula:registros")

        def lista(**filtro):
            return [r.estudiante for r in self.client.get(url, filtro).context["registros"]]

        self.assertEqual(lista(vencidos="1"), ["Antiguo Uno"])
        self.assertEqual(lista(situacion="direccion"), ["Asignado Dos"])

    def test_motivos_separan_salidas_de_sae_y_filtran_destino(self):
        self.anotar(self.antiguo, E.NO_CONTINUA, destino="examenes_libres", causa="modalidad")
        self.anotar(self.sae, E.DESISTIO, destino="otro_colegio", causa="distancia")
        url = reverse("matricula:resumen")

        def causas(**filtro):
            return [c["nombre"] for c in self.client.get(url, filtro).context["causas"]]

        self.assertEqual(causas(), ["Necesita otra modalidad de estudio"])
        self.assertEqual(causas(grupo="sae"), ["Distancia o transporte"])
        self.assertEqual(causas(destino="otro_colegio"), [])
        # Quien nunca llegó a matricularse no cuenta como salida.
        self.assertEqual([s["total"] for s in self.client.get(url).context["salidas"]], [1])

    def test_parametros_invalidos_no_rompen(self):
        for ruta in ("resumen", "registros", "tablas"):
            basura = {"anio": "x", "colegio": "²", "curso": "9" * 30, "situacion": "x", "destino": "x"}
            self.assertEqual(self.client.get(reverse(f"matricula:{ruta}"), basura).status_code, 200)

    def test_lista_pone_primero_a_quien_nadie_contacto(self):
        self.anotar(self.antiguo, E.INDECISION, fecha=timezone.localdate() - timedelta(days=9))
        self.anotar(self.sae, E.CONTACTADO)
        orden = [r.estudiante for r in self.client.get(reverse("matricula:registros")).context["registros"]]
        self.assertEqual(orden, ["Interesado Tres", "Antiguo Uno", "Asignado Dos"])

    def test_agregar_corregir_y_anotar_desde_la_pantalla(self):
        datos = {
            "tipo": "nuevo", "via": "anotate", "curso": self.curso.pk,
            "estudiante": "Nueva Cinco", "apoderado": "Apoderada Cinco",
        }
        self.assertContains(self.client.post(reverse("matricula:registro_nuevo"), datos), "al menos un teléfono")
        datos.update(telefono="123", rut="99.000.001-k")
        self.client.post(reverse("matricula:registro_nuevo"), datos)
        registro = Registro.objects.get(estudiante="Nueva Cinco")
        self.assertEqual((registro.actualizado_por, registro.rut), (self.encargado, "99000001-K"))
        self.assertContains(self.client.post(reverse("matricula:registro_nuevo"), datos), "ya está en el registro")

        self.client.post(registro.get_absolute_url(), {
            "fecha": timezone.localdate(), "medio": "telefono", "nota": "Llamada", "estado": "visita",
            "proxima_accion": "Recibirla", "compromiso": timezone.localdate(), "responsable": "admision",
        })
        self.client.post(reverse("matricula:registro_editar", args=[registro.pk]), {**datos, "telefono": "456"})
        registro.refresh_from_db()
        self.assertEqual((registro.telefono, registro.estado, registro.proxima_accion), ("456", E.VISITA, "Recibirla"))

    def test_cupo_y_vacantes(self):
        self.client.post(reverse("matricula:vacantes", args=[self.curso.pk]), {"cupo": "2", "vacantes": "0"})
        self.curso.refresh_from_db()
        self.assertEqual((self.curso.vacantes, self.curso.vacantes_fecha), (0, timezone.localdate()))
        # Corregir solo el cupo no cambia la fecha de las vacantes; confirmar el mismo número, sí.
        ayer = timezone.localdate() - timedelta(days=1)
        Curso.objects.filter(pk=self.curso.pk).update(vacantes_fecha=ayer, cupo=3)
        for fecha in (ayer, timezone.localdate()):
            self.client.post(reverse("matricula:vacantes", args=[self.curso.pk]), {"cupo": "2", "vacantes": "0"})
            self.curso.refresh_from_db()
            self.assertEqual(self.curso.vacantes_fecha, fecha)
        self.anotar(self.sae, E.MATRICULADO)
        curso, = self.client.get(reverse("matricula:tablas")).context["cursos"]
        self.assertEqual((curso.cupo, curso.ocupacion), (2, 50))


class RedTests(Base):
    def test_central_compara_colegios_y_cada_colegio_ve_solo_lo_suyo(self):
        Colegio.objects.create(nombre="Vacío")
        self.anotar(self.antiguo, E.RENOVADO)
        url = reverse("matricula:resumen")
        self.client.force_login(self.central)
        red = self.client.get(url).context["red"]
        self.assertEqual([(f["colegio"].nombre, f["avance"]) for f in red], [("Vacío", None), ("Sur", 0), ("Norte", 50)])
        self.assertEqual(red[2]["ocupacion"], 2)  # 1 de 45
        self.assertIsNone(self.client.get(url, {"colegio": self.norte.pk}).context["red"])
        self.client.force_login(self.encargado)
        respuesta = self.client.get(url)
        self.assertIsNone(respuesta.context["red"])
        self.assertNotContains(respuesta, "Sur")

    def test_registro_se_ve_por_paginas_y_conserva_el_filtro(self):
        Registro.objects.bulk_create(
            Registro(estudiante=f"E{n}", apoderado="A", tipo=T.NUEVO, via=V.WEB, curso=self.curso) for n in range(120)
        )
        self.client.force_login(self.encargado)
        respuesta = self.client.get(reverse("matricula:registros"), {"situacion": "captacion"})
        self.assertEqual(respuesta.context["registros"].paginator.count, 121)
        self.assertContains(respuesta, "situacion=captacion")
        self.assertContains(respuesta, "pagina=2")


class EtapaTests(Base):
    def etapa(self, nombre, desde, hasta, anio=2027):
        hoy = timezone.localdate()
        return Etapa.objects.create(
            anio=anio, nombre=nombre, desde=hoy + timedelta(days=desde), que_hacer=f"Hacer {nombre}",
            hasta=None if hasta is None else hoy + timedelta(days=hasta),
        )

    def test_muestra_las_etapas_en_curso_y_la_proxima(self):
        self.etapa("Terminada", -9, -1)
        self.etapa("Termina ahora", -5, 0)
        self.etapa("Abierta", -3, None)
        self.etapa("Lejana", 20, 30)
        self.etapa("Cercana", 1, 5)
        self.etapa("De otro año", 0, 5, anio=2026)
        situacion = Etapa.situacion(2027)
        self.assertEqual([e.nombre for e in situacion["actuales"]], ["Termina ahora", "Abierta"])
        self.assertEqual(situacion["proxima"].nombre, "Cercana")
        self.client.force_login(self.encargado)
        for ruta in ("resumen", "registros"):
            respuesta = self.client.get(reverse(f"matricula:{ruta}"))
            for texto in ("Termina hoy", "sin fecha de término", "Hacer Abierta", "mañana"):
                self.assertContains(respuesta, texto)

    def test_entre_etapas_y_sin_calendario(self):
        self.client.force_login(self.encargado)
        url = reverse("matricula:resumen")
        self.assertNotContains(self.client.get(url), "En qué etapa estamos")
        self.etapa("Futura", 4, 5)
        self.assertContains(self.client.get(url), "Hoy no hay una etapa en curso")

    def test_no_termina_antes_de_empezar(self):
        with self.assertRaises(ValidationError):
            self.etapa("Al revés", 5, 1).full_clean()


class PlanillaTests(Base):
    def bajar(self, cuenta, **datos):
        self.client.force_login(cuenta)
        respuesta = self.client.post(reverse("matricula:descargar"), datos)
        return load_workbook(BytesIO(respuesta.content))

    def test_trae_las_cuatro_partes_y_deja_registro(self):
        self.anotar(self.antiguo, E.INDECISION, nota="=1+1")
        libro = self.bajar(self.encargado)
        self.assertEqual(
            libro.sheetnames, ["Estado por curso", "Antiguos sin renovar", "SAE sin formalizar", "Gestiones y motivos"],
        )
        self.assertEqual([c.value for c in libro["Estado por curso"][2]][:5], ["Norte", "1° básico A", 2, 0, 2])
        self.assertEqual(libro["Antiguos sin renovar"]["C2"].value, "Antiguo Uno")
        self.assertEqual(libro["SAE sin formalizar"]["C2"].value, "Asignado Dos")
        nota = libro["Gestiones y motivos"]["J2"]
        self.assertEqual((nota.value, nota.data_type), ("=1+1", "s"))  # texto, no fórmula
        descarga = Descarga.objects.get()
        self.assertEqual((descarga.usuario, descarga.personas, descarga.colegios), (self.encargado, 2, "Norte"))

    def test_no_incluye_otros_colegios(self):
        libro = self.bajar(self.encargado, colegio=self.sur.pk)
        self.assertEqual({f[0].value for f in libro["Antiguos sin renovar"].iter_rows(min_row=2)}, {"Norte"})
        libro = self.bajar(self.central)
        self.assertEqual({f[0].value for f in libro["Antiguos sin renovar"].iter_rows(min_row=2)}, {"Norte", "Sur"})

    def test_no_lleva_lo_conversado_en_un_caso_borde(self):
        self.anotar(self.antiguo, E.CASO_BORDE, nota="Detalle delicado")
        self.assertEqual(self.bajar(self.direccion)["Gestiones y motivos"]["J2"].value, "Antecedente restringido")

    def test_solo_por_post(self):
        self.client.force_login(self.encargado)
        self.assertEqual(self.client.get(reverse("matricula:descargar")).status_code, 405)


class CargaFicticiaTests(TestCase):
    def test_carga_y_recarga(self):
        call_command("cargar_matricula_ficticia", usuarios_demo=True, stdout=StringIO())
        total = Registro.objects.count()
        call_command("cargar_matricula_ficticia", borrar=True, usuarios_demo=True, stdout=StringIO())
        self.assertEqual(Registro.objects.count(), total)
        self.assertEqual(get_user_model().objects.get(username="demo.matricula").colegios.count(), 1)

    @override_settings(BRAND={"name": "x", "installation": "cliente", "primary_color": "", "logo_url": ""})
    def test_no_corre_en_un_cliente(self):
        with self.assertRaises(CommandError):
            call_command("cargar_matricula_ficticia", borrar=True)

    @override_settings(BRAND={"name": "x", "installation": "demo", "primary_color": "", "logo_url": ""})
    @patch.dict("os.environ", {"NOTA_DEMO_CLAVE": ""})
    def test_en_la_demo_no_muestra_claves_al_azar(self):
        with self.assertRaises(CommandError):
            call_command("cargar_matricula_ficticia", usuarios_demo=True)


class RolesTests(TestCase):
    def test_si_falta_un_permiso_no_queda_un_grupo_a_medias(self):
        with patch.dict("matricula.permisos.ROLES_POR_DEFECTO", {"Roto": ["no_existe"]}, clear=True):
            with self.assertRaises(RuntimeError):
                asegurar_roles()
        self.assertFalse(Group.objects.filter(name="Roto").exists())
