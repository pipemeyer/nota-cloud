from importlib import import_module
from datetime import date, timedelta
from io import BytesIO, StringIO
from unittest.mock import patch

from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import ValidationError
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from openpyxl import Workbook, load_workbook

from avisos.models import Aviso

from . import nomina
from .avisos import avisar_reporte_semanal
from .models import Carga, Colegio, Curso, Descarga, Etapa, Gestion, Registro, proximo_dia_habil
from .permisos import asegurar_roles

T, V, E = Registro.Tipo, Registro.Via, Registro.Estado


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        asegurar_roles()
        cls.norte, cls.sur = (Colegio.objects.create(nombre=n) for n in ("Norte", "Sur"))
        cls.curso = Curso.objects.create(colegio=cls.norte, anio=2027, nivel=3, letra="A", vacantes=4)
        cls.curso_sur = Curso.objects.create(colegio=cls.sur, anio=2027, nivel=3, letra="A")
        cls.encargado = cls.cuenta("encargado", "Encargado de admisión", cls.norte)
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
        for ruta in ("resumen", "registros", "tablas", "trabajo", "reporte"):
            self.assertEqual(self.client.get(reverse(f"matricula:{ruta}")).status_code, 403)
        self.assertEqual(self.client.post(reverse("matricula:descargar")).status_code, 403)
        self.assertNotContains(self.client.get(reverse("inicio"), follow=True), "Registro y seguimiento")

    def test_inicio_lleva_a_matricula(self):
        self.client.force_login(self.encargado)
        respuesta = self.client.get(reverse("inicio"), follow=True)
        self.assertRedirects(respuesta, reverse("matricula:trabajo"))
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

        self.assertEqual(lista(alerta="atrasada"), ["Antiguo Uno"])
        self.assertEqual(lista(situacion="direccion"), ["Asignado Dos"])

    def test_cada_caso_tiene_una_sola_alerta_y_se_filtra_por_ella(self):
        ayer = timezone.localdate() - timedelta(days=1)
        vencido_sin_gestion = self.registro("Nadie Llamo", T.NUEVO, V.WEB)
        Registro.objects.filter(pk=vencido_sin_gestion.pk).update(compromiso=ayer)
        self.anotar(self.antiguo, E.RENOVADO)
        self.anotar(self.sae, E.CONTACTADO, fecha=ayer, compromiso=ayer)
        for _ in range(2):
            self.anotar(self.interesado, E.VISITA)
        self.anotar(self.registro("Se Fue", T.NUEVO, V.WEB), E.DESISTIO, destino="otro_colegio", causa="distancia")
        esperado = {
            "sin_atender": ["Nadie Llamo"], "atrasada": ["Asignado Dos"], "en_gestion": ["Interesado Tres"],
            "efectiva": ["Antiguo Uno"], "no_sigue": ["Se Fue"],
        }
        url = reverse("matricula:registros")
        for alerta, nombres in esperado.items():
            respuesta = self.client.get(url, {"alerta": alerta})
            self.assertEqual([r.estudiante for r in respuesta.context["registros"]], nombres)
            self.assertEqual([r.alerta for r in respuesta.context["registros"]], [alerta])
            # Las cantidades no cambian al elegir una alerta.
            self.assertEqual([n for _, _, n in respuesta.context["alertas"]], [1, 1, 1, 1, 1])
        self.assertContains(self.client.get(self.sae.get_absolute_url()), "Atrasada")

    def test_filtra_por_estado_nivel_y_tipo(self):
        media = Curso.objects.create(colegio=self.norte, anio=2027, nivel=11, letra="A")
        self.registro("De Media", T.NUEVO, V.WEB, media)
        self.anotar(self.sae, E.VISITA, compromiso=timezone.localdate() + timedelta(days=3))

        def nombres(vista="registros", clave="registros", **filtro):
            contexto = self.client.get(reverse(f"matricula:{vista}"), filtro).context[clave]
            return sorted(r.estudiante if clave == "registros" else r[0].estudiante for r in contexto)

        self.assertEqual(nombres(estado="visita"), ["Asignado Dos"])
        self.assertEqual(nombres(nivel="media"), ["De Media"])
        self.assertEqual(nombres(nivel="3", situacion="nuevos"), ["Asignado Dos", "Interesado Tres"])
        self.assertEqual(nombres(situacion="antiguos"), ["Antiguo Uno"])
        self.assertEqual(len(nombres(estado="inventado", nivel="99", alerta="otra")), 4)
        self.assertEqual(nombres("trabajo", "casos", nivel="media"), ["De Media"])
        self.assertEqual(nombres("trabajo", "casos", estado="visita"), ["Asignado Dos"])

    def test_resumen_dice_cuantos_nuevos_terminaron_en_matricula(self):
        self.anotar(self.sae, E.MATRICULADO)
        self.anotar(self.interesado, E.DESISTIO, destino="otro_colegio", causa="distancia")
        self.registro("Otro Web", T.NUEVO, V.WEB)
        vias = {v["nombre"]: v for v in self.client.get(reverse("matricula:resumen")).context["vias"]}
        self.assertEqual(vias["Asignación SAE"]["porcentaje"], 100)
        web = vias["Formulario web"]
        self.assertEqual((web["total"], web["efectivas"], web["en_gestion"], web["no_siguen"]), (2, 0, 1, 1))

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
    def etapa(self, nombre, desde, hasta, paso="", anio=2027):
        hoy = timezone.localdate()
        return Etapa.objects.create(
            anio=anio, nombre=nombre, paso=paso, desde=hoy + timedelta(days=desde), que_hacer=f"Hacer {nombre}",
            hasta=None if hasta is None else hoy + timedelta(days=hasta),
        )

    def test_etapa_actual_plazo_y_pasos(self):
        self.etapa("Postular", -9, -1, "postulacion")
        self.etapa("Anotarse", -3, None, "anotate")
        self.etapa("Matricular", -5, 4, "matricula")
        self.etapa("Interna", -5, 1)
        self.etapa("Volver", 20, 30, "retorno")
        self.etapa("De otro año", 0, 0, "cupos", anio=2026)
        situacion = Etapa.situacion(2027)
        self.assertEqual(situacion["actual"].nombre, "Matricular")  # la que tiene término manda sobre la abierta
        self.assertEqual((situacion["plazo"]["etapa"].nombre, situacion["plazo"]["dias"]), ("Interna", 1))
        self.assertEqual([p["clase"] for p in situacion["pasos"]], ["lista", "actual", "", ""])
        self.client.force_login(self.encargado)
        respuesta = self.client.get(reverse("matricula:resumen"))
        for texto in ("Hacer Matricular", "Mañana", "Termina: Interna", "situacion=sae", "Ver calendario"):
            self.assertContains(respuesta, texto)
        self.assertContains(self.client.get(reverse("matricula:registros")), "Etapa actual")

    def test_entre_etapas_y_sin_calendario(self):
        self.client.force_login(self.encargado)
        url = reverse("matricula:resumen")
        self.assertNotContains(self.client.get(url), "Etapa actual")
        self.etapa("Futura", 4, 5, "matricula")
        respuesta = self.client.get(url)
        self.assertContains(respuesta, "Entre etapas")
        self.assertContains(respuesta, "Empieza: Futura")

    def test_no_termina_antes_de_empezar(self):
        with self.assertRaises(ValidationError):
            self.etapa("Al revés", 5, 1).full_clean()


