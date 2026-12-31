var MODULOS = [
  {
    id:"laboral", nombre:"Plataforma laboral", estado:"Propuesta detallada", clase:"ok",
    resumen:"Contratación, anexos, término laboral, carpeta por persona y fiscalización.",
    roles:"Director, Directorio (Académica y Financiera), abogado, área laboral central y trabajador.",
    flujo:[
      {paso:"Solicitud", rol:"Director", nota:"Solicita la contratación."},
      {paso:"Autorización", rol:"Directorio (Académica y Financiera)", nota:"Autoriza la contratación."},
      {paso:"Ficha", rol:"Persona seleccionada", nota:"Cinco documentos. Revisar datos personales (Ley 21.719)."},
      {paso:"Validación", rol:"Director, área laboral y abogado", nota:"El director aprueba la ficha, el área laboral revisa los archivos y el abogado valida antes del contrato."},
      {paso:"Contrato", rol:"Abogado", nota:"Se genera desde modelo y se carga firmado."}
    ],
    roles_lista:["Director","Directorio (Académica y Financiera)","Abogado","Área laboral central","Trabajador"],
    matriz:{
      titulo:"Matriz de roles y funciones (propuesta por validar)", texto:true,
      nota:"Según la propuesta del 2 de diciembre. «Por definir» marca lo que la propuesta no aclara.",
      columnas:["Director","Directorio","Abogado","Área laboral","Trabajador"],
      filas:[
        {funcion:"Solicitar contratación", celdas:["Solicita","No participa","No participa","No participa","No participa"]},
        {funcion:"Autorizar contratación", celdas:["No participa","Autoriza","No participa","No participa","No participa"]},
        {funcion:"Completar y validar ficha", celdas:["Aprueba","No participa","Valida","Revisa archivos","Completa y adjunta"]},
        {funcion:"Elaborar y firmar contrato", celdas:["No participa","Por definir","Elabora y carga firmado","No participa","Firma"]},
        {funcion:"Ajuste de remuneración en anexos", celdas:["Solicita","Autoriza","Elabora el anexo","Por definir","Firma"]}
      ]
    },
    debe:[
      "Contratación: solicitud del director, autorización Académica y Financiera, ficha con cinco documentos, validación del abogado y contrato desde modelo.",
      "Anexos de contrato: ajuste de remuneración con autorización del Directorio.",
      "Término laboral: propuesta con motivo y antecedentes, finiquito, firma, pago y registro en Mi DT.",
      "Carpeta laboral por persona: ingreso, contratos, remuneraciones, jornada y término.",
      "Reportes y cargas hacia Nubox, Numerus, Workera y SIGE.",
      "Fiscalización: requerimientos de la Dirección del Trabajo y de la Superintendencia de Educación."
    ],
    pendientes:[
      "Matriz de roles: confirmar lo que plantea la propuesta y completar las celdas «Por definir».",
      "Confirmar que la persona seleccionada completa la ficha y que el abogado genera el contrato.",
      "Revisar qué datos personales pide la ficha (Ley 21.719).",
      "Vía ágil para reemplazos.",
      "Convivencia con Buk."
    ],
    prototipo:true
  },
  {
    id:"compras", nombre:"Módulo de compras", estado:"Propuesta detallada", clase:"ok",
    resumen:"ERP de compras con contabilidad, pagos y rendición. Reemplaza AV Soft y Laudus.",
    roles:"Encargado de compras, director, Directorio, contador, nivel central, tesorería y operador SII.",
    debe:[
      "Compras: solicitud, cotizaciones, autorización del Directorio y orden de compra.",
      "Recepción de facturas, con el plazo SII de 8 días corridos.",
      "Recepción conforme e informes con fotografías.",
      "Contabilidad: imputación, comprobante, conciliación con el Registro de Compras y Ventas y cierre.",
      "Pagos y conciliación bancaria.",
      "Rendición de cuentas y fiscalización."
    ],
    pendientes:[
      "Validar integración con SII y banco.",
      "Validar tratamiento tributario y normativa de rendición con el contador.",
      "Confirmar si el motor contable entra en el alcance."
    ],
    prototipo:true
  },
  {
    id:"matricula", nombre:"Matrícula y cierre de año", estado:"Propuesta detallada", clase:"ok",
    resumen:"Matrícula y admisión, información estudiantil, cierre académico, envíos a Mineduc, becas, aranceles, subvenciones y financiamiento compartido.",
    panel:"matricula",
    roles:"Director, encargado de admisión, encargado de matrícula, apoderado, profesor jefe, UTP, encargado SIGE, comisión de becas, recaudación, administración, contabilidad, tesorería, nivel central y administrador institucional.",
    flujo_titulo:"Aplicaciones y responsables",
    flujo:[
      {paso:"Admisión", rol:"Encargado de admisión", nota:"Solo estudiantes nuevos: familias interesadas, cupos, resultados del SAE e ingresos por otras vías."},
      {paso:"Matrícula", rol:"Encargado de matrícula, director y apoderado", nota:"Nuevos y antiguos: renovación, ficha, firma de documentos y seguimiento de la matrícula vigente."},
      {paso:"Información estudiantil", rol:"Director", nota:"Cursos, nóminas de vigentes y retirados, asistencia y ficha con los 24 campos de SIGE."},
      {paso:"Cierre académico", rol:"Director, profesor jefe y UTP", nota:"Seguimiento, planes de acompañamiento, casos especiales y situación final."},
      {paso:"Envíos Mineduc", rol:"Encargado SIGE y director", nota:"Archivos para SAE y SIGE, firma de actas y constancias."},
      {paso:"Becas", rol:"Comisión de becas, administración y apoderado", nota:"Convocatoria, postulación, ranking revisable, apelación y resolución."},
      {paso:"Aranceles y pagarés", rol:"Recaudación, director, nivel central y administración", nota:"Cuenta familiar, regularizaciones y custodia del pagaré."},
      {paso:"Finanzas y subvenciones", rol:"Apoderado, director, contabilidad y tesorería", nota:"Pago de cuotas, liquidación de subvenciones, contabilización, conciliación y cierre del período."}
    ],
    matriz:{
      titulo:"Perfiles y acceso a información (propuesta por validar)", encabezado:"Perfil", texto:true,
      nota:"Sin permiso, los datos y las acciones se ocultan también en búsquedas, paneles y archivos exportados. Cada cambio de permiso queda registrado.",
      columnas:["Información y acciones","Información financiera","Alcance"],
      filas:[
        {funcion:"Director", celdas:["Matrícula, admisión y seguimiento","Solo si está autorizado","Su colegio"]},
        {funcion:"Encargado de admisión", celdas:["Familias interesadas, cupos, ingresos nuevos y seguimiento de todas las familias","Sin acceso a importes","Cursos asignados"]},
        {funcion:"Encargado de matrícula", celdas:["Renovaciones, fichas, firmas y retiros","Sin acceso a importes","Cursos asignados"]},
        {funcion:"Comisión de becas", celdas:["Antecedentes y resolución de becas","Solo beneficio y datos pertinentes","Convocatoria asignada"]},
        {funcion:"Recaudación / administración", celdas:["Aranceles, pagos, recibos y convenios","Consulta y operación autorizadas","Colegio asignado"]},
        {funcion:"Profesor / UTP", celdas:["Cursos, asistencia y cierre académico","Sin acceso financiero","Cursos a su cargo"]},
        {funcion:"Nivel central", celdas:["Consolidado y resolución de solicitudes","Según atribuciones otorgadas","Colegios autorizados"]}
      ]
    },
    debe:[
      "Aviso de etapa: en qué parte del proceso de admisión estamos, qué toca hacer y cuál es la próxima fecha, según el calendario oficial y la zona del colegio.",
      "Red de colegios: el nivel central ve los 10 colegios comparados y puede entrar a cada uno. Cada colegio ve solo lo suyo.",
      "Resumen primero: la pantalla principal muestra la etapa y lo importante; cada tarjeta abre la tabla completa.",
      "Panel de Matrícula: matrícula vigente, capacidad y cupos informados al Mineduc, proyección con los estudiantes antiguos, becas de libre disposición, retirados por curso, cursos informados, ingresos proyectados sin las becas y morosidad a la fecha de consulta.",
      "Filtro por año: cambia todos los indicadores de Matrícula y Admisión al período elegido.",
      "Montos según el perfil: ingresos y morosidad aparecen solo con permiso financiero.",
      "Panel de Admisión: cupos informados y matriculados, y estudiantes nuevos por SAE y por otras vías. Sin importes.",
      "Admisión: formulario web propio con aviso de privacidad, bandeja del encargado e importación de los resultados del SAE.",
      "Estado de matrícula por nivel y curso: cupos informados, matriculados, pendientes, vacantes y porcentaje ocupado, con descarga para Excel. Es la información que hoy se pide a los colegios en una planilla.",
      "Nóminas de pendientes: antiguos sin renovar y asignados por SAE sin formalizar, con el contacto del apoderado, las gestiones realizadas y el motivo de no matrícula.",
      "Registro de captación: una fila por estudiante, nuevo o de continuidad, con contacto, curso, origen, estado y próxima acción. Registrar el interés no asigna un cupo ni reemplaza la postulación en el SAE.",
      "Seguimiento: cada gestión queda con fecha, responsable, medio, lo conversado, el resultado, la próxima acción y su fecha de cumplimiento. El registro muestra la fecha de la última consulta. Si el estudiante se va, se anota el destino (otro colegio o exámenes libres) y la causa.",
      "Derivaciones al director: indecisión después del segundo contacto, casos borde con acceso restringido y cambios de colegio por fuerza mayor.",
      "Regla de conteo: una reserva sigue pendiente. La matrícula efectiva exige fecha y respaldo, y el cierre sin matrícula lo valida el director.",
      "Reporte diario al director y al nivel central, con metas semanales por nivel.",
      "Entrega de verano: los pendientes pasan al nivel central con su historial, y en marzo el colegio los recibe y reasigna.",
      "Gráficos de salidas: cuántos estudiantes se van cada año, a dónde y por qué, separando a quienes no renovaron de quienes se retiraron durante el año.",
      "Matrícula: renovación de estudiantes antiguos y formalización de nuevos y antiguos, con actualización de antecedentes y firma de documentos.",
      "Movimientos de matrícula: incorporaciones y retiros, con fecha y respaldo.",
      "Ficha única del estudiante con los 24 campos de SIGE y expediente con documentos firmados (ficha, PEI, RICE, autorizaciones y pagaré si aplica).",
      "Nómina por curso con asistencia calculada desde la incorporación y, para retirados, hasta la fecha de retiro.",
      "Becas: convocatoria versionada, postulación con RSH y liquidaciones, ranking revisable, apelación y aplicación al arancel. Reemplaza el formulario del proveedor externo.",
      "Cuenta familiar: cargos, becas, pagos y recibos; regularizaciones resueltas por el nivel central.",
      "Pagarés: control de integridad, notaría y ubicación del original.",
      "Portal de pago del apoderado: cuota con rebaja aplicada, pago en línea por pasarela externa y comprobante. El saldo baja solo con el pago confirmado.",
      "Transferencias informadas: el director adjunta el respaldo y tesorería confirma el abono antes de aplicarlo a la cuota.",
      "Subvenciones: estimación interna según matrícula y asistencia, comparada con la liquidación oficial. Se contabiliza el monto oficial, por fuente (General, SEP y PIE).",
      "Conciliación bancaria y cierre del período, con expediente para el Comprobante de Ingreso a Caja y la rendición a la Superintendencia de Educación.",
      "Cierre académico: avance por curso, planes de acompañamiento, validación por UTP y decisiones fundadas.",
      "Salidas para SAE y SIGE (matrícula, situación final) con constancia de cada carga. Los trámites oficiales siguen en esos sistemas."
    ],
    pendientes:[
      "Confirmar dos roles que la propuesta no menciona.",
      "Renovación de antiguos: la propuesta la muestra en Admisión y aquí quedó en Matrícula. Confirmar dónde y cómo se gestiona.",
      "Red de colegios: confirmar los 10 colegios, la zona de cada uno para el calendario y quién ve la red completa.",
      "Registro de captación: confirmar los estados, los orígenes, los motivos de no matrícula y los de salida. El seguimiento de las familias lo hace admisión.",
      "Cupo por curso: se usan 45 estudiantes como aproximación. Cargar el cupo real de cada curso.",
      "Vacantes: aquí son los cupos menos los matriculados. El asignado por SAE que no se matricula en el plazo pierde su vacante; confirmar qué pasa con los antiguos sin renovar.",
      "Etapas del proceso: fijar las fechas internas de la entrega de verano y del retorno en marzo, y quién carga el calendario oficial cada año.",
      "Contacto de los apoderados: definir quién lo ve y quién puede descargar las nóminas.",
      "Salidas: acordar la lista de destinos y causas, y desde cuántos casos se muestra, para no identificar a un estudiante cuando son muy pocos.",
      "Formulario web: precisar cómo llega cada contacto a la plataforma y qué hace ahí el encargado de admisión.",
      "Conciliar nóminas: aclarar qué información se compara y para qué.",
      "Movimientos: definir qué otras modificaciones se registran, además de incorporaciones y retiros.",
      "Validar la tabla de perfiles: qué directores tienen acceso financiero y quién otorga los permisos.",
      "Datos sensibles: código de etnia en la ficha, antecedentes económicos, salud o discapacidad en becas, e informes de acompañamiento. Definir quién los ve.",
      "Régimen por colegio y año: en cuáles se habilita el cobro de financiamiento compartido. En los gratuitos queda deshabilitado.",
      "Elegir la pasarela de pago y definir cómo se registran sus comisiones.",
      "Validar con el contador la política de devengo, las cuentas por fuente y los requisitos de rendición.",
      "Convivencia o migración desde Colegium, EduFácil y el sistema de becas externo.",
      "SIGE: la propuesta usa archivos exportables. Validar la plantilla oficial vigente; la conexión directa queda para una etapa posterior.",
      "Faltan los pantallazos de los sistemas que hoy usan los colegios."
    ],
    prototipo:false
  },
  {
    id:"remuneraciones", nombre:"Remuneraciones y contabilidad", estado:"Propuesta detallada", clase:"ok",
    resumen:"Desde las novedades del colegio hasta el cálculo, la contabilización, el pago, la conciliación y la rendición por subvención.",
    roles:"Director, encargado de remuneraciones, jefatura de contabilidad y remuneraciones, contabilidad central, tesorería y nivel central.",
    flujo_titulo:"Proceso mensual y responsables",
    flujo:[
      {paso:"Actualizar base y novedades", rol:"Director y encargado del colegio", nota:"Nómina vigente, altas, bajas, asistencia, licencias y respaldos."},
      {paso:"Revisar y dar visto bueno", rol:"Jefatura de contabilidad y remuneraciones", nota:"Observa y devuelve, o aprueba una versión exacta del lote."},
      {paso:"Calcular y contabilizar", rol:"Remuneraciones y contabilidad central", nota:"Liquidaciones, cierre de nómina y asiento por fuente de financiamiento."},
      {paso:"Pagar remuneraciones", rol:"Tesorería", nota:"Archivo bancario de la nómina cerrada, confirmación y conciliación."},
      {paso:"Pagar cotizaciones y otros", rol:"Tesorería y remuneraciones", nota:"Archivo Previred, impuesto, convenios y beneficios docentes."},
      {paso:"Rendir gastos anuales", rol:"Jefatura de contabilidad", nota:"Cuadratura por colegio y fuente, con informe y respaldos."}
    ],
    debe:[
      "Panel del director: personas esperadas, altas pendientes, novedades por subsanar y estado del período.",
      "Cruce con contratación: avisa si una persona con contrato vigente falta en la nómina, o si una ya terminada sigue incluida.",
      "Novedades mensuales (horas adicionales, licencias, atrasos, reemplazos) con origen y respaldo, e importación de asistencia desde Workera o planilla.",
      "Envío por versiones: una corrección abre una versión nueva que vuelve a revisión.",
      "Cálculo por contrato consolidado por persona, con Carrera Docente, bienios, descuentos y aportes del empleador. Topes y tasas configurables por período.",
      "Reliquidación: simula la diferencia sin tocar la nómina aprobada. Si el período ya se pagó, se tramita el diferencial.",
      "Contabilización: reglas por concepto, distribución del gasto por colegio y fuente (General, SEP y PIE) y comprobante cuadrado.",
      "Pago: archivo bancario, conciliación con la cartola y reintento solo de los abonos rechazados.",
      "Reportes: Libro de Remuneraciones Electrónico para Mi DT, planillas de apoyo para SIGE y declaraciones juradas 1887 y 1879 para el SII. La carga se hace en cada canal oficial y aquí queda el acuse.",
      "Expediente mensual y rendición anual a la Superintendencia de Educación, con nómina, comprobantes, cartolas y planillas previsionales.",
      "Controles: quien prepara el lote no autoriza su cierre, la subrogación tiene fechas y alcance, y las cuentas bancarias se muestran enmascaradas."
    ],
    pendientes:[
      "Definir el alcance: calcular la nómina en la plataforma o seguir calculando en Nubox o Numerus e importar el resultado. La propuesta plantea cálculo propio y usa esos sistemas como referencia y para la transición.",
      "Aclarar el calendario: la propuesta contabiliza entre los días 7 y 13 y habilita el pago después, pero paga el último día hábil. Falta precisar a qué mes corresponde cada hito y qué pasa con las novedades posteriores al corte.",
      "Validar con el contador el plan de cuentas, los parámetros de cálculo, los vencimientos y la regla para repartir el gasto entre subvenciones.",
      "Confirmar formatos vigentes de Previred, Mi DT, SIGE, SII, Superintendencia y de cada banco.",
      "Datos sensibles (Ley 21.719): licencias médicas, liquidaciones y cuentas bancarias. Definir quién ve cada una y quién puede exportarlas.",
      "Honorarios: la declaración 1879 depende de un libro de honorarios que la propuesta no detalla.",
      "Convivencia con Buk, que esta propuesta no menciona.",
      "Motor contable común con Compras y con las finanzas de Matrícula, para no contabilizar en tres lugares.",
      "Faltan los pantallazos de los sistemas que hoy usan los colegios."
    ],
    prototipo:false
  },
  {
    id:"convivencia", nombre:"Convivencia educativa", estado:"Propuesta detallada", clase:"ok",
    resumen:"Protocolos de convivencia por colegio, casos con expediente reservado, acompañamiento, plan de gestión y expediente para fiscalización.",
    roles:"Director de colegio, encargado de convivencia, investigador designado, equipo de apoyo, profesor jefe, área jurídica, apoderado y estudiante.",
    flujo_titulo:"Etapas del protocolo y responsables",
    flujo:[
      {paso:"Activar y proteger", rol:"Convivencia y dirección", nota:"Ingreso, protocolo aplicable del RICE, resguardo inicial y responsable con suplente."},
      {paso:"Denunciar si corresponde", rol:"Obligados legales y dirección", nota:"Plazo de 24 horas desde el conocimiento. Se registra organismo, fecha y comprobante."},
      {paso:"Notificar", rol:"Responsable autorizado", nota:"Plantillas para estudiante y apoderado. El apoderado responde por un portal propio."},
      {paso:"Investigar con garantías", rol:"Investigador designado", nota:"Entrevistas, descargos y evidencias con custodia de originales."},
      {paso:"Resolver y comunicar", rol:"Autoridad competente", nota:"Informe, resolución fundada con revisión humana y reconsideración."}
    ],
    debe:[
      "Catálogo de protocolos por colegio con versiones del RICE. Inventario base de 39 instrumentos; cada caso conserva la versión con que se abrió.",
      "Tablero del director con casos abiertos, actuaciones por vencer, planes de acompañamiento y avance del plan de gestión.",
      "Bandeja de casos con folio, protocolo, responsable y etapa. Las actuaciones urgentes y la denuncia no esperan el cierre de la investigación.",
      "Notificación de activación (borrador PDF, revisión y autorización de envío) y portal del apoderado para presentar antecedentes.",
      "Expediente reservado con registro de accesos; el apoderado no ve antecedentes de otras personas.",
      "Plan de acompañamiento del estudiante con acuerdos, responsables y revisiones, que sigue después de la resolución.",
      "Plan de Gestión de Convivencia con acciones preventivas, indicadores y evidencias, con información agregada.",
      "Expediente para la Superintendencia de Educación: selección de antecedentes, revisión de datos de terceros, entrega autorizada y comprobante."
    ],
    pendientes:[
      "Confirmar quiénes son los obligados a denunciar y quién designa al investigador en cada colegio.",
      "Revisar la aplicabilidad de los 39 instrumentos en cada colegio.",
      "Datos sensibles (Ley 21.719 y Ley 21.809): definir quién ve cada expediente, y que la IA quede excluida por defecto.",
      "Relación con el módulo de Fiscalización: si el expediente para la Superintendencia vive aquí o allá.",
      "Convivencia con el sistema actual de registro de casos, si existe."
    ],
    prototipo:false
  },
  {
    id:"fiscalizacion", nombre:"Fiscalización y defensa", estado:"Propuesta detallada", clase:"ok",
    resumen:"Requerimientos de la Superintendencia de Educación y de la Dirección del Trabajo, defensa jurídica, cumplimiento y prevención.",
    roles:"Director, encargado de convivencia, equipo de apoyo, área laboral, área jurídica, finanzas y Directorio.",
    flujo_titulo:"Procesos y responsables",
    flujo:[
      {paso:"Fiscalización Supereduc", rol:"Director, convivencia y Jurídica", nota:"Registrar el oficio, reunir antecedentes, responder, recibir la visita y subsanar hallazgos."},
      {paso:"Defensa ante Supereduc", rol:"Área jurídica y director", nota:"Cargos, calendario validado, descargos, resolución regional, reclamaciones y fallos."},
      {paso:"Fiscalización laboral (DT)", rol:"Área laboral, director y Jurídica", nota:"Requerimiento, antecedentes laborales, acta, vía de defensa y seguimiento."},
      {paso:"Cumplimiento y prevención", rol:"Directorio, finanzas, Jurídica y director", nota:"Medidas, sanciones y pagos, costos por caso y acciones de mejora."}
    ],
    matriz:{
      titulo:"Quién hace qué (propuesta por validar)", encabezado:"Perfil", texto:true,
      nota:"La aprobación interna no acredita la presentación: el caso queda presentado solo al adjuntar el comprobante oficial.",
      columnas:["Supereduc","Dirección del Trabajo","Cumplimiento"],
      filas:[
        {funcion:"Director", celdas:["Registra el oficio, asigna y aprueba la respuesta","Registra la inspección con el área laboral","Ejecuta medidas y acciones de mejora"]},
        {funcion:"Convivencia y equipo de apoyo", celdas:["Aportan antecedentes y corrigen hallazgos","Sin tareas en la propuesta","Refuerzan protocolos"]},
        {funcion:"Área laboral", celdas:["Sin tareas en la propuesta","Reúne antecedentes y prepara la entrega","Corrige observaciones laborales"]},
        {funcion:"Área jurídica", celdas:["Valida plazos y respuestas, y conduce la defensa","Valida plazos y define la vía de defensa","Valida el estado de cada sanción"]},
        {funcion:"Finanzas", celdas:["Sin tareas en la propuesta","Sin tareas en la propuesta","Programa pagos y registra comprobantes"]},
        {funcion:"Directorio", celdas:["Por definir","Por definir","Ve resultados y costos por colegio. Acceso al detalle de cada caso por definir"]}
      ]
    },
    debe:[
      "Panel del director: casos en curso ante ambas autoridades, próximos vencimientos, subsanaciones abiertas y defensas activas.",
      "Registro del requerimiento con oficio, medio y fecha de recepción, responsable y suplente. Jurídica valida la notificación y el vencimiento.",
      "Prórrogas: pedirla no cambia el plazo. El vencimiento se mueve solo cuando consta que fue concedida.",
      "Solicitudes internas de antecedentes con responsable y estado. Se entrega solo lo requerido, con revisión de datos de terceros.",
      "Respuesta con anexos, versiones y aprobación. La presentación se hace en el canal oficial y aquí queda el comprobante.",
      "Constancia de visita y entrega: qué se revisó o entregó, a quién y cuándo. No reemplaza el acta oficial.",
      "Subsanación: cada hallazgo con medida, responsable, plazo y evidencia. El caso se cierra solo con un documento oficial.",
      "Defensa ante Supereduc: cada cargo unido a su respaldo, borrador de descargos, resolución, reclamaciones y seguimiento en las Cortes, sin duplicar el expediente original.",
      "Fiscalización laboral: antecedentes vinculados desde la carpeta laboral, solo por las personas y los períodos requeridos, y escrito en PDF para Mi DT.",
      "Cumplimiento: medidas, multas y pagos ligados a la resolución, con enlace a contabilidad y pagos.",
      "Prevención: conflictos, resultados y costos por colegio, y acciones de mejora con evidencia."
    ],
    pendientes:[
      "Validar con Jurídica los plazos y las vías que cita la propuesta: descargos y reclamaciones ante Supereduc (Ley 20.529) y reconsideración de multas de la DT.",
      "Quién reemplaza al director y a los responsables en vacaciones, para no perder plazos.",
      "Datos sensibles (Ley 21.719): quién ve los antecedentes de estudiantes, los de salud y la identidad de un denunciante.",
      "Relación con Convivencia educativa: esa propuesta también arma un expediente para la Superintendencia. Definir dónde vive.",
      "Relación con Plataforma laboral, que también incluye requerimientos de la DT y de la Superintendencia.",
      "Qué ve el Directorio: solo cifras por colegio o también el detalle de cada caso."
    ],
    prototipo:false
  }
];

