from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from avisos.models import Aviso

from . import avisos, permisos, plazos
from .models import DatoPersonal, EventoSolicitud, Feriado, Rol, Sistema, Solicitud


class PlazosTests(TestCase):
    def test_dias_habiles_saltan_fin_de_semana_y_feriados(self):
        # Viernes 4 dic 2026 + 2 hábiles: lunes 7 y (martes 8 es feriado) miércoles 9.
        feriados = {date(2026, 12, 8)}
        self.assertEqual(plazos.sumar_dias_habiles(date(2026, 12, 4), 2, feriados), date(2026, 12, 9))

    def test_dias_habiles_sin_feriados(self):
        self.assertEqual(plazos.sumar_dias_habiles(date(2026, 12, 4), 2, set()), date(2026, 12, 8))


class SolicitudTests(TestCase):
    def crear(self, **kwargs):
        datos = dict(
            derecho=Solicitud.Derecho.ACCESO, titular_nombre="Titular Ficticio",
            titular_contacto="t@ejemplo.invalid", canal=Solicitud.Canal.CORREO,
            detalle="Prueba", fecha_ingreso=date(2026, 12, 1),
        )
        datos.update(kwargs)
        return Solicitud.objects.create(**datos)

    def test_plazo_general_30_dias_corridos(self):
        s = self.crear()
        self.assertEqual(s.fecha_limite, date(2026, 12, 31))
        self.assertTrue(s.folio.startswith("SOL-2026-"))
        self.assertEqual(s.eventos.count(), 1)

    def test_folios_correlativos(self):
        self.assertEqual(self.crear().folio, "SOL-2026-0001")
        self.assertEqual(self.crear().folio, "SOL-2026-0002")

    def test_prorroga_suma_30_dias_y_exige_motivo(self):
        s = self.crear()
        s.cambiar_estado(Solicitud.Estado.EN_REVISION)
        with self.assertRaises(ValidationError):
            s.cambiar_estado(Solicitud.Estado.PRORROGADA, "")
        s.cambiar_estado(Solicitud.Estado.PRORROGADA, "Falta información del proveedor.")
        s.refresh_from_db()
        self.assertTrue(s.prorrogada)
        self.assertEqual(s.fecha_limite, date(2027, 1, 30))

    def test_prorroga_solo_una_vez(self):
        s = self.crear()
        s.cambiar_estado(Solicitud.Estado.EN_REVISION)
        s.cambiar_estado(Solicitud.Estado.PRORROGADA, "Motivo")
        with self.assertRaises(ValidationError):
            s.cambiar_estado(Solicitud.Estado.PRORROGADA, "Otra vez")

    def test_bloqueo_dos_dias_habiles_sin_prorroga(self):
        Feriado.objects.create(fecha=date(2026, 12, 8), nombre="Feriado de prueba")
        s = self.crear(derecho=Solicitud.Derecho.BLOQUEO, fecha_ingreso=date(2026, 12, 4))
        self.assertEqual(s.fecha_limite, date(2026, 12, 9))
        s.cambiar_estado(Solicitud.Estado.EN_REVISION)
        with self.assertRaises(ValidationError):
            s.cambiar_estado(Solicitud.Estado.PRORROGADA, "Motivo")

    def test_respondida_no_se_reabre(self):
        s = self.crear()
        s.cambiar_estado(Solicitud.Estado.ACOGIDA, "Listo", fecha=date(2026, 12, 10))
        self.assertEqual(s.fecha_respuesta, date(2026, 12, 10))
        with self.assertRaises(ValidationError):
            s.cambiar_estado(Solicitud.Estado.EN_REVISION)
        self.assertEqual(EventoSolicitud.objects.filter(solicitud=s).count(), 2)

    def test_respuesta_simultanea_no_pisa_la_primera(self):
        s = self.crear()
        otra_pantalla = Solicitud.objects.get(pk=s.pk)
        s.cambiar_estado(Solicitud.Estado.ACOGIDA, "Primera respuesta")
        with self.assertRaises(ValidationError):
            otra_pantalla.cambiar_estado(Solicitud.Estado.DENEGADA, "Segunda respuesta")
        s.refresh_from_db()
        self.assertEqual((s.estado, s.respuesta), (Solicitud.Estado.ACOGIDA, "Primera respuesta"))
        self.assertEqual(s.eventos.count(), 2)

    def test_denegar_exige_motivo(self):
        for estado in [Solicitud.Estado.DENEGADA, Solicitud.Estado.ACOGIDA_PARCIAL]:
            with self.subTest(estado=estado):
                s = self.crear()
                with self.assertRaises(ValidationError):
                    s.cambiar_estado(estado, "  ")
                s.refresh_from_db()
                self.assertEqual(s.estado, Solicitud.Estado.RECIBIDA)
                self.assertEqual(s.eventos.count(), 1)
                s.cambiar_estado(estado, "Hay una obligación legal de conservarlos.")
                self.assertEqual(s.respuesta, "Hay una obligación legal de conservarlos.")

    def test_semaforo(self):
        s = self.crear()  # vence el 31-12-2026
        self.assertEqual(s.semaforo(hoy=date(2026, 12, 10)), "en_plazo")
        self.assertEqual(s.semaforo(hoy=date(2026, 12, 27)), "por_vencer")
        self.assertEqual(s.semaforo(hoy=date(2027, 1, 2)), "vencida")
        self.assertEqual(s.dias_atraso(hoy=date(2027, 1, 2)), 2)
        s.cambiar_estado(Solicitud.Estado.DENEGADA, "No procede", fecha=date(2027, 1, 5))
        self.assertEqual(s.semaforo(), "fuera_de_plazo")


