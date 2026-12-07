"""Guionista local: arma guiones del motor propio SIN IA, sin tokens y sin key.

Devuelve texto en el formato que entiende motor.py, listo para guardar como .txt y editar a mano.
Tiene dos modos:

  - historia: cuenta lo que paso como un relato (narrador, personajes que conversan, un giro y
    una moraleja). Si recibe 'datos' de investigar.buscar usa DOS hechos cortos como puntos de la
    trama; no copia el articulo de Wikipedia. La charla es inventada: sirve para contar, no es
    una cita real (queda aclarado en el encabezado del guion).
  - explicacion: para preguntas ('por que...', 'como...'), con las cuatro frases de siempre.

Los objetos y los fondos salen de MUNDOS: cada tema trae su escenario y sus dibujos, asi que una
historia del papa no aparece con la espada y el escudo de Perseo.
"""
import pathlib
import random
import re

import investigar

BASE = pathlib.Path(__file__).parent

# ---------------------------------------------------------------------------
# Mundo: que escenario y que objetos le quedan a cada tipo de historia.
# ---------------------------------------------------------------------------
MUNDOS = [
    {"claves": ["papa", "vaticano", "iglesia", "misa", "obispo", "cardenal", "sacerdote",
                "religion", "fe", "catolic", "santo", "santa", "cristo", "francisco", "monja",
                "parroquia", "evangelio"],
     "fondos": ["iglesia", "plaza"], "objetos": ["libro", "paloma", "cruz"]},
    {"claves": ["guerra", "batalla", "ejercito", "soldado", "pelea", "invasio", "revolucion",
                "resistencia", "armas"],
     "fondos": ["templo", "noche"], "objetos": ["bandera", "escudo", "piedra"]},
    {"claves": ["mar", "oceano", "barco", "pesca", "olas", "puerto", "rio", "naufragio", "isla"],
     "fondos": ["mar", "costa"], "objetos": ["barco", "mapa", "nube"]},
    {"claves": ["espacio", "planeta", "estrella", "luna", "universo", "cohete", "marte",
                "galaxia", "satelite", "astronauta"],
     "fondos": ["noche"], "objetos": ["cohete", "tierra", "luna"]},
    {"claves": ["escuela", "estudio", "libro", "universidad", "maestro", "ciencia", "invento",
                "premio", "fisica", "matematica", "escritor", "poeta", "pintor", "artista"],
     "fondos": ["ciudad", "cielo"], "objetos": ["libro", "idea", "reloj"]},
    {"claves": ["musica", "cancion", "cantante", "guitarra", "banda", "concierto", "rock",
                "tango", "orquesta"],
     "fondos": ["plaza", "ciudad"], "objetos": ["microfono", "corazon", "estrella"]},
    {"claves": ["futbol", "deporte", "equipo", "partido", "atleta", "olimp", "gol", "campeon",
                "boxeo", "tenis"],
     "fondos": ["costa", "ciudad"], "objetos": ["pelota", "corona", "bandera"]},
    {"claves": ["comida", "cocina", "pan", "receta", "restaurante", "chef", "hambre", "campo",
                "cosecha"],
     "fondos": ["costa", "cielo"], "objetos": ["pan", "manzana", "flor"]},
    {"claves": ["dinero", "empresa", "negocio", "banco", "precio", "economia", "pobreza",
                "fabrica", "obrero"],
     "fondos": ["ciudad"], "objetos": ["bolsa", "cofre", "reloj"]},
    {"claves": ["salud", "medico", "hospital", "enfermo", "vacuna", "cuerpo", "cerebro",
                "medicina", "enfermera"],
     "fondos": ["ciudad", "cielo"], "objetos": ["corazon", "ojo", "idea"]},
    {"claves": ["viaje", "camino", "montana", "avion", "pais", "frontera", "exilio", "mudanza",
                "tren", "barco"],
     "fondos": ["ciudad", "noche"], "objetos": ["mapa", "avion", "llave"]},
    {"claves": ["perseo", "medusa", "mito", "mitologia", "dios", "dioses", "grecia", "heroe",
                "monstruo", "olimpo", "zeus"],
     "fondos": ["templo", "cueva"], "objetos": ["espada", "escudo", "medusa"]},
]
GENERAL = {"fondos": ["ciudad", "cielo"], "objetos": ["libro", "paloma", "puerta"]}