class GraficosTests(Base):
    def test_compara_con_el_anio_anterior(self):
        for anio, total in ((2025, 5), (2026, 3)):
            Curso.objects.create(colegio=self.norte, anio=anio, nivel=3, letra="A", matricula_total=total)
        self.anotar(self.antiguo, E.RENOVADO)
        self.client.force_login(self.encargado)
        contexto = self.client.get(reverse("matricula:resumen")).context
        self.assertEqual([(a["anio"], a["total"]) for a in contexto["por_anio"]], [(2025, 5), (2026, 3), (2027, 1)])
        self.assertEqual(contexto["por_anio"][2]["cambio"], {"texto": "▼ −2", "clase": "negativo"})
        self.assertEqual([(d["nombre"], d["texto"]) for d in contexto["diferencias"]], [("1° básico", "▼ −2")])
        self.assertEqual(contexto["ocupacion_detalle"][0]["porcentaje"], 2)
        self.assertEqual({s["nombre"]: s["n"] for s in contexto["situaciones"]}, {"Por contactar": 1})
        self.assertEqual({v["nombre"]: v["total"] for v in contexto["vias"]}, {"Asignación SAE": 1, "Formulario web": 1})

    def test_en_las_salidas_lo_malo_es_que_suban(self):
        anterior = Curso.objects.create(colegio=self.norte, anio=2026, nivel=3, letra="A")
        motivo = {"destino": "otro_colegio", "causa": "domicilio"}
        self.anotar(self.registro("Se Fue", T.CONTINUIDAD, V.VIGENTE, anterior), E.NO_CONTINUA, **motivo)
        for r in (self.antiguo, self.registro("Otro", T.CONTINUIDAD, V.VIGENTE)):
            self.anotar(r, E.NO_CONTINUA, **motivo)
        self.client.force_login(self.encargado)
        salidas = self.client.get(reverse("matricula:resumen")).context["salidas"]
        self.assertEqual(salidas[1]["cambio"], {"texto": "▲ +1", "clase": "negativo"})