// Cifras ficticias del panel de Matrícula y Admisión, por año. null = todavía no hay dato.
// Es una maqueta: en la plataforma real, el servidor no debe enviar montos a un perfil sin permiso financiero.
// renovacionCerrada: el período para renovar ya terminó, aunque el año escolar siga en curso.
// Matrícula vigente = renovados + nuevos por SAE + nuevos por otras vías - retirados.
var PANEL_MATRICULA = {
  inicial:"2026",
  anios:{
    "2023":{cerrado:true, renovacionCerrada:true, vigente:819, capacidad:990, cupos:930, proyeccion:805, becados:52, montoBecas:27300000, arancel:700000,
      cursosInformados:22, morosidad:3900000, saeAsignados:70, saeMatriculados:58, otrasVias:13, porRenovar:800, renovados:772,
      docsGenerados:843, docsEnviados:843, docsFirmados:843,
      retiros:[["3° básico A",4],["6° básico A",5],["7° básico B",3],["I medio A",7],["II medio A",5]]},
    "2024":{cerrado:true, renovacionCerrada:true, vigente:826, capacidad:990, cupos:935, proyeccion:812, becados:55, montoBecas:29906250, arancel:725000,
      cursosInformados:22, morosidad:4800000, saeAsignados:67, saeMatriculados:55, otrasVias:13, porRenovar:805, renovados:780,
      docsGenerados:848, docsEnviados:848, docsFirmados:848,
      retiros:[["1° básico B",4],["4° básico A",3],["8° básico A",4],["I medio B",6],["III medio B",5]]},
    "2025":{cerrado:true, renovacionCerrada:true, vigente:838, capacidad:990, cupos:940, proyeccion:821, becados:58, montoBecas:32625000, arancel:750000,
      cursosInformados:22, morosidad:6200000, saeAsignados:66, saeMatriculados:55, otrasVias:14, porRenovar:812, renovados:790,
      docsGenerados:859, docsEnviados:859, docsFirmados:859,
      retiros:[["2° básico B",3],["5° básico A",4],["8° básico B",4],["I medio B",6],["III medio A",4]]},
    "2026":{renovacionCerrada:true, vigente:850, capacidad:990, cupos:950, proyeccion:832, becados:64, montoBecas:37440000, arancel:780000,
      cursosInformados:22, morosidad:18400000, saeAsignados:70, saeMatriculados:58, otrasVias:14, porRenovar:821, renovados:796,
      docsGenerados:868, docsEnviados:868, docsFirmados:868,
      retiros:[["1° básico A",3],["4° básico B",2],["7° básico A",4],["I medio A",5],["II medio B",3],["III medio A",1]]},
    "2027":{vigente:866, capacidad:990, cupos:990, proyeccion:null, becados:61, montoBecas:36600000, arancel:800000,
      cursosInformados:null, morosidad:0, saeAsignados:80, saeMatriculados:64, otrasVias:16, porRenovar:832, renovados:786,
      docsGenerados:940, docsEnviados:920, docsFirmados:866,
      retiros:[]}
  }
};

