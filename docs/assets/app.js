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
    (m.panel === "matricula" ? panelMatricula()+registroCaptacion()+graficosSalidas() : '')+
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

function registroCaptacion(){
  var tipos = Object.keys(CAPTACION.tipos).map(function(t){
    return '<option value="'+t+'">'+esc(CAPTACION.tipos[t].nombre)+'</option>';
  }).join("");
  return '<section class="panel" aria-labelledby="cap-titulo"><h2 id="cap-titulo">Registro de captación '+CAPTACION.anio+'</h2>'+
    '<p class="muted">Seguimiento de estudiantes nuevos y de los actuales que podrían continuar. Personas ficticias: lo que agregues o cambies aquí se borra al recargar, así que no escribas datos reales.</p>'+
    '<h3 class="solo-lector">Resumen</h3><div id="cap-resumen" class="datos"></div>'+
    '<div class="filtros"><label>Mostrar<select id="cap-filtro"><option value="">Nuevos y continuidad</option>'+
    '<option value="nuevo">Solo nuevos</option><option value="continuidad">Solo continuidad</option></select></label></div>'+
    '<div class="tabla"><table role="table" class="captacion" aria-labelledby="cap-titulo"><thead role="rowgroup"><tr role="row">'+
    ["Estudiante","Tipo","Curso "+CAPTACION.anio,"Origen","Estado","Próxima acción o motivo"].map(function(c){
      return '<th role="columnheader" scope="col">'+c+'</th>';
    }).join("")+'</tr></thead><tbody role="rowgroup" id="cap-filas"></tbody></table></div>'+
    '<details class="agregar"><summary>Agregar al registro</summary><form id="cap-form" autocomplete="off"><div class="campos">'+
    '<label>Tipo<select name="tipo">'+tipos+'</select></label>'+
    '<label>Estudiante<input name="estudiante" required maxlength="80"></label>'+
    '<label>Apoderado<input name="apoderado" required maxlength="80"></label>'+
    '<label>Curso '+CAPTACION.anio+'<select name="curso">'+opciones(CAPTACION.cursos)+'</select></label>'+
    '<label>Origen<select name="origen"></select></label>'+
    '<label>Estado<select name="estado"></select></label>'+
    '<label>Próxima acción (opcional)<input name="accion" maxlength="80"></label>'+
    '</div><button type="submit" class="primary">Agregar</button></form></details>'+
    '<p id="cap-aviso" class="muted" role="status"></p></section>';
}

function resumenCaptacion(){
  return Object.keys(CAPTACION.tipos).map(function(t){
    var tipo = CAPTACION.tipos[t];
    var suyos = CAPTACION.registros.filter(function(r){ return r.tipo === t; });
    var logrados = suyos.filter(function(r){ return r.estado === tipo.logrado; }).length;
    var abiertos = suyos.filter(function(r){ return tipo.cerrados.indexOf(r.estado) < 0; }).length;
    return dato(tipo.plural, suyos.length, tipo.logrado+": "+logrados+" · En gestión: "+abiertos);
  }).join("");
}

// Si la familia no sigue, en vez de la próxima acción se pide el motivo.
function siguientePaso(r, i){
  var tipo = CAPTACION.tipos[r.tipo];
  if(r.estado === tipo.perdido) return '<select data-fila="'+i+'" data-campo="motivo" aria-label="Motivo de '+esc(r.estudiante)+'">'+
    opciones(SALIDAS.motivos, r.motivo || "Sin motivo informado")+'</select>';
  return esc(tipo.cerrados.indexOf(r.estado) < 0 && r.accion ? r.accion : "Sin acción pendiente");
}

