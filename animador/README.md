# Agente animador

Menu de agente.py:
  1) Manim con IA          2) Guion para video con IA          3) Unir clips
  4) Motor propio (guiones de texto, sin IA para animar)  <- el que usa la saga de Perseo

## Motor propio (opcion 4)
Los guiones estan en la carpeta `guiones`. Cada linea es una instruccion:
  estilo: palitos            fondo: palacio
  personaje: Perseo | marron | alas | izquierda | voz=tomas
  titulo: ...   narra: ...   Perseo: frase   entra: Perseo | centro   muestra: objeto | frase
Fondos: cielo, ciudad, mar, costa, isla, templo, palacio, cueva, noche
Tez: clara, marron, negra (o un color hex como #AA8866)
Simbolos del protagonista: alas, casco, escudo, espada (se pueden combinar con +)
Voces: elena, tomas (Argentina), dalia, jorge (Mexico)

Variables utiles (cmd): set CALIDAD=l  (rapido)  |  set CALIDAD=m  (720p)  |  set SIN_VOZ=1 (mudo)

## Emociones y personajes (novedades)
  personaje: Dánae | marron | | derecha | voz=elena | genero=mujer | pelo=castano
  Dánae (triste): frase con emocion        emocion: Perseo | enojado | frase  (zoom dramatico)
Emociones: neutra, feliz, risa, triste, enojado, sorpresa, miedo, pensando, verguenza
La mujer lleva pelo largo, lazo y falda; el hombre pelo corto en puntas. Si no se indica
genero=, se deduce de la voz (elena/dalia = mujer, tomas/jorge = hombre).

## Fondo vivo y ropa (novedades)
- El fondo se mueve solo: nubes, olas, sol, pajaros, estrellas, llamas, coches y motas de polvo.
- Reacciona a los personajes: parallax al caminar, llamas y pajaros se agitan en los momentos
  dramaticos, polvo al caminar y aterrizar, sombras bajo los pies, y todos miran el objeto que aparece.
- Ropa: ropa=griega (tunica con cinturon y cenefa, por defecto), ropa=moderna (pollera) o ropa=ninguna.
  Color de la tunica: traje=blanco|azul|rojo|verde|naranja|violeta|amarillo
- Los personajes estan mas juntos y los dialogos van seguidos, sin pausas largas.

## Puesta en escena y edicion (novedades)
- Ritmo variable: las frases con '...' o '?' respiran, las que tienen '!' o emociones fuertes entran rapido y
  con gestos mas amplios. `pausa: 0.6` mete un silencio dramatico.
- Encuadres 2D: `plano: Perseo | cerrado` (medio/cerrado/general). Solo traslacion y escala en el plano.
- Poses clave: `pose: Perseo | ataque | frase` (guardia, ataque, victoria, susto, neutra). La embestida
  usa guardia -> carrera -> ataque (con 'hold') y la camara la acompana.
- Transiciones: `fondo: mar | barrido` (cambio de lugar), `| corte` (accion), por defecto fundido (tiempo).
- Sonido: efectos sintetizados (whoosh, impacto, magia, ping, trueno, piedra) sincronizados con cada accion.
  Musica opcional: `musica: tema.mp3 | 0.18` (archivo en la carpeta `musica`; baja sola cuando alguien habla).
  Para silenciar los efectos: set SIN_SFX=1
- Verificaciones: `python verificar_audio.py` (audio) y `manim -ql verificar_manim.py Verificar` (animacion).
