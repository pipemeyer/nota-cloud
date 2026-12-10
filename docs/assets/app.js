var B = /\/modulos\//.test(location.pathname) ? "../" : "";
var PAGINAS = [
  {id:"inicio", nombre:"Inicio", href:"inicio.html"},
  {id:"laboral", nombre:"Plataforma laboral", href:"modulos/laboral.html"},
  {id:"compras", nombre:"Módulo de compras", href:"modulos/compras.html"},
  {id:"matricula", nombre:"Matrícula y cierre", href:"modulos/matricula.html"},
  {id:"convivencia", nombre:"Convivencia educativa", href:"modulos/convivencia.html"},
  {id:"fiscalizacion", nombre:"Fiscalización", href:"modulos/fiscalizacion.html"},
  {id:"estructuracion", nombre:"En estructuración", href:"en-estructuracion.html"},
  {id:"prototipo", nombre:"Prototipo de flujos", href:"prototipo/"}
];

function esc(s){ return String(s==null?"":s).replace(/[&<>"']/g, function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];}); }

function menu(act, usuario){
  var links = PAGINAS.map(function(p){
    return '<a href="'+B+p.href+'"'+(p.id===act?' class="active"':'')+'>'+esc(p.nombre)+'</a>';
  }).join("");
  return '<div class="marca"><img src="'+B+'assets/logo.svg" alt="">Nota Cloud</div><nav>'+links+'</nav>'+
    '<div class="pie"><span class="muted">'+esc(usuario)+'</span><button class="quiet" id="salir">Salir</button></div>';
}

function inicio(){
  var tarjetas = MODULOS.map(function(m){
    return '<a class="card'+(m.clase==="warn"?" wip":"")+'" href="'+B+'modulos/'+m.id+'.html">'+
      '<span class="badge '+m.clase+'">'+esc(m.estado)+'</span>'+
      '<h2>'+esc(m.nombre)+'</h2>'+
      '<p class="muted">'+esc(m.resumen)+'</p></a>';
  }).join("");
  return '<div class="banner">Aún en estructuración. Esta maqueta muestra lo que tenemos estudiado; los módulos marcados como propuesta no están implementados.</div>'+
    '<h1>Inicio</h1><p class="muted">Elige un módulo en el menú o en las tarjetas.</p>'+
    '<div class="grid" style="margin-top:14px">'+tarjetas+'</div>'+
    '<h3>Por estructurar</h3><p><a href="'+B+'en-estructuracion.html">Ver lo que sigue en estructuración</a></p>'+
    '<h3>Prototipo de flujos</h3><p class="muted">Recorrido paso a paso de Contratación y Compras, con notas de validación.</p>'+
    '<p><a href="'+B+'prototipo/">Abrir prototipo de flujos</a></p>';
}

function estructuracion(){
  var items = EN_ESTRUCTURACION.map(function(e){
    return '<li><strong style="font-weight:500">'+esc(e.nombre)+'</strong>: <span class="muted">'+esc(e.nota)+'</span></li>';
  }).join("");
  return '<h1>En estructuración</h1><p class="muted">Temas que todavía no tienen propuesta detallada.</p><ul>'+items+'</ul>';
}

function vistaModulo(m){
  var lista = function(arr){ return '<ul>'+arr.map(function(x){return '<li>'+esc(x)+'</li>';}).join("")+'</ul>'; };
  var html = '<span class="badge '+m.clase+'">'+esc(m.estado)+'</span>'+
    '<h1>'+esc(m.nombre)+'</h1>'+
    '<p class="muted">'+esc(m.resumen)+'</p>'+
    '<h3>Roles</h3><p>'+esc(m.roles)+'</p>';
  if(m.flujo){
    html += '<h3>'+esc(m.flujo_titulo||"Flujo de contratación")+'</h3><ol class="flujo">'+m.flujo.map(function(f,i){
      return '<li><span class="n">'+(i+1)+'</span><strong>'+esc(f.paso)+'</strong>'+
        '<span class="rol">'+esc(f.rol)+'</span><span class="muted">'+esc(f.nota)+'</span></li>';
    }).join("")+'</ol>';
  }
  if(m.matriz){
    html += '<h3>Matriz de roles y funciones</h3><div class="tabla"><table><thead><tr><th>Función</th>'+
      m.matriz.columnas.map(function(c){return '<th>'+esc(c)+'</th>';}).join("")+'</tr></thead><tbody>'+
      m.matriz.filas.map(function(f){
        return '<tr><td>'+esc(f.funcion)+'</td>'+f.celdas.map(function(c){
          return '<td'+(c==="—"?' class="vacio"':'')+'>'+esc(c)+'</td>';
        }).join("")+'</tr>';
      }).join("")+'</tbody></table></div><p class="muted">«—» indica que todavía no está definido.</p>';
  }
  html += '<h3>Qué debe tener</h3>'+lista(m.debe)+
    '<h3>Pendiente de validar</h3>'+lista(m.pendientes)+
    (m.prototipo ? '<p style="margin-top:16px"><a href="'+B+'prototipo/">Ver flujos en el prototipo</a></p>' : '');
  return html;
}

function login(){
  var f = document.getElementById("login-form");
  f.onsubmit = function(e){
    e.preventDefault();
    var u = f.u.value.trim(), p = f.p.value;
    if(!u || !p){ document.getElementById("err").textContent = "Escribe usuario y clave."; return; }
    sessionStorage.setItem("nota_user", u);
    location.href = "inicio.html";
  };
}

document.addEventListener("DOMContentLoaded", function(){
  var pag = document.body.dataset.pagina;
  if(pag === "login"){ login(); return; }
  var usuario = sessionStorage.getItem("nota_user");
  if(!usuario){ location.replace(B+"index.html"); return; }
  var act = pag === "modulo" ? document.body.dataset.modulo : pag;
  document.getElementById("nav").innerHTML = menu(act, usuario);
  document.getElementById("salir").onclick = function(){
    sessionStorage.removeItem("nota_user");
    location.href = B+"index.html";
  };
  var c = document.getElementById("contenido");
  if(pag === "inicio") c.innerHTML = inicio();
  else if(pag === "estructuracion") c.innerHTML = estructuracion();
  else if(pag === "modulo") c.innerHTML = vistaModulo(MODULOS.filter(function(m){ return m.id === document.body.dataset.modulo; })[0]);
});