class TrabajoTests(Base):
    def setUp(self):
        self.url = reverse("matricula:trabajo")
        self.hoy = timezone.localdate()
        self.client.force_login(self.encargado)

    def ver(self, **filtros):
        return self.client.get(self.url, filtros)

    def nombres(self, respuesta):
        return [r.estudiante for r, _, _ in respuesta.context["casos"]]

    def test_colas_del_dia(self):
        ayer = self.hoy - timedelta(days=1)
        self.anotar(self.antiguo, E.CONTACTADO, self.encargado, fecha=ayer, compromiso=ayer)
        self.anotar(self.sae, E.CONTACTADO, self.encargado)
        futuro = self.registro("Futuro Cinco", T.NUEVO, V.WEB)
        self.anotar(futuro, E.VISITA, self.encargado, compromiso=self.hoy + timedelta(days=3))
        respuesta = self.ver()
        self.assertEqual(self.nombres(respuesta), ["Antiguo Uno", "Asignado Dos", "Interesado Tres"])
        self.assertEqual([n for _, _, n in respuesta.context["colas"]], [1, 1, 1])
        self.assertEqual((respuesta.context["proximas"], respuesta.context["hechas_hoy"]), (1, 2))
        self.assertEqual(self.nombres(self.ver(cola="hoy")), ["Asignado Dos"])
        self.assertEqual(self.nombres(self.ver(cola="sin_contactar")), ["Interesado Tres"])

    def test_cada_uno_parte_por_lo_suyo(self):
        self.anotar(self.sae, E.CASO_BORDE, self.encargado, nota="Detalle delicado")
        self.assertNotIn("Asignado Dos", self.nombres(self.ver()))
        self.client.force_login(self.direccion)
        self.assertEqual(self.nombres(self.ver()), ["Asignado Dos"])
        self.client.force_login(self.central)
        respuesta = self.ver()
        self.assertEqual(len(self.nombres(respuesta)), 4)
        self.assertNotContains(respuesta, "Detalle delicado")

    def test_anotar_sin_salir_de_la_lista(self):
        self.assertContains(self.ver(caso=self.sae.pk), "Anotar gestión: Asignado Dos")
        datos = {
            "fecha": self.hoy, "medio": "telefono", "nota": "Vendrá", "estado": "contactado",
            "proxima_accion": "Recibirla", "compromiso": self.hoy + timedelta(days=2), "responsable": "admision",
        }
        url = f"{self.url}?caso={self.sae.pk}&de=admision"
        self.assertContains(self.client.post(url, {**datos, "nota": ""}), "Anotar gestión: Asignado Dos")
        self.assertRedirects(self.client.post(url, datos), f"{self.url}?anio=2027&colegio=&de=admision&cola=")
        self.assertEqual(self.sae.gestiones.get().nota, "Vendrá")

    def test_avisa_que_la_fecha_vencida_se_reemplaza(self):
        ayer = self.hoy - timedelta(days=1)
        self.anotar(self.antiguo, E.CONTACTADO, self.encargado, fecha=ayer, compromiso=ayer)
        self.assertContains(self.ver(caso=self.antiguo.pk), f"Vencía el {ayer:%d-%m-%Y}. Es el próximo día hábil.")
        self.anotar(self.sae, E.CONTACTADO, self.encargado)
        self.assertNotContains(self.ver(caso=self.sae.pk), "Es el próximo día hábil.")

    def test_no_contesto_con_un_clic(self):
        self.anotar(self.antiguo, E.INDECISION, self.encargado)
        self.client.post(f"{self.url}?caso={self.antiguo.pk}", {"sin_respuesta": "1"})
        self.antiguo.refresh_from_db()
        # Sigue igual y con admisión: que no conteste no es una segunda indecisión.
        self.assertEqual((self.antiguo.estado, self.antiguo.responsable), ("indecision", "admision"))
        self.assertGreater(self.antiguo.compromiso, self.hoy)
        self.assertEqual(self.antiguo.gestiones.first().detalle, "Sin respuesta")

    def test_no_contesto_no_reabre_un_caso_cerrado(self):
        self.anotar(self.antiguo, E.RENOVADO)
        self.client.post(f"{self.url}?caso={self.antiguo.pk}", {"sin_respuesta": "1"})
        self.assertEqual(self.antiguo.gestiones.count(), 1)

    def test_no_se_anota_en_otro_colegio(self):
        respuesta = self.client.post(f"{self.url}?caso={self.ajeno.pk}", {"sin_respuesta": "1"})
        self.assertEqual((respuesta.status_code, self.ajeno.gestiones.count()), (404, 0))

    def test_proximo_dia_habil_salta_el_fin_de_semana(self):
        self.assertEqual(proximo_dia_habil(date(2027, 1, 8)), date(2027, 1, 11))
        self.assertEqual(proximo_dia_habil(date(2027, 1, 11)), date(2027, 1, 12))