PERSONAJES = [
    {"nombre": "Nara", "tez": "marron", "voz": "elena", "genero": "mujer", "pelo": "castano"},
    {"nombre": "Tomi", "tez": "clara", "voz": "tomas", "genero": "hombre", "pelo": "negro"},
    {"nombre": "Duna", "tez": "negra", "voz": "dalia", "genero": "mujer", "pelo": "rubio"},
    {"nombre": "Bruno", "tez": "marron", "voz": "jorge", "genero": "hombre", "pelo": "gris"},
]

# ---------------------------------------------------------------------------
# Banco de frases del relato (todo inventado: la historia se cuenta, no se copia).
# ---------------------------------------------------------------------------
GANCHOS = [
    "Esto no empieza en un libro: empieza un día cualquiera, con alguien tomando una decisión.",
    "Antes de las fechas y los títulos hubo un día común en el que todo esto arrancó.",
    "Te lo cuento como se cuenta una historia: con gente, con miedo y con una elección.",
    "Nadie sabía que ese día iba a quedar en la historia. Ni siquiera él.",
]
PUENTES = ["Primero", "Después", "Con los años", "Y entonces", "Más tarde", "Al tiempo"]

# Preguntas y respuestas van de a pares: cada pregunta tiene su respuesta coherente.
PAREJAS = [
    ("¿Y por qué hizo eso?", "Porque había gente esperando del otro lado. Con eso alcanzaba."),
    ("¿No tenía miedo?", "Miedo tenía. Pero se dio cuenta de que callarse costaba más."),
    ("¿Y qué pasó después?", "Lo que nadie esperaba: siguió. Sin hacer ruido, de a un día."),
    ("¿Nadie lo ayudó?", "Al principio casi nadie. Y así, a los tumbos, igual siguió."),
    ("¿Cómo siguió adelante?", "Haciéndolo de a un día. No hay otra forma."),
    ("¿Y eso alcanzaba?", "Alcanzaba para empezar. Lo demás vino después."),
]
CIERRES = [
    "Lo que queda no es la fecha: es lo que hizo con lo que tenía.",
    "Y así, sin aplausos, cambió un poquito el mundo de los que estaban cerca.",
    "Por eso todavía se cuenta: no por los datos, sino por lo que se animó a hacer.",
    "Esa es la parte que no está en los papeles. Y es la que importa.",
]
MORALEJAS = [
    "Y así terminó: no con un discurso, sino con una decisión chiquita que movió todo lo demás.",
    "Lo que queda de esta historia no es la fecha. Es lo que hizo con lo que tenía.",
    "Los datos se olvidan. Lo que alguien se animó a hacer, no.",
]

# Que decir de cada objeto cuando aparece: le da textura al relato en vez de enumerar.
QUE_ES = {
    "libro": "Las palabras pesan distinto cuando alguien las dice en voz alta.",
    "paloma": "Un símbolo simple para algo que casi nunca es simple: la paz.",
    "cruz": "Una marca chiquita que carga siglos de historias encima.",
    "bandera": "Un trapo de colores que de golpe significa todo.",
    "escudo": "Algo para taparse, aunque no siempre sirve.",
    "piedra": "Lo que queda cuando ya no queda nada más.",
    "barco": "Un pedazo de madera y una decisión: irse.",
    "mapa": "Una hoja con líneas que promete que hay algo más allá.",
    "nube": "El cielo también se mueve aunque nadie lo mire.",
    "cohete": "Todo lo que la gente se animó a calcular, junto, de una vez.",
    "tierra": "El lugar del que todos venimos, aunque nos olvidemos.",
    "luna": "La compañera de siempre, la que no se va.",
    "idea": "Una luz chiquita que aparece cuando ya casi no quedaba nada.",
    "reloj": "El único que sigue contando aunque uno se detenga.",
    "microfono": "Una voz que de golpe llega lejos.",
    "corazon": "Lo que se acelera aunque uno quiera parecer tranquilo.",
    "estrella": "Algo que se mira cuando no hay respuestas.",
    "pelota": "Un objeto tonto que junta a miles de personas.",
    "corona": "Pesa más de lo que parece desde afuera.",
    "pan": "Lo que hay que ganarse todos los días.",
    "manzana": "Un regalo simple, si hay con qué darlo.",
    "flor": "Algo que crece donde nadie lo plantó.",
    "bolsa": "Lo que entra y sale, y casi nunca alcanza.",
    "cofre": "Lo que se guarda por miedo a que se pierda.",
    "ojo": "Mirar también es una forma de cuidar.",
    "avion": "Irse lejos en unas horas de algo que tardó años en construirse.",
    "llave": "Abrir una puerta cambia la historia entera.",
    "puerta": "A veces la historia entera depende de animarse a cruzarla.",
    "medusa": "Un miedo con serpientes en la cabeza.",
    "espada": "La solución rápida, que casi nunca es la mejor.",
}
FRASES_OBJETO = ["Esto también es parte del relato.", "Un detalle que dice mucho.",
                 "Y acá conviene detenerse un segundo.", "Todo esto tiene su historia atrás."]

