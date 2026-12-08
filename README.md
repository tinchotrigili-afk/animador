# Agente animador

Idea -> guion -> voz -> animación con subtítulos, **sin IA, sin tokens y sin key**.
Manim dibuja, `edge-tts` pone la voz y FFmpeg mezcla el audio y quema los subtítulos.

## Dos formas de usarlo

**1. Web local (lo más simple).** Doble clic en `animar-web.bat` (o `python web.py`):
se abre `http://127.0.0.1:8765` con un formulario —idea, formato, estilo, calidad y si
buscar en internet—, la barra de progreso del render y botones para ver y descargar el
video, los subtítulos y la portada.

La página es **local** a propósito: renderizar Manim necesita Python y FFmpeg en esta
computadora, y eso no se puede alojar en una web pública. Si algún día querés publicarla,
hay que hacerlo en un servidor con Python (VPS/PC encendida), no en un hosting estático.

**2. Menú de consola.** `python agente.py` (o `animar.bat`):

    1) Manim con IA (opcional)          5) Video completo desde una idea
    2) Guion de clips para Flow/Gemini  6) Abrir la web local
    3) Unir mis clips                   7) Varios videos de una vez (lote)
    4) Motor propio (guiones de texto)  0) Salir

## Línea de comandos

    python agente.py "la historia de perseo" --calidad b --duracion 10
    python agente.py --idea "fotosintesis" --formato cuadrado --estilo palitos
    python agente.py --lote guiones/*.txt          (una saga completa de una sentada)
    python agente.py --web --puerto 8765

    --formato   vertical (9:16) | cuadrado (1:1) | horizontal (16:9)
    --estilo    anime | palitos
    --calidad   b borrador 360p | l 480p | m 720p | h 1080p
    --duracion  duración mínima en segundos (8 a 180)
    --sin-internet   no buscar datos reales (Tavily / Wikipedia)

## Cada video es un proyecto

    proyectos/la-historia-de-perseo/
        guion.txt          (editable con el bloc de notas)
        manifest.json      (idea, formato, estilo, calidad, fuente y fecha)
        video.mp4          (el resultado)
        video.srt          (subtítulos aparte, para subir a la plataforma)
        video_portada.jpg  (thumbnail)
        video_hoja.jpg     (grilla de fotogramas: revisás el video entero de un vistazo)

Antes las salidas eran `salidas/animacion_7.mp4` y no había forma de saber qué guion las
había generado. Si querés rehacer un video con otro ajuste, editá `guion.txt` y volvé a
renderizar con la opción 4.

## Qué hace el video

- **Voz sincronizada con la boca.** `edge-tts` devuelve el tiempo de cada palabra y la
  escena abre la boca exactamente en esa palabra (no un ciclo genérico). También usa esos
  tiempos para los subtítulos, así que los tres —voz, boca y subtítulo— van juntos.
- **Subtítulos** estilo redes: en vertical se usa `subtitulos_estilo: tiktok` (3 palabras
  por pantalla, grandes, al centro bajo y con un pop al entrar). También hay `redes`
  (contorno con la palabra que suena en amarillo), `caja` (fondo negro) y `grande`. Se
  queman en el video y además salen como `.srt`.
- **Audio normalizado** a −14 LUFS con limitador: la voz, los efectos y la música no
  saturan ni suenan desparejos.
- **Duración**: la del guion o `duracion_minima`, lo que sea mayor.

## Sin IA: de dónde sale el guion

- Si la idea es una historia, `guionista.py` arma un **relato**: gancho de narrador,
  presentación, dos escenas con objetos, una charla **inventada** entre el protagonista y un
  acompañante, un giro y una moraleja. Si la idea es una pregunta ("por qué…", "cómo…"),
  arma la explicación en cuatro beats.
- `investigar.py` busca primero en **Tavily** (resúmenes listos para narrar; usa
  `TAVILY_API_KEY` o el CLI `tvly` ya autenticado) y cae a **Wikipedia** si no está
  configurado. De Wikipedia saca del **cuerpo del artículo** los hechos que tienen fecha y
  verbo, en orden cronológico. Se usan dos como puntos de la trama; el artículo no se copia.
  La fuente queda anotada como comentario.
- La fuente se elige con `INVESTIGAR_PROVEEDOR=auto` (default: Tavily si hay, si no
  Wikipedia), `tavily` o `wikipedia`.
- Con `TAVILY_API_KEY` en el `.env` se usa la API (lo más simple). Sin key se usa el CLI
  `tvly` ya autenticado, que necesita el runtime de bun.
- Objetos y escenario salen de `MUNDOS`: cada tema trae los suyos (una historia del papa usa
  iglesia/plaza + libro/paloma/cruz, no la espada y el escudo de Perseo).
- `investigar.imagenes()` baja fotos reales del tema desde Wikimedia Commons (sin key) y el
  guion las muestra con `imagen:`; quedan en `proyectos/<slug>/imagenes/`.
- Sin internet, sigue con el relato de plantilla (sin hechos ni fotos).

## Con IA: gratis, sin cuenta y sin key (Pollinations)

El guion se puede escribir con un modelo en vez de la plantilla local. El proyecto ya viene
así: `PROVEEDOR=pollinations` es la API gratuita y anónima de Pollinations, que habla el
mismo formato que OpenAI (`/v1/chat/completions`) y **no pide key, ni cuenta, ni tarjeta**.

    PROVEEDOR=pollinations
    MODELO=openai-fast             (opcional; también hay `openai`)

El servicio atiende las peticiones anónimas de a una y con 45 s de espera entre medio (y
corta la respuesta a ~800 tokens), de sobra para un guion. Si no hay internet, si está
saturado o si el guion no pasa la validación, el agente sigue solo con el guionista local:
la IA nunca corta el video.

El guion de la IA se valida con `motor.parsear()`: si trae líneas sin instrucción, objetos
que no existen o fotos que no están en la carpeta, se descarta y se usa la plantilla.

### Otras opciones

- **Ollama (local, sin internet, sin cupo):** instalá ollama.com, `ollama pull qwen2.5:3b` y
  poné `PROVEEDOR=ollama` + `MODELO=qwen2.5:3b`. No usa key ni manda nada afuera.
- **DeepSeek (con key y pago):** `PROVEEDOR=deepseek`, `DEEPSEEK_API_KEY=…` y
  `MODELO=deepseek-flash`. Es el más barato de los pagos y el de mejor prosa en español.
- **Gemini / Anthropic:** `PROVEEDOR=gemini` con `GEMINI_API_KEY`, o `PROVEEDOR=anthropic`
  con `ANTHROPIC_API_KEY`.

Todos usan el mismo camino (`urllib`, sin dependencias nuevas) y todos caen al guionista
local si fallan.

## Formatos y estilos

    formato: vertical      (9:16, Reels / TikTok / Shorts)
    formato: cuadrado      (1:1, feed)
    formato: horizontal    (16:9, YouTube)

    estilo: anime       (cuerpo recortado con cuello, brazos y piernas articulados, manos,
                         ojos grandes con iris y pestana, nariz y flequillo)
    estilo: palitos     (línea simple)

La escena adapta el encuadre: personajes, objetos, títulos y decorado se reacomodan para
que nada quede fuera de cuadro.

## Guion (opción 4 y carpeta `guiones`)

Cada línea es una instrucción:

    estilo: palitos            fondo: palacio
    personaje: Perseo | marron | alas | izquierda | voz=tomas
    titulo: ...   narra: ...   Perseo: frase   entra: Perseo | centro   muestra: objeto | frase
    imagen: imagenes/foto-1.jpg | frase | Perseo      (foto real, enmarcada)

Fondos: cielo, ciudad, mar, costa, isla, templo, palacio, cueva, noche, iglesia, plaza,
ring, arena, estadio (arena de sumo dibujada, con público estático y ring de madera)

Estilos: anime, palitos y caricatura (cara simple, cejas gruesas y paleta cálida).
`paleta: calida` activa crema, terracota, oliva, carbón y vino; `paleta: oscuro` activa
la paleta oscura (negro, gris, azul oscuro, acentos amarillos) basada en videos de
referencia de yakuza/sumo. `dia: DÍA 8/15` agrega el rótulo fijo arriba. En el elenco,
`cuerpo=sumo` da panza, mawashi y moño de luchador.
Objetos: tierra, luna, sol, manzana, pelota, estrella, cohete, idea, nube, cofre, medusa,
espada, escudo, espejo, casco, alas, sandalias, bolsa, corona, piedra, monstruo, rayo, ojo,
libro, biblia, paloma, cruz, iglesia, microfono, bandera, mapa, avion, computadora, corazon,
llave, puerta, arbol, flor, reloj, carta, barco, montana, gente
Tez: clara, marron, negra (o un color hex como #AA8866)
Símbolos: alas, casco, escudo, espada (se combinan con `+`)
Voces: elena, tomas (Argentina), dalia, jorge (México)

Ritmo y tono de la voz (global o por personaje):

    ritmo: rapido        (normal, rapido o lento; también +15% / -10%)
    personaje: Nara | marron | | centro | voz=elena | ritmo=rapido | tono=grave

Emociones: neutra, feliz, risa, triste, enojado, sorpresa, miedo, pensando, verguenza
La mujer lleva pelo largo, lazo y falda; el hombre pelo corto en puntas. Si no se indica
`genero=`, se deduce de la voz.

## Puesta en escena y edición

- Títulos con tipografía cinética: las palabras entran una por una con un subrayado de acento.
- Ritmo variable: las frases con `...` o `?` respiran; las que tienen `!` o emociones fuertes
  entran rápido. `pausa: 0.6` mete un silencio dramático.
- Encuadres 2D: `plano: Perseo | cerrado` (medio/cerrado/rostro/general). `rostro` es un
  cierre explícito para un momento clave, no automático.
- Poses clave: `pose: Perseo | empuje | frase` (guardia, ataque, victoria, susto, empuje,
  sumo, celebracion, senalar, neutra).
- Transiciones: `fondo: mar | barrido` (cambio de lugar), `| corte` (acción), por defecto fundido.
  También `| zoom`, `| deslizar` y `| circulo` (iris).
- Animación de entrada de títulos y objetos, al estilo de los editores de video:

      animacion: pop        (aparece con rebote, por defecto)
      animacion: zoom       (crece desde el centro)
      animacion: fundido    (suave)
      animacion: deslizar   (entra de costado)
      animacion: rebote     (cae y bota)
      animacion: girar      (giro al entrar)

  Y la transición por defecto entre escenas: `transicion: circulo` (o fundido, corte,
  barrido, zoom, deslizar). En la web se elige con el desplegable **Animación**.
- Sonido: efectos sintetizados con FFmpeg (whoosh, impacto, magia, ping, trueno, piedra),
  sincronizados con cada acción. Música opcional: `musica: tema.mp3 | 0.18` (archivo en la
  carpeta `musica`; baja sola cuando alguien habla). `SIN_SFX=1` silencia los efectos.
- El fondo se mueve solo y reacciona: nubes, olas, parallax al caminar, polvo al aterrizar,
  llamas y pájaros en los momentos dramáticos.

## Variables de entorno

    set CALIDAD=b        (borrador rápido)      set SIN_VOZ=1     (video mudo)
    set SIN_SFX=1        (sin efectos)          set VOZ=es-MX-DaliaNeural

La opción 1 usa IA por defecto (`PROVEEDOR=pollinations`, gratis y sin key). Podés cambiarla
por `deepseek` + `DEEPSEEK_API_KEY`, `gemini` + `GEMINI_API_KEY`, `ollama` local o
`anthropic`; con `PROVEEDOR=local` no sale nada a internet. Si la IA falla o no hay
conexión, la 1 pasa sola al motor propio y la 2 usa la plantilla local de clips.

## Instalación

Python 3.12, FFmpeg en el PATH (`ffmpeg` y `ffprobe`) y:

    python -m pip install -r requirements.txt

La key del `.env` solo hace falta si vas a usar las opciones con IA; para el resto no.

## Verificaciones

- `python verificar_audio.py` (audio: efectos, voces, música con ducking)
- `manim -ql verificar_manim.py Verificar` (animación y personajes)
- `python -m py_compile agente.py motor.py personaje.py escena_guion.py guionista.py investigar.py proyectos.py web.py`