class ReporteTests(Base):
    def setUp(self):
        self.url = reverse("matricula:reporte")
        self.hoy = timezone.localdate()
        antes = self.hoy - timedelta(days=20)
        self.anotar(self.antiguo, E.CONTACTADO, self.encargado, nota="Primera", fecha=antes)
        self.anotar(self.antiguo, E.RENOVADO, self.encargado, nota="Firmó")
        self.anotar(self.sae, E.CASO_BORDE, self.encargado, nota="Detalle delicado")

    def test_reune_lo_hecho_con_cada_uno_en_el_periodo(self):
        self.client.force_login(self.central)
        respuesta = self.client.get(self.url)
        self.assertEqual([(r.estudiante, len(g)) for r, g in respuesta.context["casos"]], [("Antiguo Uno", 1), ("Asignado Dos", 1)])
        self.assertEqual((respuesta.context["total"], respuesta.context["logradas"]), (2, 1))
        self.assertNotContains(respuesta, "Detalle delicado")
        self.assertNotContains(respuesta, "Primera")
        desde = (self.hoy - timedelta(days=30)).isoformat()
        self.assertContains(self.client.get(self.url, {"desde": desde}), "Primera")
        self.assertEqual(self.client.get(self.url, {"desde": "ayer"}).status_code, 200)

    def test_muestra_a_quien_no_se_ha_atendido(self):
        self.client.force_login(self.encargado)
        respuesta = self.client.get(self.url, {"mostrar": "sin"})
        self.assertEqual([r.estudiante for r, _ in respuesta.context["casos"]], ["Interesado Tres"])

    def test_excel_por_estudiante_y_por_gestion(self):
        self.client.force_login(self.encargado)
        respuesta = self.client.post(reverse("matricula:reporte_descargar"))
        libro = load_workbook(BytesIO(respuesta.content))
        self.assertEqual(libro.sheetnames, ["Por estudiante", "Gestiones"])
        self.assertEqual([f[2].value for f in libro["Por estudiante"].iter_rows(min_row=2)], ["Antiguo Uno", "Asignado Dos"])
        self.assertEqual([f[10].value for f in libro["Gestiones"].iter_rows(min_row=2)], ["Firmó", "Antecedente restringido"])
        self.assertEqual(Descarga.objects.get().personas, 2)

    def test_aviso_semanal_a_nivel_central(self):
        lunes = self.hoy - timedelta(days=self.hoy.weekday() + 7)
        self.anotar(self.interesado, E.CONTACTADO, self.encargado, fecha=lunes)
        for _ in range(2):  # repetirlo no duplica
            avisar_reporte_semanal(None)
        aviso = Aviso.objects.get()
        self.assertEqual(aviso.usuario, self.central)
        self.assertNotIn("Interesado", aviso.titulo + aviso.texto)
        self.client.force_login(self.central)
        self.assertContains(self.client.get(aviso.destino), "Interesado Tres")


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