CAPTION_FOTO = ["Esta es la cara de la historia.", "Una foto vale más que una fecha.",
                "Y acá, lo que quedó de esos días."]

# Formas de pedirlo que no son parte del tema: se sacan antes de escribir el titulo y las frases.
_PREFIJOS = (
    "quiero hacer un video sobre ", "quiero hacer un video de ", "quiero hacer un video ",
    "quiero hacer una animacion sobre ", "quiero hacer una animación sobre ",
    "quiero hacer la animacion de ", "quiero hacer la animación de ",
    "quiero hacer ", "quiero un video sobre ", "quiero un video de ", "quiero ",
    "necesito hacer ", "necesito un video sobre ", "necesito ",
    "haceme un video sobre ", "haceme un video de ", "haceme una animacion de ",
    "haceme una animación de ", "haceme ", "hacer un video sobre ", "hacer un video de ",
    "un video sobre ", "un video de ", "video sobre ", "video de ",
    "un guion sobre ", "un guion de ", "guion sobre ", "guion de ",
    "una animacion sobre ", "una animación sobre ", "animacion sobre ",
    "por favor, ", "por favor ",
)


def limpiar_idea(idea):
    """Saca el pedido ("quiero hacer...") y deja lo que es el tema del video."""
    t = " ".join((idea or "").split()).strip(" .:;,¡!¿?\"'")
    cambios = True
    while cambios and t:
        cambios = False
        bajo = t.lower()
        for p in _PREFIJOS:
            if bajo.startswith(p):
                t = t[len(p):].strip(" .:;,¡!¿?\"'")
                cambios = True
                break
    return t or (idea or "").strip()


def _plano(texto):
    """minusculas y sin acentos, para comparar palabras clave."""
    t = (texto or "").lower()
    for a, b in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ñ", "n"), ("ü", "u")):
        t = t.replace(a, b)
    return t


def _limpio(texto):
    """Deja el texto en una sola linea y sin pipes: el formato del guion usa '|' como separador."""
    t = " ".join(str(texto or "").split())
    return t.replace("|", ",").strip()


def _en_relato(frase):
    """Un hecho suelto, listo para entrar despues de una coma ('Mas tarde, en 2013 ...')."""
    t = _limpio(frase).rstrip(".")
    palabras = _plano(t).split()
    if palabras and palabras[0] in ("el", "la", "los", "las", "un", "una", "se", "en", "tras",
                                    "durante", "fue", "es", "con", "desde", "su", "sus"):
        t = t[:1].lower() + t[1:]
    return t


def _titulo(idea, maximo=48):
    t = " ".join((idea or "").split()).strip(" .:;,¡!¿?")
    t = t[:1].upper() + t[1:] if t else "Video"
    if len(t) > maximo:
        t = t[:maximo].rsplit(" ", 1)[0]
    return t


def _idea_corta(idea, maximo=70):
    return " ".join((idea or "").split()).strip(" .")[:maximo]


def _es_pregunta(texto):
    return _plano(texto).startswith(("por que", "como", "que ", "cuando", "donde", "quien",
                                     "cuanto", "para que"))


def mundo_de(idea, datos=None):
    """Elige escenario y objetos segun lo que se cuenta (no siempre Perseo)."""
    texto = " " + _plano(" ".join(filter(None, [
        idea, (datos or {}).get("titulo", ""), (datos or {}).get("descripcion", ""),
        " ".join((datos or {}).get("oraciones", [])[:1])]))) + " "
    palabras = set(re.findall(r"[a-z0-9]+", texto))
    mejor, puntos = GENERAL, 0
    for m in MUNDOS:
        n = sum(1 for c in m["claves"] if _plano(c) in palabras)
        if n > puntos:
            mejor, puntos = m, n
    return mejor


def tema_de(idea):
    """Compatibilidad: devuelve el mundo que le corresponde a la idea."""
    return mundo_de(idea)


