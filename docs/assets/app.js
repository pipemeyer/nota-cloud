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

function listaFlujo(pasos){
  return '<ol class="flujo">'+pasos.map(function(f, i){
    return '<li><span class="n">'+(i+1)+'</span><strong>'+esc(f.paso)+'</strong>'+
      '<span class="rol">'+esc(f.rol)+'</span><span class="muted">'+esc(f.nota)+'</span></li>';
  }).join("")+'</ol>';
}

function vistaModulo(m){
  var cabeza = '<span class="badge '+m.clase+'">'+esc(m.estado)+'</span>'+
    '<h1>'+esc(m.nombre)+'</h1>'+
    '<p class="muted">'+esc(m.resumen)+'</p>';
  return cabeza+(m.panel === "matricula" ? vistasMatricula(m) : propuestaModulo(m));
}

function propuestaModulo(m){
  var lista = function(arr){ return '<ul>'+arr.map(function(x){return '<li>'+conTema(x)+'</li>';}).join("")+'</ul>'; };
  var html = '<section class="pendientes"><h2>Pendiente de validar ('+m.pendientes.length+')</h2>'+lista(m.pendientes)+'</section>'+
    '<h2 class="sec">Roles</h2><p>'+esc(m.roles)+'</p>';
  if(m.flujo){
    html += '<h2 class="sec">'+esc(m.flujo_titulo||"Flujo de contratación")+'</h2>'+listaFlujo(m.flujo);
  }
  if(m.matriz) html += tabla(m.matriz);
  html += '<h2 class="sec">Qué debe tener</h2>'+lista(m.debe)+
    (m.prototipo ? '<p style="margin-top:16px"><a href="'+B+'prototipo/">Ver flujos en el prototipo</a></p>' : '');
  return html;
}

// Colegio elegido en Matrícula: su posición en RED, o "" para toda la red.
var colegioElegido = "";

function colegiosVisibles(){ return colegioElegido === "" ? RED : [RED[colegioElegido]]; }

function enColegio(r){ return colegioElegido === "" || r.colegio === Number(colegioElegido); }

function sumarListas(listas){
  return listas.reduce(function(t, l){ return t.map(function(n, i){ return n + l[i]; }); });
}

// Niveles del colegio elegido. En la red, en vez de cursos van los colegios.
// Cada fila de cursos: [nombre, cupos, matriculados, antiguos sin renovar, SAE sin formalizar].
function nivelesDe(colegios){
  var red = colegios.length > 1, cupo = ESTADO_MATRICULA.cupo;
  return CAPTACION.cursos.map(function(nombre, i){
    var suyos = colegios.map(function(c){ return c.niveles[i]; });
    return {
      nivel:nombre,
      previo:suyos.reduce(function(t, n){ return t + n[0]; }, 0),
      cursos:red ?
        suyos.map(function(n, c){ return [colegios[c].nombre, n[1].length * cupo].concat(sumarListas(n[1])); }) :
        suyos[0][1].map(function(c, k){ return ["AB"[k], cupo].concat(c); }),
      continuidad:sumarListas(suyos.map(function(n){ return n[2]; })),
      sae:sumarListas(suyos.map(function(n){ return n[3]; }))
    };
  });
}

function motivosActuales(){
  return ESTADO_MATRICULA.motivos.map(function(m, i){
    return [m].concat(sumarListas(colegiosVisibles().map(function(c){ return c.motivos[i]; })));
  });
}

function salidasDe(colegios, anio){
  var suyas = colegios.map(function(c){ return c.salidas[anio]; });
  return {
    noRenovaron:suyas.reduce(function(t, x){ return t + x[0]; }, 0),
    retiros:suyas.reduce(function(t, x){ return t + x[1]; }, 0),
    causas:SALIDAS.destinos.map(function(d, i){ return sumarListas(suyas.map(function(x){ return x[2][i]; })); })
  };
}

function salidasActuales(anio){ return salidasDe(colegiosVisibles(), anio); }

function cifrasColegios(colegios){
  var t = {cupos:0, matriculados:0, antiguos:0, sae:0, previo:0};
  nivelesDe(colegios).forEach(function(n){
    n.cursos.forEach(function(c){ t.cupos += c[1]; t.matriculados += c[2]; t.antiguos += c[3]; t.sae += c[4]; });
    t.previo += n.previo;
  });
  t.pendientes = t.antiguos + t.sae;
  t.potencial = t.matriculados + t.pendientes;
  t.salidas = salidasDe(colegios, SALIDAS.inicial);
  t.salidas = t.salidas.noRenovaron + t.salidas.retiros;
  return t;
}

// Matrícula se divide en vistas: el resumen primero y las tablas a un clic. La vista va en la dirección (#cursos).
function vistasMatricula(m){
  return '<div class="filtros"><label>Colegio<select id="colegio"><option value="">Toda la red ('+RED.length+' colegios)</option>'+RED.map(function(c, i){
    return '<option value="'+i+'">'+esc(c.nombre)+'</option>';
  }).join("")+'</select></label><span class="badge">Datos de ejemplo</span></div>'+
    '<nav class="vistas" aria-label="Vistas de Matrícula">'+contenidoVistas(m).map(function(v){
      return '<a href="#'+v[0]+'">'+v[1]+'</a>';
    }).join("")+'</nav><div id="vistas"></div>';
}

function contenidoVistas(m){
  return [
    ["resumen", "Resumen", avisoEtapa()+resumenMatricula()],
    ["colegios", "Colegios", tablaColegios()],
    ["cursos", "Por nivel y curso", estadoMatricula()],
    ["registro", "Registro y seguimiento", registroCaptacion()+derivacionesCaptacion()],
    ["salidas", "Salidas", graficosSalidas()],
    ["anual", "Indicadores por año", colegioElegido === "" || colegioElegido === "0" ? panelMatricula() : '<p>Por ahora, los indicadores por año están solo para el '+esc(RED[0].nombre)+'.</p>'],
    ["propuesta", "Propuesta", etapasCaptacion()+propuestaModulo(m)]
  ];
}

