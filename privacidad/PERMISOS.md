# Permisos por rol del módulo de privacidad

Estado: **propuesta para validar con el cliente**. Los roles reales de SERT aún no se conocen; la matriz por defecto es un punto de partida y se ajusta en el admin sin tocar código.

## Cómo funciona

Hay dos piezas distintas:

| Pieza | Qué define | Dónde se configura |
|---|---|---|
| **Grupos** (roles de acceso) | Qué puede *hacer* cada persona: ver inventario, ver solicitudes, gestionarlas, editar el inventario. | Admin › Autenticación y autorización › Grupos |
| **Roles del inventario** («quién lo ve») | Qué *datos restringidos* ve cada persona. | Admin › Privacidad › Roles (campo «personas que ejercen este rol») y en cada dato |

Un dato es **restringido** si es sensible o es un caso reservado. Lo ve:

- quien tiene el permiso «Puede ver todos los datos sensibles y casos reservados» (`ver_restringidos`), o
- quien ejerce alguno de los roles del inventario listados en «quién lo ve» de ese dato.

Quien no puede verlo no lo encuentra en el listado (solo ve un aviso con la cantidad de datos ocultos) y su detalle responde 404, para no confirmar que existe. Lo mismo vale en el admin.

Para **cambiar el estado** de una solicitud hay que tener el permiso `gestionar_solicitud` y poder ver **todos** los datos que la solicitud involucra.

La matriz vigente se ve en `/privacidad/permisos/`.

## Matriz por defecto

| Capacidad | Encargado de datos | Revisor de solicitudes | Consulta |
|---|:-:|:-:|:-:|
| Ver el inventario (datos comunes) | Sí | Sí | Sí |
| Ver todos los datos sensibles y casos reservados | Sí | Solo los de su rol | Solo los de su rol |
| Editar inventario, sistemas, roles y feriados | Sí | No | No |
| Ver solicitudes | Sí | Sí | Sí |
| Ingresar solicitudes (admin) | Sí | No | No |
| Cambiar estado, prorrogar y responder | Sí | Sí | No |
| Borrar solicitudes | Nadie (trazabilidad) | | |

Comandos:

```bash
python manage.py crear_roles                # crea los grupos que falten; no toca los existentes
python manage.py crear_roles --restablecer  # devuelve sus permisos de privacidad a los por defecto
```

Acceso al admin: además del grupo, la cuenta debe tener «es staff». Las personas sin acceso al admin ingresan por `/cuenta/ingresar/`.

## Supuestos a validar con Jorge y Daniel

1. **Quién es el encargado de datos en SERT** y si es una sola persona o un equipo. Se supuso que ve todo, incluidos los casos reservados.
2. **Revisor y responsable de respuesta son el mismo rol.** Hoy el revisor puede prorrogar y también responder (acoger o denegar). Si SERT quiere que solo el encargado o un abogado firme la respuesta, se separa en dos permisos.
3. **Sensible equivale a restringido.** Todo dato sensible se trata como reservado para efectos de visibilidad, aunque esté marcado como acceso común.
4. **Las solicitudes no se ocultan por dato.** Quien ve solicitudes ve todas, con el nombre y contacto del titular; solo se ocultan los datos restringidos que involucran. Si los casos reservados (por ejemplo, denuncias) deben ocultar la solicitud completa, hay que agregarlo.
5. **Consulta ve el nombre y contacto de los titulares.** Si debe ver solo plazos y cifras, se agrega un permiso para el contacto.
6. **Ingreso de solicitudes solo por el encargado** desde el admin, mientras no exista el formulario para titulares.
7. **Nadie borra solicitudes**, ni el encargado, y las respondidas tampoco se editan, para mantener la trazabilidad exigida por la ley.
8. **Roles del inventario por área** (Personas, Finanzas, etc.) como en la carga ficticia; se reemplazan por los cargos reales tras el levantamiento.

## Revisión con datos ficticios

```bash
python manage.py cargar_datos_ficticios --borrar --usuarios-demo
```

Crea `demo.encargado`, `demo.revisor` (ejerce «Personas»: ve licencias médicas, no exámenes preocupacionales ni antecedentes) y `demo.consulta`, con claves aleatorias que se muestran una vez. Solo para ambientes de revisión.