# ---------------------------------------------------------------------------
# Personajes y hechos
# ---------------------------------------------------------------------------

def _persona(idea, datos=None):
    """Nombre del protagonista y genero, sacados del titulo de la fuente o de la idea."""
    base = ""
    if datos and datos.get("titulo"):
        base = re.sub(r"\s*\([^)]*\)", "", datos["titulo"]).strip()
    if not base:
        base = re.sub(r"^(la|el|los|las)\s+", "", limpiar_idea(idea), flags=re.I)
        base = re.sub(r"^(historia|vida|biografia|biografía|mito|leyenda)\s+(de|del|de la|de los)?\s*",
                      "", base, flags=re.I)
    palabras = [p for p in base.split() if p]
    if len(palabras) > 2:
        palabras = palabras[-2:]
    nombre = " ".join(palabras).strip(" .,;:")[:30] or "Alguien"
    nombre = " ".join(w[:1].upper() + w[1:] if w[:1].islower() else w for w in nombre.split())
    genero = "mujer" if _plano(nombre).split()[-1].endswith("a") else "hombre"
    return nombre, genero


def _latidos(datos, n=2):
    """Dos hechos cortos de la fuente, elegidos por ser concretos (con ano) y por cortos.
    No se copia el articulo: son puntos de la trama, el relato lo pone el guionista."""
    fuente = ((datos or {}).get("relato") or (datos or {}).get("oraciones") or [])
    frases = [_limpio(f).rstrip(".") for f in fuente]
    frases = [f for f in frases if 6 <= len(f.split()) <= 26]
    con_ano = [f for f in frases if re.search(r"\b(1[89]\d\d|20\d\d)\b", f)]
    orden = con_ano + [f for f in frases if f not in con_ano]
    elegidos = []
    for f in orden:
        if _plano(f)[:50] in [_plano(e)[:50] for e in elegidos]:
            continue
        elegidos.append(f)
        if len(elegidos) >= n:
            break
    return elegidos


def _objeto(world, i):
    lista = list(world["objetos"]) + [o for o in GENERAL["objetos"] if o not in world["objetos"]]
    return lista[i % len(lista)]


def _fondo(world, i):
    lista = list(world["fondos"]) or ["cielo"]
    return lista[i % len(lista)]


def _tarjeta_personaje(nombre, tez, lado, voz, genero, pelo, traje, ropa="moderna", ritmo=""):
    extra = f"voz={voz} | genero={genero} | pelo={pelo} | ropa={ropa} | traje={traje}"
    if ritmo:
        extra += f" | ritmo={ritmo}"
    return f"personaje: {nombre} | {tez} | | {lado} | {extra}"


# ---------------------------------------------------------------------------
# Guion de historia
# ---------------------------------------------------------------------------

