/* ARMTech — comportamiento general del sitio.
   Sin dependencias: IntersectionObserver, matchMedia y un puñado de eventos. */
(function () {
    "use strict";

    var raiz = document.documentElement;
    var cuerpo = document.body;

    /* ---------- Tema claro / oscuro ---------- */
    var botonTema = document.querySelector("[data-theme-toggle]");
    if (botonTema) {
        botonTema.addEventListener("click", function () {
            var actual = raiz.getAttribute("data-theme");
            var nuevo = actual === "claro" ? "oscuro" : "claro";
            raiz.setAttribute("data-theme", nuevo);
            try {
                localStorage.setItem("tema-armtech", nuevo);
            } catch (e) { /* modo privado: se ignora */ }
        });
    }

    /* ---------- Menú móvil ---------- */
    var botonMenu = document.querySelector("[data-menu-toggle]");
    var menu = document.querySelector("[data-menu]");
    if (botonMenu && menu) {
        botonMenu.addEventListener("click", function () {
            var abierto = menu.classList.toggle("is-abierto");
            botonMenu.setAttribute("aria-expanded", abierto ? "true" : "false");
            cuerpo.classList.toggle("no-scroll", abierto);
        });
        menu.addEventListener("click", function (evento) {
            if (evento.target.tagName === "A") {
                menu.classList.remove("is-abierto");
                botonMenu.setAttribute("aria-expanded", "false");
                cuerpo.classList.remove("no-scroll");
            }
        });
    }

    /* ---------- Cabecera al hacer scroll ---------- */
    var cabecera = document.querySelector("[data-header]");
    var botonArriba = document.querySelector("[data-scroll-top]");

    function alDesplazar() {
        var y = window.scrollY || window.pageYOffset;
        if (cabecera) {
            cabecera.classList.toggle("esta-scrolled", y > 12);
        }
        if (botonArriba) {
            botonArriba.classList.toggle("es-visible", y > 620);
        }
    }

    var esperando = false;
    window.addEventListener("scroll", function () {
        if (esperando) { return; }
        esperando = true;
        window.requestAnimationFrame(function () {
            alDesplazar();
            esperando = false;
        });
    }, { passive: true });
    alDesplazar();

    if (botonArriba) {
        botonArriba.addEventListener("click", function () {
            window.scrollTo({ top: 0, behavior: "smooth" });
        });
    }

    /* ---------- Animación de entrada al hacer scroll ---------- */
    var animables = document.querySelectorAll("[data-reveal]");
    if (animables.length) {
        if ("IntersectionObserver" in window) {
            var observador = new IntersectionObserver(function (entradas) {
                entradas.forEach(function (entrada) {
                    if (!entrada.isIntersecting) { return; }
                    var elemento = entrada.target;
                    var hermanos = Array.prototype.indexOf.call(
                        elemento.parentElement ? elemento.parentElement.children : [],
                        elemento
                    );
                    elemento.style.transitionDelay = Math.min(hermanos, 8) * 70 + "ms";
                    elemento.classList.add("es-visible");
                    observador.unobserve(elemento);
                });
            }, { threshold: 0.12, rootMargin: "0px 0px -8% 0px" });

            animables.forEach(function (elemento) {
                observador.observe(elemento);
            });
        } else {
            animables.forEach(function (elemento) {
                elemento.classList.add("es-visible");
            });
        }
    }

    /* ---------- Brillo que sigue al cursor en las tarjetas ---------- */
    var tarjetas = document.querySelectorAll(".linea");
    tarjetas.forEach(function (tarjeta) {
        tarjeta.addEventListener("pointermove", function (evento) {
            var caja = tarjeta.getBoundingClientRect();
            tarjeta.style.setProperty("--mx", (evento.clientX - caja.left) + "px");
            tarjeta.style.setProperty("--my", (evento.clientY - caja.top) + "px");
        });
    });

    /* ---------- Filtros: conserva categoría y orden al buscar ---------- */
    var formulario = document.querySelector("[data-filtros]");
    if (formulario) {
        var campoCategoria = formulario.querySelector('input[name="categoria"]');
        var campoOrden = formulario.querySelector('input[name="orden"]');
        var chips = formulario.querySelectorAll(".chip");

        chips.forEach(function (chip) {
            chip.addEventListener("click", function () {
                if (!campoCategoria) { return; }
                try {
                    var url = new URL(chip.href, window.location.href);
                    campoCategoria.value = url.searchParams.get("categoria") || "";
                    if (campoOrden) {
                        campoOrden.value = url.searchParams.get("orden") || "relevancia";
                    }
                } catch (e) { /* href inválido: se deja el valor actual */ }
            });
        });
    }

    /* ---------- Búsqueda con retardo ---------- */
    var buscador = document.querySelector('.filtros__buscador input[type="search"]');
    if (buscador) {
        var formularioBusqueda = buscador.closest("form");
        var temporizador = null;
        buscador.addEventListener("input", function () {
            if (!formularioBusqueda) { return; }
            window.clearTimeout(temporizador);
            temporizador = window.setTimeout(function () {
                formularioBusqueda.submit();
            }, 700);
        });
    }
})();