// Calendario oficial de admisión 2027: Resolución exenta 1.210 de Mineduc (Diario Oficial, 19 de marzo de 2026).
// Las fechas son reales y cambian cada año. Si varían por zona, desde y hasta traen una fecha por zona.
// orden: cuál se muestra primero cuando hay varias etapas en curso. Sin hasta = el calendario no fija un día de término.
var PROCESO = {
  anio:"2027",
  vigente:"2027-11-30", // desde aquí hay que cargar el calendario 2028
  // Fuente: https://www.diariooficial.interior.gob.cl/publicaciones/2026/03/19/44404/01/2781429.pdf
  // Zonas: norte (Arica y Parinacota a Valparaíso), rm, sur (O'Higgins a Los Lagos) y austral (Aysén y Magallanes).
  zona:"sur",
  // Línea de tiempo del aviso. grupo une cada paso con sus etapas; cuando es la fecha de un paso interno.
  pasos:[
    {nombre:"Cupos", grupo:"cupos"},
    {nombre:"Postulación", grupo:"postulacion"},
    {nombre:"Matrícula", grupo:"matricula"},
    {nombre:"Anótate en la Lista", grupo:"anotate"},
    {nombre:"Retorno de pendientes", cuando:"Marzo"}
  ],
  etapas:[
    {nombre:"Reporte de cupos", grupo:"cupos", desde:"2026-05-04", hasta:"2026-06-11", orden:2, hacer:"Informa a Mineduc los cupos por nivel.", ir:["cursos","Ver cupos"]},
    {nombre:"Postulación principal", grupo:"postulacion", desde:"2026-08-04", hasta:"2026-08-27", orden:2, hacer:"Orienta a las familias para que postulen en el SAE."},
    {nombre:"Resultados y respuesta de las familias", grupo:"postulacion", desde:"2026-10-15", hasta:"2026-10-21", orden:2, hacer:"Llama a los asignados para que acepten su vacante."},
    {nombre:"Resultados de listas de espera", grupo:"postulacion", desde:"2026-10-28", hasta:"2026-10-29", orden:2, hacer:"Llama a quienes obtuvieron vacante en la lista de espera."},
    {nombre:"Postulación complementaria", grupo:"postulacion", desde:"2026-11-10", hasta:"2026-11-17", orden:2, hacer:"Avisa a las familias sin colegio que aún pueden postular."},
    {nombre:"Resultados complementarios", grupo:"postulacion", desde:"2026-12-01", hasta:"2026-12-03", orden:2, hacer:"Recibe la lista de asignados y prepara la matrícula."},
    {nombre:"Matrícula de antiguos y asignados por SAE", grupo:"matricula", desde:"2026-12-09", hasta:{norte:"2026-12-22", rm:"2026-12-22", sur:"2026-12-22", austral:"2026-12-29"}, orden:1,
      hacer:"Matricula a los asignados dentro del plazo: después pierden su vacante."},
    {nombre:"Anótate en la Lista: repitentes", grupo:"anotate", desde:"2026-12-09", hasta:"2026-12-10", orden:2, hacer:"Recibe a los repitentes que pidieron vacante."},
    {nombre:"Anótate en la Lista: estudiantes sin asignación", grupo:"anotate", desde:"2026-12-11", hasta:{norte:"2026-12-13", rm:"2026-12-17", sur:"2026-12-15", austral:"2026-12-15"}, orden:2,
      hacer:"Recibe a los estudiantes sin asignación que pidieron vacante."},
    {nombre:"Anótate en la Lista: público general", grupo:"anotate", desde:{norte:"2026-12-14", rm:"2026-12-18", sur:"2026-12-16", austral:"2026-12-16"}, orden:2,
      hacer:"Llama a las familias anotadas: tienen 2 días hábiles para responder."},
    {nombre:"Solicitud de reducción de cupos", desde:"2026-12-21", hasta:"2027-01-29", orden:3, hacer:"Decide con el director si se pide reducir cupos.", ir:["cursos","Ver cupos"]}
  ]
};

