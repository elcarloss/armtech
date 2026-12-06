# ARMTech — sitio corporativo y arcade

Sitio web de venta e implementación de equipo de cómputo especializado
(boards ARM, routers pfSense sobre x86, nodos de inteligencia artificial) con
una sección de **arcade de clásicos MS-DOS y un homebrew de NES emulados en
el navegador**.

El sitio se sirve desde este mismo servidor Orange Pi (`opi5`), con Flask +
gunicorn en el puerto **5150**.

---

## Contenido

| Sección | Ruta | Qué hay |
|---|---|---|
| Inicio | `/` | Hero, líneas de negocio, catálogo destacado, comparativa, IA, seguridad, servicios, arcade |
| Catálogo | `/catalogo` | 29 productos con búsqueda, filtro por categoría y 4 ordenamientos |
| Ficha | `/catalogo/<slug>` | Especificaciones, destacados y productos relacionados |
| Servicios | `/servicios` | Servicios de implementación con alcance, entregables y precios |
| IA | `/inteligencia-artificial` | Arquitectura RAG local y tabla de modelos por hardware |
| Seguridad | `/seguridad` | CrowdStrike Real Time Response: aislamiento remoto y cadena de ejecución |
| Arcade | `/arcade` | 24 clásicos MSDOS y un homebrew NES, con carátulas y filtros por género |
| Consola NES | `/arcade/nes` | Emulador de NES donde cargas tu propia ROM (en local, sin subirla) |
| Juego | `/arcade/<slug>` | Reproductor con js-dos o jsNES y controles propios |
| Contacto | `/contacto` | Formulario con validación y envío opcional por SMTP |
| API | `/api/health`, `/api/productos`, `/api/juegos` | JSON para integraciones |

---

## Puesta en marcha

```bash
cd ~/Proyectos/armtech
../bin/python app.py --port 5150     # desarrollo
../bin/gunicorn -b 0.0.0.0:5150 --workers 1 --threads 4 app:app   # producción
```

El sitio se administra con **systemd --user**:

```bash
systemctl --user daemon-reload
systemctl --user enable --now armtech.service
systemctl --user status armtech.service
journalctl --user -u armtech.service -f
```

---

## Estructura

```
armtech/
├── app.py                  Servidor Flask: rutas, API, sitemap y formulario
├── armtech/
│   ├── config.py           Datos de la empresa y ajustes del sitio
│   ├── catalog.py          Catálogo: carga, búsqueda, filtros y relacionados
│   └── arcade.py           Registro de juegos y resolución de bundles
├── data/
│   ├── empresa.json        ← datos reales de la empresa (editar)
│   ├── productos.json      Catálogo de productos y servicios
│   └── juegos.json         Registro del arcade (metadatos y origen)
├── templates/              Jinja2: base, páginas y macros
├── static/
│   ├── css/styles.css      Sistema de estilos completo (tema oscuro y claro)
│   ├── js/app.js           Menú, tema, animaciones de entrada, filtros
│   ├── js/arcade.js        Reproductor del emulador y sus controles
│   ├── img/                Ilustraciones SVG propias + carátulas del arcade
│   ├── games/              Bundles .jsdos servidos al navegador
│   ├── roms/nes/           ROMs .nes del homebrew servidas al navegador
│   ├── vendor/js-dos/      js-dos 8.5.4 (DOSBox-X en WebAssembly), local
│   └── vendor/jsnes/       jsNES 2.0.0 (emulador de NES), local
├── scripts/
│   ├── build_assets.py     Genera las ilustraciones SVG del sitio
│   ├── build_games.py      Descarga y empaqueta los bundles .jsdos
│   ├── build_nes_roms.py  Ensambla el homebrew de NES (atrapa.nes)
│   ├── nes/                Ensamblador 6502, fuente y generador de CHR
│   ├── verify_site.py      Verificación end-to-end con Chromium
│   ├── verify_games.py     Arranque real de cada juego del arcade
│   ├── verify_nes.py       Arranque del juego de NES en Chromium
│   └── screenshots.py      Capturas de pantalla para revisión visual
└── tests/                  50 pruebas (pytest)
```

---

## Personalización

### Datos de la empresa

Todo lo que aparece en el hero, el pie y el formulario sale de
**`data/empresa.json`**. Antes de publicar, sustituye los valores de ejemplo:

```json
{
  "email": "contacto@armtech.mx",
  "telefono": "+52 668 123 4567",
  "whatsapp": "526681234567",
  "ubicacion": "Los Mochis, Sinaloa, México"
}
```

### Catálogo

`data/productos.json` es un arreglo de objetos. Los campos mínimos son `slug`,
`nombre`, `categoria` y `resumen`; el resto tiene valores por defecto:

```json
{
  "slug": "mi-producto",
  "nombre": "Mi producto",
  "marca": "Marca",
  "sku": "ARM-001",
  "categoria": "sbc",
  "precio": 2450,
  "imagen": "sbc-board",
  "resumen": "Una línea corta.",
  "descripcion": "Párrafo largo.",
  "especificaciones": { "CPU": "..." },
  "destacados": ["Punto uno", "Punto dos"],
  "destacado": false
}
```