def _historia(idea, datos, rs, formato, estilo, animacion, duracion_minima, fotos):
    world = mundo_de(idea, datos)
    nombre, genero = _persona(idea, datos)
    voz = "elena" if genero == "mujer" else "tomas"
    pelo = rs.choice(["negro", "castano", "gris", "blanco"])
    nombres_h = [n for n in ("Luca", "Bruno", "Tomi") if n != nombre]
    nombres_m = [n for n in ("Nina", "Duna", "Elena") if n != nombre]
    if genero == "mujer":                       # el acompañante es del otro genero, para que se distingan
        amigo, voz_amigo, genero_amigo = rs.choice(nombres_h), "jorge", "hombre"
    else:
        amigo, voz_amigo, genero_amigo = rs.choice(nombres_m), "dalia", "mujer"
    tez_amigo = rs.choice(["clara", "marron", "negra"])
    caps = rs.sample(CAPTION_FOTO, 2)

    o1, o2, o3 = _objeto(world, 0), _objeto(world, 1), _objeto(world, 2)
    fondo1, fondo2 = _fondo(world, 0), _fondo(world, 1)
    hechos = _latidos(datos, 2)
    corta = _idea_corta(idea)
    gancho = rs.choice(GANCHOS)
    puente1 = rs.choice(PUENTES)
    puente2 = rs.choice([p for p in PUENTES if p != puente1])
    (p1, r1), (p2, r2) = rs.sample(PAREJAS, 2)
    moraleja = rs.choice(MORALEJAS)
    cierre = rs.choice(CIERRES)

    lineas = ["# Guion de historia generado por el guionista local (sin IA). Editable a mano.",
              "# La charla entre los personajes es inventada: sirve para contar la historia, no es una cita real."]
    if (datos or {}).get("url"):
        lineas.append(f"# Fuente de los hechos: {datos['url']}")
    lineas += [
        f"estilo: {estilo}",
        f"formato: {formato}",
        "subtitulos: si",
        "subtitulos_estilo: tiktok",
        "ritmo: rapido",
        f"animacion: {animacion}",
        f"duracion_minima: {duracion_minima}",
        f"fondo: {fondo1}",
        _tarjeta_personaje(nombre, "clara", "izquierda", voz, genero, pelo, "blanco"),
        _tarjeta_personaje(amigo, tez_amigo, "derecha", voz_amigo, genero_amigo, "negro", "azul"),
        f"titulo: {_titulo(idea)}",
        "narra: " + _limpio(gancho),
        f"plano: {nombre} | medio",
        f"narra: Así empieza la historia de {nombre}. Y no empieza donde uno esperaría.",
        f"muestra: {o1} | {_limpio(QUE_ES.get(o1, rs.choice(FRASES_OBJETO)))} | {nombre}",
        f"plano: general",
        f"{amigo} (sorpresa): {_limpio(p1)}",
        f"{nombre}: {_limpio(r1)}",
    ]
    if hechos:
        lineas.append(f"narra: {puente1}, {_en_relato(hechos[0])}.")
    lineas += [
        "limpia:",
        f"fondo: {fondo2} | barrido",
        f"muestra: {o2} | {_limpio(QUE_ES.get(o2, rs.choice(FRASES_OBJETO)))} | {nombre}",
    ]
    if fotos:
        lineas += ["limpia:", f"imagen: {fotos[0]} | {caps[0]} | {amigo}"]
    if len(hechos) > 1:
        lineas.append(f"narra: {puente2}, {_en_relato(hechos[1])}.")
    lineas += [
        f"{amigo} (pensando): {_limpio(p2)}",
        f"{nombre} (pensando): {_limpio(r2)}",
        "limpia:",
        f"muestra: {o3} | {_limpio(QUE_ES.get(o3, rs.choice(FRASES_OBJETO)))} | {nombre}",
    ]
    if len(fotos) > 1:
        lineas += ["limpia:", f"imagen: {fotos[1]} | {caps[1]} | {amigo}"]
    lineas += [
        "pausa: 0.6",
        f"narra: {_limpio(moraleja)}",
        f"fin: {nombre} | {_limpio(cierre)}",
    ]
    return "\n".join(lineas) + "\n"


# ---------------------------------------------------------------------------
# Guion de explicacion (preguntas: 'por que...', 'como...')
# ---------------------------------------------------------------------------
EXPLICACION = {
    "iglesia": ["La fe se sostiene en gestos chiquitos, repetidos durante siglos.",
                "Cada uno de esos gestos tiene un motivo que casi nadie recuerda.",
                "Y cuando el motivo se pierde, queda la costumbre."],
    "mar": ["El agua parece quieta, pero está en movimiento todo el tiempo.",
            "Algo tira de ella desde lejos y arma el vaivén.",
            "Entender ese movimiento es la mitad del asunto."],
    "noche": ["Todo lo que ves cuelga de una fuerza que no se ve.",
              "Cuanto más grande es un cuerpo, más fuerte atrae a lo que tiene cerca.",
              "Y si algo se mueve lo bastante rápido, nunca termina de caer."],
    "ciudad": ["Detrás de lo que usás todos los días hay pasos simples, uno tras otro.",
               "Nada de eso piensa: repite instrucciones sin cansarse.",
               "Y el truco está en dividir el problema en partes chiquitas."],
    "costa": ["Todo lo que comemos viene de una planta o de un animal.",
              "Lo que lo hace crecer es energía que llega de arriba.",
              "Con pocos pasos bien elegidos alcanza."],
}


