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
    id:"matricula", nombre:"Matrícula y cierre de año", estado:"Propuesta recibida, en revisión", clase:"warn",
    resumen:"Matrícula y cierre del año escolar.",
    roles:"Por definir. La propuesta fue enviada el 4 de diciembre a Ricardo Rosales y Miguel Vilches.",
    debe:["Detalle pendiente: el archivo de la propuesta aún no está revisado."],
    pendientes:["Revisar la propuesta recibida.", "Confirmar roles de Ricardo Rosales y Miguel Vilches."],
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
  {nombre:"Casos reservados y convivencia", nota:"Ley 21.809. Acceso restringido y la IA queda excluida por defecto."},
  {nombre:"Repositorio documental", nota:"Núcleo común para todas las áreas."},
  {nombre:"Reportes y cargas externas", nota:"Formatos para SIGE, Nubox y Workera."}
];