class DatoPersonalTests(TestCase):
    def test_reservado_nunca_permite_ia(self):
        sistema = Sistema.objects.create(nombre="Archivo", tipo=Sistema.Tipo.PAPEL, area_responsable="Personas")
        dato = DatoPersonal(
            nombre="Licencias", titular=DatoPersonal.Titular.TRABAJADORES, finalidad="Prueba",
            sistema=sistema, nivel_acceso=DatoPersonal.NivelAcceso.RESERVADO, permite_ia=True,
        )
        with self.assertRaises(ValidationError):
            dato.full_clean()
        dato.save()
        self.assertFalse(dato.permite_ia)


def usuario_en(grupo, nombre, roles_inventario=()):
    usuario = get_user_model().objects.create_user(nombre, password="clave-de-prueba-123")
    usuario.groups.add(Group.objects.get(name=grupo))
    usuario.roles_privacidad.set(Rol.objects.filter(nombre__in=roles_inventario))
    return usuario


class PermisosBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("cargar_datos_ficticios", stdout=open("/dev/null", "w"))
        cls.encargado = usuario_en("Encargado de datos", "encargado")
        # Ejerce «Personas»: ve licencias médicas (reservado, rol Personas)
        # pero no exámenes preocupacionales ni certificado de antecedentes.
        cls.revisor = usuario_en("Revisor de solicitudes", "revisor", ["Personas"])
        cls.consulta = usuario_en("Consulta", "consulta")
        cls.sin_grupo = get_user_model().objects.create_user("sin-grupo", password="clave-de-prueba-123")
        cls.licencias = DatoPersonal.objects.get(nombre="Licencias médicas")
        cls.examenes = DatoPersonal.objects.get(nombre="Exámenes preocupacionales")
        cls.comun = DatoPersonal.objects.get(nombre="Nombre y RUT")


class RolesPorDefectoTests(PermisosBase):
    def test_grupos_creados_con_permisos(self):
        self.assertTrue(self.encargado.has_perm(permisos.VER_RESTRINGIDOS))
        self.assertTrue(self.encargado.has_perm(permisos.GESTIONAR_SOLICITUDES))
        self.assertTrue(self.revisor.has_perm(permisos.GESTIONAR_SOLICITUDES))
        self.assertFalse(self.revisor.has_perm(permisos.VER_RESTRINGIDOS))
        self.assertFalse(self.revisor.has_perm("privacidad.change_datopersonal"))
        self.assertTrue(self.consulta.has_perm(permisos.VER_SOLICITUDES))
        self.assertFalse(self.consulta.has_perm(permisos.GESTIONAR_SOLICITUDES))

    def test_crear_roles_respeta_ajustes_salvo_restablecer(self):
        grupo = Group.objects.get(name="Consulta")
        grupo.permissions.clear()
        call_command("crear_roles", stdout=open("/dev/null", "w"))
        self.assertFalse(grupo.permissions.exists())
        call_command("crear_roles", "--restablecer", stdout=open("/dev/null", "w"))
        self.assertTrue(grupo.permissions.filter(codename="view_solicitud").exists())


