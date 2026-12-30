// El guía: un asistente en la esquina de cada página.
//
// El acceso abre un buscador, tres rutas y una vista de consulta.
// En móvil pasa a la cabecera. La ayuda conserva la última consulta en memoria.
//
// No es un modelo de lenguaje y no redacta nada: busca entre textos ya
// publicados y comprobados, y cuando no encuentra, lo dice. Lo que sabe viaja
// en `guia.json`, que arma `validador/guia.py` al montar el sitio, y no se
// pide hasta que alguien abre el panel. La pregunta no sale del navegador.
//
// No se escribe en ninguna página: la etiqueta que lo carga la pone el
// montaje en todas, con la huella de este fichero en la dirección. Así no hay
// ocho copias que se separen, y una página nueva lo lleva sin acordarse.
// Solo aparece por iniciativa del visitante.
(function () {
  "use strict";
  // Dónde está lo que el guía sabe. Al montar el sitio se le pone la huella
  // del fichero, así que esta línea tiene que seguir escrita tal cual.
  const DATOS_EN = "./guia.json";
  const desdeLaRaiz = document.currentScript?.getAttribute("src")?.startsWith("/");
  const SVG = "http://www.w3.org/2000/svg";

  let datos = null;
  let pidiendo = null;

  // --- Los dibujos ----------------------------------------------------------
  const TRAZOS = {
    brujula: ["0 0 32 32", "M16 2a14 14 0 1 0 0 28 14 14 0 1 0 0-28 M16 2v3 M16 27v3 M2 16h3 M27 16h3", "M22.8 9.2l-4 9.6-9.6 4 4-9.6z M13.2 13.2l5.6 5.6"],
    volver: ["0 0 24 24", "M19 12H5 M11 6l-6 6 6 6"],
    mundo: ["0 0 24 24", "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20M2 12h20M12 2q-8 10 0 20 8-10 0-20"],
    hoja: ["0 0 24 24", "M5 3h10l4 4v14H5z M14 3v5h5 M9 11h6 M9 15h4"],
    libro: ["0 0 24 24", "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14"],
    candado: ["0 0 24 24", "M5 10h14v11H5z M8 10V7a4 4 0 0 1 8 0v3 M12 14v3"],
    cerrar: ["0 0 24 24", "M6 6l12 12", "M18 6L6 18"],
    seguir: ["0 0 24 24", "M5 12h14", "M13 6l6 6-6 6"],
    fuera: ["0 0 24 24", "M14 4h6v6", "M20 4l-9 9", "M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"],
    buscar: ["0 0 24 24", "M11 4a7 7 0 1 0 0 14a7 7 0 1 0 0-14z", "M20 20l-4.2-4.2"],
    ayuda: ["0 0 24 24", "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18z", "M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .8-1 1.5v.7", "M12 17h.01"],
    enviar: ["0 0 24 24", "M4 12l16-8-6 16-2.5-6.5z"],
  };

  function dibujo(nombre, clase) {
    const [caja, ...trazos] = TRAZOS[nombre];
    const svg = document.createElementNS(SVG, "svg");
    svg.setAttribute("viewBox", caja);
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    svg.setAttribute("class", clase || "guia-dibujo");
    trazos.forEach(function (d) {
      const trazo = document.createElementNS(SVG, "path");
      trazo.setAttribute("d", d);
      svg.appendChild(trazo);
    });
    return svg;
  }

  // Todo con nodos y textContent: lo que escribe el visitante nunca entra en
  // la página como HTML.
  function nodo(etiqueta, clase, texto) {
    const nuevo = document.createElement(etiqueta);
    if (clase) nuevo.className = clase;
    if (texto) nuevo.textContent = texto;
    return nuevo;
  }

  function enlace(texto, url, deFuera) {
    const a = nodo("a", "", texto);
    a.href = desdeLaRaiz && url.startsWith("./") ? "/" + url.slice(2) : url;
    if (deFuera) { a.target = "_blank"; a.rel = "noopener noreferrer"; }
    return a;
  }

  function boton(clase, texto) {
    const b = nodo("button", clase, texto);
    b.type = "button";
    return b;
  }

  // --- Los datos ------------------------------------------------------------

  function cargar() {
    if (!pidiendo) {
      // Consultar el catálogo abre otra tarea. El testigo general sigue
      // contando la descarga. Si aún se valida, la lectura sigue abierta.
      if (typeof cerrarLectura === "function" && typeof leyendo !== "undefined" && !leyendo) {
        cerrarLectura();
      }
      pidiendo = fetch(desdeLaRaiz ? "/" + DATOS_EN.slice(2) : DATOS_EN).then(function (respuesta) {
        if (!respuesta.ok) throw new Error("HTTP " + respuesta.status);
        return respuesta.json();
      }).then(function (leido) {
        leido.lasVacias = new Set(leido.vacias);
        leido.lasPropias = new Set(leido.propias);
        datos = leido;
        tarjetaDeCorreo.href = "mailto:" + leido.correo + "?subject=" +
          encodeURIComponent("Glosa-e: pregunta");
        tarjetaDeCorreo.hidden = false;
        return leido;
      }).catch(function (error) {
        pidiendo = null;
        throw error;
      });
    }
    return pidiendo;
  }

  // --- Trocear y buscar -----------------------------------------------------
  // Lo mismo que hace validador/guia.py, que es la referencia y la que tiene
  // pruebas. Para que estas dos copias no se separen sin que nadie lo vea, el
  // fichero trae preguntas con la respuesta que da aquella, y el guía las
  // repite al abrir cualquier página con #comprobar-guia.

  function tiene(objeto, clave) { return Object.prototype.hasOwnProperty.call(objeto, clave); }

  function sinAcentos(texto) {
    return texto.toLowerCase().normalize("NFD").replace(/\p{Mn}/gu, "");
  }

  function raiz(palabra) {
    if (!/^[a-z]+$/.test(palabra) || datos.lasPropias.has(palabra)) return palabra;
    if (palabra.length > 4 && palabra.endsWith("es")) palabra = palabra.slice(0, -2);
    else if (palabra.length > 4 && palabra.endsWith("s")) palabra = palabra.slice(0, -1);
    if (palabra.length > 3 && palabra.endsWith("e")) palabra = palabra.slice(0, -1);
    return palabra;
  }

  function trocear(texto) {
    const piezas = [];
    const encajes = sinAcentos(texto).match(/[a-z0-9]+(?:-[a-z0-9]+)*/g) || [];
    encajes.forEach(function (encaje) {
      const partes = (encaje.indexOf("-") >= 0 && /[0-9]/.test(encaje))
        ? [encaje.split("-").join("")] : encaje.split("-");
      partes.forEach(function (parte) {
        if (datos.lasVacias.has(parte) || parte.length < 2) return;
        const suya = raiz(parte);
        piezas.push(tiene(datos.iguales, suya) ? datos.iguales[suya] : suya);
      });
    });
    return piezas;
  }

  function referencias(consulta) {
    const texto = sinAcentos(consulta).toUpperCase().replace(/[\u2010-\u2014\u2212]/g, "-");
    const encajes = texto.match(new RegExp(datos.patron_codigo, "g")) || [];
    const desconocido = new RegExp(datos.patron_desconocido);
    return Array.from(new Set(encajes.map(c => c.replace(/[ -]+/g, "-"))))
      .filter(c => tiene(datos.referencias, c) || desconocido.test(c));
  }

  function consultaDirecta(texto) {
    for (const [numero, patrones] of datos.consultas_directas) {
      if (patrones.every(p => new RegExp(p).test(texto))) {
        if (datos.fichas[numero].id === "pagina-incidencias" &&
            new RegExp(datos.fuera_de_codigos).test(texto)) continue;
        return numero;
      }
    }
    return null;
  }

  function buscar(consulta) {
    const clave = sinAcentos(consulta).replace(/^[ ¿?¡!.]+|[ ¿?¡!.]+$/g, "").trim().replace(/\s+/g, " ");
    if (datos.destinos && tiene(datos.destinos, clave)) return [datos.destinos[clave]];
    const nombrados = referencias(consulta);
    if (nombrados.length) {
      return nombrados.filter(c => tiene(datos.referencias, c)).map(c => datos.referencias[c]);
    }
    const texto = sinAcentos(consulta);
    if (new RegExp(datos.otros_territorios).test(texto)) return [];
    if (new RegExp(datos.rechazo_ambiguo).test(texto)) return [];
    const directa = consultaDirecta(texto);
    if (directa !== null) return [directa];
    const trozos = Array.from(new Set(trocear(consulta)));
    const piezas = trozos.filter(function (pieza) {
      return tiene(datos.indice, pieza);
    });
    // Una coincidencia aislada dentro de una consulta más larga no basta.
    if (!piezas.length || (trozos.length > 1 && piezas.length === 1)) return [];
    const puntos = new Map();
    const aciertos = new Map();
    piezas.forEach(function (pieza) {
      datos.indice[pieza].forEach(function (par) {
        puntos.set(par[0], (puntos.get(par[0]) || 0) + par[1]);
        aciertos.set(par[0], (aciertos.get(par[0]) || 0) + 1);
      });
    });
    const hacenFalta = Math.floor((2 * piezas.length + 2) / 3);
    const problema = new RegExp(datos.problema_de_uso).test(texto);
    const validas = Array.from(puntos.keys()).filter(function (n) {
      return aciertos.get(n) >= hacenFalta && puntos.get(n) >= datos.umbral &&
        (!problema || datos.fichas[n].tipo !== "articulo");
    });
    if (!validas.length) return [];
    validas.sort(function (a, b) { return (puntos.get(b) - puntos.get(a)) || (a - b); });
    const mejor = puntos.get(validas[0]);
    return validas.slice(0, 1 + datos.otras).filter(function (n) {
      return puntos.get(n) * 100 >= mejor * datos.cerca &&
        (datos.fichas[n].tipo !== "articulo" || n === validas[0] ||
         datos.fichas[validas[0]].tipo === "articulo");
    });
  }

  // --- El armazón -----------------------------------------------------------

  const raizDelGuia = nodo("div", "guia");
  raizDelGuia.lang = "es";
  const enIngles = document.documentElement.lang === "en";
  const nombreGuia = enIngles ? "Guía (ES)" : "Guía";
  const abrirGuia = enIngles ? "Abrir el guía de Glosa-e en español" : "Abrir el guía de Glosa-e";

  const lanzador = boton("guia-lanzador");
  lanzador.setAttribute("aria-expanded", "false");
  lanzador.setAttribute("aria-controls", "guia-panel");
  lanzador.setAttribute("aria-label", abrirGuia);
  lanzador.appendChild(dibujo("brujula", "guia-dibujo guia-signo"));
  const rotulo = nodo("span", "", nombreGuia);
  lanzador.appendChild(rotulo);

  // Un `div` y no un `section`, y la cabecera tampoco es un `header`: la hoja
  // del sitio da relleno a toda `section` y hace pegajosa y translúcida toda
  // `header`, y dentro del panel eso apagaba el color de la cabecera.
  const panel = nodo("div", "guia-panel");
  panel.id = "guia-panel";
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-labelledby", "guia-titulo");
  panel.hidden = true;

  const cabeza = nodo("div", "guia-cabeza");
  const firma = nodo("p", "guia-firma");
  firma.appendChild(dibujo("brujula", "guia-dibujo guia-signo"));
  firma.appendChild(nodo("span", "", "Guía de Glosa-e"));
  const cerrar = boton("guia-cerrar");
  cerrar.setAttribute("aria-label", "Cerrar el guía");
  cerrar.appendChild(dibujo("cerrar"));
  const titulo = nodo("h2", "guia-titulo", "Guía de Glosa-e");
  titulo.id = "guia-titulo";
  cabeza.append(firma, titulo);

  // Inicio: pregunta libre, ejemplos y accesos directos.
  const vistaInicio = nodo("div", "guia-vista guia-inicio");
  const buscador = nodo("form", "guia-tarjeta guia-buscador");
  const etiqueta = nodo("label", "guia-tapada", "Tu duda");
  etiqueta.htmlFor = "guia-duda-inicio";
  const cajaInicio = nodo("input");
  cajaInicio.id = "guia-duda-inicio";
  cajaInicio.type = "text";
  cajaInicio.autocomplete = "off";
  cajaInicio.maxLength = 300;
  cajaInicio.placeholder = "Escribe tu pregunta o un código";
  const lupa = nodo("button", "guia-icono");
  lupa.type = "submit";
  lupa.setAttribute("aria-label", "Preguntar");
  lupa.appendChild(dibujo("buscar"));
  buscador.append(etiqueta, cajaInicio, lupa);

  function tarjeta(etiquetaHtml, principal, secundario, cual) {
    const t = nodo(etiquetaHtml, "guia-tarjeta guia-salida");
    if (etiquetaHtml === "button") t.type = "button";
    const textos = nodo("span", "guia-textos");
    textos.append(nodo("span", "guia-principal", principal), nodo("span", "guia-secundario", secundario));
    t.append(dibujo(cual, "guia-emblema"), textos, dibujo("seguir"));
    return t;
  }
  const tarjetaObliga = tarjeta("button", "Preparar una operación",
    "Elige los países para ver las pruebas técnicas disponibles", "mundo");
  const tarjetaCodigos = tarjeta("button", "Entender un informe",
    "Consulta uno o varios códigos a la vez", "hoja");
  const tarjetaFormato = tarjeta("a", "Formatos y cobertura",
    "Consulta qué revisa el validador", "libro");
  tarjetaFormato.href = desdeLaRaiz ? "/sobre#cobertura" : "./sobre#cobertura";
  const tarjetaDeCorreo = nodo("a", "guia-correo", "Escribir a Glosa-e");
  tarjetaDeCorreo.append(dibujo("fuera"));
  tarjetaDeCorreo.hidden = true;
  const ejemplos = nodo("div", "guia-muestras");
  ejemplos.append(nodo("span", "", "Prueba con"));
  for (const [texto, pregunta] of [["BR-CO-10", "BR-CO-10"], ["Privacidad", "¿Mi factura se sube a algún servidor?"]]) {
    const ejemplo = boton("guia-ejemplo", texto);
    ejemplo.addEventListener("click", () => conDatos(() => responder(pregunta)));
    ejemplos.append(ejemplo);
  }
  const rutas = nodo("div", "guia-rutas");
  rutas.append(tarjetaCodigos, tarjetaObliga, tarjetaFormato);
  const privacidad = nodo("p", "guia-privado");
  privacidad.append(dibujo("candado"), nodo("span", "", "La consulta se queda en este dispositivo. Evita incluir datos de tu factura."));
  vistaInicio.append(buscador, ejemplos, nodo("h3", "guia-seccion", "Accesos directos"), rutas, privacidad, tarjetaDeCorreo);

  // Preguntas: el hilo, con la caja abajo.
  const vistaPreguntas = nodo("div", "guia-vista guia-preguntas");
  const hilo = nodo("div", "guia-hilo");
  hilo.setAttribute("aria-live", "polite");
  const vacio = nodo("p", "guia-vacio", "Todavía no has preguntado nada. " +
    "Escribe abajo tu duda con tus palabras, o el código tal como sale en el informe.");
  hilo.appendChild(vacio);
  const escribir = nodo("form", "guia-escribir");
  const etiqueta2 = nodo("label", "guia-tapada", "Tu duda");
  etiqueta2.htmlFor = "guia-duda";
  const caja = nodo("input");
  caja.id = "guia-duda";
  caja.type = "text";
  caja.autocomplete = "off";
  caja.maxLength = 300;
  caja.placeholder = "Haz otra consulta";
  const mandar = nodo("button", "guia-icono");
  mandar.type = "submit";
  mandar.setAttribute("aria-label", "Preguntar");
  mandar.appendChild(dibujo("enviar"));
  escribir.append(etiqueta2, caja, mandar);
  vistaPreguntas.append(hilo, escribir);

  // Ayuda: qué es esto y qué no, y dónde está todo entero.
  const vistaAyuda = nodo("div", "guia-vista guia-ayuda");
  const filas = nodo("ul", "guia-filas");
  [
    ["No es una inteligencia artificial", "No redacta. Busca entre textos ya " +
      "escritos y comprobados, y enseña el que mejor encaja, con su enlace."],
    ["No sale de tu navegador", "Lo que escribes no se manda a ningún sitio. " +
      "La búsqueda corre aquí, igual que el validador."],
    ["Cuando no sabe, lo dice", "Si no encuentra nada que conteste, no " +
      "improvisa. Ofrece un enlace de contacto."],
    ["No certifica", "Cada respuesta normativa indica su ámbito y su fuente. " +
      "Confirma los requisitos de tu operación antes de enviar una factura."],
    ["No estudia tu caso", "Explica qué significa cada cosa. No ordena los " +
      "fallos de tus facturas ni dice a quién le toca arreglarlos."],
  ].forEach(function (fila) {
    const li = nodo("li");
    li.append(nodo("b", "", fila[0]), nodo("span", "", fila[1]));
    filas.appendChild(li);
  });
  const dondeTitulo = nodo("h3", "guia-subtitulo", "Dónde seguir leyendo");
  const donde = nodo("ul", "guia-donde");
  [
    ["Catálogo de códigos", "./incidencias"],
    ["Preguntas frecuentes", "./#preguntas"],
    ["Guías y casos", "./bitacora"],
    ["Cambios del validador", "./novedades"],
    ["Sobre Glosa-e", "./sobre"],
  ].forEach(function (par) {
    const li = nodo("li");
    li.appendChild(enlace(par[0], par[1], false));
    donde.appendChild(li);
  });
  vistaAyuda.append(filas, dondeTitulo, donde);

  const VISTAS = {
    inicio: [vistaInicio, "¿Qué necesitas consultar?"],
    preguntas: [vistaPreguntas, "Tu consulta"],
    ayuda: [vistaAyuda, "Cómo funciona"],
  };
  const volver = boton("guia-volver", "Inicio");
  volver.prepend(dibujo("volver"));
  const ayuda = boton("guia-ayuda-boton");
  ayuda.setAttribute("aria-label", "Cómo funciona el Guía");
  ayuda.title = "Cómo funciona el Guía";
  ayuda.append(dibujo("ayuda"));
  const acciones = nodo("div", "guia-acciones");
  acciones.append(ayuda, cerrar);
  cabeza.prepend(volver);
  cabeza.insertBefore(acciones, titulo);
  const cuerpo = nodo("div", "guia-cuerpo");
  cuerpo.append(vistaInicio, vistaPreguntas, vistaAyuda);
  panel.append(cabeza, cuerpo);
  let anterior = "inicio";
  function regresar() {
    const destino = panel.dataset.vista === "ayuda" ? anterior : "inicio";
    mostrar(destino);
    if (destino === "inicio") enfocarInicio();
    else ayuda.focus();
  }
  volver.addEventListener("click", regresar);
  ayuda.addEventListener("click", () => {
    anterior = panel.dataset.vista;
    mostrar("ayuda");
    volver.focus();
  });
  const reanudar = boton("guia-reanudar", "Volver a mi consulta");
  reanudar.append(dibujo("seguir"));
  reanudar.hidden = true;
  ejemplos.after(reanudar);
  reanudar.addEventListener("click", () => {
    mostrar("preguntas");
    volver.focus();
  });

  const borrar = boton("guia-opcion", "Borrar consulta");
  borrar.addEventListener("click", () => {
    olvidarVigencia();
    hilo.replaceChildren(vacio);
    caja.value = cajaInicio.value = "";
    mostrar("inicio");
    enfocarInicio();
  });
  cabeza.append(borrar);
  const actual = document.querySelector(".ficha-codigo h1");
  if (actual) {
    const codigo = actual.textContent.trim();
    const explicar = boton("guia-opcion", "Consultar " + codigo);
    explicar.addEventListener("click", () => conDatos(() => responder(codigo)));
    buscador.after(explicar);
  }

  raizDelGuia.append(panel, lanzador);
  document.body.appendChild(raizDelGuia);
  const pantallaEstrecha = window.matchMedia("(max-width: 34rem)");
  const barra = document.querySelector("header .barra");
  const menu = barra?.querySelector(".menu");
  // El piloto inglés tiene navegación propia, sin el menú desplegable.
  const piloto = enIngles && document.querySelector("header .rutas-piloto");
  if (enIngles) lanzador.lang = "es";
  // En un teléfono la esquina inferior coincide con botones del informe.
  // Reutilizar el mismo control conserva el foco de retorno y la consulta.
  function situarAcceso() {
    if (pantallaEstrecha.matches && menu) barra.insertBefore(lanzador, menu);
    else if (pantallaEstrecha.matches && piloto) piloto.append(lanzador);
    else raizDelGuia.append(lanzador);
    lanzador.title = "Preguntar al Guía de Glosa-e";
  }
  situarAcceso();
  pantallaEstrecha.addEventListener("change", situarAcceso);
  pantallaEstrecha.addEventListener("change", ajustarVentana);
  // La navegación no depende de la descarga de las respuestas del Guía.
  const navegacion = barra?.querySelector(".principal");
  const compacto = window.matchMedia("(max-width: 53rem)");
  const grupos = [...(navegacion?.querySelectorAll(".grupo") || [])];
  let porRaton = null;
  function cerrarMenu() {
    grupos.forEach(g => { g.open = false; });
    if (menu) menu.open = false;
    porRaton = null;
  }
  function desplegar(grupo) {
    grupos.forEach(g => { g.open = g === grupo; });
    porRaton = null;
  }
  for (const grupo of grupos) {
    const resumen = grupo.querySelector("summary");
    grupo.addEventListener("pointerenter", e => {
      if (compacto.matches || e.pointerType !== "mouse" || grupo.open) return;
      desplegar(grupo);
      porRaton = grupo;
    });
    resumen.addEventListener("click", e => {
      if (grupo === porRaton && e.detail) {
        // El primer clic tras pasar el cursor fija el panel hasta salir.
        e.preventDefault();
        porRaton = null;
      } else {
        porRaton = null;
        grupos.forEach(g => { if (g !== grupo) g.open = false; });
      }
    });
    grupo.addEventListener("keydown", e => {
      if (e.key === "Escape" && grupo.open) {
        e.stopPropagation();
        grupo.open = false;
        resumen.focus();
      } else if (["ArrowDown", "ArrowUp"].includes(e.key)) {
        e.preventDefault();
        desplegar(grupo);
        const opciones = [...grupo.querySelectorAll("a")];
        const indice = opciones.indexOf(e.target);
        const siguiente = e.key === "ArrowDown" ? indice + 1 : (indice <= 0 ? opciones.length - 1 : indice - 1);
        opciones[siguiente % opciones.length].focus();
      }
    });
  }
  navegacion?.addEventListener("pointerleave", e => {
    if (e.pointerType === "mouse" && !compacto.matches && !navegacion.querySelector("a:focus-visible")) cerrarMenu();
  });
  navegacion?.addEventListener("click", e => {
    if (e.target.closest("a")) cerrarMenu();
  });
  function enMenu(el) { return menu?.contains(el) || navegacion?.contains(el); }
  document.addEventListener("pointerdown", e => {
    if (!enMenu(e.target)) cerrarMenu();
    else if (!panel.hidden) cerrarElPanel(false);
  });
  document.addEventListener("focusin", e => {
    if (!enMenu(e.target)) cerrarMenu();
    else if (!compacto.matches && e.target.matches("summary:focus-visible")) {
      grupos.forEach(g => { if (!g.contains(e.target)) g.open = false; });
    }
  });
  document.addEventListener("keydown", e => {
    if (e.key !== "Escape") return;
    if (!panel.hidden) { cerrarElPanel(); cerrarMenu(); }
    else {
      if (menu?.open) menu.querySelector("summary").focus();
      cerrarMenu();
    }
  });
  compacto.addEventListener("change", cerrarMenu);
  menu?.addEventListener("toggle", () => {
    if (!menu.open && compacto.matches) cerrarMenu();
  });

  // El contenido completo y los enlaces originales siguen disponibles sin JavaScript.
  const gruposDeLectura = document.querySelectorAll(".tema-blog");
  const filasDeLectura = [...document.querySelectorAll(".entradas > li, li.novedad")];
  if (filasDeLectura.length) {
    const controles = nodo("div", "filtros-web");
    const filtro = nodo("input");
    filtro.type = "search";
    filtro.placeholder = gruposDeLectura.length ? "Busca un caso, formato o tema" : "Busca un código o un cambio";
    filtro.setAttribute("aria-label", filtro.placeholder);
    const contador = nodo("span");
    contador.setAttribute("role", "status");
    const historico = nodo("input");
    historico.type = "checkbox";
    controles.append(filtro, contador);
    if (!gruposDeLectura.length) {
      const etiqueta = nodo("label", "filtro-historico");
      etiqueta.append(historico, " Incluir versiones anteriores");
      controles.append(etiqueta);
      historico.addEventListener("change", filtrarLectura);
    }
    const registros = filasDeLectura.map(fila => {
      const tema = fila.closest(".tema-blog")?.querySelector("h2")?.textContent || "";
      const copia = fila.cloneNode(true);
      copia.querySelectorAll("details").forEach(d => d.remove());
      const actual = sinAcentos(tema + " " + copia.textContent);
      const original = fila.querySelector("details");
      const conceptos = fila.dataset.conceptos || "";
      const pista = nodo("span", "coincidencia");
      (fila.querySelector("a") && !original ? fila.querySelector("a") : fila).append(pista);
      return {fila, actual, original, conceptos, pista, historial: sinAcentos(original?.textContent || "")};
    });
    const primerGrupo = document.querySelector(".tema-blog") || filasDeLectura[0].parentElement;
    primerGrupo.before(controles);
    function filtrarLectura() {
      const palabras = sinAcentos(filtro.value.trim()).split(/\s+/);
      let visibles = 0;
      for (const {fila, actual, original, conceptos, pista, historial} of registros) {
        const faltan = palabras.filter(p => !actual.includes(p));
        const claves = faltan.filter(p => sinAcentos(conceptos).includes(p));
        const enOriginal = faltan.length !== claves.length && historico.checked && original &&
          faltan.every(p => historial.includes(p) || claves.includes(p));
        fila.hidden = !enOriginal && faltan.length !== claves.length;
        pista.replaceChildren();
        if (enOriginal) {
          const ver = boton("ver-original", "Coincidencia en el original");
          ver.textContent = "Coincidencia en el original";
          ver.addEventListener("click", () => {
            original.open = true;
            original.querySelector("summary").focus();
          });
          pista.append(ver);
        } else if (claves.length) {
          pista.textContent = "Incluye " + conceptos.split(" ").filter(c => claves.some(p => sinAcentos(c).includes(p))).join(", ");
        }
        if (!fila.hidden) visibles++;
      }
      gruposDeLectura.forEach(g => { g.hidden = !g.querySelector("li:not([hidden])"); });
      contador.textContent = visibles ? visibles + " de " + filasDeLectura.length : "Sin resultados. Prueba con otro término.";
    }
    filtro.addEventListener("input", filtrarLectura);
    filtrarLectura();
  }
  const lectura = document.querySelector("article.entrada, .vista-legal main, .vista-sobre main");
  if (lectura) {
    const secciones = [...lectura.querySelectorAll("h2")];
    if (secciones.length > 2) {
      const indice = nodo("details", "indice-lectura");
      indice.append(nodo("summary", "", lectura.matches("article") ? "En esta guía" : "En esta página"));
      secciones.forEach((h, i) => {
        if (!h.id) h.id = "apartado-" + (i + 1);
        const ir = nodo("a", "", h.textContent);
        ir.href = "#" + h.id;
        indice.append(ir);
      });
      (lectura.querySelector(":scope > .lema") || lectura.querySelector(".portada") || lectura.querySelector("h1"))?.after(indice);
    }
  }

  // --- Abrir, cerrar y volver a la última consulta --------------------------

  function mostrar(cual) {
    if (cual === "preguntas") revisarVigencia();
    for (const [clave, [vista]] of Object.entries(VISTAS)) vista.hidden = clave !== cual;
    panel.dataset.vista = cual;
    titulo.textContent = VISTAS[cual][1];
    volver.hidden = cual === "inicio";
    firma.hidden = cual !== "inicio";
    borrar.hidden = cual !== "preguntas";
    ayuda.hidden = cual === "ayuda";
    reanudar.hidden = !hilo.querySelector(".guia-entrada");
    cuerpo.scrollTop = 0;
  }

  function enfocarInicio() {
    // En un teléfono, abrir el teclado taparía las tres rutas.
    if (pantallaEstrecha.matches) cerrar.focus();
    else cajaInicio.focus();
  }

  function abrir(cual = "inicio") {
    cerrarMenu();
    rotulo.textContent = "Cerrar";
    panel.hidden = false;
    raizDelGuia.setAttribute("data-abierto", "si");
    lanzador.setAttribute("aria-expanded", "true");
    lanzador.setAttribute("aria-label", "Cerrar el guía");
    mostrar(cual);
    ajustarVentana();
    cargar().catch(function () { /* lo dice quien pregunte */ });
    if (cual === "inicio") enfocarInicio();
    else caja.focus();
  }

  function ajustarVentana() {
    panel.setAttribute("aria-modal", String(pantallaEstrecha.matches));
    if (!window.visualViewport || panel.hidden) return;
    const { height, offsetTop } = window.visualViewport;
    panel.style.setProperty("--guia-ventana-alto", height + "px");
    panel.style.setProperty("--guia-ventana-arriba", offsetTop + "px");
  }

  if (window.visualViewport) {
    window.visualViewport.addEventListener("resize", ajustarVentana);
    window.visualViewport.addEventListener("scroll", ajustarVentana);
  }

  function cerrarElPanel(devolverFoco = true) {
    rotulo.textContent = nombreGuia;
    panel.hidden = true;
    raizDelGuia.removeAttribute("data-abierto");
    lanzador.setAttribute("aria-expanded", "false");
    lanzador.setAttribute("aria-label", abrirGuia);
    if (devolverFoco) lanzador.focus({ preventScroll: true });
  }

  lanzador.addEventListener("click", function () {
    if (panel.hidden) abrir("inicio"); else cerrarElPanel();
  });
  cerrar.addEventListener("click", () => cerrarElPanel());
  panel.addEventListener("keydown", function (evento) {
    if (evento.key === "Tab" && pantallaEstrecha.matches) {
      const controles = [...panel.querySelectorAll("a, button, input, textarea, select, summary")]
        .filter(e => e.getClientRects().length && !e.disabled);
      const ultimo = controles[controles.length - 1];
      if (evento.shiftKey && evento.target === controles[0]) { evento.preventDefault(); ultimo.focus(); }
      else if (!evento.shiftKey && evento.target === ultimo) { evento.preventDefault(); controles[0].focus(); }
    }
  });

  // --- Pintar las respuestas ------------------------------------------------

  // Una entrada del hilo: lo que se preguntó y, debajo, lo que contesta.
  // Solo se conserva la última pregunta mientras se consulta esta página.
  function entrada(pregunta) {
    olvidarVigencia();
    hilo.replaceChildren();
    const una = nodo("article", "guia-entrada");
    if (pregunta) una.appendChild(nodo("p", "guia-tuya", pregunta));
    const respuesta = nodo("div", "guia-respuesta");
    respuesta.tabIndex = -1;
    una.appendChild(respuesta);
    hilo.appendChild(una);
    requestAnimationFrame(function () { hilo.scrollTop = una.offsetTop - 12; });
    return respuesta;
  }

  function fuentes(lista) {
    const ul = nodo("ul", "guia-fuentes");
    lista.forEach(function (fuente) {
      const li = nodo("li", "", "Fuente: ");
      li.appendChild(enlace(fuente[0], fuente[1], true));
      ul.appendChild(li);
    });
    return ul;
  }

  // La última respuesta puede seguir abierta o recuperarse después de que
  // venza su revisión. Solo se vigila mientras se conserva esa consulta.
  let respuestaNacional = null;
  let relojVigencia = null;

  function olvidarVigencia() {
    clearInterval(relojVigencia);
    relojVigencia = null;
    respuestaNacional = null;
  }

  function diaUTC(fecha) {
    const inicio = Date.parse(fecha + "T00:00:00Z");
    if (!Number.isFinite(inicio) || new Date(inicio).toISOString().slice(0, 10) !== fecha) return NaN;
    return inicio;
  }

  function revisarVigencia() {
    if (!respuestaNacional) return false;
    const ahora = Date.now();
    const dia = 86400000;
    const fin = diaUTC(datos.vence_es) + dia;
    const inicio = diaUTC(datos.lectura_es);
    if (fin - inicio === 31 * dia && ahora >= inicio && ahora < fin) {
      // Comprobar cada día y acortar el último intervalo hasta medianoche UTC.
      clearInterval(relojVigencia);
      relojVigencia = setInterval(revisarVigencia, Math.min(dia, fin - ahora));
      return true;
    }
    const donde = respuestaNacional;
    olvidarVigencia();
    donde.replaceChildren(
      nodo("p", "", "La guía de España está pendiente de una nueva revisión."),
      enlace("Preparar una prueba técnica", "./#tab-preparar", false),
      enlace("Consultar las fuentes oficiales de España", "./espana.html#estado", false));
    return false;
  }

  // El navegador puede suspender el reloj al ocultar o congelar la pestaña.
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) revisarVigencia();
  });
  window.addEventListener("pageshow", revisarVigencia);

  function orientar(donde, continuar) {
    donde.append(nodo("h3", "", "¿Dónde operan las dos partes?"),
      nodo("p", "", "La orientación normativa disponible se limita a operaciones en España. Para otros países puedes preparar pruebas técnicas."));
    const opciones = nodo("div", "guia-opciones");
    for (const opcion of ["Ambas en España", "Otro país", "Países distintos", "Aún no lo sé"]) {
      const elegir = boton("guia-opcion", opcion);
      elegir.addEventListener("click", () => {
        donde.replaceChildren();
        if (opcion !== "Ambas en España") return sinCobertura(donde);
        respuestaNacional = donde;
        if (!revisarVigencia()) return;
        donde.append(nodo("p", "guia-de-donde", "España · Operación interior"));
        continuar();
      });
      opciones.append(elegir);
    }
    donde.append(opciones);
  }

  function sinCobertura(donde) {
    donde.append(nodo("h3", "", "Requisitos por confirmar"),
      nodo("p", "", "Todavía no hay una guía revisada para esta operación. Confirma el perfil y el canal con el destinatario."),
      enlace("Preparar una prueba técnica", "./#tab-preparar", false),
      nodo("p", "guia-ir"));
    donde.lastChild.append(enlace("Ver la cobertura", "./sobre#cobertura", false));
  }

  function elegirOrigen(donde, ficha) {
    donde.append(nodo("h3", "", "¿Dónde aparece " + ficha.id + "?"));
    const opciones = nodo("div", "guia-opciones");
    const propio = boton("guia-opcion", "Informe de Glosa-e");
    const externo = boton("guia-opcion", "Acuse de la AEAT · España");
    propio.addEventListener("click", () => {
      donde.replaceChildren();
      pintarFicha(donde, {...ficha, rechazo_aeat: null});
    });
    externo.addEventListener("click", () => {
      donde.replaceChildren();
      pintarFicha(donde, {tipo: "aeat", titulo: ficha.id, pie: "España · AEAT",
        texto: "Compara el texto de tu acuse con los mensajes de la lista.",
        mensajes: ficha.mensajes_aeat, url: ficha.rechazo_aeat, enlace: "Ver el rechazo y su fuente"});
    });
    opciones.append(propio, externo);
    donde.append(opciones);
  }

  function pintarFicha(donde, ficha, confirmado = false) {
    if (ficha.rechazo_aeat) return elegirOrigen(donde, ficha);
    if (ficha.ambito === "ES" && !confirmado) {
      return orientar(donde, () => pintarFicha(donde, ficha, true));
    }
    donde.appendChild(nodo("h3", "", ficha.titulo));
    donde.appendChild(nodo("p", "guia-de-donde",
      ficha.tipo === "codigo" ? "Código de Glosa-e · " + ficha.pie : ficha.pie));
    if (ficha.corta) donde.appendChild(nodo("p", "guia-corta", ficha.corta + "."));
    donde.appendChild(nodo("p", "", ficha.texto));
    if (ficha.mensajes) {
      const mensajes = nodo("ul");
      ficha.mensajes.forEach(mensaje => mensajes.appendChild(nodo("li", "", mensaje)));
      donde.appendChild(mensajes);
      if (ficha.mensajes.length > 1) compararMensaje(donde, ficha.mensajes);
    }
    if (ficha.aviso) donde.appendChild(nodo("p", "guia-advertencia", ficha.aviso));
    if (ficha.fuentes) donde.appendChild(fuentes(ficha.fuentes));
    if (ficha.id === "tema-fechas") {
      donde.appendChild(enlace("Calendario de España y estado de la norma", "./espana.html", false));
    }
    if (ficha.url) {
      const p = nodo("p", "guia-ir");
      p.appendChild(enlace(ficha.enlace, ficha.url, false));
      donde.appendChild(p);
    }
    enlaceAlRechazo(donde, ficha);
  }

  function enlaceAlRechazo(donde, ficha) {
    if (!ficha.rechazo_aeat) return;
    const p = nodo("p", "guia-ir");
    p.appendChild(enlace("Ver el mismo código en la lista de la AEAT", ficha.rechazo_aeat, false));
    donde.appendChild(p);
  }

  function compararMensaje(donde, mensajes) {
    const formulario = nodo("form", "guia-codigo-directo");
    const etiqueta = nodo("label", "", "Mensaje del acuse");
    const texto = nodo("input");
    texto.required = true;
    texto.maxLength = 600;
    etiqueta.appendChild(texto);
    const enviar = nodo("button", "guia-boton", "Comparar el mensaje");
    enviar.type = "submit";
    const resultado = nodo("p");
    resultado.setAttribute("aria-live", "polite");
    const limpiar = valor => valor.trim().replace(/^"+|"+$/g, "").trim().replace(/\s+/g, " ");
    formulario.addEventListener("submit", function (evento) {
      evento.preventDefault();
      const leido = limpiar(texto.value);
      if (!leido) return;
      const coincide = mensajes.some(function (mensaje) {
        const partes = limpiar(mensaje).split("%s");
        if (!partes[0].trim()) return false;
        const patron = partes.map(parte => parte.replace(/[.*+?^$\x24{}()|[\]\\]/g, "\\$&"));
        return new RegExp("^" + patron.join(".*?")).test(leido);
      });
      resultado.textContent = coincide ? "Coincide con uno de los mensajes de esta regla."
        : "No coincide con los mensajes de esta regla. Puede ser un mensaje general del acuse.";
    });
    formulario.append(etiqueta, enviar);
    donde.append(formulario, resultado);
  }

  // El informe y el acuse pueden usar la misma clave con mensajes distintos.
  // Cada fila conserva su procedencia. Nunca se mezclan palabras de dos mensajes.
  function normalizarMensaje(texto) {
    return sinAcentos(texto).replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  }

  // Solo se memorizan textos del catálogo. La consulta nunca se guarda aquí.
  const textosIndice = new Map();
  function normalizarIndice(campo) {
    if (!textosIndice.has(campo)) textosIndice.set(campo, normalizarMensaje(campo));
    return textosIndice.get(campo);
  }

  function coincidePlantilla(texto, plantilla) {
    // Los huecos representan valores variables. Comparar los tramos en orden
    // sin construir expresiones regulares con el texto que se ha pegado.
    if (!plantilla.includes("%s")) return false;
    const partes = plantilla.split("%s").map(normalizarIndice);
    if (partes.length < 2 || partes.join("").length < 12) return false;
    let desde = 0;
    for (let i = 0; i < partes.length; i++) {
      const parte = partes[i];
      if (!parte) continue;
      const pos = texto.indexOf(parte, desde);
      if (pos < 0 || (i === 0 && pos !== 0)) return false;
      desde = pos + parte.length;
    }
    return !partes[partes.length - 1] || desde === texto.length;
  }

  function buscarMensaje(consulta, origen) {
    const texto = normalizarMensaje(consulta);
    const palabras = texto.split(" ").filter(p => p.length > 1);
    const nombres = referencias(consulta).filter(c => !/^(BT|BG)-/.test(c));
    const faltan = nombres.filter(c => !tiene(datos.referencias, c));
    const filas = [];
    function agregar(ficha, tipo, mensajes, url) {
      if (origen && origen !== tipo) return;
      const propio = tipo === "codigo";
      let puntos = 0;
      let muestra = "";
      if (texto.length >= 3) {
        for (const mensaje of mensajes) {
          const base = normalizarIndice(mensaje);
          const valor = texto === base ? 5 : coincidePlantilla(texto, mensaje) ? 4 :
            nombres.length ? 0 :
            base.includes(texto) || (base.length >= 24 && texto.includes(base)) ? 3 :
            palabras.length >= 2 && palabras.every(p => base.includes(p)) ? 2 : 0;
          if (valor > puntos) { puntos = valor; muestra = mensaje; }
        }
        if (!puntos && !nombres.length && propio && palabras.length) {
          const campos = [ficha.texto, ficha.revision].filter(Boolean).map(normalizarIndice);
          if (campos.some(c => palabras.every(p => c.includes(p)))) puntos = 1;
        }
      }
      if (puntos || nombres.includes(ficha.id)) filas.push({ficha, tipo, url, puntos, muestra, mensajes});
    }
    for (const ficha of datos.fichas) {
      if (ficha.tipo === "codigo") agregar(ficha, "codigo", ficha.mensajes_glosa || [], ficha.url);
      if (ficha.tipo === "aeat") agregar(ficha, "aeat", ficha.mensajes, ficha.url);
      if (ficha.rechazo_aeat) agregar(ficha, "aeat", ficha.mensajes_aeat, ficha.rechazo_aeat);
    }
    filas.sort((a, b) => b.puntos - a.puntos);
    // Una regla puede citar otra en el mensaje. Una coincidencia completa
    // tiene prioridad sobre esas citas, incluso si el código citado es ajeno.
    if (filas.length && filas[0].puntos >= 4) {
      return {resultados: filas.filter(f => f.puntos >= 4), faltan: []};
    }
    // Un fallo del servicio no es un rechazo de factura. Solo se admiten
    // las dos consultas explícitas del Guía, sin adivinar por palabras sueltas.
    if (!filas.length && !faltan.length && origen !== "codigo") {
      const clave = sinAcentos(consulta);
      if (!new RegExp(datos.otros_territorios).test(clave) && !new RegExp(datos.rechazo_ambiguo).test(clave)) {
        const numero = consultaDirecta(clave);
        const pregunta = numero === null ? null : datos.fichas[numero];
        if (pregunta && ["pregunta-spfe-4028", "pregunta-spfe-soap"].includes(pregunta.id)) {
          return {resultados: filas, faltan, pregunta};
        }
      }
    }
    return {resultados: filas, faltan};
  }

  function mostrarMensaje(fila, unico) {
    const {ficha, tipo, url, mensajes, muestra} = fila;
    const propio = tipo === "codigo";
    const detalle = nodo("details");
    detalle.open = unico;
    const titulo = nodo("summary", "", ficha.id);
    titulo.append(nodo("span", "procedencia", propio ? " · Informe de Glosa-e" : " · Acuse de la AEAT"));
    detalle.append(titulo);
    if (propio) {
      detalle.append(nodo("p", "procedencia", ficha.norma + " · " + ficha.pie),
        nodo("p", "", ficha.texto));
      const paso = nodo("div", "paso-error");
      paso.append(nodo("b", "", "Qué revisar"), nodo("p", "", ficha.revision));
      paso.append(nodo("p", "", "Después de corregir el dato en tu programa, genera el archivo de nuevo y vuelve a validarlo."));
      detalle.append(paso);
    } else {
      detalle.append(nodo("p", "procedencia", "España · Lista de la AEAT del " + datos.lista_aeat[0]));
      const ejemplos = muestra ? [muestra] : mensajes;
      for (const mensaje of ejemplos.slice(0, 3)) {
        detalle.append(nodo("p", "mensaje-lista", mensaje.replaceAll("%s", "[dato]")));
      }
      if (ejemplos.length > 3) detalle.append(nodo("p", "", "La lista recoge " + ejemplos.length + " mensajes para este código."));
      detalle.append(nodo("p", "", "Compara el mensaje con tu acuse. [dato] indica un valor variable. Revisa el campo que señala la AEAT antes de corregir la factura."));
      if (ficha.rechazo_aeat) detalle.append(nodo("p", "paso-error",
        "Glosa-e también usa este código. Comprueba el texto del acuse antes de aplicar una corrección del informe."));
    }
    const acciones = nodo("div", "acciones-error");
    acciones.append(enlace(propio ? "Abrir ficha completa ↗" : "Ver el rechazo en el catálogo ↗", url, true));
    if (!propio && ficha.rechazo_aeat) acciones.append(enlace("Comparar con la ficha de Glosa-e ↗", ficha.url, true));
    if (!propio) acciones.append(enlace("Lista oficial de la AEAT ↗", datos.lista_aeat[1], true));
    detalle.append(acciones);
    return detalle;
  }

  const formulario = document.getElementById("busca-codigo");
  if (formulario) {
    const consulta = document.getElementById("consulta-codigo");
    // Cuando no se carga la guía queda disponible el enlace al catálogo.
    formulario.hidden = false;
    document.querySelector(".codigos-rapidos").hidden = false;
    const estado = document.getElementById("estado-codigos");
    const resultado = document.getElementById("resultado-codigos");
    const origen = document.getElementById("origen-codigo");
    const volver = boton("enlace-tarea", "Volver al validador");
      resultado.after(volver, document.createTextNode(" · "));
    const informe = document.getElementById("informe");
    const actualizarVuelta = () => {
      volver.textContent = informe.childElementCount ? "Volver al informe" : "Volver al validador";
    };
    actualizarVuelta();
    new MutationObserver(actualizarVuelta).observe(informe, {childList: true});
    volver.addEventListener("click", () => {
      const validar = document.getElementById("tab-validar");
      validar.click();
      const destino = informe.childElementCount ? informe : validar;
      if (destino === informe) destino.tabIndex = -1;
      destino.focus({preventScroll: true});
      destino.scrollIntoView({block:"center"});
    });
    origen.addEventListener("change", () => {
      limpiarResultados();
      if (consulta.value.trim()) formulario.requestSubmit();
    });
    let turno = 0;
    function limpiarResultados() {
      turno++;
      resultado.replaceChildren();
      estado.textContent = "";
    }
    consulta.addEventListener("input", limpiarResultados);
    formulario.addEventListener("submit", async evento => {
      evento.preventDefault();
      limpiarResultados();
      const actual = turno;
      const texto = consulta.value.trim();
      if (!texto) { estado.textContent = "Escribe el código o parte del mensaje."; return; }
      estado.textContent = "Abriendo el catálogo…";
      try {
        await cargar();
      } catch {
        if (turno === actual) estado.textContent = "No se pudo abrir el catálogo. Vuelve a intentarlo o usa el enlace de abajo.";
        return;
      }
      if (turno !== actual) return;
      const {resultados, faltan, pregunta} = buscarMensaje(texto, origen.value);
      const total = resultados.length;
      if (pregunta) {
        estado.textContent = "España · Servicio web de la AEAT";
        resultado.append(nodo("p", "", pregunta.texto), enlace(pregunta.titulo, pregunta.url, false));
        return;
      }
      estado.textContent = total
        ? (total === 1 ? "Una coincidencia." : total + " coincidencias. Compara el origen y el mensaje.") +
          (total > 12 ? " Se muestran las 12 primeras. Añade palabras para concretar." : "")
        : (origen.value ? "Sin coincidencias en este origen. Prueba con todos los orígenes."
                        : "Sin coincidencias. Revisa el código o prueba con menos palabras.");
      for (const fila of resultados.slice(0, 12)) resultado.append(mostrarMensaje(fila, total === 1));
      sinFicha(resultado, faltan);
    });
    for (const boton of document.querySelectorAll(".codigos-rapidos button")) {
      boton.addEventListener("click", () => {
        consulta.value = boton.textContent;
        formulario.requestSubmit();
      });
    }
  }

  function pintarCodigos(donde, numeros) {
    const lista = nodo("div", "guia-codigos");
    numeros.forEach(function (n) {
      const ficha = datos.fichas[n];
      const uno = nodo("div", "guia-codigo");
      if (ficha.tipo === "aeat" || ficha.rechazo_aeat) {
        pintarFicha(uno, ficha);
        lista.appendChild(uno);
        return;
      }
      uno.appendChild(enlace(ficha.titulo, ficha.url, false));
      uno.appendChild(nodo("span", "guia-gravedad", "Código de Glosa-e · " + ficha.pie));
      uno.appendChild(nodo("p", "", ficha.texto));
      enlaceAlRechazo(uno, ficha);
      lista.appendChild(uno);
    });
    donde.appendChild(lista);
  }

  function sinFicha(donde, nombres) {
    const faltan = nombres.filter(c => !tiene(datos.referencias, c));
    if (faltan.length) donde.appendChild(nodo("p", "", "No encuentro ficha para " +
      faltan.join(", ") + ". Comprueba si el código está escrito tal como sale en el informe."));
  }

  function noLoSe(donde) {
    donde.appendChild(nodo("h3", "", "No lo sé."));
    donde.appendChild(nodo("p", "", "¿Es un aviso del informe o una duda sobre la web? " +
      "Si tienes un aviso, pega su código. Si algo falla en la web, dime en qué paso."));
    const p = nodo("p");
    p.appendChild(enlace("Contacto", "mailto:" + datos.correo + "?subject=" +
      encodeURIComponent("Glosa-e: pregunta"), false));
    donde.appendChild(p);
  }

  function explicarAvisos(donde, ficha) {
    donde.appendChild(nodo("h3", "", "Dónde consultar los códigos"));
    donde.appendChild(nodo("p", "", "Pulsa el código junto al aviso en el informe, " +
      "o pégalo aquí para ver qué significa."));
    const formulario = nodo("form", "guia-codigo-directo");
    const etiqueta = nodo("label", "", "Código del aviso");
    const campo = nodo("input");
    campo.required = true;
    campo.maxLength = 300;
    campo.autocomplete = "off";
    campo.placeholder = "BR-CO-10";
    etiqueta.appendChild(campo);
    const enviar = nodo("button", "guia-boton", "Explicar el código");
    enviar.type = "submit";
    formulario.append(etiqueta, enviar);
    formulario.addEventListener("submit", evento => alPreguntar(evento, campo));
    donde.append(formulario, enlace(ficha.titulo, ficha.url, false));
  }

  function responder(pregunta) {
    const donde = entrada(pregunta);
    donde.focus({ preventScroll: true });
    const encontradas = buscar(pregunta);
    const nombres = referencias(pregunta);
    if (nombres.length) {
      if (encontradas.length === 1) pintarFicha(donde, datos.fichas[encontradas[0]]);
      else if (encontradas.length > 1) pintarCodigos(donde, encontradas);
      sinFicha(donde, nombres);
      return;
    }
    if (new RegExp(datos.otros_territorios).test(sinAcentos(pregunta))) return sinCobertura(donde);
    if (new RegExp(datos.rechazo_ambiguo).test(sinAcentos(pregunta))) {
      donde.appendChild(nodo("h3", "", "¿Qué quieres saber sobre el rechazo?"));
      const opciones = nodo("div", "guia-opciones");
      for (const [rotulo, consulta] of [
        ["El plazo para rechazar", "Hasta cuándo puedo rechazar una factura"],
        ["Por qué falla la validación", "Me rechazan la factura al validar"],
      ]) {
        const opcion = boton("guia-opcion", rotulo);
        opcion.addEventListener("click", () => responder(consulta));
        opciones.appendChild(opcion);
      }
      donde.appendChild(opciones);
      return;
    }
    if (!encontradas.length) { noLoSe(donde); return; }
    const primera = datos.fichas[encontradas[0]];
    if (primera.id === "pagina-incidencias") explicarAvisos(donde, primera);
    else pintarFicha(donde, primera);
    if (encontradas.length > 1) {
      const mas = nodo("div", "guia-tambien");
      mas.appendChild(nodo("p", "", "Más sobre la pregunta"));
      const ul = nodo("ul");
      encontradas.slice(1).forEach(function (n) {
        const li = nodo("li");
        const otra = boton("guia-otra", datos.fichas[n].titulo);
        otra.addEventListener("click", function () {
          pintarFicha(entrada(pregunta), datos.fichas[n]);
        });
        li.appendChild(otra);
        ul.appendChild(li);
      });
      mas.appendChild(ul);
      donde.appendChild(mas);
    }
  }

  function cuestionario(donde) {
    const todo = datos.cuestionario;
    function paso(nombre) {
      if (!revisarVigencia()) return;
      if (tiene(todo.respuestas, nombre)) {
        const final = todo.respuestas[nombre];
        donde.appendChild(nodo("h3", "", final.texto));
        donde.appendChild(fuentes(final.fuentes));
        donde.appendChild(nodo("p", "guia-advertencia", todo.aviso));
        donde.appendChild(enlace("Consultar fechas y fuentes de España", "./espana.html", false));
        return;
      }
      const este = todo.pasos[nombre];
      donde.appendChild(nodo("p", "guia-paso", este.pregunta));
      const salidas = nodo("div", "guia-opciones");
      este.salidas.forEach(function (salida) {
        const opcion = boton("guia-opcion", salida[0]);
        opcion.addEventListener("click", function () {
          donde.replaceChild(nodo("p", "guia-elegido", salida[0]), salidas);
          paso(salida[1]);
        });
        salidas.appendChild(opcion);
      });
      donde.appendChild(salidas);
      const primera = salidas.querySelector("button");
      if (primera) primera.focus();
    }
    paso(todo.inicio);
  }

  function informe() {
    const donde = entrada("Tengo un informe con códigos");
    donde.appendChild(nodo("p", "", "Pega solo los códigos del informe. Puedes separarlos con espacios o saltos de línea."));
    const area = nodo("textarea", "guia-area");
    area.setAttribute("aria-label", "Los códigos de tu informe");
    const explicar = boton("guia-boton", "Explicarlos");
    const resultado = nodo("div");
    explicar.addEventListener("click", function () {
      resultado.textContent = "";
      const nombres = referencias(area.value);
      if (!nombres.length) {
        resultado.appendChild(nodo("p", "", "No he encontrado ningún código " +
          "en ese texto. Son como BR-CO-10 o FIRMA-CADUCADA, y salen a la " +
          "izquierda de cada aviso del informe."));
        return;
      }
      const numeros = nombres.filter(c => tiene(datos.referencias, c)).map(c => datos.referencias[c]);
      if (numeros.length) pintarCodigos(resultado, numeros);
      sinFicha(resultado, nombres);
    });
    donde.append(area, explicar, resultado);
    area.focus();
  }

  // Que esta copia busca igual que la de Python. Se pide a mano, abriendo
  // cualquier página con #comprobar-guia, y lo cuenta en el hilo.
  function comprobar() {
    const donde = entrada("#comprobar-guia");
    const fallos = [];
    datos.comprobaciones.forEach(function (caso) {
      const aqui = buscar(caso[0]).map(function (n) { return datos.fichas[n].id; });
      if (JSON.stringify(aqui) !== JSON.stringify(caso[1])) {
        fallos.push(JSON.stringify(caso[0]) + ": aquí " + JSON.stringify(aqui) +
          ", al montar " + JSON.stringify(caso[1]));
      }
    });
    const total = datos.comprobaciones.length;
    const dicho = nodo("h3", "", (total - fallos.length) + " de " + total +
      " comprobaciones coinciden con las del montaje.");
    dicho.id = "comprobado";
    dicho.setAttribute("data-fallos", String(fallos.length));
    donde.appendChild(dicho);
    fallos.forEach(function (fallo) { donde.appendChild(nodo("p", "", fallo)); });
  }

  // --- Los gestos -----------------------------------------------------------

  function conDatos(hacer) {
    mostrar("preguntas");
    volver.focus({ preventScroll: true });
    cargar().then(() => {
      if (!panel.hidden && panel.dataset.vista === "preguntas") hacer();
    }).catch(function () {
      const donde = entrada("");
      donde.appendChild(nodo("h3", "", "El guía no ha podido cargar lo que sabe."));
      donde.appendChild(nodo("p", "", "Vuelve a intentarlo dentro de un momento. " +
        "Mientras tanto, puedes consultar el catálogo y las preguntas frecuentes."));
    });
  }

  function alPreguntar(evento, desde) {
    evento.preventDefault();
    const pregunta = desde.value.trim();
    if (!pregunta) { desde.focus(); return; }
    desde.value = "";
    conDatos(function () { responder(pregunta); });
  }
  buscador.addEventListener("submit", function (evento) { alPreguntar(evento, cajaInicio); });
  escribir.addEventListener("submit", function (evento) { alPreguntar(evento, caja); });
  tarjetaObliga.addEventListener("click", () => conDatos(() => {
    const donde = entrada("Preparar una operación");
    donde.focus({ preventScroll: true });
    orientar(donde, () => cuestionario(donde));
  }));
  panel.addEventListener("click", e => {
    if (e.target.closest("a[href]") && !e.target.closest("a[target]")) cerrarElPanel();
  });
  tarjetaCodigos.addEventListener("click", function () { conDatos(informe); });

  if (location.hash === "#comprobar-guia") {
    abrir("preguntas");
    conDatos(comprobar);
  }
})();