def _explicacion(idea, datos, rs, formato, estilo, animacion, duracion_minima, fotos):
    world = mundo_de(idea, datos)
    p = rs.choice(PERSONAJES)
    o1, o2, o3 = _objeto(world, 0), _objeto(world, 1), _objeto(world, 2)
    fondo1, fondo2 = _fondo(world, 0), _fondo(world, 1)
    corta = _idea_corta(idea)
    base = EXPLICACION.get(fondo1) or [
        "Empecemos por lo basico, sin apuro.",
        "Cada parte cumple una funcion simple dentro del conjunto.",
        "Cuando las partes encajan, todo funciona con menos esfuerzo.",
    ]
    hechos = _latidos(datos, 1)
    lineas = ["# Guion generado por el guionista local (sin IA). Editable a mano."]
    if (datos or {}).get("url"):
        lineas.append(f"# Fuente: {datos['url']}")
    lineas += [
        f"estilo: {estilo}",
        f"formato: {formato}",
        "subtitulos: si",
        "subtitulos_estilo: tiktok",
        "ritmo: rapido",
        f"animacion: {animacion}",
        f"duracion_minima: {duracion_minima}",
        f"fondo: {fondo1}",
        _tarjeta_personaje(p["nombre"], p["tez"], "centro", p["voz"], p["genero"], p["pelo"], "azul"),
        f"titulo: {_titulo(idea)}",
        f"narra: {corta[:1].upper() + corta[1:]} tiene una respuesta más simple de lo que parece.",
        f"muestra: {o1} | {_limpio(base[0])}",
        f"fondo: {fondo2} | fundido",
        f"muestra: {o2} | {_limpio(base[1])}",
    ]
    if hechos:
        lineas.append(f"narra: {_limpio(hechos[0]).rstrip('.')}.")
    if fotos:
        lineas.append(f"imagen: {fotos[0]} | {rs.choice(CAPTION_FOTO)}")
    lineas += [
        f"{p['nombre']} (feliz): Y eso es lo importante de {corta.lower()}.",
        f"muestra: {o3} | {_limpio(base[2])}",
        "limpia:",
        f"fin: Si te sirvió, seguime para la próxima.",
    ]
    return "\n".join(lineas) + "\n"


# ---------------------------------------------------------------------------
# Guion con IA (DeepSeek, Gemini u Ollama): el modelo escribe el MISMO formato del motor
# ---------------------------------------------------------------------------
SISTEMA_IA = """Sos guionista y director de animacion de historias cortas para redes.
Escribis el guion de un video que se dibuja con Manim a partir de una idea, y devolves SOLO
el guion: texto plano, sin markdown, sin bloques de codigo, sin comentarios y sin explicar nada.

FORMATO: una instruccion por linea. Los valores de una linea van separados con |.

  estilo: anime
  formato: vertical
  subtitulos: si
  ritmo: normal
  animacion: pop
  duracion_minima: 18
  fondo: <fondo>                       (sin | = fondo inicial del video)
  personaje: Nombre | clara | | izquierda | voz=elena | genero=mujer | pelo=negro | traje=blanco
  titulo: <titulo corto>
  plano: Nombre | medio
  narra: <lo que dice el narrador>
  Nombre: <lo que dice el personaje>
  Nombre (sorpresa): <lo que dice, con emocion>
  muestra: <objeto> | <frase corta> | Nombre
  imagen: <ruta exacta de la foto> | <frase corta> | Nombre
  limpia:
  pausa: 0.6
  fondo: <otro fondo> | barrido
  fin: Nombre | <frase final>

COMO SE CUENTA:
- Es una HISTORIA, no una ficha: un gancho, un protagonista, dos o tres escenas que avanzan,
  un giro y una moraleja. Nada de listar datos ni de copiar la enciclopedia.
- Los hechos reales que te doy son solo puntos de la trama: contalos con palabras propias y
  en orden. La charla entre los personajes es INVENTADA (sirve para narrar, no es una cita).
- Frases de 8 a 20 palabras, en espanol rioplatense (voseo), claras y concretas.
- Entre 16 y 24 instrucciones en total; maximo 2 personajes y 4 objetos distintos.
- Usa solo los fondos, objetos, emociones y voces de las listas que te paso.
- Arranca con 'fondo:' y cerra con 'fin:'.
- No inventes fechas ni nombres que no esten en la informacion que te doy.
"""

PREFIJOS_CFG = ("estilo", "formato", "subtitulos", "ritmo", "animacion", "duracion_minima")


def _sin_cercas(texto):
    """Saca los bloques ``` que a veces agrega el modelo y deja una instruccion por linea."""
    t = re.sub(r"```[a-zA-Z]*", "", str(texto or ""))
    return "\n".join(l.rstrip() for l in t.replace("\r", "").splitlines() if l.strip())


def _clave(linea):
    return linea.split(":", 1)[0].strip().lower()


