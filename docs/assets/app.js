var B = /\/modulos\//.test(location.pathname) ? "../" : "";
var PAGINAS = [
  {id:"inicio", nombre:"Inicio", href:"inicio.html"},
  {id:"laboral", nombre:"Plataforma laboral", href:"modulos/laboral.html"},
  {id:"compras", nombre:"Módulo de compras", href:"modulos/compras.html"},
  {id:"matricula", nombre:"Matrícula y cierre de año", href:"modulos/matricula.html"},
  {id:"remuneraciones", nombre:"Remuneraciones y contabilidad", href:"modulos/remuneraciones.html"},
  {id:"convivencia", nombre:"Convivencia educativa", href:"modulos/convivencia.html"},
  {id:"fiscalizacion", nombre:"Fiscalización y defensa", href:"modulos/fiscalizacion.html"},
  {id:"estructuracion", nombre:"En estructuración", href:"en-estructuracion.html"},
  {id:"prototipo", nombre:"Prototipo de flujos", href:"prototipo/"}
];

function esc(s){ return String(s==null?"":s).replace(/[&<>"']/g, function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];}); }

function menu(act){
  var links = PAGINAS.map(function(p){
    return '<a href="'+B+p.href+'"'+(p.id===act?' class="active" aria-current="page"':'')+'>'+esc(p.nombre)+'</a>';
  }).join("");
  return '<div class="marca"><img src="'+B+'assets/logo.svg" alt="">Nota Cloud'+
    '<button type="button" class="menu-btn" aria-expanded="false" aria-controls="menu">Menú</button></div>'+
    '<nav id="menu">'+links+'</nav>';
}

function inicio(){
  var tarjetas = MODULOS.map(function(m){
    return '<a class="card" href="'+B+'modulos/'+m.id+'.html">'+
      '<span class="badge '+m.clase+'">'+esc(m.estado)+'</span>'+
      '<h2>'+esc(m.nombre)+'</h2>'+
      '<p class="muted">'+esc(m.resumen)+'</p></a>';
  }).join("");
  return '<div class="banner">Aún en estructuración. Esta maqueta muestra lo que tenemos estudiado; los módulos marcados como propuesta no están implementados.</div>'+
    '<h1>Inicio</h1><p class="muted">Elige un módulo en el menú o en las tarjetas.</p>'+
    '<div class="grid" style="margin-top:14px">'+tarjetas+'</div>'+
    '<h2 class="sec">Por estructurar</h2><p><a href="'+B+'en-estructuracion.html">Ver lo que sigue en estructuración</a></p>'+
    '<h2 class="sec">Prototipo de flujos</h2><p class="muted">Recorrido paso a paso de Contratación y Compras, con notas de validación.</p>'+
    '<p><a href="'+B+'prototipo/">Abrir prototipo de flujos</a></p>';
}

function estructuracion(){
  var items = EN_ESTRUCTURACION.map(function(e){
    return '<li><strong style="font-weight:500">'+esc(e.nombre)+'</strong>: <span class="muted">'+esc(e.nota)+'</span></li>';
  }).join("");
  return '<h1>En estructuración</h1><p class="muted">Temas que todavía no tienen propuesta detallada.</p><ul>'+items+'</ul>';
}

function vistaModulo(m){
  var lista = function(arr){ return '<ul>'+arr.map(function(x){return '<li>'+conTema(x)+'</li>';}).join("")+'</ul>'; };
  var html = '<span class="badge '+m.clase+'">'+esc(m.estado)+'</span>'+
    '<h1>'+esc(m.nombre)+'</h1>'+
    '<p class="muted">'+esc(m.resumen)+'</p>'+
    (m.panel === "matricula" ? panelMatricula()+estadoMatricula()+registroCaptacion()+graficosSalidas() : '')+
    '<section class="pendientes"><h2>Pendiente de validar ('+m.pendientes.length+')</h2>'+lista(m.pendientes)+'</section>'+
    '<h2 class="sec">Roles</h2><p>'+esc(m.roles)+'</p>';
  if(m.flujo){
    html += '<h2 class="sec">'+esc(m.flujo_titulo||"Flujo de contratación")+'</h2><ol class="flujo">'+m.flujo.map(function(f,i){
      return '<li><span class="n">'+(i+1)+'</span><strong>'+esc(f.paso)+'</strong>'+
        '<span class="rol">'+esc(f.rol)+'</span><span class="muted">'+esc(f.nota)+'</span></li>';
    }).join("")+'</ol>';
  }
  if(m.matriz) html += tabla(m.matriz);
  html += '<h2 class="sec">Qué debe tener</h2>'+lista(m.debe)+
    (m.prototipo ? '<p style="margin-top:16px"><a href="'+B+'prototipo/">Ver flujos en el prototipo</a></p>' : '');
  return html;
}

function miles(n){ return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, "."); }
function porcentaje(parte, total){ return (parte / total * 100).toFixed(1).replace(".", ",") + "%"; }

function panelMatricula(){
  var anios = Object.keys(PANEL_MATRICULA.anios).map(function(a){
    return '<option'+(a === PANEL_MATRICULA.inicial ? ' selected' : '')+'>'+a+'</option>';
  }).join("");
  return '<section class="panel" aria-labelledby="panel-titulo"><h2 id="panel-titulo">Panel de ejemplo</h2>'+
    '<p class="muted">Cifras ficticias. Cambia el año o el perfil para ver cómo responde el panel.</p>'+
    '<div class="filtros"><label>Año<select id="panel-anio">'+anios+'</select></label>'+
    '<label>Ver como<select id="panel-perfil"><option value="finanzas">Director con permiso financiero</option>'+
    '<option value="sin-montos">Perfil sin permiso financiero</option></select></label></div>'+
    '<div id="panel-datos"></div><p id="panel-aviso" class="solo-lector" role="status"></p></section>';
}

function dato(nombre, valor, nota, extra){
  return '<div class="dato"><h4>'+esc(nombre)+'</h4><p class="valor">'+esc(valor)+'</p><p class="muted">'+esc(nota)+'</p>'+(extra||'')+'</div>';
}

function datosMatricula(anio, conMontos){
  var d = PANEL_MATRICULA.anios[anio], sig = Number(anio) + 1;
  var bruto = d.vigente * d.arancel;
  var retirados = d.retiros.reduce(function(t, r){ return t + r[1]; }, 0);
  var porCurso = retirados ? '<details><summary>Ver por curso</summary><ul>'+d.retiros.map(function(r){
    return '<li>'+esc(r[0])+': '+r[1]+'</li>';
  }).join("")+'</ul></details>' : '';
  return '<h3>Admisión</h3><p class="muted">Ingreso y cupos de estudiantes nuevos. A cargo del encargado de admisión.</p><div class="datos">'+
    dato("Cupos informados / matriculados", miles(d.cupos)+" / "+miles(d.vigente), porcentaje(d.vigente, d.cupos)+" de ocupación, con nuevos y antiguos")+
    dato("Nuevos por SAE", d.saeMatriculados+" de "+d.saeAsignados, "Matriculados, del total asignado")+
    dato("Nuevos por otras vías", d.otrasVias, "Con origen y respaldo")+
    '</div>'+
    '<h3>Matrícula</h3><p class="muted">Renovación y formalización de nuevos y antiguos, y seguimiento. A cargo del encargado de matrícula y del director.</p><div class="datos">'+
    dato("Matrícula vigente "+anio, miles(d.vigente), d.cerrado ? "Estudiantes al cierre del año" : "Estudiantes a la fecha de consulta")+
    dato("Capacidad / cupos informados", miles(d.capacidad)+" / "+miles(d.cupos), "Informados al Mineduc para "+anio)+
    dato("Renovación de antiguos", d.renovados+" de "+d.porRenovar, (d.porRenovar - d.renovados)+(d.renovacionCerrada ? " no renovaron" : " pendientes"))+
    dato("Documentos firmados", d.docsFirmados+" de "+d.docsGenerados, (d.docsGenerados - d.docsFirmados)+" firmas pendientes")+
    dato("Proyección de matrícula "+sig, d.proyeccion === null ? "Sin datos" : miles(d.proyeccion), d.proyeccion === null ? "Se calcula durante "+anio : "Antiguos que podrían continuar")+
    dato("Becas de libre disposición", d.becados+" · "+porcentaje(d.becados, d.vigente), "Estudiantes con beca y su porcentaje")+
    dato("Estudiantes retirados", retirados, "Retiros de "+anio, porCurso)+
    dato("Cursos informados", d.cursosInformados === null ? "Por informar" : d.cursosInformados, "Al Mineduc para "+anio)+
    (conMontos ?
      dato("Proyección de ingresos "+anio, "$"+miles(bruto - d.montoBecas), "Ya descuenta $"+miles(d.montoBecas)+" en becas ("+porcentaje(d.montoBecas, bruto)+")")+
      dato("Morosidad", "$"+miles(d.morosidad), "Deuda de "+anio+" a la fecha de consulta") : '')+
    '</div>'+(conMontos ? '' : '<p class="muted">Este perfil no ve ingresos ni morosidad.</p>');
}

function activarPanel(){
  var anio = document.getElementById("panel-anio"), perfil = document.getElementById("panel-perfil");
  if(!anio) return;
  var pintar = function(){
    document.getElementById("panel-datos").innerHTML = datosMatricula(anio.value, perfil.value === "finanzas");
  };
  var cambiar = function(){
    pintar();
    document.getElementById("panel-aviso").textContent = "Panel actualizado: año "+anio.value+", "+perfil.options[perfil.selectedIndex].text+".";
  };
  anio.addEventListener("change", cambiar);
  perfil.addEventListener("change", cambiar);
  pintar();
}

function opciones(lista, elegida){
  return lista.map(function(x){ return '<option'+(x === elegida ? ' selected' : '')+'>'+esc(x)+'</option>'; }).join("");
}

// Descarga filas como CSV con punto y coma, que Excel en español abre en columnas.
function descargar(nombre, filas){
  var texto = filas.map(function(f){
    return f.map(function(v){
      v = String(v == null ? "" : v);
      if(/^[=+\-@\t\r]/.test(v)) v = "'"+v; // evita que Excel lo lea como fórmula
      return '"'+v.replace(/"/g, '""')+'"';
    }).join(";");
  }).join("\r\n");
  var a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob(["\ufeff"+texto], {type:"text/csv;charset=utf-8"}));
  a.download = nombre;
  a.click();
  setTimeout(function(){ URL.revokeObjectURL(a.href); }, 1000);
}

var COLUMNAS_ESTADO = ["Cupos informados","Matriculados","Antiguos sin renovar","SAE sin formalizar","Vacantes"];

function sumar(filas){
  return filas.reduce(function(t, f){ return t.map(function(n, i){ return n + f[i]; }); }, [0,0,0,0,0]);
}

// Vacantes = cupos informados - matriculados. Incluye los lugares de las matrículas pendientes.
function cifrasCurso(c){ return [c[1], c[2], c[3], c[4], c[1] - c[2]]; }

function filasEstado(nivel){
  var n = ESTADO_MATRICULA.niveles;
  if(nivel !== "") return n[nivel].cursos.map(function(c){ return [n[nivel].nivel+" "+c[0]].concat(cifrasCurso(c)); });
  return n.map(function(x){ return [x.nivel].concat(sumar(x.cursos.map(cifrasCurso))); });
}

function estadoMatricula(){
  var cabeza = function(cols){
    return '<thead role="rowgroup"><tr role="row">'+cols.map(function(c){ return '<th role="columnheader" scope="col">'+esc(c)+'</th>'; }).join("")+'</tr></thead>';
  };
  return '<section class="panel" aria-labelledby="est-titulo"><h2 id="est-titulo">Estado de matrícula '+ESTADO_MATRICULA.anio+' por nivel y curso</h2>'+
    '<p class="muted">Cifras ficticias. Elige un nivel para ver sus cursos. Las vacantes son los cupos informados menos los matriculados.</p>'+
    '<div class="filtros"><label>Nivel<select id="est-nivel"><option value="">Todos los niveles</option>'+ESTADO_MATRICULA.niveles.map(function(n, i){
      return '<option value="'+i+'">'+esc(n.nivel)+'</option>';
    }).join("")+'</select></label><button type="button" id="est-bajar">Descargar para Excel</button></div>'+
    '<div class="tabla"><table role="table" class="cifras" aria-labelledby="est-titulo">'+cabeza(["Nivel o curso"].concat(COLUMNAS_ESTADO))+'<tbody role="rowgroup" id="est-filas"></tbody></table></div>'+
    '<h3 id="est-motivos">Motivos de no matrícula</h3><p class="muted">Por qué las familias pendientes aún no concretan, según el seguimiento.</p>'+
    '<div class="tabla"><table role="table" class="cifras" aria-labelledby="est-motivos">'+cabeza(["Motivo","Antiguos sin renovar","SAE sin formalizar"])+'<tbody role="rowgroup">'+
    ESTADO_MATRICULA.motivos.map(function(m){ return filaCifras(m, ["Antiguos sin renovar","SAE sin formalizar"]); }).join("")+
    '</tbody></table></div><p id="est-aviso" class="solo-lector" role="status"></p></section>';
}

function filaCifras(f, columnas){
  return '<tr role="row"><th role="rowheader" scope="row">'+esc(f[0])+'</th>'+f.slice(1).map(function(v, i){
    return '<td role="cell" data-col="'+esc(columnas[i])+'">'+miles(v)+'</td>';
  }).join("")+'</tr>';
}

function activarEstado(){
  var nivel = document.getElementById("est-nivel");
  if(!nivel) return;
  var conTotal = function(filas){ return filas.concat([["Total"].concat(sumar(filas.map(function(f){ return f.slice(1); })))]); };
  var pintar = function(){
    document.getElementById("est-filas").innerHTML = conTotal(filasEstado(nivel.value)).map(function(f){ return filaCifras(f, COLUMNAS_ESTADO); }).join("");
  };
  nivel.addEventListener("change", function(){
    pintar();
    document.getElementById("est-aviso").textContent = "Tabla actualizada: "+nivel.options[nivel.selectedIndex].text+".";
  });
  // La planilla siempre lleva todos los cursos, sin importar el nivel elegido.
  document.getElementById("est-bajar").addEventListener("click", function(){
    var cursos = ESTADO_MATRICULA.niveles.reduce(function(t, n, i){ return t.concat(filasEstado(i)); }, []);
    descargar("estado-matricula-"+ESTADO_MATRICULA.anio+"-ficticio.csv", [["Curso"].concat(COLUMNAS_ESTADO)].concat(conTotal(cursos)));
  });
  pintar();
}

// Filtros del registro. Pendiente = todavía en gestión, sin matricularse ni desistir.
var FILTROS_CAPTACION = {
  todos:{nombre:"Nuevos y continuidad", prueba:function(){ return true; }},
  nuevo:{nombre:"Solo nuevos", prueba:function(r){ return r.tipo === "nuevo"; }},
  continuidad:{nombre:"Solo continuidad", prueba:function(r){ return r.tipo === "continuidad"; }},
  antiguos:{nombre:"Antiguos sin renovar", prueba:function(r){ return r.tipo === "continuidad" && enGestion(r); }},
  sae:{nombre:"SAE sin formalizar", prueba:function(r){ return r.origen === "Asignación SAE" && enGestion(r); }}
};

function enGestion(r){ return CAPTACION.tipos[r.tipo].cerrados.indexOf(r.estado) < 0; }

function registroCaptacion(){
  var tipos = Object.keys(CAPTACION.tipos).map(function(t){
    return '<option value="'+t+'">'+esc(CAPTACION.tipos[t].nombre)+'</option>';
  }).join("");
  return '<section class="panel" aria-labelledby="cap-titulo"><h2 id="cap-titulo">Registro de captación '+CAPTACION.anio+'</h2>'+
    '<p class="muted">Estudiantes nuevos y actuales que podrían continuar. El encargado de matrícula contacta a cada familia y anota el seguimiento. Personas ficticias: lo que agregues o cambies aquí se borra al recargar, así que no escribas datos reales.</p>'+
    '<h3 class="solo-lector">Resumen</h3><div id="cap-resumen" class="datos"></div>'+
    '<div class="filtros"><label>Mostrar<select id="cap-filtro">'+Object.keys(FILTROS_CAPTACION).map(function(f){
      return '<option value="'+f+'">'+FILTROS_CAPTACION[f].nombre+'</option>';
    }).join("")+'</select></label><button type="button" id="cap-bajar">Descargar para Excel</button></div>'+
    '<div class="tabla"><table role="table" class="captacion" aria-labelledby="cap-titulo"><thead role="rowgroup"><tr role="row">'+
    ["Estudiante","Tipo y origen","Curso "+CAPTACION.anio,"Estado","Próxima acción o causa","Última consulta"].map(function(c){
      return '<th role="columnheader" scope="col">'+c+'</th>';
    }).join("")+'</tr></thead><tbody role="rowgroup" id="cap-filas"></tbody></table></div>'+
    '<details class="agregar"><summary>Agregar al registro</summary><form id="cap-form" autocomplete="off"><div class="campos">'+
    '<label>Tipo<select name="tipo">'+tipos+'</select></label>'+
    '<label>Estudiante<input name="estudiante" required maxlength="80"></label>'+
    '<label>Apoderado<input name="apoderado" required maxlength="80"></label>'+
    '<label>Teléfono o correo del apoderado<input name="contacto" maxlength="80"></label>'+
    '<label>Curso '+CAPTACION.anio+'<select name="curso">'+opciones(CAPTACION.cursos)+'</select></label>'+
    '<label>Origen<select name="origen"></select></label>'+
    '<label>Estado<select name="estado"></select></label>'+
    '<label>Próxima acción (opcional)<input name="accion" maxlength="80"></label>'+
    '</div><button type="submit" class="primary">Agregar</button></form></details>'+
    '<p id="cap-aviso" class="muted" role="status"></p><dialog id="seg" class="panel" aria-labelledby="seg-titulo"></dialog></section>';
}

function resumenCaptacion(){
  return Object.keys(CAPTACION.tipos).map(function(t){
    var tipo = CAPTACION.tipos[t];
    var suyos = CAPTACION.registros.filter(function(r){ return r.tipo === t; });
    var logrados = suyos.filter(function(r){ return r.estado === tipo.logrado; }).length;
    var abiertos = suyos.filter(function(r){ return enGestion(r); }).length;
    return dato(tipo.plural, suyos.length, tipo.logrado+": "+logrados+" · En gestión: "+abiertos);
  }).join("");
}

// Si la familia no sigue, en vez de la próxima acción se muestra a dónde se fue y por qué.
function siguientePaso(r){
  var tipo = CAPTACION.tipos[r.tipo];
  if(r.estado === tipo.perdido) return r.causa ? r.destino+": "+r.causa.toLowerCase() : "Falta anotar la causa";
  return enGestion(r) && r.accion ? r.accion : "Sin acción pendiente";
}

function pasoYMotivo(r){
  return esc(siguientePaso(r))+(enGestion(r) && r.motivo ? '<span class="muted">Motivo: '+esc(r.motivo.toLowerCase())+'</span>' : '');
}

function fechaCorta(iso){ return iso.split("-").reverse().join("-"); }

function hoy(){
  var d = new Date(), dos = function(n){ return (n < 10 ? "0" : "")+n; };
  return d.getFullYear()+"-"+dos(d.getMonth() + 1)+"-"+dos(d.getDate());
}

function historial(r){
  var notas = r.seguimiento || [];
  if(!notas.length) return '<p class="muted">Todavía no hay anotaciones.</p>';
  return '<ul class="notas">'+notas.map(function(n){
    return '<li><strong>'+fechaCorta(n.fecha)+' · '+esc(n.medio)+'</strong><span>'+esc(n.nota)+'</span>'+
      '<span class="muted">Resultado: '+esc(n.estado)+' · Anotó: encargado de matrícula</span></li>';
  }).join("")+'</ul>';
}

function fichaSeguimiento(r){
  var tipo = CAPTACION.tipos[r.tipo];
  return '<h2 id="seg-titulo">Seguimiento de '+esc(r.estudiante)+'</h2>'+
    '<p class="muted">'+esc(tipo.nombre)+' · '+esc(r.curso)+' · Apoderado: '+esc(r.apoderado)+' · '+esc(r.contacto || "Sin contacto")+'</p>'+
    historial(r)+
    '<form id="seg-form" class="agregar" autocomplete="off"><h3>Anotar contacto con la familia</h3><div class="campos">'+
    '<label>Fecha<input type="date" name="fecha" required value="'+hoy()+'" max="'+hoy()+'"></label>'+
    '<label>Medio<select name="medio">'+opciones(CAPTACION.medios)+'</select></label>'+
    '<label class="ancho">Qué se conversó<textarea name="nota" required maxlength="400" rows="3" aria-describedby="seg-ayuda"></textarea></label>'+
    '<p id="seg-ayuda" class="muted ancho">Anota solo lo necesario, sin diagnósticos ni detalles de otras personas.</p>'+
    '<label>Resultado<select name="estado">'+opciones(tipo.estados, r.estado)+'</select></label>'+
    '<label data-si="sigue">Próxima acción (opcional)<input name="accion" maxlength="80" value="'+esc(r.accion)+'"></label>'+
    '<label data-si="sigue">Motivo de no matrícula<select name="motivo"><option value="">Por averiguar</option>'+opciones(CAPTACION.motivos, r.motivo)+'</select></label>'+
    '<label data-si="salida">A dónde se va<select name="destino">'+opciones(SALIDAS.destinos, r.destino || "Sin destino informado")+'</select></label>'+
    '<label data-si="salida">Causa<select name="causa">'+opciones(SALIDAS.causas, r.causa || "Sin causa informada")+'</select></label>'+
    '</div><p id="seg-error" class="err" role="alert"></p><div class="acciones"><button type="submit" class="primary">Guardar anotación</button>'+
    '<button type="button" class="quiet" id="seg-cerrar">Cerrar</button></div></form>';
}

function filasCaptacion(filtro){
  return CAPTACION.registros.map(function(r, i){
    if(!FILTROS_CAPTACION[filtro].prueba(r)) return "";
    var tipo = CAPTACION.tipos[r.tipo];
    var celda = function(col, html){ return '<td role="cell" data-col="'+esc(col)+'">'+html+'</td>'; };
    return '<tr role="row"><th role="rowheader" scope="row">'+esc(r.estudiante)+'<span class="muted">Apoderado: '+esc(r.apoderado)+'</span><span class="muted">'+esc(r.contacto || "Sin contacto")+'</span></th>'+
      celda("Tipo y origen", esc(tipo.nombre)+'<span class="muted">'+esc(r.origen)+'</span>')+
      celda("Curso "+CAPTACION.anio, esc(r.curso))+
      celda("Estado", '<select data-fila="'+i+'" aria-label="Estado de '+esc(r.estudiante)+'">'+opciones(tipo.estados, r.estado)+'</select>')+
      celda("Próxima acción o causa", pasoYMotivo(r))+
      celda("Última consulta", '<span class="ultima">'+((r.seguimiento || []).length ? fechaCorta(r.seguimiento[0].fecha) : "Sin consultas")+'</span><button type="button" data-seguir="'+i+'" aria-label="Seguimiento de '+esc(r.estudiante)+'">'+
        "Seguimiento"+'</button>')+'</tr>';
  }).join("");
}

function activarCaptacion(){
  var form = document.getElementById("cap-form");
  if(!form) return;
  var filtro = document.getElementById("cap-filtro"), filas = document.getElementById("cap-filas"), aviso = document.getElementById("cap-aviso");
  var resumir = function(){ document.getElementById("cap-resumen").innerHTML = resumenCaptacion(); };
  var listar = function(){ filas.innerHTML = filasCaptacion(filtro.value); };
  var segunTipo = function(){
    var tipo = CAPTACION.tipos[form.elements.tipo.value];
    form.elements.origen.innerHTML = opciones(tipo.origenes);
    form.elements.estado.innerHTML = opciones(tipo.estados);
  };
  filtro.addEventListener("change", function(){
    listar();
    aviso.textContent = "Se muestran "+filas.rows.length+" registros.";
  });
  document.getElementById("cap-bajar").addEventListener("click", function(){
    var visibles = CAPTACION.registros.filter(FILTROS_CAPTACION[filtro.value].prueba);
    descargar("captacion-"+CAPTACION.anio+"-ficticio.csv", [["Estudiante","Apoderado","Contacto","Tipo","Curso","Origen","Estado","Próxima acción o causa","Motivo de no matrícula","Última consulta","Gestiones"]].concat(visibles.map(function(r){
      var notas = r.seguimiento || [];
      return [r.estudiante, r.apoderado, r.contacto, CAPTACION.tipos[r.tipo].nombre, r.curso, r.origen, r.estado, siguientePaso(r), enGestion(r) ? r.motivo : "",
        notas.length ? fechaCorta(notas[0].fecha) : "", notas.map(function(n){ return fechaCorta(n.fecha)+" "+n.medio+": "+n.nota; }).join(" | ")];
    })));
    aviso.textContent = "Se descargaron "+visibles.length+" registros, según lo que muestra la tabla.";
  });
  // Al cambiar el estado no se vuelve a dibujar la tabla, para no perder el foco del teclado.
  filas.addEventListener("change", function(e){
    var r = CAPTACION.registros[e.target.dataset.fila];
    r.estado = e.target.value;
    e.target.closest("tr").querySelector('[data-col="Próxima acción o causa"]').innerHTML = pasoYMotivo(r);
    resumir();
    aviso.textContent = r.estudiante+" quedó en «"+r.estado+"».";
  });
  filas.addEventListener("click", function(e){
    var boton = e.target.closest("[data-seguir]");
    if(boton) abrirSeguimiento(Number(boton.dataset.seguir), function(texto){ resumir(); listar(); aviso.textContent = texto; });
  });
  form.elements.tipo.addEventListener("change", segunTipo);
  form.addEventListener("submit", function(e){
    e.preventDefault();
    var r = {};
    ["tipo","estudiante","apoderado","contacto","curso","origen","estado","accion"].forEach(function(k){ r[k] = form.elements[k].value.trim(); });
    var falta = ["estudiante","apoderado"].filter(function(k){ return !r[k]; })[0];
    if(falta){
      aviso.textContent = "Falta el nombre del "+falta+".";
      form.elements[falta].focus();
      return;
    }
    CAPTACION.registros.unshift(r);
    if(!FILTROS_CAPTACION[filtro.value].prueba(r)) filtro.value = "todos";
    resumir();
    listar();
    form.reset();
    segunTipo();
    aviso.textContent = r.estudiante+" se agregó al registro como "+CAPTACION.tipos[r.tipo].nombre.toLowerCase()+".";
  });
  segunTipo();
  resumir();
  listar();
}

function abrirSeguimiento(i, alGuardar){
  var r = CAPTACION.registros[i], dialogo = document.getElementById("seg");
  dialogo.innerHTML = fichaSeguimiento(r);
  var form = document.getElementById("seg-form"), campos = form.elements;
  // Próxima acción y motivo de no matrícula, mientras siga en gestión; destino y causa, si se va.
  var segunResultado = function(){
    var tipo = CAPTACION.tipos[r.tipo], estado = campos.estado.value;
    var caso = estado === tipo.perdido ? "salida" : estado === tipo.logrado ? "" : "sigue";
    form.querySelectorAll("[data-si]").forEach(function(l){ l.hidden = l.dataset.si !== caso; });
  };
  var cerrar = function(){
    dialogo.close();
    var boton = document.querySelector('[data-seguir="'+i+'"]');
    if(boton) boton.focus();
  };
  campos.estado.addEventListener("change", segunResultado);
  document.getElementById("seg-cerrar").addEventListener("click", cerrar);
  form.addEventListener("submit", function(e){
    e.preventDefault();
    var nota = campos.nota.value.trim();
    if(!nota){
      document.getElementById("seg-error").textContent = "Escribe qué se conversó.";
      campos.nota.focus();
      return;
    }
    r.estado = campos.estado.value;
    if(r.estado === CAPTACION.tipos[r.tipo].perdido){
      r.destino = campos.destino.value;
      r.causa = campos.causa.value;
    } else {
      r.accion = campos.accion.value.trim();
      r.motivo = campos.motivo.value;
    }
    r.seguimiento = [{fecha:campos.fecha.value, medio:campos.medio.value, nota:nota, estado:r.estado}].concat(r.seguimiento || []);
    r.seguimiento.sort(function(a, b){ return b.fecha.localeCompare(a.fecha); });
    alGuardar("Se guardó la anotación de "+r.estudiante+".");
    cerrar();
  });
  segunResultado();
  dialogo.showModal();
}

function totalSalidas(anio){ return SALIDAS.anios[anio].noRenovaron + SALIDAS.anios[anio].retiros; }

function graficosSalidas(){
  var anios = Object.keys(SALIDAS.anios);
  var mayor = Math.max.apply(null, anios.map(totalSalidas));
  var columnas = anios.map(function(a){
    var d = SALIDAS.anios[a];
    var tramo = function(clase, n, texto){
      return '<span class="tramo '+clase+'" style="height:'+(n / mayor * 150)+'px" data-dato="'+n+' '+texto+'"></span>';
    };
    return '<li><strong>'+totalSalidas(a)+'</strong>'+tramo("retiros", d.retiros, "se retiraron en "+a)+
      tramo("no-renovaron", d.noRenovaron, "no renovaron para "+a)+'<span class="anio">'+a+'</span></li>';
  }).join("");
  var fila = function(nombre, valores){
    return '<tr role="row"><th role="rowheader" scope="row">'+esc(nombre)+'</th>'+valores.map(function(v, i){
      return '<td role="cell" data-col="'+anios[i]+'">'+v+'</td>';
    }).join("")+'</tr>';
  };
  return '<section class="panel" aria-labelledby="sal-titulo"><h2 id="sal-titulo">Salidas de estudiantes y sus causas</h2>'+
    '<p class="muted">Cifras ficticias. Suma a quienes no renovaron para ese año y a quienes se retiraron durante el año.</p>'+
    '<div class="graficos"><div><h3 id="sal-anios">Salidas por año</h3>'+
    '<p class="leyenda muted"><span><i class="retiros"></i>Se retiraron en el año</span><span><i class="no-renovaron"></i>No renovaron</span></p>'+
    '<ul class="columnas" aria-labelledby="sal-anios">'+columnas+'</ul></div>'+
    '<div><h3 id="sal-causas">Por qué se fueron</h3>'+
    '<div class="filtros"><label>Año<select id="sal-anio"><option value="">Todos los años</option>'+opciones(anios, SALIDAS.inicial)+'</select></label>'+
    '<label>Se fueron a<select id="sal-destino"><option value="">Todos los destinos</option>'+SALIDAS.destinos.map(function(d, i){
      return '<option value="'+i+'">'+esc(d)+'</option>';
    }).join("")+'</select></label></div>'+
    '<ul class="barras" id="sal-barras" aria-labelledby="sal-causas"></ul></div></div>'+
    '<details class="agregar"><summary>Ver los datos en tabla</summary><div class="tabla"><table role="table" aria-labelledby="sal-titulo"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">Salidas</th>'+
    anios.map(function(a){ return '<th role="columnheader" scope="col">'+a+'</th>'; }).join("")+'</tr></thead><tbody role="rowgroup">'+
    fila("Total", anios.map(totalSalidas))+
    fila("No renovaron", anios.map(function(a){ return SALIDAS.anios[a].noRenovaron; }))+
    fila("Se retiraron en el año", anios.map(function(a){ return SALIDAS.anios[a].retiros; }))+
    SALIDAS.destinos.map(function(d, i){ return fila("Destino: "+d.toLowerCase(), anios.map(function(a){ return salidasPorDestino(a, i); })); }).join("")+
    SALIDAS.causas.map(function(c, i){ return fila("Causa: "+c.toLowerCase(), anios.map(function(a){ return salidasPorCausa(a, i, ""); })); }).join("")+
    '</tbody></table></div></details><p id="sal-aviso" class="solo-lector" role="status"></p></section>';
}

function barrasCausas(anio, destino){
  var anios = anio ? [anio] : Object.keys(SALIDAS.anios);
  var filas = SALIDAS.causas.map(function(c, i){
    return {causa:c, n:anios.reduce(function(t, a){ return t + salidasPorCausa(a, i, destino); }, 0)};
  }).filter(function(f){ return f.n; }).sort(function(a, b){ return b.n - a.n; });
  var total = filas.reduce(function(t, f){ return t + f.n; }, 0);
  return filas.map(function(f){
    return '<li data-dato="'+porcentaje(f.n, total)+' de estas salidas"><span>'+esc(f.causa)+'</span>'+
      '<span class="pista"><span class="barra" style="width:'+(f.n / filas[0].n * 85)+'%"></span><strong>'+f.n+'</strong></span></li>';
  }).join("");
}

function activarSalidas(){
  var anio = document.getElementById("sal-anio"), destino = document.getElementById("sal-destino");
  if(!anio) return;
  var pintar = function(){ document.getElementById("sal-barras").innerHTML = barrasCausas(anio.value, destino.value); };
  var cambiar = function(){
    pintar();
    document.getElementById("sal-aviso").textContent = "Causas actualizadas: "+anio.options[anio.selectedIndex].text+", "+destino.options[destino.selectedIndex].text+".";
  };
  anio.addEventListener("change", cambiar);
  destino.addEventListener("change", cambiar);
  pintar();
}

// Suma las salidas de una causa. Sin destino, cuenta todos los destinos.
function salidasPorCausa(anio, causa, destino){
  return SALIDAS.anios[anio].causas.reduce(function(t, cifras, d){
    return destino === "" || Number(destino) === d ? t + cifras[causa] : t;
  }, 0);
}

function salidasPorDestino(anio, destino){
  return SALIDAS.anios[anio].causas[destino].reduce(function(t, n){ return t + n; }, 0);
}

// Destaca el tema cuando el texto empieza con «Tema: detalle».
function conTema(x){
  var i = x.indexOf(": ");
  return i > 0 && i < 50 ? '<strong>'+esc(x.slice(0,i+1))+'</strong>'+esc(x.slice(i+1)) : esc(x);
}

// En el celular cada fila se muestra como ficha. Los role conservan la tabla para lectores de pantalla.
function tabla(t){
  var clase = {"Por definir":"definir", "No participa":"vacio", "Sin tareas en la propuesta":"vacio"};
  return '<h2 class="sec">'+esc(t.titulo)+'</h2><div class="tabla"><table role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">'+esc(t.encabezado||"Función")+'</th>'+
    t.columnas.map(function(c){return '<th role="columnheader" scope="col">'+esc(c)+'</th>';}).join("")+'</tr></thead><tbody role="rowgroup">'+
    t.filas.map(function(f){
      return '<tr role="row"><th role="rowheader" scope="row">'+esc(f.funcion)+'</th>'+f.celdas.map(function(c,i){
        return '<td role="cell" data-col="'+esc(t.columnas[i])+'"'+(clase[c]?' class="'+clase[c]+'"':'')+'>'+esc(c)+'</td>';
      }).join("")+'</tr>';
    }).join("")+'</tbody></table></div><p class="muted">'+esc(t.nota)+'</p>';
}

document.addEventListener("DOMContentLoaded", function(){
  var pag = document.body.dataset.pagina;
  var act = pag === "modulo" ? document.body.dataset.modulo : pag;
  var nav = document.getElementById("nav");
  nav.innerHTML = menu(act);
  var btn = nav.querySelector(".menu-btn");
  btn.addEventListener("click", function(){
    var abierto = nav.classList.toggle("abierto");
    btn.setAttribute("aria-expanded", abierto);
  });
  var c = document.getElementById("contenido");
  if(pag === "inicio") c.innerHTML = inicio();
  else if(pag === "estructuracion") c.innerHTML = estructuracion();
  else if(pag === "modulo") c.innerHTML = vistaModulo(MODULOS.filter(function(m){ return m.id === document.body.dataset.modulo; })[0]);
  activarPanel();
  activarEstado();
  activarCaptacion();
  activarSalidas();
});