class NominaTests(Base):
    def setUp(self):
        Colegio.objects.filter(pk=self.norte.pk).update(rbd=90001)
        Colegio.objects.filter(pk=self.sur.pk).update(rbd=90002)
        self.anio = timezone.localdate().year
        self.curso_sigue = Curso.objects.create(colegio=self.norte, anio=self.anio + 1, nivel=4, letra="A")
        self.url = reverse("matricula:nomina")
        self.client.force_login(self.encargado)

    def fila(self, run=99200001, **cambios):
        return {
            "Año": self.anio, "RBD": 90001, "Código tipo de enseñanza": 110, "Código de grado": 1,
            "Letra de curso": "A", "RUN": run, "Dígito verificador": nomina.digito_verificador(run),
            "Nombres": "Emilia", "Apellido paterno": "Rojas", "Apellido materno": f"N{run}", "Celular": 900000000,
            "Correo electrónico": "f@ejemplo.invalid", "Dirección": "Pasaje Secreto 1", "Código de etnia": 7,
            "Fecha de retiro": "01-01-1900", **cambios,
        }

    def subir(self, *filas, columnas=nomina.COLUMNAS):
        libro = Workbook()
        libro.active.append(columnas)
        for f in filas:
            libro.active.append([f.get(c) for c in columnas])
        archivo = BytesIO()
        libro.save(archivo)
        archivo.seek(0)
        archivo.name = "nomina.xlsx"
        return self.client.post(self.url, {"archivo": archivo})

    def confirmar(self, revision):
        return self.client.post(self.url, {"confirmar": revision.context["firmado"]})

    def test_digito_verificador(self):
        casos = {11111111: "1", 12345678: "5", 6: "K", 14: "0"}
        self.assertEqual({n: nomina.digito_verificador(n) for n in casos}, casos)

    def test_revisar_no_guarda_y_confirmar_si(self):
        antes = Registro.objects.count()
        revision = self.subir(self.fila(), self.fila(99200002, **{"Letra de curso": "b"}))
        self.assertEqual(Registro.objects.count(), antes)
        self.assertNotContains(revision, "Pasaje Secreto")
        self.assertContains(revision, "Se crea, con cupo de 45", count=1)
        self.confirmar(revision)
        r = Registro.objects.get(rut=f"99200001-{nomina.digito_verificador(99200001)}")
        self.assertEqual((r.curso, r.tipo, r.via, r.estado), (self.curso_sigue, T.CONTINUIDAD, V.VIGENTE, E.POR_CONTACTAR))
        self.assertEqual((r.telefono, r.correo, r.apoderado), ("900000000", "f@ejemplo.invalid", ""))
        self.assertEqual((r.responsable, r.actualizado_por), ("admision", self.encargado))
        self.assertTrue(Curso.objects.filter(colegio=self.norte, anio=self.anio + 1, nivel=4, letra="B").exists())
        carga = Carga.objects.get()
        self.assertEqual((carga.usuario, carga.personas, carga.colegios), (self.encargado, 2, "Norte"))
        for ruta in ("registros", "resumen", "tablas"):
            self.assertEqual(self.client.get(reverse(f"matricula:{ruta}")).status_code, 200)

    def test_repetir_la_carga_no_duplica(self):
        revision = self.subir(self.fila())
        self.confirmar(revision)
        self.confirmar(revision)
        self.assertEqual(Registro.objects.filter(rut__startswith="99200001").count(), 1)
        self.assertEqual(Carga.objects.count(), 1)
        self.assertEqual(self.subir(self.fila()).context["plan"]["ya_estaban"], 1)

    def test_sube_de_nivel_y_egresados_y_retirados_no_siguen(self):
        def ensenanza(tipo, grado):
            return {"Código tipo de enseñanza": tipo, "Código de grado": grado}
        revision = self.subir(
            self.fila(1, **ensenanza(10, 4)), self.fila(2, **ensenanza(10, 5)), self.fila(3, **ensenanza(110, 8)),
            self.fila(4, **ensenanza(410, 3)), self.fila(5, **ensenanza(310, 4)),
            self.fila(6, **{"Fecha de retiro": timezone.datetime(self.anio, 9, 15)}),
            self.fila(7, **{"Fecha de retiro": f"15/09/{self.anio}"}),
        )
        self.assertEqual([c.nivel for c, _ in revision.context["plan"]["nuevos"]], [2, 3, 11, 14])
        self.assertEqual((revision.context["leido"]["egresan"], revision.context["leido"]["retirados"]), (1, 2))

    def test_informa_las_filas_con_problemas_y_carga_el_resto(self):
        revision = self.subir(
            self.fila(), self.fila(), self.fila(2, **{"Dígito verificador": "K"}), self.fila(3, RBD=90002),
            self.fila(4, **{"Código tipo de enseñanza": 363}), self.fila(5, **{"Año": self.anio - 1}),
            self.fila(6, **{"Fecha de retiro": "ayer"}), self.fila(7, Nombres=None),
        )
        self.assertEqual([fila for fila, _ in revision.context["problemas"]], [3, 4, 5, 6, 7, 8, 9])
        self.assertNotContains(revision, "Sur")  # no confirma que ese RBD existe
        self.confirmar(revision)
        self.assertEqual(Registro.objects.filter(curso__anio=self.anio + 1, rut__contains="-").count(), 1)

    def test_un_caso_sin_run_con_el_mismo_nombre_no_se_duplica(self):
        Registro.objects.create(
            curso=self.curso_sigue, tipo=T.CONTINUIDAD, via=V.VIGENTE, estudiante="emilia rojas n99200001",
        )
        revision = self.subir(self.fila())
        self.assertEqual((len(revision.context["plan"]["nuevos"]), len(revision.context["problemas"])), (0, 1))

    def test_rechaza_otros_archivos(self):
        otro = BytesIO(b"no es un excel")
        otro.name = "nomina.xlsx"
        self.assertContains(self.client.post(self.url, {"archivo": otro}), "No se pudo leer")
        sin_run = [c for c in nomina.COLUMNAS if c != "RUN"]
        self.assertContains(self.subir(self.fila(), columnas=sin_run), "Faltan columnas en la primera fila: RUN.")
        self.assertContains(self.subir(), "La nómina está vacía")
        self.assertContains(self.subir(self.fila(**{"Año": 2015})), "tiene que ser del año")

    def test_no_se_confirma_lo_de_otra_persona_ni_lo_alterado(self):
        revision = self.subir(self.fila())
        self.client.force_login(self.direccion)
        self.confirmar(revision)
        self.client.post(self.url, {"confirmar": "inventado"})
        self.assertFalse(Carga.objects.exists())

    def test_solo_quien_puede_ingresar(self):
        self.client.force_login(self.central)
        for ruta in ("nomina", "nomina_ejemplo"):
            self.assertEqual(self.client.get(reverse(f"matricula:{ruta}")).status_code, 403)

    def test_el_ejemplo_se_puede_cargar_y_no_existe_en_un_cliente(self):
        url = reverse("matricula:nomina_ejemplo")
        archivo = BytesIO(self.client.get(url).content)
        archivo.name = "ejemplo.xlsx"
        revision = self.client.post(self.url, {"archivo": archivo})
        self.assertEqual(len(revision.context["problemas"]), 2)
        self.confirmar(revision)
        self.assertEqual(Carga.objects.get().personas, len(revision.context["plan"]["nuevos"]))
        with override_settings(BRAND={"name": "x", "installation": "cliente", "primary_color": "", "logo_url": ""}):
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertNotContains(self.client.get(self.url), "archivo de ejemplo")