function activarMatricula(m){
  var selector = document.getElementById("colegio");
  if(!selector) return;
  var mostrar = function(){
    var vistas = document.querySelectorAll("[data-vista]");
    var pedida = location.hash.slice(1), elegida = vistas[0];
    vistas.forEach(function(v){ if(v.dataset.vista === pedida) elegida = v; });
    vistas.forEach(function(v){ v.hidden = v !== elegida; });
    document.querySelectorAll(".vistas a").forEach(function(a){
      if(a.hash === "#"+elegida.dataset.vista) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    return elegida;
  };
  var pintar = function(){
    document.getElementById("vistas").innerHTML = contenidoVistas(m).map(function(v){
      return '<div class="vista" data-vista="'+v[0]+'" tabindex="-1" aria-label="'+v[1]+'" role="region" hidden>'+v[2]+'</div>';
    }).join("");
    activarPanel();
    activarEstado();
    activarCaptacion();
    activarSalidas();
    mostrar();
  };
  var elegir = function(i){
    colegioElegido = i;
    selector.value = i;
    pintar();
  };
  selector.addEventListener("change", function(){ elegir(selector.value); });
  document.getElementById("vistas").addEventListener("click", function(e){
    var boton = e.target.closest("[data-colegio]");
    if(!boton) return;
    elegir(boton.dataset.colegio);
    if(location.hash === "" || location.hash === "#resumen") mostrar().focus({preventScroll:true});
    else location.hash = "resumen";
    window.scrollTo(0, 0);
  });
  window.addEventListener("hashchange", function(){
    mostrar().focus({preventScroll:true});
    window.scrollTo(0, 0);
  });
  pintar();
}

function botonColegio(i){ return '<button type="button" class="enlace" data-colegio="'+i+'">'+esc(RED[i].nombre)+'</button>'; }

// Matriculados por año, del más antiguo al que está en curso.
function matriculaPorAnio(colegios){
  var t = cifrasColegios(colegios), anio = Number(ESTADO_MATRICULA.anio);
  return Object.keys(RED[0].historia).map(function(a){
    return {anio:a, valor:colegios.reduce(function(n, c){ return n + c.historia[a]; }, 0)};
  }).concat([{anio:String(anio - 1), valor:t.previo}, {anio:String(anio), valor:t.matriculados, enCurso:true}]);
}

function signo(n, maloSiSube){ return n ? ((maloSiSube ? n > 0 : n < 0) ? " malo" : " bueno") : ""; }

// Cambio con flecha y signo: verde si es favorable, rojo si no. maloSiSube: por ejemplo, las salidas. neutro: sin color.
function cambio(n, maloSiSube, texto, neutro){
  if(!n) return '<span class="cambio">Sin cambio</span>';
  return '<span class="cambio'+(neutro ? '' : signo(n, maloSiSube))+'">'+(n > 0 ? "▲ " : "▼ ")+(texto || conSigno(n))+'</span>';
}

function puntos(n){ return conSigno(Math.round(n * 10) / 10).replace(".", ",")+" pts"; }

function grafico(id, titulo, nota, contenido, ancho){
  return '<div'+(ancho ? ' class="ancho"' : '')+'><h3 id="'+id+'">'+esc(titulo)+'</h3>'+(nota ? '<p class="muted">'+esc(nota)+'</p>' : '')+contenido+'</div>';
}

// Columnas por año con el cambio frente al anterior. datos: [{anio, valor, texto, delta, enCurso}].
function columnasAnio(id, datos, opciones){
  var o = opciones || {}, mayor = Math.max.apply(null, datos.map(function(d){ return d.valor; }));
  var conCurso = datos.some(function(d){ return d.enCurso; });
  return '<ul class="columnas" aria-labelledby="'+id+'">'+datos.map(function(d, i){
    var n = i ? d.valor - datos[i - 1].valor : 0;
    return '<li'+(d.anio === o.elegido ? ' class="elegido"' : '')+'><strong>'+(d.texto || miles(d.valor))+'</strong>'+
      (i ? cambio(n, o.maloSiSube, o.formato && o.formato(n), o.neutro) : '<span class="cambio">&nbsp;</span>')+
      '<span class="tramo barra-anio" style="height:'+(mayor ? d.valor / mayor * 130 : 0)+'px"></span><span class="anio">'+d.anio+(conCurso ? '<span>'+(d.enCurso ? "en curso" : "&nbsp;")+'</span>' : '')+'</span></li>';
  }).join("")+'</ul>';
}

// Barras a los dos lados del cero. filas: [nombre en HTML seguro, diferencia].
function barrasDiferencia(id, filas, maloSiSube){
  var mayor = Math.max.apply(null, filas.map(function(f){ return Math.abs(f[1]); })) || 1;
  return '<ul class="diferencias" aria-labelledby="'+id+'">'+filas.map(function(f){
    return '<li><span>'+f[0]+'</span><span class="eje"><span class="'+(f[1] < 0 ? "resta" : "suma")+signo(f[1], maloSiSube)+'" style="width:'+(Math.abs(f[1]) / mayor * 50)+'%"></span></span>'+cambio(f[1], maloSiSube)+'</li>';
  }).join("")+'</ul>';
}

function linea(valores, clase){
  var menor = Math.min.apply(null, valores), mayor = Math.max.apply(null, valores), rango = mayor - menor || 1;
  var puntosLinea = valores.map(function(v, i){ return [6 + i * 188 / (valores.length - 1), 44 - (v - menor) / rango * 36]; });
  var fin = puntosLinea[puntosLinea.length - 1];
  return '<svg class="linea'+clase+'" viewBox="0 0 200 52" aria-hidden="true"><polyline points="'+puntosLinea.map(function(q){ return q.map(function(x){ return x.toFixed(1); }).join(","); }).join(" ")+'"/><circle cx="'+fin[0]+'" cy="'+fin[1].toFixed(1)+'" r="4"/></svg>';
}

function evolucionColegios(){
  return '<ul class="evolucion" aria-labelledby="red-evolucion">'+RED.map(function(c, i){
    var datos = matriculaPorAnio([c]), valores = datos.map(function(d){ return d.valor; }), n = valores.length;
    var dif = valores[n - 1] - valores[n - 2];
    return '<li><span class="fila">'+botonColegio(i)+cambio(dif)+'</span>'+linea(valores, signo(dif))+
      '<span class="fila muted"><span>'+datos[0].anio+': '+miles(valores[0])+'</span><span>'+datos[n - 1].anio+': <strong>'+miles(valores[n - 1])+'</strong></span></span></li>';
  }).join("")+'</ul>';
}

// Avance de cada colegio; los que van bajo el promedio de la red se marcan como atrasados.
function avanceColegios(){
  var red = cifrasColegios(RED), promedio = red.matriculados / red.potencial * 100;
  var filas = RED.map(function(c, i){
    var t = cifrasColegios([c]);
    return {i:i, avance:t.matriculados / t.potencial * 100};
  }).sort(function(a, b){ return a.avance - b.avance; });
  return '<ul class="barras" aria-labelledby="red-avance">'+filas.map(function(f){
    var atraso = f.avance - promedio < -0.05;
    return '<li><span>'+botonColegio(f.i)+(atraso ? ' '+cambio(f.avance - promedio, false, puntos(f.avance - promedio)) : '')+'</span><span class="pista"><span class="barra'+(atraso ? ' malo' : '')+'" style="width:'+(f.avance * .85)+'%"></span><strong>'+porcentaje(f.avance, 100)+'</strong></span></li>';
  }).join("")+'</ul>';
}

function graficosColegios(){
  var anio = SALIDAS.inicial, antes = String(anio - 1);
  var ocupacion = RED.map(function(c, i){ var t = cifrasColegios([c]); return {i:i, n:t.matriculados / t.cupos * 100}; }).sort(function(a, b){ return b.n - a.n; });
  var salidas = RED.map(function(c, i){
    var total = function(a){ return c.salidas[a][0] + c.salidas[a][1]; };
    return [botonColegio(i), total(anio) - total(antes)];
  }).sort(function(a, b){ return b[1] - a[1]; });
  return '<div class="graficos">'+
    grafico("red-evolucion", "Matrícula por colegio, "+Object.keys(RED[0].historia)[0]+" a "+ESTADO_MATRICULA.anio, "La escala es propia de cada colegio. El cambio compara con "+(ESTADO_MATRICULA.anio - 1)+".", evolucionColegios(), true)+
    grafico("red-avance", "Avance de matrícula", "Marcados, los que van bajo el promedio de la red ("+porcentaje(cifrasColegios(RED).matriculados, cifrasColegios(RED).potencial)+").", avanceColegios())+
    grafico("red-ocupacion", "Cupos ocupados", "", '<ul class="barras" aria-labelledby="red-ocupacion">'+ocupacion.map(function(f){
      return '<li><span>'+botonColegio(f.i)+'</span><span class="pista"><span class="barra" style="width:'+(f.n * .85)+'%"></span><strong>'+porcentaje(f.n, 100)+'</strong></span></li>';
    }).join("")+'</ul>')+
    grafico("red-salidas", "Salidas "+anio+" frente a "+antes, "Marcados, los colegios con más salidas que el año anterior.", barrasDiferencia("red-salidas", salidas, true))+'</div>';
}

function tablaColegios(){
  var columnas = ["Matriculados","Antiguos sin renovar","SAE sin formalizar","Avance","% ocupado","Diferencia con "+(ESTADO_MATRICULA.anio - 1),"Salidas "+SALIDAS.inicial];
  var fila = function(nombre, t, actual){
    var valores = [miles(t.matriculados), t.antiguos, t.sae, porcentaje(t.matriculados, t.potencial), porcentaje(t.matriculados, t.cupos), cambio(t.matriculados - t.previo), t.salidas];
    return '<tr role="row"'+(actual ? ' class="actual"' : '')+'><th role="rowheader" scope="row">'+nombre+'</th>'+valores.map(function(v, i){
      return '<td role="cell" data-col="'+esc(columnas[i])+'">'+v+'</td>';
    }).join("")+'</tr>';
  };
  return '<section class="panel" aria-labelledby="red-titulo"><h2 id="red-titulo">Comparación de la red, matrícula '+ESTADO_MATRICULA.anio+'</h2>'+
    '<p class="muted">Elige un colegio para ver su detalle.</p>'+
    graficosColegios()+'<details class="agregar"><summary>Ver los datos en tabla</summary><div class="tabla"><table role="table" class="cifras" id="red-tabla" aria-labelledby="red-titulo"><thead role="rowgroup"><tr role="row">'+
    ["Colegio"].concat(columnas).map(function(c){ return '<th role="columnheader" scope="col">'+esc(c)+'</th>'; }).join("")+'</tr></thead><tbody role="rowgroup">'+
    RED.map(function(c, i){ return fila(botonColegio(i), cifrasColegios([c]), String(i) === colegioElegido); }).join("")+
    fila("Toda la red", cifrasColegios(RED))+'</tbody></table></div></details></section>';
}

function miles(n){ return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, "."); }
function porcentaje(parte, total){ return (parte / total * 100).toFixed(1).replace(".", ",") + "%"; }

function diasEntre(a, b){ return Math.round((Date.parse(b) - Date.parse(a)) / 86400000); }

function etapasDeZona(zona){
  var fecha = function(f){ return f && typeof f === "object" ? f[zona] : f; };
  return PROCESO.etapas.map(function(e){
    return {nombre:e.nombre, hacer:e.hacer, orden:e.orden, grupo:e.grupo, ir:e.ir, desde:fecha(e.desde), hasta:fecha(e.hasta)};
  });
}

function estadoEtapa(e, dia){
  if(dia < e.desde) return "Por venir";
  return e.hasta && dia > e.hasta ? "Terminada" : "En curso";
}

function fechaBreve(iso){
  var f = iso.split("-").map(Number);
  return f[2]+" "+["ene","feb","mar","abr","may","jun","jul","ago","sep","oct","nov","dic"][f[1] - 1];
}

function tramoFechas(desde, hasta){ return hasta ? fechaBreve(desde)+" al "+fechaBreve(hasta) : "Desde el "+fechaBreve(desde); }

// El próximo término de una etapa en curso o, si no hay, el próximo inicio.
function proximoPlazo(etapas, dia){
  var primera = function(campo, lista){
    return lista.sort(function(a, b){ return a[campo].localeCompare(b[campo]); })[0];
  };
  var cierra = primera("hasta", etapas.filter(function(e){ return e.hasta && estadoEtapa(e, dia) === "En curso"; }));
  if(cierra) return {fecha:cierra.hasta, texto:"Termina: "+cierra.nombre};
  var abre = primera("desde", etapas.filter(function(e){ return e.desde > dia; }));
  return abre ? {fecha:abre.desde, texto:"Empieza: "+abre.nombre} : null;
}

// Pasos de la línea de tiempo. Cada uno reúne las etapas oficiales de su grupo; los internos solo traen el texto de la fecha.
function pasosEtapa(etapas, actual, dia){
  return PROCESO.pasos.map(function(p){
    var suyas = etapas.filter(function(e){ return p.grupo && e.grupo === p.grupo; });
    var esActual = !!actual && !!p.grupo && actual.grupo === p.grupo;
    var lista = suyas.length && suyas.every(function(e){ return estadoEtapa(e, dia) === "Terminada"; });
    var desde = suyas.map(function(e){ return e.desde; }).sort()[0];
    var abierta = suyas.some(function(e){ return !e.hasta; });
    var hasta = abierta ? "" : suyas.map(function(e){ return e.hasta; }).sort().pop();
    return {nombre:p.nombre, fecha:p.cuando || (esActual ? tramoFechas(actual.desde, actual.hasta) : tramoFechas(desde, hasta)), clase:esActual ? "actual" : lista ? "lista" : ""};
  });
}

function avisoEtapa(){
  var dia = hoy(), etapas = etapasDeZona(PROCESO.zona);
  if(dia > PROCESO.vigente) return '';
  var actual = etapas.filter(function(e){ return estadoEtapa(e, dia) === "En curso"; }).sort(function(a, b){ return a.orden - b.orden; })[0];
  var plazo = proximoPlazo(etapas, dia), n = plazo ? diasEntre(dia, plazo.fecha) : 0;
  return '<section class="aviso-etapa" aria-labelledby="pro-titulo"><div class="cabeza"><div><p class="muted">Etapa actual</p><h2 id="pro-titulo">'+esc(actual ? actual.nombre : "Entre etapas")+'</h2></div>'+
    (plazo ? '<div><p class="muted">Próximo plazo</p><p class="plazo">'+fechaBreve(plazo.fecha)+' <span class="badge warn">'+(n === 0 ? "Hoy" : n === 1 ? "Mañana" : "En "+n+" días")+'</span></p><p class="muted">'+esc(plazo.texto)+'</p></div>' : '')+'</div>'+
    '<ol class="pasos">'+pasosEtapa(etapas, actual, dia).map(function(p){
      return '<li class="'+p.clase+'"'+(p.clase === "actual" ? ' aria-current="step"' : '')+'>'+esc(p.nombre)+(p.clase === "lista" ? '<span class="solo-lector">, terminada</span>' : '')+'<span class="muted">'+esc(p.fecha)+'</span></li>';
    }).join("")+'</ol>'+
    (actual ? '<div class="accion"><p>'+esc(actual.hacer)+'</p><a class="boton" href="#'+(actual.ir ? actual.ir[0] : "registro")+'">'+(actual.ir ? actual.ir[1] : "Ver casos")+'</a></div>' : '')+
    '<details><summary>Ver calendario</summary><ol class="etapas">'+etapas.map(function(e){
      var estado = estadoEtapa(e, dia);
      return '<li'+(estado === "En curso" ? ' class="actual"' : '')+'><span>'+esc(e.nombre)+'<span class="muted">'+tramoFechas(e.desde, e.hasta)+'</span></span><span class="badge'+(estado === "En curso" ? ' warn' : '')+'">'+estado+'</span></li>';
    }).join("")+'</ol></details></section>';
}

function panelMatricula(){
  var anios = Object.keys(PANEL_MATRICULA.anios).map(function(a){
    return '<option'+(a === PANEL_MATRICULA.inicial ? ' selected' : '')+'>'+a+'</option>';
  }).join("");
  return '<section class="panel" aria-labelledby="panel-titulo"><h2 id="panel-titulo">Indicadores por año: '+esc(RED[0].nombre)+'</h2>'+
    '<div class="filtros"><label>Año<select id="panel-anio">'+anios+'</select></label>'+
    '<label>Ver como<select id="panel-perfil"><option value="finanzas">Director con permiso financiero</option>'+
    '<option value="sin-montos">Perfil sin permiso financiero</option></select></label></div>'+
    '<div id="panel-datos"></div><p id="panel-aviso" class="solo-lector" role="status"></p></section>';
}

function dato(nombre, valor, nota, extra){
  return '<div class="dato"><h4>'+esc(nombre)+'</h4><p class="valor">'+esc(valor)+'</p><p class="muted">'+esc(nota)+'</p>'+(extra||'')+'</div>';
}

function nuevosPorVia(){
  var P = PANEL_MATRICULA.anios, anios = Object.keys(P);
  var mayor = Math.max.apply(null, anios.map(function(a){ return P[a].saeMatriculados + P[a].otrasVias; }));
  return '<p class="leyenda muted"><span><i class="barra"></i>SAE</span><span><i class="retiros"></i>Otras vías</span></p><ul class="barras apiladas" aria-labelledby="pan-nuevos">'+anios.map(function(a){
    var d = P[a];
    return apilada(a, [["barra", d.saeMatriculados, "SAE"], ["retiros", d.otrasVias, "Otras vías"]], mayor, d.saeMatriculados + d.otrasVias);
  }).join("")+'</ul>';
}

function graficosPanel(anio, conMontos){
  var serie = function(valor, texto, hasta){
    return Object.keys(PANEL_MATRICULA.anios).filter(function(a){ return !hasta || a <= hasta; }).map(function(a){
      var d = PANEL_MATRICULA.anios[a], v = valor(d);
      return {anio:a, valor:v, texto:texto && texto(v), enCurso:a === ESTADO_MATRICULA.anio};
    });
  };
  var enMillones = function(n){ return (Math.abs(n) / 1e6).toFixed(1).replace(".", ","); };
  var millones = function(n){ return "$"+enMillones(n); };
  var difMillones = function(n){ return (n > 0 ? "+" : "−")+enMillones(n); };
  var pct = function(n){ return porcentaje(n, 100); };
  var retiros = function(d){ return d.retiros.reduce(function(t, r){ return t + r[1]; }, 0); };
  var uno = function(id, titulo, datos, o){ o.elegido = anio; return grafico(id, titulo, "", columnasAnio(id, datos, o)); };
  return '<div class="graficos">'+
    uno("pan-vigente", "Matrícula vigente", serie(function(d){ return d.vigente; }), {})+
    uno("pan-renovacion", "Renovación de antiguos, en %", serie(function(d){ return d.renovados / d.porRenovar * 100; }, pct, PANEL_MATRICULA.inicial), {formato:function(n){ return puntos(n).replace(" pts", ""); }})+
    uno("pan-retiros", "Estudiantes retirados", serie(retiros, null, PANEL_MATRICULA.inicial), {maloSiSube:true})+
    uno("pan-becas", "Estudiantes con beca", serie(function(d){ return d.becados; }), {neutro:true})+
    (conMontos ?
      uno("pan-ingresos", "Proyección de ingresos, en millones", serie(function(d){ return d.vigente * d.arancel - d.montoBecas; }, millones), {formato:difMillones})+
      uno("pan-morosidad", "Morosidad, en millones", serie(function(d){ return d.morosidad; }, millones, PANEL_MATRICULA.inicial), {maloSiSube:true, formato:difMillones}) : '')+
    grafico("pan-nuevos", "De dónde vienen los nuevos", "", nuevosPorVia(), true)+'</div>';
}

function datosMatricula(anio, conMontos){
  var d = PANEL_MATRICULA.anios[anio], sig = Number(anio) + 1;
  var bruto = d.vigente * d.arancel;
  var retirados = d.retiros.reduce(function(t, r){ return t + r[1]; }, 0);
  var porCurso = retirados ? '<details><summary>Ver por curso</summary><ul>'+d.retiros.map(function(r){
    return '<li>'+esc(r[0])+': '+r[1]+'</li>';
  }).join("")+'</ul></details>' : '';
  return graficosPanel(anio, conMontos)+'<h3>Admisión</h3><p class="muted">Ingreso y cupos de estudiantes nuevos. A cargo del encargado de admisión.</p><div class="datos">'+
    dato("Cupos informados / matriculados", miles(d.cupos)+" / "+miles(d.vigente), porcentaje(d.vigente, d.cupos)+" de ocupación, con nuevos y antiguos")+
    dato("Nuevos por SAE", d.saeMatriculados+" de "+d.saeAsignados, "Matriculados, del total asignado")+
    dato("Nuevos por otras vías", d.otrasVias, "Con origen y respaldo")+
    '</div>'+
    '<h3>Matrícula</h3><p class="muted">Renovación y formalización de nuevos y antiguos. A cargo del encargado de matrícula y del director.</p><div class="datos">'+
    dato("Matrícula vigente "+anio, miles(d.vigente), d.cerrado ? "Estudiantes al cierre del año" : "Estudiantes a la fecha de consulta")+
    dato("Capacidad / cupos informados", miles(d.capacidad)+" / "+miles(d.cupos), "Informados al Mineduc para "+anio)+
    dato("Renovación de antiguos", d.renovados+" de "+d.porRenovar, (d.porRenovar - d.renovados)+(d.renovacionCerrada ? " no renovaron" : " pendientes"))+
    dato("Documentos firmados", d.docsFirmados+" de "+d.docsGenerados, miles(d.docsEnviados)+" enviados · "+(d.docsGenerados - d.docsFirmados)+" firmas pendientes")+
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

var COLUMNAS_ESTADO = ["Cupos informados","Matriculados","Antiguos sin renovar","SAE sin formalizar","Vacantes","% ocupado"];

function sumar(filas){
  return filas.reduce(function(t, f){ return t.map(function(n, i){ return n + f[i]; }); }, filas[0].map(function(){ return 0; }));
}

// Vacantes = cupos informados - matriculados. Incluye los lugares de las matrículas pendientes.
function cifrasCurso(c){ return [c[1], c[2], c[3], c[4], c[1] - c[2]]; }

function filasEstado(nivel){
  var n = nivelesDe(colegiosVisibles());
  if(nivel !== "") return n[nivel].cursos.map(function(c){ return [n[nivel].nivel+(colegioElegido === "" ? ", " : " ")+c[0]].concat(cifrasCurso(c)); });
  return n.map(function(x){ return [x.nivel].concat(sumar(x.cursos.map(cifrasCurso))); });
}

// nombre ya viene como HTML seguro.
function barra(nombre, n, mayor){
  return '<li><span>'+nombre+'</span><span class="pista"><span class="barra" style="width:'+(n / mayor * 85)+'%"></span><strong>'+miles(n)+'</strong></span></li>';
}

function nivelesMatricula(){
  return nivelesDe(colegiosVisibles()).map(function(n){
    var t = sumar(n.cursos.map(cifrasCurso));
    return {nivel:n.nivel, matriculados:t[1], pendientes:t[2] + t[3], previo:n.previo};
  });
}

// Tarjeta que lleva a la vista con el detalle. filtro: con qué filtro se abre el registro.
function tarjeta(vista, nombre, valor, nota, filtro, extra){
  return '<a class="dato" href="#'+vista+'"'+(filtro ? ' data-filtro="'+filtro+'"' : '')+'><h3>'+esc(nombre)+'</h3><p class="valor">'+esc(valor)+'</p><p class="muted">'+esc(nota)+'</p>'+(extra ? '<p>'+extra+'</p>' : '')+'</a>';
}

function casosDelDirector(){ return CAPTACION.registros.filter(function(r){ return enColegio(r) && derivado(r); }).length; }

function resumenMatricula(){
  var anio = ESTADO_MATRICULA.anio, enRed = colegioElegido === "", t = cifrasColegios(colegiosVisibles());
  var dif = t.matriculados - t.previo, difSalidas = t.salidas - totalSalidas(String(SALIDAS.inicial - 1));
  var red = cifrasColegios(RED), atraso = (t.matriculados / t.potencial - red.matriculados / red.potencial) * 100;
  var diferencias = enRed ? RED.map(function(c, i){ var x = cifrasColegios([c]); return [botonColegio(i), x.matriculados - x.previo]; }) :
    nivelesMatricula().map(function(n){ return [esc(n.nivel), n.matriculados - n.previo]; });
  var porPendientes = function(a, b){ return b.pendientes - a.pendientes; };
  var prioridades = nivelesMatricula().sort(porPendientes).slice(0, enRed ? 10 : 5);
  var colegios = RED.map(function(c, i){ return {i:i, pendientes:cifrasColegios([c]).pendientes}; }).sort(porPendientes);
  return '<section class="panel" aria-labelledby="mon-titulo"><h2 id="mon-titulo">Lo importante de la matrícula '+anio+': '+(enRed ? "toda la red" : esc(RED[colegioElegido].nombre))+'</h2>'+
    '<p class="muted">Elige una tarjeta para ver el detalle.</p><div class="datos">'+
    tarjeta(enRed ? "colegios" : "cursos", "Avance de matrícula", porcentaje(t.matriculados, t.potencial), miles(t.matriculados)+" matriculados de "+miles(t.potencial)+" potenciales", "", enRed ? "" : cambio(atraso, false, puntos(atraso)+" frente a la red"))+
    tarjeta("registro", "Antiguos sin renovar", miles(t.antiguos), "Continuidad pendiente", "antiguos")+
    tarjeta("registro", "SAE sin formalizar", miles(t.sae), "Asignados que no se matriculan", "sae")+
    tarjeta("registro", "Por resolver del director", casosDelDirector(), "Casos derivados", "director")+
    tarjeta("cursos", "Cupos ocupados", porcentaje(t.matriculados, t.cupos), miles(t.cupos - t.matriculados)+" vacantes de "+miles(t.cupos)+" cupos", "", cambio(dif, false, conSigno(dif)+" matrículas que en "+(anio - 1)))+
    tarjeta("salidas", "Salidas en "+SALIDAS.inicial, miles(t.salidas), "Causa principal: "+causasOrdenadas(SALIDAS.inicial, "")[0].causa.toLowerCase(), "", cambio(difSalidas, true, conSigno(difSalidas)+" que en "+(SALIDAS.inicial - 1)))+
    '</div><div class="graficos'+(enRed ? " dos" : "")+'">'+
    grafico("mon-anios", "Matrícula por año", "", columnasAnio("mon-anios", matriculaPorAnio(colegiosVisibles())))+
    grafico("mon-diferencia", "Diferencia con "+(anio - 1)+(enRed ? " por colegio" : " por nivel"), "", barrasDiferencia("mon-diferencia", diferencias.sort(function(a, b){ return a[1] - b[1]; })))+
    (enRed ? grafico("mon-colegios", "Pendientes por colegio", "", '<ul class="barras" aria-labelledby="mon-colegios">'+
      colegios.map(function(c){ return barra(botonColegio(c.i), c.pendientes, colegios[0].pendientes); }).join("")+'</ul>') : '')+
    grafico("mon-prioridades", "Niveles con más pendientes", "", '<ul class="barras" aria-labelledby="mon-prioridades">'+
      prioridades.map(function(n){ return barra(esc(n.nivel), n.pendientes, prioridades[0].pendientes); }).join("")+'</ul>')+'</div></section>';
}

function conSigno(n){ return (n > 0 ? "+" : n < 0 ? "−" : "")+miles(Math.abs(n)); }

function estadoMatricula(){
  var cabeza = function(cols){
    return '<thead role="rowgroup"><tr role="row">'+cols.map(function(c){ return '<th role="columnheader" scope="col">'+esc(c)+'</th>'; }).join("")+'</tr></thead>';
  };
  return '<section class="panel" aria-labelledby="est-titulo"><h2 id="est-titulo">Estado de matrícula '+ESTADO_MATRICULA.anio+' por nivel y curso</h2>'+
    '<p class="muted">Elige un nivel para ver '+(colegioElegido === "" ? "los colegios" : "sus cursos")+'. El % ocupado cuenta solo a los matriculados.</p>'+
    '<div class="filtros"><label>Nivel<select id="est-nivel"><option value="">Todos los niveles</option>'+CAPTACION.cursos.map(function(n, i){
      return '<option value="'+i+'">'+esc(n)+'</option>';
    }).join("")+'</select></label><button type="button" id="est-bajar">Descargar para Excel</button></div>'+
    '<div class="graficos dos">'+
    grafico("est-cupos", "Cómo se llenan los cupos", "", '<p class="leyenda muted"><span><i class="barra"></i>Matriculados</span><span><i class="retiros"></i>Pendientes</span><span><i class="libre"></i>Cupo libre</span></p><ul class="barras apiladas" id="est-barras" aria-labelledby="est-cupos"></ul>')+
    grafico("est-diferencia", "Diferencia con "+(ESTADO_MATRICULA.anio - 1), "", barrasDiferencia("est-diferencia", nivelesMatricula().map(function(n){ return [esc(n.nivel), n.matriculados - n.previo]; })))+
    grafico("est-motivos", "Motivos de no matrícula", "Por qué las familias pendientes aún no concretan.", barrasMotivos())+
    grafico("est-situacion", "Pendientes por situación", "Una reserva cuenta como pendiente hasta confirmar la matrícula.",
      '<div class="filtros"><label>Ver<select id="est-via"><option value="continuidad">Continuidad</option><option value="sae">Asignación SAE</option></select></label></div><ul class="barras" id="est-situacion-barras" aria-labelledby="est-situacion"></ul>')+'</div>'+
    '<details class="agregar"><summary>Ver los datos en tabla</summary>'+
    '<div class="tabla"><table role="table" class="cifras" aria-labelledby="est-titulo">'+cabeza(["Nivel o curso"].concat(COLUMNAS_ESTADO))+'<tbody role="rowgroup" id="est-filas"></tbody></table></div>'+
    '<h3>Motivos de no matrícula</h3><div class="tabla"><table role="table" class="cifras" aria-labelledby="est-motivos">'+cabeza(["Motivo","Antiguos sin renovar","SAE sin formalizar"])+'<tbody role="rowgroup">'+
    motivosActuales().map(function(m){ return filaCifras(m, ["Antiguos sin renovar","SAE sin formalizar"]); }).join("")+
    '</tbody></table></div>'+
    '<h3>Pendientes por situación</h3><div class="tabla"><table role="table" class="cifras" aria-labelledby="est-situacion">'+cabeza(["Nivel"].concat(ESTADO_MATRICULA.situaciones))+'<tbody role="rowgroup" id="est-situaciones"></tbody></table></div>'+
    '<h3>Diferencia con '+(ESTADO_MATRICULA.anio - 1)+'</h3>'+
    '<div class="tabla"><table role="table" class="cifras" aria-labelledby="est-diferencia">'+cabeza(["Nivel", ESTADO_MATRICULA.anio - 1, ESTADO_MATRICULA.anio, "Diferencia"])+'<tbody role="rowgroup">'+
    nivelesMatricula().map(function(n){ return filaCifras([n.nivel, n.previo, n.matriculados, cambio(n.matriculados - n.previo)], [ESTADO_MATRICULA.anio - 1, ESTADO_MATRICULA.anio, "Diferencia"]); }).join("")+
    '</tbody></table></div></details>'+
    '<p id="est-aviso" class="solo-lector" role="status"></p></section>';
}

function apilada(nombre, partes, total, texto){
  return '<li><span>'+esc(nombre)+'</span><span class="pista">'+'<span class="pila">'+partes.map(function(p){
    return p[1] ? '<span class="'+p[0]+'" style="width:'+(p[1] / total * 100)+'%" title="'+esc(p[2]+": "+miles(p[1]))+'"></span>' : '';
  }).join("")+'</span><strong>'+texto+'</strong></span></li>';
}

// Cada barra es el total de cupos. Las filas vienen de filasEstado.
function barrasCupos(filas){
  return filas.map(function(f){
    var pendientes = f[3] + f[4];
    return apilada(f[0], [["barra", f[2], "Matriculados"], ["retiros", pendientes, "Pendientes"], ["libre", f[1] - f[2] - pendientes, "Cupo libre"]], f[1], porcentaje(f[2], f[1]));
  }).join("");
}

function barrasMotivos(){
  var filas = motivosActuales().sort(function(a, b){ return b[1] + b[2] - a[1] - a[2]; }), mayor = filas[0][1] + filas[0][2];
  return '<p class="leyenda muted"><span><i class="barra"></i>Antiguos sin renovar</span><span><i class="retiros"></i>SAE sin formalizar</span></p><ul class="barras apiladas" aria-labelledby="est-motivos">'+filas.map(function(f){
    return apilada(f[0], [["barra", f[1], "Antiguos sin renovar"], ["retiros", f[2], "SAE sin formalizar"]], mayor, f[1] + f[2]);
  }).join("")+'</ul>';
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
  // El porcentaje se calcula después de sumar, para que el total también sea correcto.
  var conOcupacion = function(filas){ return conTotal(filas).map(function(f){ return f.concat(porcentaje(f[2], f[1])); }); };
  var pintar = function(){
    document.getElementById("est-filas").innerHTML = conOcupacion(filasEstado(nivel.value)).map(function(f){ return filaCifras(f, COLUMNAS_ESTADO); }).join("");
    document.getElementById("est-barras").innerHTML = barrasCupos(filasEstado(nivel.value));
  };
  var via = document.getElementById("est-via");
  var pintarSituacion = function(){
    var filas = nivelesDe(colegiosVisibles()).map(function(n){ return [n.nivel].concat(n[via.value]); });
    document.getElementById("est-situaciones").innerHTML = conTotal(filas).map(function(f){ return filaCifras(f, ESTADO_MATRICULA.situaciones); }).join("");
    var totales = sumarListas(filas.map(function(f){ return f.slice(1); })), mayor = Math.max.apply(null, totales) || 1;
    document.getElementById("est-situacion-barras").innerHTML = ESTADO_MATRICULA.situaciones.map(function(x, i){ return barra(esc(x), totales[i], mayor); }).join("");
  };
  via.addEventListener("change", function(){
    pintarSituacion();
    document.getElementById("est-aviso").textContent = "Pendientes por situación: "+via.options[via.selectedIndex].text+".";
  });
  pintarSituacion();
  nivel.addEventListener("change", function(){
    pintar();
    document.getElementById("est-aviso").textContent = "Cifras actualizadas: "+nivel.options[nivel.selectedIndex].text+".";
  });
  // La planilla siempre lleva todos los cursos, sin importar el nivel elegido.
  document.getElementById("est-bajar").addEventListener("click", function(){
    var cursos = CAPTACION.cursos.reduce(function(t, n, i){ return t.concat(filasEstado(i)); }, []);
    descargar("estado-matricula-"+ESTADO_MATRICULA.anio+"-ficticio.csv", [["Curso"].concat(COLUMNAS_ESTADO)].concat(conOcupacion(cursos)));
  });
  pintar();
}

// Filtros del registro. Pendiente = todavía en gestión, sin matricularse ni desistir.
var FILTROS_CAPTACION = {
  todos:{nombre:"Nuevos y antiguos", prueba:function(){ return true; }},
  nuevo:{nombre:"Nuevos (admisión)", prueba:function(r){ return r.tipo === "nuevo"; }},
  continuidad:{nombre:"Antiguos (renovación)", prueba:function(r){ return r.tipo === "continuidad"; }},
  antiguos:{nombre:"Antiguos sin renovar", prueba:function(r){ return r.tipo === "continuidad" && enGestion(r); }},
  sae:{nombre:"SAE sin formalizar", prueba:function(r){ return r.origen === "Asignación SAE" && enGestion(r); }},
  hoy:{nombre:"Para hoy", prueba:function(r){ return enGestion(r) && r.plazo === hoy(); }},
  director:{nombre:"Derivados al director", prueba:derivado}
};

// Alerta de cada caso, de lo más urgente a lo ya resuelto. Gana la primera que se cumple. Son las mismas de la app.
var ALERTAS = {
  sinatender:{nombre:"Sin atender", icono:"!", nota:"Nadie ha llamado", prueba:function(r){ return enGestion(r) && !(r.seguimiento || []).length; }},
  atrasada:{nombre:"Atrasada", icono:"⏱\ufe0e", nota:"Venció la próxima acción", prueba:function(r){ return enGestion(r) && r.plazo && r.plazo < hoy(); }},
  gestion:{nombre:"En gestión", icono:"→", nota:"Contactada y al día", prueba:enGestion},
  efectiva:{nombre:"Matrícula efectiva", icono:"✓", nota:"Matriculado o renovado", prueba:function(r){ return r.estado === CAPTACION.tipos[r.tipo].logrado; }},
  nosigue:{nombre:"No sigue", icono:"✕", nota:"Cerrada sin matrícula", prueba:function(){ return true; }}
};

function etiquetaAlerta(a){ return '<span aria-hidden="true">'+ALERTAS[a].icono+' </span>'+ALERTAS[a].nombre; }

function alertaDe(r){ return Object.keys(ALERTAS).filter(function(a){ return ALERTAS[a].prueba(r); })[0]; }

var CICLOS = {"Parvularia":[0, 2], "Básica":[2, 10], "Media":[10, 14]};

function estadosCaptacion(){
  return Object.keys(CAPTACION.tipos).reduce(function(t, k){
    return t.concat(CAPTACION.tipos[k].estados.filter(function(e){ return t.indexOf(e) < 0; }));
  }, []);
}

// Mueve las fechas de ejemplo para que siempre queden alrededor de hoy.
(function(){
  var dias = diasEntre(CAPTACION.corte, hoy());
  var mover = function(iso){ return new Date(Date.parse(iso) + dias * 86400000).toISOString().slice(0, 10); };
  CAPTACION.registros.forEach(function(r){
    if(r.plazo) r.plazo = mover(r.plazo);
    (r.seguimiento || []).forEach(function(n){ n.fecha = mover(n.fecha); });
  });
})();

function enGestion(r){ return CAPTACION.tipos[r.tipo].cerrados.indexOf(r.estado) < 0; }

function registroCaptacion(){
  var tipos = Object.keys(CAPTACION.tipos).map(function(t){
    return '<option value="'+t+'">'+esc(CAPTACION.tipos[t].nombre)+'</option>';
  }).join("");
  return '<section class="panel" aria-labelledby="cap-titulo"><h2 id="cap-titulo">Registro de captación '+CAPTACION.anio+'</h2>'+
    '<p class="muted">Familias nuevas y actuales, con su próxima acción y su plazo.</p>'+
    '<h3 class="solo-lector">Alertas</h3><div id="cap-resumen" class="datos alertas" role="group" aria-label="Filtrar por alerta"></div><p id="cap-logro" class="muted"></p>'+
    '<div class="filtros"><label>Mostrar<select id="cap-filtro">'+Object.keys(FILTROS_CAPTACION).map(function(f){
      return '<option value="'+f+'">'+FILTROS_CAPTACION[f].nombre+'</option>';
    }).join("")+'</select></label><label>Estado<select id="cap-estado"><option value="">Todos</option>'+opciones(estadosCaptacion())+'</select></label>'+
    '<label>Nivel<select id="cap-nivel"><option value="">Todos</option>'+Object.keys(CICLOS).map(function(c){
      return '<optgroup label="'+c+'"><option value="'+c+'">Todo '+c+'</option>'+opciones(CAPTACION.cursos.slice(CICLOS[c][0], CICLOS[c][1]))+'</optgroup>';
    }).join("")+'</select></label><label>Buscar<input type="search" id="cap-buscar" placeholder="Estudiante, RUT o apoderado"></label><button type="button" id="cap-bajar">Descargar para Excel</button></div>'+
    '<div class="tabla"><table role="table" class="captacion" aria-labelledby="cap-titulo"><thead role="rowgroup"><tr role="row">'+
    ["Estudiante","Tipo y origen","Curso "+CAPTACION.anio,"Estado","Próxima acción o causa","Último contacto"].map(function(c){
      return '<th role="columnheader" scope="col">'+c+'</th>';
    }).join("")+'</tr></thead><tbody role="rowgroup" id="cap-filas"></tbody></table></div>'+
    '<details class="agregar"><summary>Agregar al registro</summary><p class="muted">No escribas datos reales: esta versión no guarda los cambios.</p><form id="cap-form" autocomplete="off"><div class="campos">'+
    (colegioElegido === "" ? '<label>Colegio<select name="colegio">'+RED.map(function(c, i){ return '<option value="'+i+'">'+esc(c.nombre)+'</option>'; }).join("")+'</select></label>' : '')+
    '<label>Tipo<select name="tipo">'+tipos+'</select></label>'+
    '<label>Estudiante<input name="estudiante" required maxlength="80"></label>'+
    '<label>Apoderado<input name="apoderado" required maxlength="80"></label>'+
    '<label>RUT del estudiante (opcional)<input name="rut" maxlength="12"></label>'+
    '<label>Teléfono (opcional)<input name="telefono" type="tel" maxlength="20"></label>'+
    '<label>Correo (opcional)<input name="correo" type="email" maxlength="80"></label>'+
    '<label>Curso '+CAPTACION.anio+'<select name="curso">'+opciones(CAPTACION.cursos)+'</select></label>'+
    '<label>Origen<select name="origen"></select></label>'+
    '<label>Estado<select name="estado"></select></label>'+
    '<label>Próxima acción (opcional)<input name="accion" maxlength="80"></label>'+
    '<label>Responsable<select name="responsable">'+opciones(CAPTACION.equipo)+'</select></label>'+
    '<label>Fecha de cumplimiento (opcional)<input type="date" name="plazo"></label>'+
    '</div><button type="submit" class="primary">Agregar</button></form></details>'+
    '<p id="cap-aviso" class="muted" role="status"></p><dialog id="seg" class="panel" aria-labelledby="seg-titulo"></dialog></section>';
}

// Una tarjeta por alerta con casos. Al tocarla, la tabla muestra solo esos.
function resumenCaptacion(elegida){
  var suyos = CAPTACION.registros.filter(enColegio);
  return Object.keys(ALERTAS).map(function(a){
    var n = suyos.filter(function(r){ return alertaDe(r) === a; }).length;
    return '<button type="button" class="dato alerta-'+a+'" data-alerta="'+a+'" aria-pressed="'+(a === elegida)+'"><span class="nombre">'+etiquetaAlerta(a)+'</span><span class="valor">'+n+'</span><span class="muted">'+ALERTAS[a].nota+'</span></button>';
  }).join("");
}

function logroCaptacion(){
  return Object.keys(CAPTACION.tipos).map(function(t){
    var tipo = CAPTACION.tipos[t];
    var suyos = CAPTACION.registros.filter(function(r){ return enColegio(r) && r.tipo === t; });
    return (t === "nuevo" ? "Admisión de nuevos: " : "Renovación de antiguos: ")+suyos.filter(function(r){ return r.estado === tipo.logrado; }).length+" de "+suyos.length+" con matrícula efectiva";
  }).join(" · ");
}

// Si la familia no sigue, en vez de la próxima acción se muestra a dónde se fue y por qué.
function siguientePaso(r){
  var tipo = CAPTACION.tipos[r.tipo];
  if(r.estado === tipo.perdido) return r.causa ? r.destino+": "+r.causa.toLowerCase() : "Falta anotar la causa";
  if(r.estado === tipo.logrado) return r.folio ? "Folio "+r.folio : "Falta el folio";
  return r.accion || "Sin acción pendiente";
}

function pasoYMotivo(r){
  var linea = function(t){ return '<span class="muted">'+esc(t)+'</span>'; };
  if(!enGestion(r)) return esc(siguientePaso(r));
  return esc(siguientePaso(r))+
    (r.responsable ? linea(r.responsable) : "")+(r.plazo ? linea("Plazo: "+fechaCorta(r.plazo)) : "")+
    (r.motivo ? linea("Motivo: "+r.motivo.toLowerCase()) : "");
}

function contacto(r){ return [r.telefono, r.correo].filter(Boolean).join(" · ") || "Sin contacto"; }

// Está en la bandeja del director mientras la última gestión no sea suya.
// Un cambio por fuerza mayor sigue ahí hasta que se cierra o cambia de estado.
function derivado(r){
  var notas = r.seguimiento || [];
  if(r.estado === "Cambio por fuerza mayor") return true;
  if(!CAPTACION.derivaciones[r.estado] || (notas.length && notas[0].autor === "Director")) return false;
  return r.estado !== "Indecisión" || notas.length > 1;
}

function fechaCorta(iso){ return iso.split("-").reverse().join("-"); }

function hoy(){
  var d = new Date(), dos = function(n){ return (n < 10 ? "0" : "")+n; };
  return d.getFullYear()+"-"+dos(d.getMonth() + 1)+"-"+dos(d.getDate());
}

function historial(r, director){
  var notas = r.seguimiento || [];
  if(!notas.length) return '<p class="muted">Todavía no hay anotaciones.</p>';
  return '<ul class="notas">'+notas.map(function(n){
    return '<li><strong>'+fechaCorta(n.fecha)+' · '+esc(n.medio)+'</strong><span>'+esc(n.estado === "Caso borde" && !director ? "Detalle reservado para Dirección." : n.nota)+'</span>'+
      '<span class="muted">Resultado: '+esc(n.estado)+' · Anotó: '+esc(n.autor.toLowerCase())+'</span></li>';
  }).join("")+'</ul>';
}

function fichaSeguimiento(r, director){
  var tipo = CAPTACION.tipos[r.tipo];
  return '<h2 id="seg-titulo">Seguimiento de '+esc(r.estudiante)+'</h2>'+
    '<p class="muted">'+esc(tipo.nombre)+' · '+esc(r.curso)+' · RUT '+esc(r.rut || "sin registrar")+' · Apoderado: '+esc(r.apoderado)+' · '+esc(contacto(r))+'</p>'+
    historial(r, director)+
    '<form id="seg-form" class="agregar" autocomplete="off"><h3>Anotar contacto con la familia</h3><div class="campos">'+
    '<label>Fecha<input type="date" name="fecha" required value="'+hoy()+'" max="'+hoy()+'"></label>'+
    '<label>Quién hizo la gestión<select name="autor">'+opciones(CAPTACION.equipo, director ? "Director" : "")+'</select></label>'+
    '<label>Medio<select name="medio">'+opciones(CAPTACION.medios)+'</select></label>'+
    '<label class="ancho">Qué se conversó<textarea name="nota" required maxlength="400" rows="3" aria-describedby="seg-ayuda"></textarea></label>'+
    '<p id="seg-ayuda" class="muted ancho">Anota solo lo necesario, sin diagnósticos ni detalles de otras personas.</p>'+
    '<label>Resultado<select name="estado">'+opciones(tipo.estados, r.estado)+'</select></label>'+
    '<label data-si="sigue">Próxima acción (opcional)<input name="accion" maxlength="80" value="'+esc(r.accion)+'"></label>'+
    '<label data-si="sigue">Responsable<select name="responsable">'+opciones(CAPTACION.equipo, r.responsable)+'</select></label>'+
    '<label data-si="sigue">Fecha de cumplimiento (opcional)<input type="date" name="plazo" value="'+esc(r.plazo)+'"></label>'+
    '<label data-si="logrado">Folio de la matrícula<input name="folio" maxlength="30" value="'+esc(r.folio)+'"></label>'+
    '<label data-si="sigue">Motivo de no matrícula<select name="motivo"><option value="">Por averiguar</option>'+opciones(CAPTACION.motivos, r.motivo)+'</select></label>'+
    '<label data-si="salida">A dónde se va<select name="destino">'+opciones(SALIDAS.destinos, r.destino || "Sin destino informado")+'</select></label>'+
    '<label data-si="salida">Causa<select name="causa">'+opciones(SALIDAS.causas, r.causa || "Sin causa informada")+'</select></label>'+
    '</div><p id="seg-error" class="err" role="alert"></p><div class="acciones"><button type="submit" class="primary">Guardar anotación</button>'+
    '<button type="button" class="quiet" id="seg-cerrar">Cerrar</button></div></form>';
}

// f: {grupo, alerta, estado, nivel, texto}. nivel es un ciclo o un curso.
function visibleEn(r, f){
  var ciclo = CICLOS[f.nivel], curso = CAPTACION.cursos.indexOf(r.curso);
  return enColegio(r) && FILTROS_CAPTACION[f.grupo].prueba(r) && (!f.alerta || alertaDe(r) === f.alerta) && (!f.estado || r.estado === f.estado) &&
    (!f.nivel || (ciclo ? curso >= ciclo[0] && curso < ciclo[1] : r.curso === f.nivel)) &&
    [r.estudiante, r.rut, r.apoderado].join(" ").toLowerCase().indexOf(f.texto.trim().toLowerCase()) >= 0;
}

// Lo más urgente primero; dentro de cada alerta, por plazo.
function captacionVisible(f){
  var orden = Object.keys(ALERTAS);
  return CAPTACION.registros.filter(function(r){ return visibleEn(r, f); }).sort(function(a, b){
    return orden.indexOf(alertaDe(a)) - orden.indexOf(alertaDe(b)) || (a.plazo || "9").localeCompare(b.plazo || "9");
  });
}

function filasCaptacion(f){
  return captacionVisible(f).map(function(r){
    var i = CAPTACION.registros.indexOf(r), alerta = alertaDe(r);
    var tipo = CAPTACION.tipos[r.tipo];
    var celda = function(col, html){ return '<td role="cell" data-col="'+esc(col)+'">'+html+'</td>'; };
    return '<tr role="row" class="alerta-'+alerta+'"><th role="rowheader" scope="row">'+esc(r.estudiante)+(colegioElegido === "" ? '<span class="muted">'+esc(RED[r.colegio].nombre)+'</span>' : '')+'<span class="muted">Apoderado: '+esc(r.apoderado)+'</span><span class="muted">'+esc(r.telefono || r.correo || "Sin contacto")+'</span></th>'+
      celda("Tipo y origen", esc(tipo.nombre)+'<span class="muted">'+esc(r.origen)+'</span>')+
      celda("Curso "+CAPTACION.anio, esc(r.curso))+
      celda("Estado", '<span class="alerta">'+etiquetaAlerta(alerta)+'</span><span class="estado">'+esc(r.estado)+'</span>'+(derivado(r) ? '<span class="muted">Derivado al director</span>' : ''))+
      celda("Próxima acción o causa", pasoYMotivo(r))+
      celda("Último contacto", '<span class="ultima">'+((r.seguimiento || []).length ? fechaCorta(r.seguimiento[0].fecha) : "Sin contacto")+'</span><button type="button" data-seguir="'+i+'" aria-label="Seguimiento de '+esc(r.estudiante)+'">'+
        "Seguimiento"+'</button>')+'</tr>';
  }).join("");
}

function activarCaptacion(){
  var form = document.getElementById("cap-form");
  if(!form) return;
  var alerta = {value:""}, estado = document.getElementById("cap-estado"), nivel = document.getElementById("cap-nivel");
  var filtro = document.getElementById("cap-filtro"), filas = document.getElementById("cap-filas"), aviso = document.getElementById("cap-aviso");
  var resumir = function(){
    document.getElementById("cap-resumen").innerHTML = resumenCaptacion(alerta.value);
    document.getElementById("cap-logro").textContent = logroCaptacion();
    document.querySelector('[data-filtro="director"] .valor').textContent = casosDelDirector();
  };
  var buscar = document.getElementById("cap-buscar"), bandeja = document.getElementById("der-filas");
  var leer = function(){ return {grupo:filtro.value, alerta:alerta.value, estado:estado.value, nivel:nivel.value, texto:buscar.value}; };
  var limpiar = function(){ [alerta, estado, nivel, buscar].forEach(function(c){ c.value = ""; }); filtro.value = "todos"; };
  var listar = function(){
    filas.innerHTML = filasCaptacion(leer()) || '<tr role="row"><td role="cell" colspan="6">Ningún registro coincide.</td></tr>';
    bandeja.innerHTML = filasDerivadas() || '<tr role="row"><td role="cell" colspan="4">No hay casos por resolver.</td></tr>';
  };
  var contar = function(){ aviso.textContent = "Registros en la tabla: "+filas.querySelectorAll("th").length+"."; };
  var alGuardar = function(texto){ resumir(); listar(); aviso.textContent = texto; };
  document.querySelectorAll("a[data-filtro]").forEach(function(a){
    a.addEventListener("click", function(){
      limpiar();
      filtro.value = a.dataset.filtro;
      resumir();
      listar();
      contar();
    });
  });
  var segunTipo = function(){
    var tipo = CAPTACION.tipos[form.elements.tipo.value];
    form.elements.origen.innerHTML = opciones(tipo.origenes);
    // Matricular o cerrar se hace desde el seguimiento, que pide el respaldo.
    form.elements.estado.innerHTML = opciones(tipo.estados.filter(function(e){ return tipo.cerrados.indexOf(e) < 0; }));
  };
  [filtro, estado, nivel].forEach(function(c){
    c.addEventListener("change", function(){
      resumir();
      listar();
      contar();
    });
  });
  document.getElementById("cap-resumen").addEventListener("click", function(e){
    var boton = e.target.closest("[data-alerta]");
    if(!boton) return;
    var elegida = boton.dataset.alerta, quitar = alerta.value === elegida;
    limpiar();
    alerta.value = quitar ? "" : elegida;
    resumir();
    listar();
    contar();
    document.querySelector('[data-alerta="'+elegida+'"]').focus();
  });
  buscar.addEventListener("input", function(){
    listar();
    contar();
  });
  // Mismas columnas de la planilla que usan los colegios, más las del seguimiento.
  document.getElementById("cap-bajar").addEventListener("click", function(){
    var visibles = captacionVisible(leer());
    var si = function(r, estado){ return r.estado === estado ? "SÍ" : "NO"; };
    descargar("captacion-"+CAPTACION.anio+"-ficticio.csv", [["N°","Nivel","Nombre estudiante","RUT","Nombre apoderado","Teléfono","Mail","Matrícula "+CAPTACION.anio,"Acción desarrollada",
      "Acuerdo reserva de matrícula","Indecisión","Caso borde","Cambio de colegio por fuerza mayor","Observaciones","Estado","Próxima acción o causa","Responsable","Fecha de cumplimiento","Motivo de no matrícula","Último contacto","Colegio","Alerta"]].concat(visibles.map(function(r, i){
      var ultima = (r.seguimiento || [])[0];
      return [i + 1, r.curso, r.estudiante, r.rut, r.apoderado, r.telefono, r.correo, r.tipo === "continuidad" ? "Continuidad" : r.origen,
        ultima ? fechaCorta(ultima.fecha)+" "+ultima.autor+", "+ultima.medio.toLowerCase() : "",
        si(r, "Acuerdo de reserva"), si(r, "Indecisión"), si(r, "Caso borde"), si(r, "Cambio por fuerza mayor"),
        !ultima ? "" : ultima.estado === "Caso borde" ? "Antecedente restringido" : ultima.nota,
        r.estado, siguientePaso(r), enGestion(r) ? r.responsable : "", enGestion(r) && r.plazo ? fechaCorta(r.plazo) : "", enGestion(r) ? r.motivo : "", ultima ? fechaCorta(ultima.fecha) : "", RED[r.colegio].nombre, ALERTAS[alertaDe(r)].nombre];
    })));
    aviso.textContent = "Se descargaron "+visibles.length+" registros, según lo que muestra la tabla.";
  });
  filas.addEventListener("click", function(e){
    var boton = e.target.closest("[data-seguir]");
    if(boton) abrirSeguimiento(Number(boton.dataset.seguir), alGuardar);
  });
  bandeja.addEventListener("click", function(e){
    var boton = e.target.closest("[data-resolver]");
    if(boton) abrirSeguimiento(Number(boton.dataset.resolver), alGuardar, true);
  });
  form.elements.tipo.addEventListener("change", segunTipo);
  form.addEventListener("submit", function(e){
    e.preventDefault();
    var r = {};
    ["tipo","estudiante","rut","apoderado","telefono","correo","curso","origen","estado","accion","responsable","plazo"].forEach(function(k){ r[k] = form.elements[k].value.trim(); });
    r.colegio = Number(colegioElegido === "" ? form.elements.colegio.value : colegioElegido);
    var falta = ["estudiante","apoderado"].filter(function(k){ return !r[k]; })[0];
    if(falta){
      aviso.textContent = "Falta el nombre del "+falta+".";
      form.elements[falta].focus();
      return;
    }
    CAPTACION.registros.unshift(r);
    if(!visibleEn(r, leer())) limpiar();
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

function filasDerivadas(){
  return CAPTACION.registros.map(function(r, i){
    if(!enColegio(r) || !derivado(r)) return "";
    return '<tr role="row"><th role="rowheader" scope="row">'+esc(r.estudiante)+'<span class="muted">'+esc(r.curso)+(colegioElegido === "" ? ", "+esc(RED[r.colegio].nombre) : "")+'</span></th>'+
      '<td role="cell" data-col="Motivo">'+esc(r.estado)+(r.estado === "Caso borde" ? '<span class="muted">Acceso restringido</span>' : '')+'</td>'+
      '<td role="cell" data-col="Decisión requerida">'+esc(CAPTACION.derivaciones[r.estado])+'</td>'+
      '<td role="cell" data-col="Resolución"><button type="button" data-resolver="'+i+'" aria-label="Resolver caso de '+esc(r.estudiante)+'">Resolver</button></td></tr>';
  }).join("");
}

function derivacionesCaptacion(){
  return '<section class="panel" aria-labelledby="der-titulo"><h2 id="der-titulo">Derivaciones al director</h2>'+
    '<p class="muted">Casos que necesitan una decisión del director.</p>'+
    '<div class="tabla"><table role="table" class="captacion" aria-labelledby="der-titulo"><thead role="rowgroup"><tr role="row">'+
    ["Estudiante","Motivo","Decisión requerida","Resolución"].map(function(c){ return '<th role="columnheader" scope="col">'+c+'</th>'; }).join("")+
    '</tr></thead><tbody role="rowgroup" id="der-filas" tabindex="-1"></tbody></table></div></section>';
}

function etapasCaptacion(){
  return '<section class="panel" aria-labelledby="eta-titulo"><h2 id="eta-titulo">Captación de diciembre a marzo</h2>'+listaFlujo(CAPTACION.etapas)+'</section>';
}

function abrirSeguimiento(i, alGuardar, director){
  var r = CAPTACION.registros[i], dialogo = document.getElementById("seg");
  dialogo.innerHTML = fichaSeguimiento(r, director);
  var form = document.getElementById("seg-form"), campos = form.elements;
  // Próxima acción y motivo de no matrícula, mientras siga en gestión; destino y causa, si se va.
  var segunResultado = function(){
    var tipo = CAPTACION.tipos[r.tipo], estado = campos.estado.value;
    var caso = estado === tipo.perdido ? "salida" : estado === tipo.logrado ? "logrado" : "sigue";
    form.querySelectorAll("[data-si]").forEach(function(l){ l.hidden = l.dataset.si !== caso; });
  };
  var cerrar = function(){
    dialogo.close();
    var boton = document.querySelector('['+(director ? "data-resolver" : "data-seguir")+'="'+i+'"]');
    if(boton) boton.focus();
    else if(director) document.getElementById("der-filas").focus();
  };
  campos.estado.addEventListener("change", segunResultado);
  document.getElementById("seg-cerrar").addEventListener("click", cerrar);
  form.addEventListener("submit", function(e){
    e.preventDefault();
    var tipo = CAPTACION.tipos[r.tipo], estado = campos.estado.value, nota = campos.nota.value.trim();
    var error = function(texto, campo){
      document.getElementById("seg-error").textContent = texto;
      campo.focus();
    };
    if(!nota) return error("Escribe qué se conversó.", campos.nota);
    if(estado === tipo.logrado && !campos.folio.value.trim()) return error("La matrícula efectiva necesita un folio de respaldo.", campos.folio);
    // En la maqueta no hay cuentas: el cierre solo se acepta desde la bandeja del director. En la app real lo controla el servidor.
    if(estado === tipo.perdido && !(director && campos.autor.value === "Director")) return error("El cierre sin matrícula lo valida el director desde «Derivaciones al director». Usa «Cambio por fuerza mayor» para derivarlo.", campos.estado);
    r.estado = estado;
    if(estado === tipo.perdido){
      r.destino = campos.destino.value;
      r.causa = campos.causa.value;
    } else if(estado === tipo.logrado){
      r.folio = campos.folio.value.trim();
    } else {
      r.accion = campos.accion.value.trim();
      r.motivo = campos.motivo.value;
      r.responsable = campos.responsable.value;
      r.plazo = campos.plazo.value;
    }
    r.seguimiento = [{fecha:campos.fecha.value, autor:campos.autor.value, medio:campos.medio.value, nota:nota, estado:estado}].concat(r.seguimiento || []);
    r.seguimiento.sort(function(a, b){ return b.fecha.localeCompare(a.fecha); });
    alGuardar("Se guardó la anotación de "+r.estudiante+".");
    cerrar();
  });
  segunResultado();
  dialogo.showModal();
}

function totalSalidas(anio){
  var d = salidasActuales(anio);
  return d.noRenovaron + d.retiros;
}

function aniosSalidas(){ return Object.keys(RED[0].salidas); }

function graficosSalidas(){
  var anios = aniosSalidas();
  var mayor = Math.max.apply(null, anios.map(totalSalidas));
  var columnas = anios.map(function(a){
    var d = salidasActuales(a);
    var tramo = function(clase, n, texto){
      return '<span class="tramo '+clase+'" style="height:'+(n / mayor * 150)+'px" data-dato="'+n+' '+texto+'"></span>';
    };
    var antes = anios[anios.indexOf(a) - 1], n = antes ? totalSalidas(a) - totalSalidas(antes) : 0;
    return '<li><strong>'+totalSalidas(a)+'</strong>'+(antes ? cambio(n, true) : '<span class="cambio">&nbsp;</span>')+tramo("retiros", d.retiros, "se retiraron en "+a)+
      tramo("no-renovaron", d.noRenovaron, "no renovaron para "+a)+'<span class="anio">'+a+'</span></li>';
  }).join("");
  var fila = function(nombre, valores){
    return '<tr role="row"><th role="rowheader" scope="row">'+esc(nombre)+'</th>'+valores.map(function(v, i){
      return '<td role="cell" data-col="'+anios[i]+'">'+v+'</td>';
    }).join("")+'</tr>';
  };
  return '<section class="panel" aria-labelledby="sal-titulo"><h2 id="sal-titulo">Salidas de estudiantes y sus causas</h2>'+
    '<p class="muted">Suma a quienes no renovaron para ese año y a quienes se retiraron durante el año.</p>'+
    '<div class="graficos"><div><h3 id="sal-anios">Salidas por año</h3>'+
    '<p class="leyenda muted"><span><i class="retiros"></i>Se retiraron en el año</span><span><i class="no-renovaron"></i>No renovaron</span></p>'+
    '<ul class="columnas" aria-labelledby="sal-anios">'+columnas+'</ul></div>'+
    '<div><h3 id="sal-causas">Por qué se fueron</h3>'+
    '<div class="filtros"><label>Año<select id="sal-anio"><option value="">Todos los años</option>'+opciones(anios, SALIDAS.inicial)+'</select></label>'+
    '<label>Se fueron a<select id="sal-destino"><option value="">Todos los destinos</option>'+SALIDAS.destinos.map(function(d, i){
      return '<option value="'+i+'">'+esc(d)+'</option>';
    }).join("")+'</select></label></div>'+
    '<ul class="barras" id="sal-barras" aria-labelledby="sal-causas"></ul></div>'+
    grafico("sal-cambio", "Qué causas suben y cuáles bajan", SALIDAS.inicial+" frente a "+(SALIDAS.inicial - 1)+". Marcadas, las causas que aumentan.", barrasDiferencia("sal-cambio", SALIDAS.causas.map(function(c, i){
      return [esc(c), salidasPorCausa(SALIDAS.inicial, i, "") - salidasPorCausa(String(SALIDAS.inicial - 1), i, "")];
    }).sort(function(a, b){ return b[1] - a[1]; }), true))+'</div>'+
    '<details class="agregar"><summary>Ver los datos en tabla</summary><div class="tabla"><table role="table" aria-labelledby="sal-titulo"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">Salidas</th>'+
    anios.map(function(a){ return '<th role="columnheader" scope="col">'+a+'</th>'; }).join("")+'</tr></thead><tbody role="rowgroup">'+
    fila("Total", anios.map(totalSalidas))+
    fila("No renovaron", anios.map(function(a){ return salidasActuales(a).noRenovaron; }))+
    fila("Se retiraron en el año", anios.map(function(a){ return salidasActuales(a).retiros; }))+
    SALIDAS.destinos.map(function(d, i){ return fila("Destino: "+d.toLowerCase(), anios.map(function(a){ return salidasPorDestino(a, i); })); }).join("")+
    SALIDAS.causas.map(function(c, i){ return fila("Causa: "+c.toLowerCase(), anios.map(function(a){ return salidasPorCausa(a, i, ""); })); }).join("")+
    '</tbody></table></div></details><p id="sal-aviso" class="solo-lector" role="status"></p></section>';
}

function causasOrdenadas(anio, destino){
  var anios = anio ? [anio] : aniosSalidas();
  return SALIDAS.causas.map(function(c, i){
    return {causa:c, n:anios.reduce(function(t, a){ return t + salidasPorCausa(a, i, destino); }, 0)};
  }).filter(function(f){ return f.n; }).sort(function(a, b){ return b.n - a.n; });
}

function barrasCausas(anio, destino){
  var filas = causasOrdenadas(anio, destino);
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
  return salidasActuales(anio).causas.reduce(function(t, cifras, d){
    return destino === "" || Number(destino) === d ? t + cifras[causa] : t;
  }, 0);
}

function salidasPorDestino(anio, destino){
  return salidasActuales(anio).causas[destino].reduce(function(t, n){ return t + n; }, 0);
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
  if(pag === "modulo") activarMatricula(MODULOS.filter(function(m){ return m.id === document.body.dataset.modulo; })[0]);
});