Las categorías válidas son `sbc`, `router`, `ia`, `seguridad`, `accesorios` y
`servicios` (se definen en `armtech/config.py`). La imagen debe ser una de las
ilustraciones de `static/img/productos/`.

Para añadir un producto nuevo basta con añadir el objeto al JSON: no hay que
tocar el código.

### Sección de seguridad

El alcance real de la línea de seguridad es **CrowdStrike Falcon Real Time
Response**: aislamiento remoto del host afectado y revisión de la cadena de
ejecución. No se declara experiencia en gestión de vulnerabilidades, gestión
de privilegios, gestión de secretos ni acceso zero trust.

Se edita en dos sitios:

- **`armtech/config.py` → `seguridad()`**: capacidades (aislamiento remoto y
  revisión de la cadena de ejecución), procedimiento de trabajo en cuatro
  pasos y el texto de alcance y límites.
- **`data/productos.json`** (`categoria: "seguridad"`): los servicios que se
  cotizan, en dos modalidades — por incidente y retainer mensual — con el
  mismo alcance técnico.

La página incluye una nota que aclara que **no son reseller autorizado** de
CrowdStrike ni de ninguna otra plataforma: la licencia y el soporte los
mantiene el cliente con el fabricante. Ajusta ese texto si tu relación
comercial es otra.

### Correo del formulario

Sin configurar SMTP el mensaje se registra en el log del servidor (el sitio
funciona igual). Para enviarlo:

```bash
export SMTP_HOST=smtp.tu-proveedor.com
export SMTP_PORT=587
export SMTP_USER=cuenta@tu-dominio.com
export SMTP_PASS=clave
export SMTP_DESTINO=buzon@tu-dominio.com
```

---

## El arcade

### Cómo funciona

1. El navegador descarga `js-dos.js` y `emulators/` desde **este servidor**
   (nada de CDN: el emulador se sirve en local).
2. Se descarga el bundle `.jsdos` del juego, que es un ZIP con los archivos
   del juego y `.jsdos/dosbox.conf`.
3. DOSBox-X compilado a WebAssembly arranca y ejecuta el ejecutable del juego
   dentro de un `<canvas>`.
4. El reproductor propio (`static/js/arcade.js`) maneja pausa, reinicio,
   pantalla completa, sonido y captura opcional del ratón.

El tema `kiosk` de js-dos oculta su panel lateral: la interfaz es toda
nuestra y está en español.

### Los juegos del arcade

24 títulos en versiones **shareware o freeware** (más un *cardware*) y un
homebrew de NES escrito por nosotros:

| Año | Títulos |
|---|---|
| 1988-1990 | Tetris 3D, Loom |
| 1991 | Commander Keen 1, Duke Nukem, Prince of Persia, Catacomb 3-D, Jazz Jackrabbit, Pharaoh's Tomb, Nitemare-3D, Alone in the Dark, Cyberboard Kid, Dark Ages |
| 1992 | Cosmo's Cosmic Adventure |
| 1993 | Commander Keen 2, Duke Nukem II, Hocus Pocus, Monster Bash |
| 1994-1995 | VGATetris, Atomic Tetris, Wolfenstein 3D |
| 1996 | Doom, Quake |
| 2011 | Paku Paku (clon de Pac-Man, cardware) |
| 2026 | ATRAPA (homebrew original de NES) |

Géneros disponibles: Disparadores, Aventura, Plataformas, Puzzle, Arcade y Acción.

### El homebrew de NES: ATRAPA

`ATRAPA` es un juego **original de ARMTech** para NES, escrito en 6502
(`scripts/nes/atrapa.asm`) y con los gráficos generados tile a tile
(`scripts/nes/chrs.py`). Mueve una cesta con las flechas y atrapa las
manzanas que caen; las estrellas doradas valen cinco puntos. No usa ningún
material de terceros, así que podemos distribuirlo libremente.

La paleta se elige con índices de 4 bits (`$0F` negro, `$30` blanco, `$21`
naranja, `$11` rojo, `$2C` amarillo…): cada sprite escoge su paleta con el
byte de atributos del OAM, así que la cesta es naranja, la manzana roja y la
estrella amarilla.

Se reconstruye con:

```bash
pip install py65 pillow          # sólo hace falta para reconstruir el ROM
python3 scripts/build_nes_roms.py # escribe static/roms/nes/atrapa.nes
```

El emulador es **jsNES 2.0.0** (Apache-2.0), servido en local desde
`static/vendor/jsnes/`. El reproductor (`static/js/arcade.js`) elige el motor
según el campo `motor` del registro: `dos` usa js-dos y `nes` usa jsNES, con
teclado, mando y cruceta en pantalla.

El lienzo de NES se dimensiona a mano (`ajustarLienzo()`), porque el bitmap de
un `<canvas>` no se escala con `object-fit`: se calcula la mayor escala que
cabe en el marco y el juego queda centrado y entero, con bandas laterales
igual que los juegos de DOS. En pantalla completa la imagen de 256x240 llena la
altura del monitor.