def _existe_foto(archivo):
    ruta = pathlib.Path((archivo or "").strip().strip('"'))
    if not ruta.is_absolute():
        ruta = BASE / ruta
    return bool(str(ruta)) and ruta.exists()


def validar_guion(texto):
    """Un guion de IA solo se usa si el motor lo puede leer entero. Devuelve (ok, motivo)."""
    import motor
    lineas = _sin_cercas(texto).splitlines()
    sin_instruccion = [l for l in lineas if ":" not in l and not l.startswith("#")]
    if sin_instruccion:
        return False, "hay lineas sin instruccion: " + sin_instruccion[0][:60]
    pasos, cfg = motor.parsear("\n".join(lineas))
    tipos = [p.get("tipo") for p in pasos]
    if not (cfg.get("elenco") or []):
        return False, "no definio ningun personaje"
    if len(pasos) < 10:
        return False, f"quedaron muy pocas instrucciones ({len(pasos)})"
    if len(pasos) > 45:
        return False, f"demasiadas instrucciones ({len(pasos)})"
    if not any(t in ("narra", "habla", "dice") for t in tipos):
        return False, "no hay narracion ni dialogo"
    if not any(t in ("muestra", "imagen") for t in tipos):
        return False, "no muestra ningun objeto ni foto"
    return True, ""


def _normalizar_ia(texto, idea, formato, estilo, animacion, duracion_minima, ritmo="normal"):
    """Pone el encabezado que eligio el usuario y saca lo que romperia el render."""
    cuerpo = []
    for linea in _sin_cercas(texto).splitlines():
        if linea.startswith("#"):
            continue                      # los comentarios los escribe el agente
        clave = _clave(linea)
        if clave in PREFIJOS_CFG:
            continue                      # el encabezado lo fija el agente, no el modelo
        if clave == "imagen" and not _existe_foto(linea.split(":", 1)[1].split("|")[0]):
            print("  (foto inexistente en el guion de la IA, la salto: " + linea[:70] + ")")
            continue
        cuerpo.append(linea.strip())
    if not any(_clave(l) == "titulo" for l in cuerpo):
        cuerpo.insert(0, f"titulo: {_titulo(idea)}")
    if not any(_clave(l) == "fondo" for l in cuerpo):
        cuerpo.insert(0, f"fondo: {_fondo(mundo_de(idea), 0)}")
    encabezado = ["# Guion escrito con IA y validado por el motor. Editable a mano.",
                  "# La charla entre los personajes es inventada: sirve para contar la historia, no es una cita real.",
                  f"estilo: {estilo}", f"formato: {formato}", "subtitulos: si",
                  f"ritmo: {ritmo}", f"animacion: {animacion}",
                  f"duracion_minima: {duracion_minima}"]
    return "\n".join(encabezado + cuerpo) + "\n"


def _prompt_ia(idea, formato, duracion_minima, datos, estilo, animacion, fotos):
    import motor
    world = mundo_de(idea, datos)
    objetos = list(dict.fromkeys(list(world["objetos"]) + motor.OBJETOS))
    fondos = list(dict.fromkeys(list(world["fondos"]) + motor.FONDOS))
    hechos = _latidos(datos, 4)
    partes = [f"Idea del usuario: {idea}",
              f"Formato: {formato} | estilo de dibujo: {estilo} | animacion: {animacion} | "
              f"duracion minima: {duracion_minima} s"]
    if (datos or {}).get("titulo"):
        partes.append(f"Titulo de la fuente: {datos['titulo']}")
    if (datos or {}).get("descripcion"):
        partes.append("Resumen de la fuente: " + _limpio(datos["descripcion"])[:400])
    if hechos:
        partes.append("Hechos reales, en orden (usalos como puntos de la trama, con tus palabras):")
        partes += ["- " + _limpio(h) for h in hechos]
    if fotos:
        partes.append("Fotos reales descargadas (mostra como maximo dos, copiando la ruta tal cual):")
        partes += ["- " + str(f) for f in fotos[:3]]
    partes += [f"Fondos disponibles: {', '.join(fondos)}",
               f"Objetos disponibles: {', '.join(objetos)}",
               f"Emociones: {', '.join(motor.EMOCIONES)}",
               "Voces: elena y tomas (Argentina), dalia y jorge (Mexico)",
               "Escribi el guion ahora, solo las lineas, empezando por 'fondo:' y cerrando con 'fin:'."]
    return "\n".join(partes)