class VisibilidadTests(PermisosBase):
    def test_encargado_ve_todo(self):
        self.assertEqual(permisos.datos_visibles(self.encargado).count(), DatoPersonal.objects.count())

    def test_restringidos_solo_por_rol(self):
        visibles = set(permisos.datos_visibles(self.revisor))
        self.assertIn(self.comun, visibles)
        self.assertIn(self.licencias, visibles)
        self.assertNotIn(self.examenes, visibles)
        self.assertFalse(any(d.es_restringido for d in permisos.datos_visibles(self.consulta)))

    def test_sin_permiso_no_ve_nada(self):
        self.assertFalse(permisos.datos_visibles(self.sin_grupo).exists())

    def test_dato_sensible_comun_tambien_restringido(self):
        dato = DatoPersonal.objects.get(nombre="Certificado de antecedentes")
        self.assertTrue(dato.es_restringido)
        self.assertFalse(permisos.puede_ver_dato(self.revisor, dato))


class PantallasTests(PermisosBase):
    def get(self, usuario, url):
        self.client.force_login(usuario)
        return self.client.get(url)

    def test_requiere_sesion(self):
        respuesta = self.client.get(reverse("privacidad:inventario"))
        self.assertEqual(respuesta.status_code, 302)

    def test_sin_grupo_recibe_403(self):
        for url in [reverse("privacidad:inventario"), reverse("privacidad:solicitudes"),
                    Solicitud.objects.first().get_absolute_url(), self.comun.get_absolute_url()]:
            with self.subTest(url=url):
                self.assertEqual(self.get(self.sin_grupo, url).status_code, 403)

    def test_listados_y_detalles(self):
        dato = DatoPersonal.objects.first()
        solicitud = Solicitud.objects.first()
        for url in [
            reverse("privacidad:inventario"),
            reverse("privacidad:inventario") + "?sensible=1&q=licencia",
            dato.get_absolute_url(),
            reverse("privacidad:solicitudes"),
            reverse("privacidad:solicitudes") + "?estado=todas",
            solicitud.get_absolute_url(),
            reverse("privacidad:matriz_permisos"),
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.get(self.encargado, url).status_code, 200)

    def test_inventario_oculta_restringidos(self):
        respuesta = self.get(self.consulta, reverse("privacidad:inventario"))
        self.assertNotContains(respuesta, "Licencias médicas")
        self.assertContains(respuesta, "Nombre y RUT")
        self.assertContains(respuesta, "que tu rol no puede ver")
        respuesta = self.get(self.revisor, reverse("privacidad:inventario"))
        self.assertContains(respuesta, "Licencias médicas")
        self.assertNotContains(respuesta, "Exámenes preocupacionales")

    def test_detalle_restringido_responde_404(self):
        self.assertEqual(self.get(self.revisor, self.examenes.get_absolute_url()).status_code, 404)
        self.assertEqual(self.get(self.revisor, self.licencias.get_absolute_url()).status_code, 200)
        self.assertEqual(self.get(self.encargado, self.examenes.get_absolute_url()).status_code, 200)

    def test_cambio_de_estado_desde_detalle(self):
        self.client.force_login(self.revisor)
        s = (Solicitud.objects.filter(estado=Solicitud.Estado.RECIBIDA)
             .exclude(derecho=Solicitud.Derecho.BLOQUEO).first())
        self.assertTrue(permisos.puede_gestionar(self.revisor, s))
        respuesta = self.client.post(s.get_absolute_url(), {"estado": "en_revision", "nota": "Revisando"})
        self.assertRedirects(respuesta, s.get_absolute_url())
        s.refresh_from_db()
        self.assertEqual(s.estado, Solicitud.Estado.EN_REVISION)
        self.assertEqual(s.eventos.last().usuario, self.revisor)
        historial = self.client.get(s.get_absolute_url()).content.decode().split("<h2>Historial</h2>")[1]
        self.assertIn("revisor", historial)

    def test_denegar_sin_motivo_muestra_error(self):
        s = Solicitud.objects.filter(estado=Solicitud.Estado.RECIBIDA).first()
        self.client.force_login(self.encargado)
        respuesta = self.client.post(s.get_absolute_url(), {"estado": "denegada", "nota": ""})
        self.assertContains(respuesta, "hay que indicar el motivo")
        s.refresh_from_db()
        self.assertEqual(s.estado, Solicitud.Estado.RECIBIDA)

    def test_consulta_no_puede_cambiar_estado(self):
        s = Solicitud.objects.filter(estado=Solicitud.Estado.RECIBIDA).first()
        respuesta = self.get(self.consulta, s.get_absolute_url())
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotContains(respuesta, "Cambiar estado")
        respuesta = self.client.post(s.get_absolute_url(), {"estado": "en_revision"})
        self.assertEqual(respuesta.status_code, 403)
        s.refresh_from_db()
        self.assertEqual(s.estado, Solicitud.Estado.RECIBIDA)

    def test_revisor_no_gestiona_si_no_ve_un_dato_involucrado(self):
        s = Solicitud.objects.create(
            derecho=Solicitud.Derecho.ACCESO, titular_nombre="Titular Ficticio",
            titular_contacto="t@ejemplo.invalid", canal=Solicitud.Canal.CORREO, detalle="Prueba",
        )
        s.datos.set([self.comun, self.examenes])
        self.assertFalse(permisos.puede_gestionar(self.revisor, s))
        self.assertTrue(permisos.puede_gestionar(self.encargado, s))
        respuesta = self.get(self.revisor, s.get_absolute_url())
        self.assertNotContains(respuesta, "Exámenes preocupacionales")
        self.assertContains(respuesta, "que tu rol no puede ver")
        self.assertEqual(self.client.post(s.get_absolute_url(), {"estado": "en_revision"}).status_code, 403)

    def test_menu_segun_permisos(self):
        respuesta = self.get(self.sin_grupo, reverse("privacidad:matriz_permisos"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotContains(respuesta, "Inventario de datos</a>")

    def test_admin_oculta_restringidos(self):
        staff = usuario_en("Revisor de solicitudes", "staff-revisor")
        staff.is_staff = True
        staff.save()
        respuesta = self.get(staff, reverse("admin:privacidad_datopersonal_changelist"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotContains(respuesta, "Licencias médicas")
        self.assertContains(respuesta, "Nombre y RUT")


class SolicitudAdminTests(PermisosBase):
    def setUp(self):
        self.encargado.is_staff = True
        self.encargado.save()
        self.client.force_login(self.encargado)

    def formulario(self, solicitud=None, **cambios):
        eventos = list(solicitud.eventos.all()) if solicitud else []
        datos = {
            "derecho": "acceso", "titular_nombre": "Titular Ficticio", "titular_contacto": "t@ejemplo.invalid",
            "canal": "correo", "detalle": "Prueba", "fecha_ingreso": "2026-12-01",
            "initial-fecha_ingreso": "2026-12-01",
            "eventos-TOTAL_FORMS": len(eventos), "eventos-INITIAL_FORMS": len(eventos),
        }
        for n, evento in enumerate(eventos):
            datos[f"eventos-{n}-id"] = evento.pk
            datos[f"eventos-{n}-solicitud"] = solicitud.pk
        return {**datos, **cambios}

    def url(self, solicitud, accion="change"):
        return reverse(f"admin:privacidad_solicitud_{accion}", args=[solicitud.pk])

    def test_ingreso_y_correccion_guardan_autor(self):
        self.client.post(reverse("admin:privacidad_solicitud_add"), self.formulario())
        s = Solicitud.objects.latest("pk")
        self.assertEqual(s.eventos.get().usuario, self.encargado)
        self.client.post(self.url(s), self.formulario(s, titular_nombre="Otro Ficticio"))
        s.refresh_from_db()
        self.assertEqual(s.titular_nombre, "Otro Ficticio")
        evento = s.eventos.last()
        self.assertEqual(evento.usuario, self.encargado)
        self.assertEqual(evento.nota, "Datos corregidos: nombre del titular.")

    def test_respondida_no_se_edita_ni_se_borra(self):
        s = Solicitud.objects.filter(estado=Solicitud.Estado.ACOGIDA).first()
        superusuario = get_user_model().objects.create_superuser("super", password="clave-de-prueba-123")
        for usuario in [self.encargado, superusuario]:
            with self.subTest(usuario=usuario.username):
                self.client.force_login(usuario)
                self.assertEqual(self.client.get(self.url(s)).status_code, 200)
                respuesta = self.client.post(self.url(s), self.formulario(s, titular_nombre="Cambiado"))
                self.assertEqual(respuesta.status_code, 403)
                self.assertEqual(self.client.post(self.url(s, "delete"), {"post": "yes"}).status_code, 403)
                respuesta = self.client.post(reverse("admin:privacidad_solicitud_changelist"), {
                    "action": "delete_selected", "_selected_action": s.pk, "post": "yes",
                })
                # El encargado ni siquiera tiene la acción: el listado se vuelve a mostrar sin hacer nada.
                self.assertEqual(respuesta.status_code, 403 if usuario == superusuario else 200)
                s.refresh_from_db()
                self.assertNotEqual(s.titular_nombre, "Cambiado")

    def test_ingreso_avisa_a_quien_puede_gestionar_los_datos(self):
        # Los datos se guardan después de la solicitud: el aviso debe esperarlos.
        Aviso.objects.all().delete()
        self.client.post(reverse("admin:privacidad_solicitud_add"), self.formulario(datos=[self.examenes.pk]))
        self.assertFalse(Aviso.objects.exists())  # el revisor no ve ese dato y el encargado la ingresó
        self.client.post(reverse("admin:privacidad_solicitud_add"), self.formulario(datos=[self.comun.pk]))
        self.assertEqual(Aviso.objects.get().usuario, self.revisor)


class AvisosTests(PermisosBase):
    def setUp(self):
        Solicitud.objects.all().delete()
        self.solicitud = Solicitud.objects.create(
            derecho="acceso", titular_nombre="Titular Ficticio", titular_contacto="t@ejemplo.invalid",
            canal="correo", detalle="Prueba reservada", fecha_ingreso=date(2026, 12, 1),
        )  # vence el 31-12-2026

    def titulos(self, usuario):
        return list(Aviso.objects.filter(usuario=usuario).order_by("pk").values_list("titulo", flat=True))

    def test_avisa_a_los_5_dias_al_dia_1_y_al_vencer_sin_repetir(self):
        limite = self.solicitud.fecha_limite
        cantidades = []
        for faltan in [6, 5, 4, 2, 1, 0, -1, -2]:
            avisos.revisar_plazos(hoy=limite - timedelta(days=faltan))
            cantidades.append(len(self.titulos(self.revisor)))
        self.assertEqual(cantidades, [0, 1, 1, 1, 2, 2, 3, 3])
        self.assertEqual(len(self.titulos(self.encargado)), 3)
        self.assertEqual(self.titulos(self.consulta), [])

    def test_prorroga_vuelve_a_avisar_por_el_plazo_nuevo(self):
        avisos.revisar_plazos(hoy=self.solicitud.fecha_limite)
        self.solicitud.cambiar_estado("en_revision")
        self.solicitud.cambiar_estado("prorrogada", "Motivo")
        avisos.revisar_plazos(hoy=self.solicitud.fecha_limite)
        self.assertEqual(len(self.titulos(self.revisor)), 2)

    def test_respondida_no_avisa_plazos(self):
        self.solicitud.cambiar_estado("acogida", "Listo")
        avisos.revisar_plazos(hoy=date(2027, 6, 1))
        self.assertEqual(self.titulos(self.revisor), [])

    def test_bloqueo_no_repite_el_aviso_al_entrar(self):
        s = Solicitud.objects.create(
            derecho="bloqueo", titular_nombre="Otro Ficticio", titular_contacto="o@ejemplo.invalid",
            canal="correo", detalle="Prueba", fecha_ingreso=date(2026, 12, 1),
        )  # vence el 3
        avisos.solicitud_nueva(s)
        avisos.revisar_plazos(hoy=date(2026, 12, 1))
        self.assertEqual(self.titulos(self.revisor), ["Entró una solicitud urgente"])
        avisos.revisar_plazos(hoy=date(2026, 12, 2))
        self.assertEqual(len(self.titulos(self.revisor)), 2)

    def test_no_avisa_a_quien_no_puede_gestionarla(self):
        self.solicitud.datos.set([self.examenes])
        avisos.revisar_plazos(hoy=self.solicitud.fecha_limite)
        self.assertEqual(self.titulos(self.revisor), [])
        self.assertEqual(len(self.titulos(self.encargado)), 1)

    def test_superusuario_recibe_avisos_solo_si_tiene_el_grupo(self):
        sin_grupo = get_user_model().objects.create_superuser("super", password="clave-de-prueba-123")
        con_grupo = get_user_model().objects.create_superuser("super-encargado", password="clave-de-prueba-123")
        con_grupo.groups.add(Group.objects.get(name="Encargado de datos"))
        avisos.revisar_plazos(hoy=self.solicitud.fecha_limite)
        self.assertEqual(self.titulos(sin_grupo), [])
        self.assertEqual(len(self.titulos(con_grupo)), 1)

    def test_respuesta_se_avisa_al_encargado_salvo_que_la_haya_dado(self):
        self.solicitud.cambiar_estado("en_revision", usuario=self.revisor)
        self.assertEqual(self.titulos(self.encargado), [])
        self.solicitud.cambiar_estado("prorrogada", "Motivo", usuario=self.encargado)
        self.assertEqual(self.titulos(self.encargado), [])
        self.solicitud.cambiar_estado("acogida", "Listo", usuario=self.revisor)
        self.assertEqual(self.titulos(self.encargado), ["Se respondió una solicitud"])
        self.assertEqual(self.titulos(self.revisor), [])

    def test_ningun_aviso_lleva_datos_del_titular(self):
        avisos.solicitud_nueva(self.solicitud)
        for faltan in [5, 1, -1]:
            avisos.revisar_plazos(hoy=self.solicitud.fecha_limite - timedelta(days=faltan))
        self.solicitud.cambiar_estado("denegada", "Motivo privado")
        self.assertEqual(Aviso.objects.filter(usuario=self.encargado).count(), 5)
        for aviso in Aviso.objects.all():
            for reservado in ["Ficticio", "ejemplo.invalid", "reservada", "privado", "acceso"]:
                self.assertNotIn(reservado, f"{aviso.titulo} {aviso.texto}")


class UsuariosDemoTests(TestCase):
    def test_crea_cuentas_por_grupo(self):
        call_command("cargar_datos_ficticios", "--usuarios-demo", stdout=open("/dev/null", "w"))
        revisor = get_user_model().objects.get(username="demo.revisor")
        self.assertTrue(revisor.groups.filter(name="Revisor de solicitudes").exists())
        self.assertTrue(revisor.roles_privacidad.filter(nombre="Personas").exists())
        self.assertTrue(get_user_model().objects.get(username="demo.encargado").is_staff)
        # La demo parte con avisos, y recargarla no los acumula.
        cantidad = Aviso.objects.filter(usuario=revisor).count()
        self.assertGreater(cantidad, 0)
        call_command("cargar_datos_ficticios", "--borrar", "--usuarios-demo", stdout=open("/dev/null", "w"))
        self.assertEqual(Aviso.objects.filter(usuario=revisor).count(), cantidad)