Para registrar otro juego de NES en `data/juegos.json` basta con añadir
`"motor": "nes"` y `"rom": "mi.nes"`; la ruta se arma sola como
`roms/nes/<slug>.nes`.

### La consola NES: cargar tu propia ROM

En `/arcade/nes` hay una consola NES donde **el usuario elige su propio
archivo `.nes`**: botón «Cargar ROM» (o arrastrarlo sobre la pantalla). El
archivo se lee con la **File API** del navegador y se queda en el equipo: el
servidor no lo recibe, no lo almacena y no tiene forma de recuperarlo. Cada
carga borra la anterior.

El emulador es el mismo **jsNES** que corre el homebrew, así que el código
compartido vive en `static/js/arcade.js`: si la entrada del registro no trae
`rom`, el reproductor espera a que el usuario elija un archivo en lugar de
descargarlo.

Las ROMs que se pueden cargar son las que el usuario ya posee (copias de sus
juegos, homebrew de dominio público o demos freely distribuibles). El sitio no
distribuye ROMs comerciales de Nintendo ni de ningún otro editor, y así se
dice explícitamente en la página.

### Reconstruir los bundles

```bash
python3 scripts/build_games.py            # descarga lo que falte y reconstruye
python3 scripts/build_games.py --offline  # solo reconstruye desde la caché
python3 scripts/build_games.py --only doom
```

Los juegos son versiones **shareware y freeware** publicadas por sus autores
en los años noventa (id Software, Apogee/3D Realms, Broderbund, Softdisk,
Lucasfilm Games, Moonlite y Epic MegaGames). El script los toma del archivo
de classics de classicdosgames.com, que los publica ya extraídos y listos para
DOSBox. Las carátulas de `static/img/juegos/` se generan en el mismo paso.

### Añadir un juego nuevo

1. Añade el objeto al arreglo de `data/juegos.json`:

```json
{
  "id": "mi-juego",
  "slug": "mi-juego",
  "titulo": "Mi juego",
  "subtitulo": "Shareware 1.0",
  "anio": 1991,
  "genero": "Plataformas",
  "estudio": "Estudio",
  "zip_origen": "mi_juego",      // nombre del archivo en el archivo de classics
  "ejecutable": "MIJUEGO.EXE",
  "descripcion": "…",
  "controles": { "Movimiento": "Flechas ← →", "Saltar": "Espacio" },
  "destacado": false
}
```

2. Ejecuta `python3 scripts/build_games.py --only mi-juego`.
3. El script verifica que el ejecutable exista dentro del ZIP y genera la
   carátula.

---

## Verificación

```bash
# Pruebas unitarias y de rutas
../bin/python -m pytest tests -q

# El juego de NES arranca, pinta y responde al teclado; además comprueba
# que la consola carga una ROM local desde el disco
../bin/python scripts/verify_nes.py

# Recorrido completo con Chromium: páginas, errores de consola y arranque
# real del emulador
python3 scripts/verify_site.py

# Arranque real de los 24 juegos: mide el lienzo del DOS, avisa de los que
# no dibujan y arma una hoja de contactos en .capturas/contacto-juegos.html
python3 scripts/verify_games.py

# Capturas para revisión visual (tema oscuro y claro)
python3 scripts/screenshots.py --tema dark
```

`verify_site.py` comprueba que el lienzo del DOS aparezca de verdad y que no
haya errores de consola; deja las capturas en `.capturas/`.

---

## Notas de operación

- El servicio usa **1 worker con 4 hilos**: el trabajo pesado (emulador,
  bundles) ocurre en el navegador, no en el servidor.
- El menú tiene ocho entradas y se adapta por anchura: a partir de 1300 px
  se oculta el botón "Ver equipo" y se reduce el relleno; a partir de 1150 px
  pasa al menú hamburguesa. Verificado de 414 px a 1440 px sin desbordes.
- Los bundles `.jsdos` ocupan unos 31 MB en total y se sirven con
  `Cache-Control` estándar de Flask; el navegador los cachea.
- El emulador se descarga en el cliente la primera vez; las visitas
  posteriores reutilizan la caché del navegador.
- `ARMTECH_SITIO` define la URL pública para el canonical y el sitemap:

```bash
export ARMTECH_SITIO=https://tu-dominio.com
```

---

## Licencia y marcas

El código del sitio se publica bajo MIT (ver `LICENSE`).

js-dos y DOSBox-X se distribuyen bajo GPL-2.0; están vendorizados en
`static/vendor/js-dos/` sin modificaciones, solo se eliminaron las
referencias a los archivos de *source map* para no servirlos.

Los juegos del arcade pertenecen a sus respectivos autores y se incluyen en
su versión shareware o freeware. Los logotipos y nombres comerciales citados
pertenecen a sus titulares; este sitio es un comercializador independiente y
no está afiliado ni patrocinado por id Software, 3D Realms, Broderbund,
Softdisk, Lucasfilm Games, Raspberry Pi, Orange Pi, Radxa, Banana Pi, NVIDIA,
Google, Netgate ni pfSense.
