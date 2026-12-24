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
    (m.panel === "matricula" ? panelMatricula() : '')+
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
    dato("Renovación de antiguos", d.renovados+" de "+d.porRenovar, (d.porRenovar - d.renovados)+(d.cerrado || d.proyeccion !== null ? " no renovaron" : " pendientes"))+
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
});