def desde_idea_ia(idea, formato="vertical", duracion_minima=18, datos=None, estilo="anime",
                  animacion="pop", llm=None, carpeta_imagenes=None, fotos=None):
    """Guion escrito por un modelo (DeepSeek, Gemini, Ollama) en el formato de motor.py.
    Si el modelo no esta o devuelve algo ilegible levanta RuntimeError, y agente.py sigue
    con el guionista local: la IA nunca corta el video."""
    if llm is None:
        raise RuntimeError("falta el modelo (llm)")
    idea = limpiar_idea(idea) or "una idea simple"
    if fotos is None and carpeta_imagenes:
        try:
            consulta = (datos or {}).get("titulo") or idea
            fotos = investigar.imagenes(consulta, 3, carpeta_imagenes)
        except Exception as e:                       # sin internet o sin fotos: el guion sigue
            print("  (sin fotos:", str(e)[:80] + ")")
            fotos = []
    prompt = _prompt_ia(idea, formato, duracion_minima, datos, estilo, animacion, fotos or [])
    texto = llm(prompt, SISTEMA_IA)
    ok, motivo = validar_guion(texto)
    if not ok:
        raise RuntimeError("guion de IA invalido: " + motivo)
    return _normalizar_ia(texto, idea, formato, estilo, animacion, duracion_minima)


# ---------------------------------------------------------------------------
# Entrada principal
# ---------------------------------------------------------------------------

def desde_idea(idea, formato="vertical", duracion_minima=18, datos=None, estilo="anime",
               animacion="pop", carpeta_imagenes=None):
    """Devuelve el guion completo (texto) para motor.crear_animacion, sin usar IA.
    Si recibe 'datos' (lo que trajo investigar.buscar) los usa como hechos de la trama.
    Si recibe 'carpeta_imagenes', baja fotos reales del tema para mostrarlas en el video."""
    idea = limpiar_idea(idea) or "una idea simple"
    rs = random.Random(sum(ord(c) for c in idea.lower()))
    fotos = []
    if carpeta_imagenes:
        try:
            consulta = (datos or {}).get("titulo") or idea
            fotos = investigar.imagenes(consulta, 3, carpeta_imagenes)
        except Exception as e:                       # sin internet o sin fotos: el guion sigue
            print("  (sin fotos:", str(e)[:80] + ")")
            fotos = []
    if _es_pregunta(_idea_corta(idea)):
        return _explicacion(idea, datos, rs, formato, estilo, animacion, duracion_minima, fotos)
    return _historia(idea, datos, rs, formato, estilo, animacion, duracion_minima, fotos)


def guion_clips(idea, n_clips=5, seg=8):
    """Guion de clips para un generador de video con IA (modo 2), armado sin IA localmente."""
    idea = limpiar_idea(idea)
    corta = _idea_corta(idea)
    estilo = ("Personaje de caricatura 2D de contorno negro grueso, cuerpo simple, colores "
              "planos y expresivos, fondo minimalista de dibujo animado, iluminacion suave.")
    estilo_en = ("2D cartoon character with thick black outlines, simple body, flat expressive "
                 "colors, minimal cartoon background, soft lighting")
    escenas = [
        ("presentacion", "wide establishing shot, the character waves at the camera",
         f"Hola, hoy te explico {corta}."),
        ("contexto", "medium shot, the character points at a simple background prop",
         "Antes de empezar, quedemonos con lo esencial."),
        ("explicacion", "medium shot, the character gestures while a simple diagram appears",
         "Cada parte cumple una funcion simple dentro del conjunto."),
        ("detalle", "close-up on the character reacting, then back to the diagram",
         "Y cuando las partes encajan, todo funciona mejor."),
        ("cierre", "wide shot, the character smiles and waves, camera pulls back",
         "Con eso claro, el resto se aprende mucho mas rapido."),
    ][:n_clips]
    lineas = [f"# {_titulo(idea)}", "", "## Personaje y estilo", estilo, ""]
    for k, (nombre, plano, texto) in enumerate(escenas, start=1):
        prompt = (f"{estilo_en}. Scene {k} of {len(escenas)}: {corta}. Shot: {plano}. "
                  "Consistent character design across all clips. 2D cartoon style, no text, "
                  "no letters, no subtitles.")
        lineas += [f"## Clip {k} ({(k - 1) * seg}-{k * seg} s)",
                   f"**Prompt:** {prompt}",
                   f"**Narracion (espanol):** {texto}", ""]
    return "\n".join(lineas)