// Etiquetas del estado de matrícula. Las cifras por colegio están en datos-red.js.
var ESTADO_MATRICULA = {
  anio:"2027",
  cupo:45, // cupo aproximado por curso
  situaciones:["En contacto","Acuerdo de reserva","Indecisión","Caso borde","Cambio por fuerza mayor"],
  motivos:["Sin respuesta de la familia","Faltan documentos","Espera cupo en otro colegio","Razones económicas","Sin motivo informado"]
};

// Registro de captación: personas ficticias. Cada tipo tiene sus propios orígenes y estados.
// logrado: estado que cuenta como matrícula formalizada en el resumen.
// cerrados: estados sin gestión pendiente. perdido: estado que pide destino y causa.
// colegio: posición en RED. plazo: fecha de cumplimiento de la próxima acción. folio: respaldo de la matrícula efectiva.
// seguimiento: gestiones con la familia, de lo más reciente a lo más antiguo.
var CAPTACION = {
  anio:"2027",
  corte:"2026-12-28", // día que toman como «hoy» las fechas de ejemplo; app.js las mueve al día actual
  equipo:["Encargado de admisión","Director"],
  // Situaciones que pasan al director y lo que debe decidir. La indecisión pasa después del segundo contacto.
  derivaciones:{
    "Indecisión":"Llamado o entrevista, y fecha de cumplimiento",
    "Caso borde":"Definir solución, responsable y plazo",
    "Cambio por fuerza mayor":"Validar el cierre y su efecto en el nivel"
  },
  etapas:[
    {paso:"Priorizar niveles y metas", rol:"Director", nota:"Revisa el avance y la planilla por nivel."},
    {paso:"Contactar y registrar", rol:"Encargado de admisión", nota:"Continuidad y SAE por separado, con cada gestión anotada."},
    {paso:"Resolver derivaciones", rol:"Director", nota:"Decide al día hábil siguiente. Los casos borde se derivan el mismo día."},
    {paso:"Formalizar y controlar", rol:"Admisión y director", nota:"Matrícula con respaldo, reporte diario y metas semanales por nivel."},
    {paso:"Entregar la cartera de verano", rol:"Colegio y nivel central", nota:"Antes de vacaciones, los pendientes pasan al nivel central con su historial."},
    {paso:"Retomar en marzo", rol:"Nivel central y colegio", nota:"El colegio recibe las novedades de enero y febrero y reasigna los casos."}
  ],
  medios:["Teléfono","Entrevista","Correo","Visita al colegio"],
  cursos:["Prekínder","Kínder","1° básico","2° básico","3° básico","4° básico","5° básico","6° básico","7° básico","8° básico","I medio","II medio","III medio","IV medio"],
  tipos:{
    nuevo:{nombre:"Nuevo", plural:"Nuevos", logrado:"Matriculado", perdido:"Desistió", cerrados:["Matriculado","Desistió"],
      origenes:["Formulario web","Redes sociales","Puertas abiertas","Recomendación","Asignación SAE","Anótate en la Lista"],
      estados:["Interesado","Contactado","Visita agendada","Orientado al SAE","Acuerdo de reserva","Indecisión","Cambio por fuerza mayor","Matriculado","Desistió"]},
    continuidad:{nombre:"Continuidad", plural:"Continuidad", logrado:"Renovado", perdido:"No continúa", cerrados:["Renovado","No continúa"],
      origenes:["Nómina de vigentes"],
      estados:["Por contactar","Contactado","Acuerdo de reserva","Indecisión","Caso borde","Cambio por fuerza mayor","Renovado","No continúa"]}
  },
  // Por qué la familia aún no concreta la matrícula, mientras sigue en gestión.
  motivos:ESTADO_MATRICULA.motivos,
  registros:[
    {tipo:"nuevo", colegio:0, estudiante:"Emilia Rojas", rut:"99.000.101-4", apoderado:"Carolina Rojas", telefono:"9 0000 0101", correo:"apoderado1@example.org", curso:"4° básico", origen:"Formulario web", estado:"Interesado", accion:"Llamar para orientar", responsable:"Encargado de admisión", plazo:"2026-12-29"},
    {tipo:"nuevo", colegio:0, estudiante:"Martín Pérez", rut:"99.000.102-2", apoderado:"Javier Pérez", telefono:"9 0000 0102", correo:"apoderado2@example.org", curso:"1° básico", origen:"Asignación SAE", estado:"Acuerdo de reserva", accion:"Pedir certificado de nacimiento", motivo:"Faltan documentos", responsable:"Encargado de admisión", plazo:"2026-12-26",
      seguimiento:[
        {fecha:"2026-12-21", autor:"Encargado de admisión", medio:"Correo", nota:"Reserva acordada. Se envió la lista de documentos que faltan.", estado:"Acuerdo de reserva"}
      ]},
    {tipo:"nuevo", colegio:0, estudiante:"Agustina Pino", rut:"99.000.103-0", apoderado:"Laura Pino", telefono:"9 0000 0103", correo:"apoderado3@example.org", curso:"7° básico", origen:"Asignación SAE", estado:"Indecisión", accion:"Entrevista con Dirección", motivo:"Espera cupo en otro colegio", responsable:"Director", plazo:"2026-12-29",
      seguimiento:[
        {fecha:"2026-12-23", autor:"Encargado de admisión", medio:"Teléfono", nota:"Sigue esperando respuesta de otro colegio. Segundo contacto sin decisión.", estado:"Indecisión"},
        {fecha:"2026-12-18", autor:"Encargado de admisión", medio:"Teléfono", nota:"La familia espera respuesta de otro colegio antes de decidir.", estado:"Contactado"}
      ]},
    {tipo:"nuevo", colegio:1, estudiante:"Matías Vera", rut:"99.000.104-9", apoderado:"Pedro Vera", telefono:"9 0000 0104", correo:"apoderado4@example.org", curso:"2° básico", origen:"Anótate en la Lista", estado:"Interesado", accion:"Avisar si hay vacante", responsable:"Encargado de admisión", plazo:"2027-01-04"},
    {tipo:"nuevo", colegio:1, estudiante:"Antonia Muñoz", rut:"99.000.105-7", apoderado:"Daniela Muñoz", telefono:"9 0000 0105", correo:"apoderado5@example.org", curso:"I medio", origen:"Puertas abiertas", estado:"Visita agendada", accion:"Recibir a la familia", responsable:"Encargado de admisión", plazo:"2026-12-28",
      seguimiento:[
        {fecha:"2026-12-22", autor:"Encargado de admisión", medio:"Teléfono", nota:"La familia quiere conocer el colegio. Se agenda visita.", estado:"Visita agendada"}
      ]},
    {tipo:"nuevo", colegio:0, estudiante:"Tomás Vidal", rut:"99.000.106-5", apoderado:"Paula Vidal", telefono:"9 0000 0106", correo:"apoderado6@example.org", curso:"Kínder", origen:"Asignación SAE", estado:"Matriculado", folio:"MAT-2027-0006",
      seguimiento:[
        {fecha:"2026-12-17", autor:"Encargado de admisión", medio:"Visita al colegio", nota:"Entregó los documentos y firmó la matrícula.", estado:"Matriculado"}
      ]},
    {tipo:"continuidad", colegio:2, estudiante:"Sofía Lagos", rut:"99.000.107-3", apoderado:"Andrés Lagos", telefono:"9 0000 0107", correo:"apoderado7@example.org", curso:"5° básico", origen:"Nómina de vigentes", estado:"Renovado", folio:"MAT-2027-0007",
      seguimiento:[
        {fecha:"2026-12-14", autor:"Encargado de admisión", medio:"Correo", nota:"Confirma que continúa y firma la renovación.", estado:"Renovado"}
      ]},
    {tipo:"continuidad", colegio:0, estudiante:"Lucas González", rut:"99.000.108-1", apoderado:"Marta González", telefono:"9 0000 0108", correo:"apoderado8@example.org", curso:"7° básico", origen:"Nómina de vigentes", estado:"Indecisión", accion:"Agendar entrevista", motivo:"Razones económicas", responsable:"Encargado de admisión", plazo:"2026-12-29",
      seguimiento:[
        {fecha:"2026-12-18", autor:"Encargado de admisión", medio:"Teléfono", nota:"El apoderado pide conversar sobre el arancel antes de decidir.", estado:"Indecisión"}
      ]},
    {tipo:"continuidad", colegio:3, estudiante:"Isidora Fuentes", rut:"99.000.109-K", apoderado:"Rodrigo Fuentes", telefono:"9 0000 0109", correo:"apoderado9@example.org", curso:"II medio", origen:"Nómina de vigentes", estado:"Por contactar", accion:"Primer llamado", responsable:"Encargado de admisión", plazo:"2026-12-29"},
    {tipo:"continuidad", colegio:0, estudiante:"Joaquín Silva", rut:"99.000.110-3", apoderado:"Rosa Silva", telefono:"9 0000 0110", correo:"apoderado10@example.org", curso:"6° básico", origen:"Nómina de vigentes", estado:"Caso borde", accion:"Definir solución y plazo", responsable:"Director", plazo:"2026-12-28",
      seguimiento:[
        {fecha:"2026-12-22", autor:"Encargado de admisión", medio:"Entrevista", nota:"Situación familiar que requiere una decisión de Dirección.", estado:"Caso borde"}
      ]},
    {tipo:"continuidad", colegio:1, estudiante:"Benjamín Mora", rut:"99.000.111-1", apoderado:"Elena Mora", telefono:"9 0000 0111", correo:"apoderado11@example.org", curso:"3° básico", origen:"Nómina de vigentes", estado:"Cambio por fuerza mayor", accion:"Validar el cierre", destino:"Otro colegio", causa:"Cambio de domicilio", responsable:"Director", plazo:"2026-12-29",
      seguimiento:[
        {fecha:"2026-12-22", autor:"Encargado de admisión", medio:"Entrevista", nota:"La familia confirma que se muda y ya tiene cupo en otro colegio.", estado:"Cambio por fuerza mayor"},
        {fecha:"2026-12-02", autor:"Encargado de admisión", medio:"Teléfono", nota:"La apoderada cuenta que evalúan cambiarse de comuna.", estado:"Contactado"}
      ]},
    {tipo:"continuidad", colegio:4, estudiante:"Josefa Araya", rut:"99.000.112-K", apoderado:"Miguel Araya", telefono:"9 0000 0112", correo:"apoderado12@example.org", curso:"III medio", origen:"Nómina de vigentes", estado:"No continúa", destino:"Exámenes libres", causa:"Necesita otra modalidad de estudio",
      seguimiento:[
        {fecha:"2026-12-11", autor:"Director", medio:"Entrevista", nota:"Se valida el cierre con la familia.", estado:"No continúa"},
        {fecha:"2026-12-10", autor:"Encargado de admisión", medio:"Entrevista", nota:"Rendirá exámenes libres porque sus horarios de entrenamiento no calzan con la jornada.", estado:"Indecisión"}
      ]}
  ]
};

// Etiquetas de las salidas. Las cifras por colegio están en datos-red.js.
var SALIDAS = {
  inicial:"2026",
  destinos:["Otro colegio","Exámenes libres","Sin destino informado"],
  causas:["Cambio de domicilio","Busca otro proyecto educativo","Razones económicas","Distancia o transporte","Convivencia escolar","Necesita otra modalidad de estudio","Sin causa informada"]
};

var EN_ESTRUCTURACION = [
  {nombre:"Repositorio documental", nota:"Núcleo común para todas las áreas."},
  {nombre:"Reportes y cargas externas", nota:"Formatos para SIGE, Nubox y Workera."}
];