function filasCaptacion(filtro){
  return CAPTACION.registros.map(function(r, i){
    if(filtro && r.tipo !== filtro) return "";
    var tipo = CAPTACION.tipos[r.tipo];
    var celda = function(col, html){ return '<td role="cell" data-col="'+esc(col)+'">'+html+'</td>'; };
    return '<tr role="row"><th role="rowheader" scope="row">'+esc(r.estudiante)+'<span class="muted">Apoderado: '+esc(r.apoderado)+'</span></th>'+
      celda("Tipo", esc(tipo.nombre))+
      celda("Curso "+CAPTACION.anio, esc(r.curso))+
      celda("Origen", esc(r.origen))+
      celda("Estado", '<select data-fila="'+i+'" data-campo="estado" aria-label="Estado de '+esc(r.estudiante)+'">'+opciones(tipo.estados, r.estado)+'</select>')+
      celda("Próxima acción o motivo", siguientePaso(r, i))+'</tr>';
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
  // Al cambiar el estado no se vuelve a dibujar la tabla, para no perder el foco del teclado.
  filas.addEventListener("change", function(e){
    var r = CAPTACION.registros[e.target.dataset.fila];
    r[e.target.dataset.campo] = e.target.value;
    if(e.target.dataset.campo === "motivo"){
      aviso.textContent = "Motivo de "+r.estudiante+": "+r.motivo+".";
      return;
    }
    e.target.closest("tr").lastElementChild.innerHTML = siguientePaso(r, e.target.dataset.fila);
    resumir();
    aviso.textContent = r.estudiante+" quedó en «"+r.estado+"».";
  });
  form.elements.tipo.addEventListener("change", segunTipo);
  form.addEventListener("submit", function(e){
    e.preventDefault();
    var r = {};
    ["tipo","estudiante","apoderado","curso","origen","estado","accion"].forEach(function(k){ r[k] = form.elements[k].value.trim(); });
    var falta = ["estudiante","apoderado"].filter(function(k){ return !r[k]; })[0];
    if(falta){
      aviso.textContent = "Falta el nombre del "+falta+".";
      form.elements[falta].focus();
      return;
    }
    CAPTACION.registros.unshift(r);
    if(filtro.value && filtro.value !== r.tipo) filtro.value = "";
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
  return '<section class="panel" aria-labelledby="sal-titulo"><h2 id="sal-titulo">Salidas de estudiantes y sus motivos</h2>'+
    '<p class="muted">Cifras ficticias. Suma a quienes no renovaron para ese año y a quienes se retiraron durante el año.</p>'+
    '<div class="graficos"><div><h3 id="sal-anios">Salidas por año</h3>'+
    '<p class="leyenda muted"><span><i class="retiros"></i>Se retiraron en el año</span><span><i class="no-renovaron"></i>No renovaron</span></p>'+
    '<ul class="columnas" aria-labelledby="sal-anios">'+columnas+'</ul></div>'+
    '<div><h3 id="sal-motivos">Por qué se fueron</h3>'+
    '<div class="filtros"><label>Año<select id="sal-anio"><option value="">Todos los años</option>'+opciones(anios, SALIDAS.inicial)+'</select></label></div>'+
    '<ul class="barras" id="sal-barras" aria-labelledby="sal-motivos"></ul></div></div>'+
    '<details class="agregar"><summary>Ver los datos en tabla</summary><div class="tabla"><table role="table" aria-labelledby="sal-titulo"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">Salidas</th>'+
    anios.map(function(a){ return '<th role="columnheader" scope="col">'+a+'</th>'; }).join("")+'</tr></thead><tbody role="rowgroup">'+
    fila("Total", anios.map(totalSalidas))+
    fila("No renovaron", anios.map(function(a){ return SALIDAS.anios[a].noRenovaron; }))+
    fila("Se retiraron en el año", anios.map(function(a){ return SALIDAS.anios[a].retiros; }))+
    SALIDAS.motivos.map(function(m, i){ return fila(m, anios.map(function(a){ return SALIDAS.anios[a].motivos[i]; })); }).join("")+
    '</tbody></table></div></details><p id="sal-aviso" class="solo-lector" role="status"></p></section>';
}

function barrasMotivos(anio){
  var anios = anio ? [anio] : Object.keys(SALIDAS.anios);
  var total = anios.reduce(function(t, a){ return t + totalSalidas(a); }, 0);
  var filas = SALIDAS.motivos.map(function(m, i){
    return {motivo:m, n:anios.reduce(function(t, a){ return t + SALIDAS.anios[a].motivos[i]; }, 0)};
  }).sort(function(a, b){ return b.n - a.n; });
  return filas.map(function(f){
    return '<li data-dato="'+porcentaje(f.n, total)+' de las salidas"><span>'+esc(f.motivo)+'</span>'+
      '<span class="pista"><span class="barra" style="width:'+(f.n / filas[0].n * 85)+'%"></span><strong>'+f.n+'</strong></span></li>';
  }).join("");
}

function activarSalidas(){
  var anio = document.getElementById("sal-anio");
  if(!anio) return;
  var pintar = function(){ document.getElementById("sal-barras").innerHTML = barrasMotivos(anio.value); };
  anio.addEventListener("change", function(){
    pintar();
    document.getElementById("sal-aviso").textContent = "Motivos actualizados: "+anio.options[anio.selectedIndex].text+".";
  });
  pintar();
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
  activarCaptacion();
  activarSalidas();
});
