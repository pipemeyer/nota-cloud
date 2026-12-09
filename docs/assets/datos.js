var MODULOS = [
  {
    id:"laboral", nombre:"Plataforma laboral", estado:"Propuesta detallada", clase:"ok",
    resumen:"Contratación, anexos, término laboral, carpeta por persona y fiscalización.",
    roles:"Director, Directorio (Académica y Financiera), abogado, área laboral central y trabajador.",
    flujo:[
      {paso:"Solicitud", rol:"Director", nota:"Solicita la contratación."},
      {paso:"Autorización", rol:"Directorio (Académica y Financiera)", nota:"Autoriza la contratación."},
      {paso:"Ficha", rol:"Por definir", nota:"Cinco documentos. Revisar datos personales (Ley 21.719)."},
      {paso:"Validación", rol:"Abogado", nota:"Valida la ficha antes del contrato."},
      {paso:"Contrato", rol:"Por definir", nota:"Se genera desde modelo."}
    ],
    roles_lista:["Director","Directorio (Académica y Financiera)","Abogado","Área laboral central","Trabajador"],
    matriz:{
      columnas:["Director","Directorio","Abogado","Área laboral","Trabajador"],
      filas:[
        {funcion:"Solicitar contratación", celdas:["Solicita","—","—","—","—"]},
        {funcion:"Autorizar contratación", celdas:["—","Autoriza","—","—","—"]},
        {funcion:"Validar ficha", celdas:["—","—","Valida","—","—"]},
        {funcion:"Ajuste de remuneración en anexos", celdas:["—","Autoriza","—","—","—"]}
      ]
    },
    debe:[
      "Contratación: solicitud del director, autorización Académica y Financiera, ficha con cinco documentos, validación del abogado y contrato desde modelo.",
      "Anexos de contrato: ajuste de remuneración con autorización del Directorio.",
      "Término laboral: propuesta con motivo y antecedentes, finiquito, firma, pago y registro en Mi DT.",
      "Carpeta laboral por persona: ingreso, contratos, remuneraciones, jornada y término.",
      "Reportes y cargas hacia Nubox, Numenus, Workera y SIGE.",
      "Fiscalización: requerimientos de la Dirección del Trabajo y de la Superintendencia de Educación."
    ],
    pendientes:[
      "Matriz de permisos por rol: completar las celdas en «—».",
      "Quién completa la ficha y quién genera el contrato.",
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
    resumen:"Admisión y matrícula, becas, aranceles y pagarés, cierre académico y envíos a Mineduc.",
    roles:"Encargado de admisión y matrícula, apoderado, comisión de becas, administración, recaudación, nivel central, director, profesor jefe, UTP y encargado SIGE.",
    flujo_titulo:"Procesos y responsables",
    flujo:[
      {paso:"Admisión y matrícula", rol:"Encargado de matrícula, apoderado y profesor", nota:"Formulario web propio, nóminas SAE y SIGE, ficha única y formalización."},
      {paso:"Becas", rol:"Comisión de becas, administración y apoderado", nota:"Convocatoria, postulación, ranking revisable, apelación y resolución."},
      {paso:"Aranceles y pagarés", rol:"Recaudación, director, nivel central y administración", nota:"Cuenta familiar, regularizaciones y custodia del pagaré."},
      {paso:"Cierre académico", rol:"Director, profesor jefe y UTP", nota:"Seguimiento, planes de acompañamiento, casos especiales y situación final."},
      {paso:"Envíos Mineduc", rol:"Encargado SIGE y director", nota:"Archivos para SAE y SIGE, firma de actas y constancias."}
    ],
    debe:[
      "Admisión: formulario web propio con aviso de privacidad, bandeja del encargado e importación de nóminas SAE y SIGE.",
      "Ficha única del estudiante y expediente con documentos firmados (ficha, PEI, RICE, autorizaciones y pagaré si aplica).",
      "Becas: convocatoria versionada, postulación con RSH y liquidaciones, ranking revisable, apelación y aplicación al arancel.",
      "Cuenta familiar: cargos, becas, pagos y recibos; regularizaciones resueltas por el nivel central.",
      "Pagarés: control de integridad, notaría y ubicación del original.",
      "Cierre académico: avance por curso, planes de acompañamiento, validación por UTP y decisiones fundadas.",
      "Salidas para SAE y SIGE (matrícula, situación final) con constancia de cada carga."
    ],
    pendientes:[
      "Confirmar roles de Ricardo Rosales y Miguel Vilches. La versión actualizada (3 de diciembre) se envió el 7 de diciembre a Pilar Mallea.",
      "Datos sensibles: antecedentes económicos, salud o discapacidad en becas, e informes de acompañamiento. Definir quién los ve.",
      "Régimen por colegio: qué funciones financieras aplican a colegios pagados y gratuitos.",
      "Convivencia con Colegium, EduFácil y el sistema de becas externo.",
      "Confirmar canal de carga a SIGE (planilla o API)."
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
    id:"fiscalizacion", nombre:"Fiscalización", estado:"Propuesta recibida, en revisión", clase:"warn",
    resumen:"Respuesta y defensa frente a requerimientos de fiscalización.",
    roles:"Por definir.",
    debe:["Detalle pendiente: el archivo de la propuesta aún no está revisado."],
    pendientes:["Revisar la propuesta recibida el 4 de diciembre."],
    prototipo:false
  }
];

var EN_ESTRUCTURACION = [
  {nombre:"Repositorio documental", nota:"Núcleo común para todas las áreas."},
  {nombre:"Reportes y cargas externas", nota:"Formatos para SIGE, Nubox y Workera."}
];
