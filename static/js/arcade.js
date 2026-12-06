/* ARMTech — reproductor del arcade.
   Dos motores, una misma consola:
     · "dos" — js-dos (DOSBox-X compilado a WebAssembly) para los clásicos MS-DOS.
     · "nes" — jsNES para el homebrew de NES, con joystick y teclado.
   El emulador se sirve desde este mismo servidor. */
(function () {
    "use strict";

    var consola = document.querySelector("[data-consola]");
    if (!consola) { return; }

    var marco = consola.querySelector("[data-marco]");
    var portada = consola.querySelector("[data-portada]");
    var botonJugar = consola.querySelector("[data-jugar]");
    var panelCarga = consola.querySelector("[data-cargando]");
    var textoEstado = consola.querySelector("[data-estado]");
    var barraProgreso = consola.querySelector("[data-progreso]");
    var panelError = consola.querySelector("[data-error]");
    var textoError = consola.querySelector("[data-error-mensaje]");
    var botonReintentar = consola.querySelector("[data-reintentar]");
    var pantalla = consola.querySelector(".consola__pantalla");

    var motor = consola.getAttribute("data-motor") || "dos";
    var zonaRom = consola.querySelector("[data-rom-zona]");
    var entradaRom = null;
    var bundleUrl = consola.getAttribute("data-bundle") || "";
    var romUrl = consola.getAttribute("data-rom") || "";
    var emuladorUrl = consola.getAttribute("data-emulador") || "";
    var pathPrefix = consola.getAttribute("data-path-prefix") || "";
    var aspecto = consola.getAttribute("data-aspecto") || "4/3";
    var titulo = consola.getAttribute("data-titulo") || "";

    var props = null;
    var nes = null;
    var lienzo = null;
    var contexto = null;
    var audio = null;
    var proceso = null;
    var pausado = false;
    var sonidoActivo = true;
    var volumenPreferido = 0.6;
    var ratonCapturado = false;
    var arrancado = false;
    var rafId = null;
    var observadorLienzo = null;
    var romActual = null;
    var nombreRomActual = "";

    var botones = {
        pausa: consola.querySelector('[data-accion="pausa"]'),
        reiniciar: consola.querySelector('[data-accion="reiniciar"]'),
        completo: consola.querySelector('[data-accion="completo"]'),
        sonido: consola.querySelector('[data-accion="sonido"]'),
        raton: consola.querySelector('[data-accion="raton"]')
    };

    /* ---------- Utilidades ---------- */
    function estado(texto) {
        if (textoEstado) { textoEstado.textContent = texto; }
    }

    function progreso(porcentaje) {
        if (barraProgreso) { barraProgreso.style.width = Math.max(0, Math.min(100, porcentaje)) + "%"; }
    }

    function mostrarError(mensaje) {
        if (panelCarga) { panelCarga.hidden = true; }
        if (portada) { portada.hidden = true; }
        if (panelError) { panelError.hidden = false; }
        if (textoError) { textoError.textContent = mensaje; }
    }

    function activarControles(activo) {
        Object.keys(botones).forEach(function (clave) {
            if (botones[clave]) { botones[clave].disabled = !activo; }
        });
    }

    function cargarScript(src) {
        return new Promise(function (resolver, rechazar) {
            var existente = document.querySelector('script[data-emulador="1"]');
            if (existente) {
                if (window.Dos) { resolver(); } else { rechazar(new Error("js-dos no está disponible")); }
                return;
            }
            var script = document.createElement("script");
            script.src = src;
            script.async = false;
            script.setAttribute("data-emulador", "1");
            script.onload = function () { resolver(); };
            script.onerror = function () {
                rechazar(new Error("No se pudo cargar el emulador desde el servidor."));
            };
            document.head.appendChild(script);
        });
    }

    function cargarScriptNes(src) {
        return new Promise(function (resolver, rechazar) {
            if (window.jsnes) { resolver(); return; }
            var script = document.createElement("script");
            script.src = src;
            script.async = false;
            script.setAttribute("data-emulador", "1");
            script.onload = function () { resolver(); };
            script.onerror = function () {
                rechazar(new Error("No se pudo cargar el emulador de NES."));
            };
            document.head.appendChild(script);
        });
    }

    /* =====================================================================
       Motor DOS (js-dos)
       ===================================================================== */
    function iniciarDos() {
        if (arrancado) { return; }
        arrancado = true;

        if (portada) { portada.hidden = true; }
        if (panelError) { panelError.hidden = true; }
        if (panelCarga) { panelCarga.hidden = false; }
        activarControles(false);
        estado("Descargando el emulador…");
        progreso(8);

        var baseVendor = pathPrefix.replace(/emulators\/$/, "");

        cargarScript(baseVendor + "js-dos.js")
            .then(function () {
                estado("Cargando " + titulo + "…");
                progreso(38);

                var estilo = document.getElementById("js-dos-css");
                if (!estilo) {
                    estilo = document.createElement("link");
                    estilo.id = "js-dos-css";
                    estilo.rel = "stylesheet";
                    estilo.href = baseVendor + "js-dos.css";
                    document.head.appendChild(estilo);
                }

                if (!marco) { throw new Error("Falta el contenedor de la pantalla."); }
                marco.innerHTML = "";

                props = window.Dos(marco, {
                    url: bundleUrl,
                    pathPrefix: pathPrefix,
                    backend: "dosboxX",
                    theme: "dark",
                    lang: "en",
                    kiosk: true,
                    autoStart: true,
                    countDownStart: 1,
                    renderAspect: "AsIs",
                    imageRendering: "pixelated",
                    mouseCapture: false,
                    autoSave: false,
                    fullScreen: false,
                    volume: volumenPreferido,
                    onEvent: function (evento) {
                        if (evento === "emu-ready") {
                            estado("Iniciando DOS…");
                            progreso(68);
                        } else if (evento === "bnd-play") {
                            estado("¡Listo! Disfruta el juego.");
                            progreso(100);
                            activarControles(true);
                        } else if (evento === "ci-ready") {
                            estado("Emulador en marcha.");
                            progreso(100);
                            activarControles(true);
                        }
                    }
                });

                window.setTimeout(function () {
                    if (panelCarga && botones.pausa && !botones.pausa.disabled) {
                        panelCarga.hidden = true;
                    }
                }, 4000);
            })
            .catch(function (error) {
                arrancado = false;
                mostrarError(
                    (error && error.message ? error.message : "Error desconocido") +
                    " Verifica que tu navegador permita WebAssembly y que el servidor " +
                    "pueda entregar el emulador."
                );
            });
    }

    /* =====================================================================
       Motor NES (jsNES)
       ===================================================================== */
    var TECLAS_NES = {
        ArrowLeft: "LEFT", ArrowRight: "RIGHT", ArrowUp: "UP", ArrowDown: "DOWN",
        KeyA: "LEFT", KeyD: "RIGHT", KeyW: "UP", KeyS: "DOWN",
        KeyX: "A", KeyK: "A", KeyZ: "B", KeyJ: "B",
        Enter: "START", Space: "START", ShiftRight: "SELECT", ShiftLeft: "SELECT",
        KeyF: "F11"
    };

    var BOTONES_NES = {
        A: 0, B: 1, SELECT: 2, START: 3, UP: 4, DOWN: 5, LEFT: 6, RIGHT: 7
    };

    function indiceBotonNes(nombre) {
        var codigo = window.jsnes.Controller["BUTTON_" + nombre];
        return typeof codigo === "number" ? codigo : null;
    }

    function pulsarNes(nombre, pulsado) {
        if (!nes) { return; }
        var codigo = indiceBotonNes(nombre);
        if (codigo === null) { return; }
        if (pulsado) {
            nes.buttonDown(1, codigo);
        } else {
            nes.buttonUp(1, codigo);
        }
    }

    function crearLienzo() {
        var lienzoNuevo = document.createElement("canvas");
        lienzoNuevo.width = 256;
        lienzoNuevo.height = 240;
        lienzoNuevo.className = "consola__lienzo";
        lienzoNuevo.setAttribute("aria-label", "Pantalla del juego");
        marco.innerHTML = "";
        marco.appendChild(lienzoNuevo);
        ajustarLienzo();
        if (window.ResizeObserver) {
            observadorLienzo = new ResizeObserver(ajustarLienzo);
            observadorLienzo.observe(marco);
        }
        return lienzoNuevo;
    }

    /* El bitmap de un <canvas> no se escala con object-fit, así que el
       tamaño del lienzo se calcula a mano para que la imagen entre entera
       en el marco, centrada y sin deformarse (como los juegos de DOS). */
    function ajustarLienzo() {
        if (!lienzo || !marco) { return; }
        var ancho = marco.clientWidth;
        var alto = marco.clientHeight;
        if (!ancho || !alto) { return; }
        var escala = Math.min(ancho / 256, alto / 240);
        lienzo.style.width = Math.floor(256 * escala) + "px";
        lienzo.style.height = Math.floor(240 * escala) + "px";
        lienzo.style.objectFit = "fill";
    }

    function pintarFrame(fotograma) {
        if (!lienzo || !fotograma) { return; }
        var ctx = lienzo.getContext("2d");
        var imagen = ctx.createImageData(256, 240);
        var datos = imagen.data;
        for (var i = 0, j = 0; i < 61440; i++) {
            var px = fotograma[i];
            datos[j++] = (px >> 16) & 0xff;
            datos[j++] = (px >> 8) & 0xff;
            datos[j++] = px & 0xff;
            datos[j++] = 0xff;
        }
        ctx.putImageData(imagen, 0, 0);
    }

    /* Audio: jsNES entrega muestras por pares; las metemos en un búfer
       circular que alimenta un ScriptProcessorNode. */
    var bucleAudio = null;

    function prepararAudio() {
        if (audio || !window.AudioContext) { return; }
        try {
            var ctx = new (window.AudioContext || window.webkitAudioContext)();
            audio = { ctx: ctx, cola: new Float32Array(8192), cabeza: 0, largo: 0 };
            proceso = ctx.createScriptProcessor(1024, 0, 2);
            proceso.onaudioprocess = function (evento) {
                var salida = evento.outputBuffer.getChannelData(0);
                var canal = evento.outputBuffer.numberOfChannels > 1
                    ? evento.outputBuffer.getChannelData(1) : null;
                for (var i = 0; i < salida.length; i++) {
                    var muestra = 0;
                    if (audio.largo > 0) {
                        muestra = audio.cola[audio.cabeza];
                        audio.cabeza = (audio.cabeza + 1) % audio.cola.length;
                        audio.largo--;
                    }
                    salida[i] = muestra;
                    if (canal) { canal[i] = muestra; }
                }
            };
            proceso.connect(ctx.destination);
        } catch (error) {
            audio = null;
        }
    }

    function muestraAudio(izquierda, derecha) {
        if (!audio || !sonidoActivo) { return; }
        var valor = ((izquierda || 0) + (derecha || 0)) / 2 / 32768;
        if (audio.largo >= audio.cola.length) { return; }
        audio.cola[(audio.cabeza + audio.largo) % audio.cola.length] = valor;
        audio.largo++;
    }

    function asegurarEmuladorNes() {
        if (window.jsnes) { return Promise.resolve(); }
        return cargarScriptNes(emuladorUrl);
    }

    function iniciarNes() {
        if (arrancado) { return; }
        arrancado = true;

        if (portada) { portada.hidden = true; }
        if (panelError) { panelError.hidden = true; }
        if (panelCarga) { panelCarga.hidden = false; }
        activarControles(false);
        estado("Descargando el emulador…");
        progreso(10);

        asegurarEmuladorNes()
            .then(function () {
                if (!romUrl) {
                    /* Modo consola: la ROM la elige el usuario. */
                    progreso(30);
                    estado("Esperando tu ROM…");
                    if (panelCarga) { panelCarga.hidden = true; }
                    prepararEntradaRom();
                    return null;
                }
                estado("Cargando la ROM…");
                progreso(45);
                return fetch(romUrl).then(function (respuesta) {
                    if (!respuesta.ok) { throw new Error("No se pudo descargar la ROM."); }
                    return respuesta.arrayBuffer();
                });
            })
            .then(function (buffer) {
                if (buffer) { arrancarNes(new Uint8Array(buffer), titulo); }
            })
            .catch(function (error) {
                arrancado = false;
                mostrarError(
                    (error && error.message ? error.message : "Error desconocido") +
                    " Verifica que tu navegador permita WebAssembly y que el servidor " +
                    "pueda entregar el emulador."
                );
            });
    }

    /* Crea el emulador con una ROM ya leída (de la web o del disco). */
    function arrancarNes(bytes, nombre) {
        romActual = bytes;
        nombreRomActual = nombre || "";
        estado("Iniciando " + (nombre || "la ROM") + "…");
        progreso(70);
        if (!marco) { throw new Error("Falta el contenedor de la pantalla."); }
        lienzo = crearLienzo();

        prepararAudio();

        nes = new window.jsnes.NES({
            onFrame: function (fotograma) { pintarFrame(fotograma); },
            onAudioSample: function (izquierda, derecha) { muestraAudio(izquierda, derecha); },
            sampleRate: 44100
        });
        nes.loadROM(bytes);

        if (portada) { portada.hidden = true; }
        if (panelError) { panelError.hidden = true; }
        progreso(100);
        estado("¡Listo! Disfruta del juego.");
        activarControles(true);
        if (panelCarga) { panelCarga.hidden = true; }
        arrancarBucle();
    }

    /* ---------- ROM local: nunca sale del navegador ---------- */
    function prepararEntradaRom() {
        if (entradaRom) { return; }
        entradaRom = document.createElement("input");
        entradaRom.type = "file";
        entradaRom.accept = ".nes";
        entradaRom.setAttribute("data-rom-input", "1");
        entradaRom.className = "rom-entrada";
        entradaRom.addEventListener("change", function () {
            var archivo = entradaRom.files && entradaRom.files[0];
            if (archivo) { leerRomLocal(archivo); }
        });
        consola.appendChild(entradaRom);
    }

    function leerRomLocal(archivo) {
        if (panelError) { panelError.hidden = true; }
        if (panelCarga) { panelCarga.hidden = false; }
        estado("Leyendo " + archivo.name + "…");
        progreso(35);

        asegurarEmuladorNes().then(function () { leerArchivo(archivo); })
            .catch(function (error) {
                arrancado = false;
                mostrarError("No se pudo cargar el emulador: " +
                    (error && error.message ? error.message : "error desconocido"));
            });
    }

    function leerArchivo(archivo) {
        var lector = new FileReader();
        lector.onload = function () {
            var bytes = new Uint8Array(lector.result);
            if (bytes.length < 16 || bytes[0] !== 0x4e || bytes[1] !== 0x45 ||
                bytes[2] !== 0x53 || bytes[3] !== 0x1a) {
                arrancado = false;
                mostrarError(
                    "«" + archivo.name + "» no parece una ROM de NES (falta la cabecera iNES)."
                );
                return;
            }
            try {
                arrancarNes(bytes, archivo.name);
            } catch (error) {
                arrancado = false;
                mostrarError("No se pudo iniciar la ROM: " + (error.message || "error desconocido"));
            }
        };
        lector.onerror = function () {
            arrancado = false;
            mostrarError("No se pudo leer el archivo. Revisa los permisos del navegador.");
        };
        lector.readAsArrayBuffer(archivo);
    }

    function abrirSelectorRom() {
        prepararEntradaRom();
        entradaRom.click();
    }

    function arrancarBucle() {
        if (rafId) { return; }
        var paso = function () {
            rafId = window.requestAnimationFrame(paso);
            if (pausado) { return; }
            leerGamepad();
            nes.frame();
        };
        rafId = window.requestAnimationFrame(paso);
    }

    function detenerBucle() {
        if (rafId) {
            window.cancelAnimationFrame(rafId);
            rafId = null;
        }
    }

    /* Mando de juego: si hay uno conectado, manda sobre el teclado. */
    var gamepadActivo = false;

    function leerGamepad() {
        if (!navigator.getGamepads) { return; }
        var mandos = navigator.getGamepads();
        for (var i = 0; i < mandos.length; i++) {
            var mando = mandos[i];
            if (!mando || !mando.connected) { continue; }
            gamepadActivo = true;
            var botonesMando = mando.buttons || [];
            var ejes = mando.axes || [];
            var aplicar = function (indice, nombre) {
                var boton = botonesMando[indice];
                if (!boton) { return; }
                pulsarNes(nombre, boton.pressed);
            };
            aplicar(0, "A");
            aplicar(1, "B");
            aplicar(2, "SELECT");
            aplicar(3, "START");
            aplicar(12, "UP");
            aplicar(13, "DOWN");
            aplicar(14, "LEFT");
            aplicar(15, "RIGHT");
            if (ejes.length > 0) {
                if (ejes[0] < -0.4) { pulsarNes("LEFT", true); } else if (ejes[0] > 0.4) { pulsarNes("RIGHT", true); }
                if (ejes.length > 1) {
                    if (ejes[1] < -0.4) { pulsarNes("UP", true); } else if (ejes[1] > 0.4) { pulsarNes("DOWN", true); }
                }
            }
            return;
        }
    }

    /* =====================================================================
       Arranque
       ===================================================================== */
    function iniciar() {
        if (motor !== "nes") {
            iniciarDos();
            return;
        }
        if (romUrl) {
            iniciarNes();
            return;
        }
        /* Consola NES: pedimos un archivo al usuario. */
        iniciarNes();
        abrirSelectorRom();
    }

    if (botonJugar) {
        botonJugar.addEventListener("click", iniciar);
    }

    if (botonReintentar) {
        botonReintentar.addEventListener("click", function () {
            if (panelError) { panelError.hidden = true; }
            if (portada) { portada.hidden = false; }
            arrancado = false;
            iniciar();
        });
    }

    /* ---------- Controles ---------- */
    if (botones.pausa) {
        botones.pausa.addEventListener("click", function () {
            pausado = !pausado;
            if (props) { props.setPaused(pausado); }
            botones.pausa.setAttribute("aria-pressed", pausado ? "true" : "false");
            botones.pausa.querySelector("span").textContent = pausado ? "Reanudar" : "Pausa";
        });
    }

    if (botones.reiniciar) {
        botones.reiniciar.addEventListener("click", function () {
            var reiniciar = function () {
                if (marco) { marco.innerHTML = ""; }
                if (observadorLienzo) { observadorLienzo.disconnect(); observadorLienzo = null; }
                lienzo = null;
                props = null;
                pausado = false;
                arrancado = false;
                nes = null;
                detenerBucle();
                if (botones.pausa) {
                    botones.pausa.setAttribute("aria-pressed", "false");
                    botones.pausa.querySelector("span").textContent = "Pausa";
                }
                if (motor === "nes" && !romUrl && romActual) {
                    arrancarNes(romActual, nombreRomActual);
                } else {
                    iniciar();
                }
            };

            if (props && typeof props.stop === "function") {
                props.stop().then(reiniciar).catch(reiniciar);
            } else {
                reiniciar();
            }
        });
    }

    if (botones.completo) {
        botones.completo.addEventListener("click", function () {
            if (!pantalla) { return; }
            if (document.fullscreenElement) {
                document.exitFullscreen();
            } else if (pantalla.requestFullscreen) {
                pantalla.requestFullscreen().catch(function () { /* el navegador lo bloqueó */ });
            }
        });
    }

    if (botones.sonido) {
        botones.sonido.addEventListener("click", function () {
            sonidoActivo = !sonidoActivo;
            if (props) { props.setVolume(sonidoActivo ? volumenPreferido : 0); }
            if (audio) {
                if (audio.ctx.state === "suspended") { audio.ctx.resume(); }
                if (!sonidoActivo && audio.ctx) { audio.ctx.suspend(); }
            }
            botones.sonido.setAttribute("aria-pressed", sonidoActivo ? "true" : "false");
            botones.sonido.querySelector("span").textContent = sonidoActivo ? "Sonido" : "Mudo";
        });
    }

    /* La captura del ratón es opt-in: sin ella no aparece el overlay de
       js-dos y el juego se controla con el teclado. Al activarla, el primer
       clic sobre la pantalla captura el puntero (Esc lo libera). */
    if (botones.raton) {
        botones.raton.addEventListener("click", function () {
            if (!props) { return; }
            ratonCapturado = !ratonCapturado;
            props.setMouseCapture(ratonCapturado);
            botones.raton.setAttribute("aria-pressed", ratonCapturado ? "true" : "false");
            botones.raton.querySelector("span").textContent =
                ratonCapturado ? "Ratón capturado" : "Ratón";
            if (ratonCapturado) {
                estado("Haz clic en la pantalla para capturar el ratón. Esc lo libera.");
            }
        });
    }

    /* ---------- Teclado de NES ---------- */
    if (motor === "nes") {
        document.addEventListener("keydown", function (evento) {
            var nombre = TECLAS_NES[evento.code];
            if (!nombre) { return; }
            var activo = document.activeElement;
            if (activo && (activo.tagName === "INPUT" || activo.tagName === "TEXTAREA")) { return; }
            evento.preventDefault();
            if (nombre === "F11") {
                if (document.fullscreenElement) { document.exitFullscreen(); }
                else if (pantalla && pantalla.requestFullscreen) {
                    pantalla.requestFullscreen().catch(function () { /* bloqueado */ });
                }
                return;
            }
            pulsarNes(nombre, true);
        });

        document.addEventListener("keyup", function (evento) {
            var nombre = TECLAS_NES[evento.code];
            if (!nombre || nombre === "F11") { return; }
            pulsarNes(nombre, false);
        });

        /* Arrastrar y soltar una ROM sobre la pantalla. */
    if (zonaRom) {
        zonaRom.addEventListener("dragover", function (evento) {
            evento.preventDefault();
            zonaRom.classList.add("es-zona-activa");
        });
        zonaRom.addEventListener("dragleave", function () {
            zonaRom.classList.remove("es-zona-activa");
        });
        zonaRom.addEventListener("drop", function (evento) {
            evento.preventDefault();
            zonaRom.classList.remove("es-zona-activa");
            var archivo = evento.dataTransfer && evento.dataTransfer.files &&
                evento.dataTransfer.files[0];
            if (archivo && motor === "nes" && !romUrl) {
                if (!arrancado) { arrancado = true; }
                if (portada) { portada.hidden = true; }
                leerRomLocal(archivo);
            }
        });
    }

    /* Botones en pantalla (móvil). */
        Array.prototype.forEach.call(
            document.querySelectorAll("[data-nes-boton]"),
            function (boton) {
                var nombre = boton.getAttribute("data-nes-boton");
                var mantener = function (evento) {
                    evento.preventDefault();
                    pulsarNes(nombre, true);
                };
                var soltar = function (evento) {
                    evento.preventDefault();
                    pulsarNes(nombre, false);
                };
                boton.addEventListener("pointerdown", mantener);
                boton.addEventListener("pointerup", soltar);
                boton.addEventListener("pointerleave", soltar);
                boton.addEventListener("pointercancel", soltar);
            }
        );
    } else {
        /* Evita que el scroll de la página se robe el teclado del juego. */
        document.addEventListener("keydown", function (evento) {
            var codigo = evento.keyCode;
            var captura = [32, 37, 38, 39, 40, 13, 27, 17, 18, 16];
            if (captura.indexOf(codigo) !== -1 && document.querySelector(".consola__pantalla")) {
                var activo = document.activeElement;
                var esCampo = activo && (activo.tagName === "INPUT" || activo.tagName === "TEXTAREA");
                if (!esCampo) {
                    evento.preventDefault();
                }
            }
        }, false);
    }

    window.addEventListener("resize", ajustarLienzo);

    document.addEventListener("fullscreenchange", function () {
        ajustarLienzo();
        if (botones.completo) {
            botones.completo.querySelector("span").textContent =
                document.fullscreenElement ? "Salir de pantalla completa" : "Pantalla completa";
        }
    });
})();