class CargaFicticiaTests(TestCase):
    def test_carga_y_recarga(self):
        call_command("cargar_matricula_ficticia", usuarios_demo=True, stdout=StringIO())
        total = Registro.objects.count()
        call_command("cargar_matricula_ficticia", borrar=True, usuarios_demo=True, stdout=StringIO())
        self.assertEqual(Registro.objects.count(), total)
        self.assertEqual(get_user_model().objects.get(username="demo.admision").colegios.count(), 1)

    @override_settings(BRAND={"name": "x", "installation": "cliente", "primary_color": "", "logo_url": ""})
    def test_no_corre_en_un_cliente(self):
        with self.assertRaises(CommandError):
            call_command("cargar_matricula_ficticia", borrar=True)

    @override_settings(BRAND={"name": "x", "installation": "demo", "primary_color": "", "logo_url": ""})
    @patch.dict("os.environ", {"NOTA_DEMO_CLAVE": ""})
    def test_en_la_demo_no_muestra_claves_al_azar(self):
        with self.assertRaises(CommandError):
            call_command("cargar_matricula_ficticia", usuarios_demo=True)


class MigracionAdmisionTests(TestCase):
    def test_si_ya_existen_los_dos_grupos_las_personas_pasan_al_nuevo(self):
        migracion = import_module("matricula.migrations.0002_admision_y_nominas")
        anterior = Group.objects.create(name="Encargado de admisión y matrícula")
        nuevo, _ = Group.objects.get_or_create(name="Encargado de admisión")
        persona = get_user_model().objects.create_user("persona", password="x")
        persona.groups.add(anterior)
        migracion.dejar_a_admision(apps, None)
        self.assertEqual(list(persona.groups.all()), [nuevo])
        self.assertFalse(Group.objects.filter(pk=anterior.pk).exists())


class RolesTests(TestCase):
    def test_si_falta_un_permiso_no_queda_un_grupo_a_medias(self):
        with patch.dict("matricula.permisos.ROLES_POR_DEFECTO", {"Roto": ["no_existe"]}, clear=True):
            with self.assertRaises(RuntimeError):
                asegurar_roles()
        self.assertFalse(Group.objects.filter(name="Roto").exists())
