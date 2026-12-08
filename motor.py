"""Motor propio: convierte un guion de texto en animacion con Manim, SIN depender de ninguna IA.
Pasos: leer guion -> (voz con edge-tts, opcional) -> render con Manim -> mezclar la voz
sincronizada con cada frase -> video final.
No importa manim: corre en el proceso del agente y llama a Manim por linea de comandos.
"""
import glob, io, json, os, pathlib, re, shutil, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request

OBJETOS = ["tierra", "luna", "sol", "manzana", "pelota", "estrella", "cohete", "idea", "nube",
           "flecha_abajo", "flecha_arriba", "cofre", "medusa", "espada", "escudo", "espejo", "casco",
           "sandalias", "alas", "bolsa", "corona", "piedra", "monstruo", "rayo", "ojo",
           "libro", "biblia", "paloma", "cruz", "iglesia", "microfono", "bandera", "mapa", "avion",
           "computadora", "corazon", "llave", "puerta", "arbol", "flor", "reloj", "carta", "barco",
           "montana", "gente"]
EFECTOS = ["caer", "orbitar", "crecer", "temblar", "girar", "subir", "latir", "flotar", "brillar",
           "desaparecer"]
EMOCIONES = ["neutra", "feliz", "risa", "triste", "enojado", "sorpresa", "miedo", "pensando", "verguenza"]
_EMO_RE = re.compile(r"^(.+?)\s*\((\w+)\)$")
FONDOS = ["cielo", "ciudad", "mar", "costa", "isla", "templo", "palacio", "cueva", "noche",
          "iglesia", "plaza", "ring", "arena", "estadio"]

# Formato del video: horizontal (YouTube), vertical (Reels/TikTok/Shorts) o cuadrado (feed).
FORMATOS = {"horizontal": (16, 9), "vertical": (9, 16), "cuadrado": (1, 1)}
FORMATO_ALIAS = {"horizontal": "horizontal", "apaisado": "horizontal", "16:9": "horizontal",
                 "vertical": "vertical", "9:16": "vertical", "reel": "vertical",
                 "reels": "vertical", "tiktok": "vertical", "shorts": "vertical",
                 "cuadrado": "cuadrado", "cuadrada": "cuadrado", "1:1": "cuadrado",
                 "instagram": "cuadrado"}
CALIDADES = {"b": 360, "l": 480, "m": 720, "h": 1080}   # lado corto; 'b' = borrador rapido
# 60 fps como referencia (igual que los Shorts de YouTube): a 24/30 fps la animacion
# se ve a saltos en vertical. El minimo es 30 para no marear en borrador.
FPS = {"b": 30, "l": 60, "m": 60, "h": 60}


def formato_def(nombre: str) -> str:
    return FORMATO_ALIAS.get((nombre or "horizontal").strip().lower(), "horizontal")


def resolucion(calidad: str = "m", formato: str = "horizontal"):
    """Devuelve (ancho, alto, fps) para la calidad y el formato pedidos."""
    calidad = (calidad or "m").lower()
    lado = CALIDADES.get(calidad, 720)
    f = formato_def(formato)
    a, b = FORMATOS[f]
    if f == "horizontal":
        alto, ancho = lado, lado * a / b
    elif f == "vertical":
        ancho, alto = lado, lado * b / a
    else:
        ancho = alto = lado
    return int(round(ancho / 2) * 2), int(round(alto / 2) * 2), FPS.get(calidad, 30)


# ---------------- Fondos dibujados por la IA gratis (Pollinations, sin cuenta ni key) ----------------
IA_IMAGEN = "https://image.pollinations.ai/prompt/{}?width={}&height={}&nologo=true&seed={}"
FONDO_PROMPT = {
    "cielo":   "cartoon anime background of a sunny grassy meadow under a bright blue sky with "
               "fluffy clouds, wide shot, empty scene, no people, no text",
    "ciudad":  "cartoon anime background of a colorful city street with buildings and cars, "
               "wide shot, empty scene, no people, no text",
    "mar":     "cartoon anime background of an open blue sea with soft waves and a wooden raft "
               "deck, wide shot, empty scene, no people, no text",
    "costa":   "cartoon anime background of a sunny beach with turquoise water and warm sand, "
               "wide shot, empty scene, no people, no text",
    "isla":    "cartoon anime background of a tropical island with palms and turquoise sea, "
               "wide shot, empty scene, no people, no text",
    "templo":  "cartoon anime background of a greek temple with white columns and torch light, "
               "wide shot, empty scene, no people, no text",
    "palacio": "cartoon anime background of a golden palace hall with columns and red carpet, "
               "wide shot, empty scene, no people, no text",
    "cueva":   "cartoon anime background of a dark cave with glowing dust and stone walls, "
               "wide shot, empty scene, no people, no text",
    "noche":   "cartoon anime background of a starry night sky over a green hill, wide shot, "
               "empty scene, no people, no text",
    "iglesia": "cartoon anime background of a church interior with a stained glass window and "
               "candles, wide shot, empty scene, no people, no text",
    "plaza":   "cartoon anime background of a european plaza with colorful buildings and a "
               "fountain, wide shot, empty scene, no people, no text",
}
FONDO_PROMPT_GEN = ("cartoon anime background of {}, wide shot, empty scene, no people, no text")


def _bajar_imagen(url, intentos=3):
    """Baja la imagen de la IA. El plan gratis deja 1 imagen cada 45 s, asi que si responde
    402 espera lo que pide y reintenta; si aun asi falla devuelve None."""
    espera = 0
    for _ in range(intentos):
        if espera:
            time.sleep(espera)
        try:
            pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(pedido, timeout=120) as r:
                datos = r.read()
            if len(datos) > 4000 and datos[:2] == b"\xff\xd8":
                return datos
            raise ValueError("respuesta sin imagen")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):      # la IA esta ocupada: se reintenta
                espera = 8
                print("    La IA esta ocupada, reintento en 8 s...")
                continue
            if e.code != 402:
                raise
            cuerpo = e.read().decode("utf-8", "replace")
            m = re.search(r"Retry after (\d+)", cuerpo)
            espera = (int(m.group(1)) + 3) if m else 45
            print(f"    La IA gratis deja 1 imagen cada 45 s: espero {espera} s...")
    return None


def fondos_ia(tipos, base, ancho, alto, formato="horizontal"):
    """Le pide a la IA gratis de Pollinations un fondo de dibujo por cada escenario del guion.
    No necesita cuenta ni key. Los guarda en 'fondos_ia/' y los reutiliza en los proximos videos.
    Devuelve {tipo: ruta}; si la IA no responde la escena dibuja el fondo de siempre."""
    if os.getenv("SIN_IA_FONDO", "") == "1":
        return {}
    carpeta = pathlib.Path(base) / "fondos_ia"
    carpeta.mkdir(exist_ok=True)
    salida = {}
    for tipo in dict.fromkeys(t for t in tipos if t):
        t = str(tipo).strip().lower()
        if t in ("ring", "arena", "estadio"):
            continue          # la arena se dibuja vectorial: no depende de la IA ni de la red
        destino = carpeta / (re.sub(r"[^a-z0-9]+", "-", t) + f"_{formato}.jpg")
        if not (destino.exists() and destino.stat().st_size > 4000):
            prompt = FONDO_PROMPT.get(t) or FONDO_PROMPT_GEN.format(t)
            url = IA_IMAGEN.format(urllib.parse.quote(prompt), ancho, alto,
                                   100 + sum(ord(c) for c in t) % 900)
            print(f"  Fondo con IA: {t}...")
            try:
                datos = _bajar_imagen(url)
            except Exception as e:
                print(f"  La IA fallo con el fondo '{t}' ({str(e)[-90:]}); lo dibujo yo.")
                continue
            if not datos:
                print(f"  La IA no dibujo el fondo '{t}'; lo dibujo yo.")
                continue
            try:      # la imagen gratis trae la marca de agua abajo: se recorta la franja
                from PIL import Image
                im = Image.open(io.BytesIO(datos)).convert("RGB")
                an, al = im.size
                im.crop((0, 0, an, int(al * 0.955))).save(destino, "JPEG", quality=90)
            except Exception:
                destino.write_bytes(datos)
        salida[t] = str(destino.resolve())
    return salida


def _rate_tts(valor) -> str:
    """'rapido' -> '+18%', 'lento' -> '-15%'; un '+10%' explicito se respeta."""
    v = (valor or "").strip().lower()
    if v.endswith("%"):
        return v if v[:1] in ("+", "-") else "+" + v
    return {"rapido": "+18%", "rápido": "+18%", "lento": "-15%", "normal": "+0%"}.get(v, "+0%")


def _pitch_tts(valor) -> str:
    """'grave' -> '-18Hz', 'agudo' -> '+18Hz'."""
    v = (valor or "").strip().lower()
    if v.endswith("hz"):
        return v if v[:1] in ("+", "-") else "+" + v
    return {"grave": "-18Hz", "agudo": "+18Hz"}.get(v, "+0Hz")

# Voces de edge-tts en espanol (verificadas): dos argentinas y dos mexicanas, mujer y hombre.
VOCES = {"elena": "es-AR-ElenaNeural", "tomas": "es-AR-TomasNeural",
         "dalia": "es-MX-DaliaNeural", "jorge": "es-MX-JorgeNeural"}
VOCES_CICLO = ["elena", "tomas", "dalia", "jorge"]


def _voz_completa(texto: str, por_defecto: str) -> str:
    t = (texto or "").strip()
    if not t:
        return por_defecto
    return VOCES.get(t.lower(), t)


def parsear(texto: str):
    """Devuelve (pasos, cfg). Una instruccion por linea: 'clave: valor | valor | valor'.
    Instrucciones: estilo, paleta, dia, fondo, color, personaje, titulo, Nombre (habla), dice,
    narra, entra, sale, camina, saluda, salta, sorpresa, petrifica, muestra, mueve, imagen,
    limpia, fin.
    """
    lineas = []
    for l in texto.splitlines():
        l = l.strip()
        if l and not l.startswith("#") and ":" in l:
            clave, valor = l.split(":", 1)
            lineas.append((clave.strip().lower(), valor.strip()))

    # pasada 1: elenco (personajes)
    cfg, elenco = {}, []
    for clave, valor in lineas:
        if clave != "personaje":
            continue
        partes = [x.strip() for x in valor.split("|")]
        d = {"nombre": partes[0], "tez": partes[1] if len(partes) > 1 and partes[1] else "clara",
             "simbolo": partes[2] if len(partes) > 2 else "",
             "lado": partes[3].lower() if len(partes) > 3 else "", "voz": "", "genero": "", "pelo": "",
             "ropa": "", "traje": "", "ritmo": "", "tono": "", "sumo": False}
        if d["simbolo"].lower() in ("-", "ninguno", "no"):
            d["simbolo"] = ""
        for extra in partes[4:]:
            e = extra.lower()
            if e.startswith("voz="):
                d["voz"] = extra[4:].strip()
            elif e.startswith("genero=") or e.startswith("género="):
                d["genero"] = e.split("=", 1)[1].strip()
            elif e.startswith("pelo="):
                d["pelo"] = extra.split("=", 1)[1].strip()
            elif e.startswith("ropa="):
                d["ropa"] = e.split("=", 1)[1].strip()
            elif e.startswith("traje="):
                d["traje"] = e.split("=", 1)[1].strip()
            elif e.startswith("ritmo="):
                d["ritmo"] = e.split("=", 1)[1].strip()
            elif e.startswith("tono="):
                d["tono"] = e.split("=", 1)[1].strip()
            elif e.startswith("sumo="):
                d["sumo"] = e.split("=", 1)[1].strip().lower() in ("si", "sí", "1", "on", "true")
            elif e.startswith("cuerpo="):
                d["sumo"] = e.split("=", 1)[1].strip().lower() in ("sumo", "luchador", "si", "sí", "1", "on", "true")
        d["voz"] = _voz_completa(d["voz"], VOCES[VOCES_CICLO[len(elenco) % len(VOCES_CICLO)]])
        if not d["genero"]:      # si no se indica, se deduce de la voz
            d["genero"] = "mujer" if d["voz"] in (VOCES["elena"], VOCES["dalia"]) else "hombre"
        elenco.append(d)
    cfg["elenco"] = elenco
    nombres = {d["nombre"].lower(): d["nombre"] for d in elenco}

    # pasada 2: pasos
    pasos, iniciado = [], False

    def agregar(paso):
        nonlocal iniciado
        pasos.append(paso)
        iniciado = True

    for clave, valor in lineas:
        partes = [x.strip() for x in valor.split("|")]
        primero = partes[0].lower() if partes else ""
        if clave == "personaje":
            continue
        if clave == "color":
            cfg["color"] = valor
        elif clave == "estilo":
            cfg["estilo"] = valor.lower()
        elif clave == "paleta":
            cfg["paleta"] = primero
        elif clave in ("dia", "día", "capitulo", "capítulo"):
            cfg["dia"] = valor
        elif clave in ("animacion", "animación"):      # preset de entrada de objetos y titulos
            cfg["animacion"] = primero
        elif clave in ("transicion", "transición"):     # transicion por defecto entre fondos
            cfg["transicion"] = primero
        elif clave == "formato":
            cfg["formato"] = formato_def(valor)
        elif clave == "fondo_ia":        # "fondo_ia: no" -> el motor dibuja los fondos de siempre
            cfg["fondo_ia"] = primero not in ("no", "0", "false", "off")
        elif clave in ("parallax", "paralaje"):          # capas del fondo con profundidad
            cfg["parallax"] = primero not in ("no", "0", "false", "off")
        elif clave in ("planos_emocion", "planos_emoción"):   # plano medio en emociones fuertes
            cfg["planos_emocion"] = primero not in ("no", "0", "false", "off")
        elif clave in ("subtitulos", "subtítulos"):
            cfg["subtitulos"] = primero in ("si", "sí", "s", "on", "true", "1")
        elif clave in ("subtitulos_estilo", "subtítulos_estilo", "estilo_subtitulos"):
            cfg["subtitulos_estilo"] = primero or "redes"    # tiktok | redes | caja | grande
        elif clave == "ritmo":
            cfg["ritmo"] = primero
        elif clave in ("duracion_minima", "duración_mínima"):   # "duracion_minima: 12" para reels cortos
            try:
                cfg["duracion_minima"] = float(primero.replace(",", "."))
            except ValueError:
                pass
        elif clave == "fondo":                                   # "fondo: mar" o "fondo: mar | barrido"
            if iniciado:
                agregar({"tipo": "fondo", "texto": primero,
                         "transicion": partes[1].lower() if len(partes) > 1 and partes[1] else "fundido"})
            else:
                cfg["fondo"] = primero
        elif clave == "pausa":                                   # silencio dramatico: "pausa: 0.6"
            try:
                agregar({"tipo": "pausa", "dur": float(valor.replace(",", "."))})
            except ValueError:
                pass
        elif clave == "plano":                                   # "plano: Perseo | cerrado" o "plano: general"
            if primero in nombres:
                agregar({"tipo": "plano", "quien": nombres[primero],
                         "plano": partes[1].lower() if len(partes) > 1 else "medio"})
            else:
                agregar({"tipo": "plano", "plano": primero or "general"})
        elif clave == "pose":                                    # "pose: Perseo | ataque | frase"
            if primero in nombres:
                agregar({"tipo": "pose", "quien": nombres[primero],
                         "pose": partes[1].lower() if len(partes) > 1 else "neutra",
                         "texto": "|".join(partes[2:]).strip()})
        elif clave == "musica":                                  # "musica: tema.mp3 | 0.18"
            cfg["musica"] = partes[0]
            try:
                cfg["musica_vol"] = float(partes[1].replace(",", ".")) if len(partes) > 1 and partes[1] else 0.18
            except ValueError:
                cfg["musica_vol"] = 0.18
        elif clave == "titulo":
            agregar({"tipo": "titulo", "texto": valor})
        elif clave in nombres:                                   # "Perseo: texto"
            agregar({"tipo": "habla", "quien": nombres[clave], "texto": valor})
        elif _EMO_RE.match(clave) and _EMO_RE.match(clave).group(1).strip() in nombres:
            m = _EMO_RE.match(clave)                             # "Perseo (miedo): texto"
            agregar({"tipo": "habla", "quien": nombres[m.group(1).strip()],
                     "emocion": m.group(2), "texto": valor})
        elif clave in ("emocion", "emoción"):                    # "emocion: Perseo | enojado | texto"
            if primero in nombres:
                agregar({"tipo": "emocion", "quien": nombres[primero],
                         "emocion": partes[1].lower() if len(partes) > 1 else "sorpresa",
                         "texto": "|".join(partes[2:]).strip()})
        elif clave == "dice":
            if len(partes) > 1 and primero in nombres:
                agregar({"tipo": "habla", "quien": nombres[primero], "texto": "|".join(partes[1:]).strip()})
            else:
                agregar({"tipo": "dice", "texto": valor})
        elif clave == "narra":
            agregar({"tipo": "narra", "texto": valor})
        elif clave == "impacto":                               # "impacto: ¡ZAS! | Perseo" (sin voz)
            paso = {"tipo": "impacto", "sfx": partes[0] or "¡PUM!"}
            if len(partes) > 1 and partes[1].lower() in nombres:
                paso["quien"] = nombres[partes[1].lower()]
            agregar(paso)
        elif clave == "poder":                                 # "poder: Perseo | frase"
            if primero in nombres:
                agregar({"tipo": "poder", "quien": nombres[primero], "texto": "|".join(partes[1:]).strip()})
        elif clave in ("entra", "sale", "camina", "embiste"):
            if primero in nombres:
                agregar({"tipo": clave, "quien": nombres[primero],
                         "lado": partes[1].lower() if len(partes) > 1 else ""})
        elif clave in ("saluda", "petrifica", "salta", "sorpresa", "fin"):
            if primero in nombres:
                agregar({"tipo": clave, "quien": nombres[primero], "texto": "|".join(partes[1:]).strip()})
            else:
                agregar({"tipo": clave, "texto": valor})
        elif clave == "muestra":
            paso = {"tipo": "muestra", "objeto": partes[0],
                    "texto": partes[1] if len(partes) > 1 else ""}
            if len(partes) > 2 and partes[2].lower() in nombres:
                paso["quien"] = nombres[partes[2].lower()]
            agregar(paso)
        elif clave == "mueve":
            palabras = partes[0].split()
            if palabras:
                paso = {"tipo": "mueve", "objeto": palabras[0],
                        "efecto": palabras[1] if len(palabras) > 1 else "brillar",
                        "texto": partes[1] if len(partes) > 1 else ""}
                if len(partes) > 2 and partes[2].lower() in nombres:
                    paso["quien"] = nombres[partes[2].lower()]
                agregar(paso)
        elif clave == "imagen":                        # "imagen: fotos/papa-1.jpg | frase | Nombre"
            paso = {"tipo": "imagen", "archivo": partes[0],
                    "texto": partes[1] if len(partes) > 1 else ""}
            if len(partes) > 2 and partes[2].lower() in nombres:
                paso["quien"] = nombres[partes[2].lower()]
            agregar(paso)
        elif clave == "limpia":
            agregar({"tipo": "limpia"})
    return pasos, cfg


def duracion(ruta) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=noprint_wrappers=1:nokey=1", str(ruta)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def sintetizar(texto: str, destino: pathlib.Path, voz: str, rate: str = "+0%", pitch: str = "+0Hz"):
    """Genera el mp3 y devuelve (ok, error, palabras). 'palabras' son (texto, inicio, fin) en
    segundos dentro de ese mp3: es lo que permite sincronizar los subtitulos palabra por palabra."""
    palabras, frases = [], []
    tmp = pathlib.Path(str(destino) + ".part")
    try:
        import asyncio
        import edge_tts

        async def _generar():
            com = edge_tts.Communicate(texto, voz, rate=rate, pitch=pitch, boundary="WordBoundary")
            with open(tmp, "wb") as f:
                async for ch in com.stream():
                    if ch["type"] == "audio":
                        f.write(ch["data"])
                    elif ch["type"] in ("WordBoundary", "SentenceBoundary"):
                        t0 = ch["offset"] / 1e7
                        dato = (ch["text"], t0, (ch["offset"] + ch["duration"]) / 1e7)
                        (palabras if ch["type"] == "WordBoundary" else frases).append(dato)

        asyncio.run(_generar())
        if tmp.exists() and tmp.stat().st_size > 1000:
            tmp.replace(destino)
            return True, "", (palabras or frases)
        return False, "edge-tts no devolvio audio", []
    except Exception as e:
        # sin red o sin el paquete: se intenta por linea de comandos (sin tiempos de palabra)
        r = subprocess.run([sys.executable, "-m", "edge_tts", "--voice", voz, "--text", texto,
                            "--write-media", str(tmp)],
                           capture_output=True, text=True, timeout=180)
        ok = r.returncode == 0 and tmp.exists() and tmp.stat().st_size > 1000
        if ok:
            tmp.replace(destino)
            return True, "", []
        return False, str(e)[-300:], []


def mezclar_voces(video, voces: dict, tiempos: dict, destino):
    """Pone cada frase de voz en el momento exacto en que aparece su globo de dialogo."""
    entradas, filtros, etiquetas = ["-i", str(video)], [], []
    for k, (i, mp3) in enumerate(sorted(voces.items()), start=1):
        ms = int(float(tiempos.get(str(i), 0)) * 1000)
        entradas += ["-i", str(mp3)]
        filtros.append(f"[{k}:a]adelay={ms}:all=1[a{k}]")
        etiquetas.append(f"[a{k}]")
    filtros.append("".join(etiquetas) +
                   f"amix=inputs={len(etiquetas)}:normalize=0:dropout_transition=0,apad[out]")
    dv = duracion(video)
    r = subprocess.run(["ffmpeg", "-y", *entradas, "-filter_complex", ";".join(filtros),
                        "-map", "0:v", "-map", "[out]", "-t", f"{dv:.2f}",
                        "-c:v", "copy", "-c:a", "aac", str(destino)],
                       capture_output=True, text=True)
    return r.returncode == 0, r.stderr[-500:]


# ---------------- Efectos de sonido sintetizados (gratis, sin descargar nada) ----------------
SIN_SFX = os.getenv("SIN_SFX", "") == "1"
SFX_DEF = {   # nombre: (entradas lavfi, grafo de filtros)
    "whoosh":  (["anoisesrc=d=0.6:c=pink:a=0.5"],
                "[0]highpass=f=250,lowpass=f=6000,afade=t=in:d=0.2,afade=t=out:st=0.3:d=0.3,volume=1.4"),
    "impacto": (["sine=f=60:d=0.55", "anoisesrc=d=0.25:c=white:a=0.6"],
                "[0]afade=t=out:st=0.05:d=0.5,volume=1.6[a];[1]lowpass=f=1800,afade=t=out:d=0.25[b];"
                "[a][b]amix=inputs=2:normalize=0:duration=longest"),
    "magia":   (["aevalsrc=0.35*sin(2*PI*(300+500*t)*t):d=1.0"],
                "[0]afade=t=in:d=0.1,afade=t=out:st=0.6:d=0.4"),
    "ping":    (["sine=f=1400:d=0.18"], "[0]afade=t=out:st=0.02:d=0.16,volume=0.9"),
    "trueno":  (["anoisesrc=d=1.4:c=brown:a=0.9"],
                "[0]lowpass=f=450,afade=t=in:d=0.05,afade=t=out:st=0.3:d=1.1,volume=2.0"),
    "piedra":  (["anoisesrc=d=1.0:c=brown:a=0.7"],
                "[0]lowpass=f=900,tremolo=f=14:d=0.8,afade=t=in:d=0.1,afade=t=out:st=0.6:d=0.4,volume=1.6"),
}


def generar_sfx(tipo, trabajo):
    """Crea (una sola vez) el .wav de un efecto con filtros de FFmpeg. Devuelve la ruta o None."""
    if tipo not in SFX_DEF:
        return None
    destino = pathlib.Path(trabajo) / f"sfx_{tipo}.wav"
    if destino.exists():
        return destino
    entradas, grafo = SFX_DEF[tipo]
    cmd = ["ffmpeg", "-y"]
    for e in entradas:
        cmd += ["-f", "lavfi", "-i", e]
    cmd += ["-filter_complex", grafo + ",aformat=sample_rates=44100:channel_layouts=mono", str(destino)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return destino if (r.returncode == 0 and destino.exists()) else None


def mezclar_audio(video, voces, tiempos, efectos, musica, vol_musica, destino, trabajo):
    """Mezcla en un solo paso: voces (en el momento de cada globo), efectos (en el instante en
    que ocurren) y musica opcional que baja de volumen mientras alguien habla (ducking)."""
    entradas, filtros, partes = ["-i", str(video)], [], []
    cuenta = {"k": 0}

    def anadir(ruta, previo=()):
        entradas.extend([*previo, "-i", str(ruta)])
        cuenta["k"] += 1
        return cuenta["k"]

    etiq_voz = []
    for i, mp3 in sorted(voces.items()):
        n = anadir(mp3)
        ms = int(float(tiempos.get(str(i), 0)) * 1000)
        filtros.append(f"[{n}:a]adelay={ms}:all=1[v{n}]")
        etiq_voz.append(f"[v{n}]")
    etiq_fx = []
    for e in efectos:
        ruta = generar_sfx(e["tipo"], trabajo)
        if ruta is None:
            continue
        n = anadir(ruta)
        ms = int(float(e["t"]) * 1000)
        filtros.append(f"[{n}:a]adelay={ms}:all=1,volume=0.7[f{n}]")
        etiq_fx.append(f"[f{n}]")
    if etiq_voz:
        filtros.append("".join(etiq_voz) + f"amix=inputs={len(etiq_voz)}:normalize=0:dropout_transition=0[voz]")
    if etiq_fx:
        filtros.append("".join(etiq_fx) + f"amix=inputs={len(etiq_fx)}:normalize=0:dropout_transition=0[fx]")
        partes.append("[fx]")
    if musica:
        n = anadir(musica, previo=["-stream_loop", "-1"])
        filtros.append(f"[{n}:a]volume={vol_musica},afade=t=in:d=1.0[mus0]")
        if etiq_voz:      # ducking: la musica baja cuando suena la voz
            filtros.append("[voz]asplit=2[voz_a][voz_b]")
            filtros.append("[mus0][voz_b]sidechaincompress=threshold=0.05:ratio=8:attack=10:release=400[mus]")
            partes = ["[voz_a]"] + partes + ["[mus]"]
        else:
            partes.append("[mus0]")
    elif etiq_voz:
        partes = ["[voz]"] + partes
    if not partes:
        return False, "no hay audio para mezclar"
    dv = duracion(video)
    if len(partes) == 1:
        filtros.append(f"{partes[0]}apad[mezcla]")
    else:
        filtros.append("".join(partes) + f"amix=inputs={len(partes)}:normalize=0:dropout_transition=0,apad[mezcla]")
    # Niveles: -14 LUFS (lo que piden las redes) y limitador para que no sature con voz + efectos.
    filtros.append("[mezcla]loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=level_in=1:level_out=1:limit=0.95[out]")
    r = subprocess.run(["ffmpeg", "-y", *entradas, "-filter_complex", ";".join(filtros),
                        "-map", "0:v", "-map", "[out]", "-t", f"{dv:.2f}",
                        "-c:v", "copy", "-c:a", "aac", "-ar", "48000", "-b:a", "192k", str(destino)],
                       capture_output=True, text=True)
    return r.returncode == 0, r.stderr[-600:]


def lineas_subtitulos(palabras, tiempos, max_palabras=4, max_chars=20):
    """Agrupa las palabras de cada frase en renglones cortos con su tiempo absoluto en el video."""
    out = []
    for i in sorted(palabras):
        base = float(tiempos.get(str(i), 0.0))
        grupo = []
        for w, t0, t1 in palabras[i]:
            w = (w or "").strip()
            if not w:
                continue
            grupo.append((w, base + float(t0), base + float(t1)))
            texto = " ".join(g[0] for g in grupo)
            if len(grupo) >= max_palabras or len(texto) >= max_chars:
                out.append(grupo)
                grupo = []
        if grupo:
            out.append(grupo)
    return out


def _ass_tiempo(t) -> str:
    t = max(0.0, float(t))
    return f"{int(t // 3600):d}:{int((t % 3600) // 60):02d}:{t % 60:05.2f}"


# estilos de subtitulo: (fuente, factor de tamano, borde, caja opaca, ajuste de margen)
SUB_ESTILOS = {
    "redes":  ("Arial Black", 0.052, 1, 0, 0.0),      # contorno negro, el de siempre
    "caja":   ("Arial", 0.048, 0, 1, 0.01),           # texto blanco sobre caja negra
    "grande": ("Arial Black", 0.070, 1, 0, 0.02),     # grande, para vertical
    # 'tiktok': 3 palabras grandes en el tercio inferior. Antes iba al 30 % extra (62 % del
    # alto) y caia justo sobre los objetos y los cuerpos; al 13 % queda debajo de todo eso.
    "tiktok": ("Arial Black", 0.095, 1, 0, 0.13),
}
TIKTOK = ("tiktok", "redes_tiktok")
# pop al entrar cada cartel: arranca 118 % y baja a su tamano en 90 ms
POP_TIKTOK = "{\\fscx118\\fscy118\\t(0,90,\\fscx100\\fscy100)}"


def escribir_ass(lineas, destino, ancho, alto, estilo="redes"):
    """Subtitulos quemados.
    'tiktok': 3 palabras por pantalla, grandes, en el centro bajo (lejos de la interfaz de la
    app) y con un pop al entrar, como los edits de redes.
    'redes': contorno con la palabra que suena en amarillo. 'caja': fondo negro. 'grande'."""
    clave = str(estilo).lower()
    fuente, factor, borde, caja, extra = SUB_ESTILOS.get(clave, SUB_ESTILOS["redes"])
    tiktok = clave in TIKTOK
    # el tamano se limita por el ANCHO: en vertical una linea larga se salia del cuadro
    fs = max(14, int(min(alto * factor, ancho * (0.105 if tiktok else 0.062))))
    margen = max(10, int(alto * (0.075 + extra)))
    ml = max(10, int(ancho * 0.07))
    cab = ("[Script Info]\nScriptType: v4.00+\n"
           f"PlayResX: {ancho}\nPlayResY: {alto}\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n"
           "[V4+ Styles]\n"
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
           "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
           "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
           f"Style: Redes,{fuente},{fs},&H00FFFFFF,&H0000E6FF,&H00000000,"
           f"{'&H00000000' if caja else '&H80000000'},"
           f"-1,0,0,0,100,100,0,0,{3 if caja else borde},{max(3, fs // 18) if not caja else 0},0,2,"
           f"{ml},{ml},{margen},1\n\n"
           "[Events]\n"
           "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    eventos = []
    for idx, grupo in enumerate(lineas):
        if tiktok:                    # un cartel por grupo: cambia entero, sin karaoke
            ini = max(0.0, grupo[0][1] - 0.04)
            fin = grupo[-1][2] + 0.18
            if idx + 1 < len(lineas):        # nunca dos carteles encimados en pantalla
                fin = min(fin, lineas[idx + 1][0][1] - 0.03)
            fin = max(ini + 0.12, fin)
            texto = " ".join(w for w, _, _ in grupo)
            # si el cartel es largo se achica SOLO ese cartel (nunca se corta en el borde)
            tam = fs
            if len(texto) > 6:
                tam = max(16, min(fs, int((ancho * 0.90) / (len(texto) * 0.66))))
            etiqueta = POP_TIKTOK if tam == fs else f"{{\\fs{tam}}}" + POP_TIKTOK
            eventos.append(f"Dialogue: 0,{_ass_tiempo(ini)},{_ass_tiempo(fin)},Redes,,0,0,0,,"
                           f"{etiqueta}{texto}")
            continue
        for k, (_, t0, _) in enumerate(grupo):
            ini = max(0.0, t0 - 0.05)
            fin = grupo[k + 1][1] if k + 1 < len(grupo) else grupo[-1][2] + 0.35
            if fin <= ini:
                fin = ini + 0.25
            partes = []
            for j, (pw, _, _) in enumerate(grupo):
                if j == k:
                    partes.append("{\\c&H00E6FF&\\fscx108\\fscy108}" + pw +
                                  "{\\c&HFFFFFF&\\fscx100\\fscy100}")
                else:
                    partes.append(pw)
            eventos.append(f"Dialogue: 0,{_ass_tiempo(ini)},{_ass_tiempo(fin)},Redes,,0,0,0,,{' '.join(partes)}")
    destino.write_text(cab + "\n".join(eventos) + "\n", encoding="utf-8")
    return destino


def quemar_subtitulos(video, destino):
    """Quema 'subtitulos.ass' (que debe estar en la carpeta de trabajo) sobre el video."""
    # Rutas absolutas: ffmpeg corre con cwd en la carpeta de salida y una ruta relativa
    # (salidas/x.mp4) terminaria buscandose dentro de 'salidas' otra vez.
    video, destino = pathlib.Path(video).resolve(), pathlib.Path(destino).resolve()
    r = subprocess.run(["ffmpeg", "-y", "-i", str(video), "-vf", "subtitles=subtitulos.ass",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                        "-pix_fmt", "yuv420p", "-c:a", "copy", str(destino)],
                       capture_output=True, text=True, cwd=str(pathlib.Path(destino).parent))
    return r.returncode == 0, r.stderr[-600:]


def escribir_srt(lineas, destino):
    """Version .srt de los subtitulos, para subir aparte a la plataforma."""
    def t_srt(t):
        t = max(0.0, float(t))
        ms = int(round((t - int(t)) * 1000))
        return f"{int(t // 3600):02d}:{int((t % 3600) // 60):02d}:{int(t % 60):02d},{ms:03d}"

    bloques, anterior = [], -1.0
    for k, grupo in enumerate(lineas, start=1):
        ini = max(0.0, grupo[0][1] - 0.05, anterior + 0.05)   # sin solapamientos entre bloques
        fin = max(ini + 0.4, grupo[-1][2] + 0.3)
        texto = " ".join(w for w, _, _ in grupo)
        bloques.append(f"{k}\n{t_srt(ini)} --> {t_srt(fin)}\n{texto}\n")
        anterior = fin
    pathlib.Path(destino).write_text("\n".join(bloques), encoding="utf-8")
    return destino


def portada(video, destino, segundo=None):
    """Saca un fotograma como portada (thumbnail) del video."""
    dur = duracion(video)
    ss = min(2.0, dur / 3) if segundo is None else max(0.0, min(float(segundo), max(0.0, dur - 0.2)))
    r = subprocess.run(["ffmpeg", "-y", "-ss", f"{ss:.2f}", "-i", str(video), "-frames:v", "1",
                        "-q:v", "3", str(destino)], capture_output=True, text=True)
    return destino if (r.returncode == 0 and pathlib.Path(destino).exists()) else None


def hoja_contactos(video, destino, cada=3.0, columnas=4, alto=320):
    """Grilla de fotogramas cada 'cada' segundos: se revisa el video entero de un vistazo."""
    import math
    dur = duracion(video)
    if dur <= 0:
        return None
    filas = max(1, math.ceil((dur / cada) / columnas))
    r = subprocess.run(["ffmpeg", "-y", "-i", str(video), "-vf",
                        f"fps=1/{cada},scale=-2:{alto},tile={columnas}x{filas}:padding=6:margin=6",
                        "-frames:v", "1", "-q:v", "3", str(destino)],
                       capture_output=True, text=True)
    return destino if (r.returncode == 0 and pathlib.Path(destino).exists()) else None


def crear_animacion(ruta_guion, base, trabajo, salidas, con_voz=True, calidad="m",
                    voz="es-AR-ElenaNeural", formato=None, nombre_salida=None, extras=True,
                    parallax=None, planos_emocion=None, subtitulos_estilo=None, paleta=None):
    base, trabajo, salidas = (pathlib.Path(p).resolve() for p in (base, trabajo, salidas))
    pasos, cfg = parsear(pathlib.Path(ruta_guion).read_text(encoding="utf-8"))
    if formato:
        cfg["formato"] = formato_def(formato)
    cfg.setdefault("formato", "horizontal")
    cfg.setdefault("subtitulos", True)
    if parallax is not None:                 # opciones de la web, sin tocar el guion
        cfg["parallax"] = bool(parallax)
    if planos_emocion is not None:
        cfg["planos_emocion"] = bool(planos_emocion)
    if subtitulos_estilo:
        cfg["subtitulos_estilo"] = str(subtitulos_estilo).lower()
    if paleta:
        cfg["paleta"] = str(paleta).lower()
    ancho, alto, fps = resolucion(calidad, cfg["formato"])
    if not any(p["tipo"] != "titulo" for p in pasos):
        raise ValueError("El guion esta vacio o no tiene lineas validas (ej: 'dice: Hola').")
    trabajo.mkdir(exist_ok=True)
    salidas.mkdir(exist_ok=True)
    for f in trabajo.glob("voz_*.mp3"):
        f.unlink()

    voces, palabras = {}, {}
    elenco = cfg.get("elenco", [])
    voz_de = {d["nombre"]: d["voz"] for d in elenco}
    datos_de = {d["nombre"]: d for d in elenco}
    for i, p in enumerate(pasos):
        texto = p.get("texto", "")
        if p["tipo"] == "titulo":      # TikTok: el gancho tiene que entrar antes de 2 s
            p["seg"] = 1.6
            continue
        if p["tipo"] == "fondo" or not texto:
            p["seg"] = 1.2
            continue
        seg = max(1.8, len(texto.split()) * 0.4)
        if con_voz:
            mp3 = trabajo / f"voz_{i}.mp3"
            ritmo_txt, tono = cfg.get("ritmo", ""), ""
            if p["tipo"] == "narra":
                voz_p = voz
            else:
                quien = p.get("quien") or (elenco[0]["nombre"] if elenco else None)
                voz_p = voz_de.get(quien, voz)
                d = datos_de.get(quien, {})
                ritmo_txt = d.get("ritmo") or ritmo_txt
                tono = d.get("tono", "")
            ok, err, pal = sintetizar(texto, mp3, voz_p, _rate_tts(ritmo_txt), _pitch_tts(tono))
            if not ok and voz_p != voz:      # si esa voz falla, probamos con la voz por defecto
                ok, err, pal = sintetizar(texto, mp3, voz, _rate_tts(ritmo_txt), _pitch_tts(tono))
            if ok:
                seg = duracion(mp3) + 0.1
                voces[i] = mp3
                palabras[i] = pal
                if pal:      # tiempos de cada palabra: la escena los usa para mover la boca
                    p["palabras"] = [[w, round(float(a), 3), round(float(b), 3)] for w, a, b in pal]
            else:
                print("  No pude generar esta voz (la frase queda sin audio):", err.strip()[-150:])
        p["seg"] = seg

    # las fotos se guardan con ruta relativa al guion: manim corre con cwd en la carpeta de trabajo
    for p in pasos:
        if p.get("tipo") == "imagen" and p.get("archivo"):
            foto = pathlib.Path(p["archivo"])
            if not foto.is_absolute():
                foto = pathlib.Path(ruta_guion).resolve().parent / foto
            p["archivo"] = str(foto.resolve())

    # Fondos de anime con la IA gratis: si no hay internet o la IA falla, no pasa nada, la
    # escena dibuja el decorado de siempre y el video sale igual.
    cfg["fondos_ia"] = {}
    if cfg.get("fondo_ia", True):
        tipos = [cfg.get("fondo") or "cielo"] + [p.get("texto") for p in pasos if p["tipo"] == "fondo"]
        try:
            cfg["fondos_ia"] = fondos_ia(tipos, base, ancho, alto, cfg["formato"])
        except Exception as e:
            print("  Sin fondos de IA:", str(e)[-160:])

    (trabajo / "pasos.json").write_text(json.dumps({"cfg": cfg, "pasos": pasos}, ensure_ascii=False),
                                        encoding="utf-8")
    (trabajo / "escena_motor.py").write_text(
        "from escena_guion import EscenaGuion\n\nclass Escena(EscenaGuion):\n    pass\n",
        encoding="utf-8")
    for nombre in ("personaje.py", "escena_guion.py"):
        shutil.copy(base / nombre, trabajo / nombre)
    for f in ("tiempos.json", "efectos.json"):
        (trabajo / f).unlink(missing_ok=True)

    print(f"  Renderizando con Manim en {ancho}x{alto} ({cfg['formato']}, puede tardar unos minutos)...")
    r = subprocess.run(["manim", "-r", f"{ancho},{alto}", "--fps", str(fps),
                        "escena_motor.py", "Escena", "--media_dir", str(trabajo)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=7200, cwd=str(trabajo),
                       env={**os.environ, "PYTHONPATH": str(trabajo),
                            "PYTHONIOENCODING": "utf-8"})
    videos = glob.glob(str(trabajo / "videos" / "escena_motor" / "*" / "Escena.mp4"))
    if r.returncode != 0 or not videos:
        (trabajo / "ultimo_error.txt").write_text(r.stderr or r.stdout, encoding="utf-8")
        raise RuntimeError("Fallo el render de Manim:\n" + (r.stderr or r.stdout)[-1200:])
    video = max(videos, key=os.path.getmtime)

    if not nombre_salida:
        nombre_salida = f"animacion_{len(list(salidas.glob('animacion_*.mp4'))) + 1}.mp4"
    destino = salidas / nombre_salida
    tiempos = {}
    if (trabajo / "tiempos.json").exists():
        tiempos = json.loads((trabajo / "tiempos.json").read_text(encoding="utf-8"))
    efectos = []
    if not SIN_SFX and (trabajo / "efectos.json").exists():
        efectos = json.loads((trabajo / "efectos.json").read_text(encoding="utf-8"))
    musica = None
    if cfg.get("musica"):
        for cand in (pathlib.Path(cfg["musica"]), base / "musica" / cfg["musica"], base / cfg["musica"]):
            if cand.exists():
                musica = cand
                break
        else:
            print(f"  No encuentro la musica '{cfg['musica']}' (ponela en la carpeta 'musica'); sigo sin musica.")
    final = None
    if voces or efectos or musica:
        ok, err = mezclar_audio(video, voces, tiempos, efectos, musica, cfg.get("musica_vol", 0.18),
                                destino, trabajo)
        if ok:
            final = destino
        else:
            print("  No pude mezclar el audio, dejo el video sin sonido:", err[-300:])
    if final is None:
        shutil.copy(video, destino)
        final = destino
    lineas = []
    if cfg.get("subtitulos") and voces:
        # en vertical (TikTok/Reels/Shorts) el look por defecto es el de redes
        estilo_sub = str(cfg.get("subtitulos_estilo") or
                         ("tiktok" if cfg.get("formato") == "vertical" else "redes")).lower()
        lineas = lineas_subtitulos(palabras, tiempos, *((3, 14) if estilo_sub in TIKTOK else (4, 20)))
        if lineas:
            escribir_ass(lineas, trabajo / "subtitulos.ass", ancho, alto, estilo_sub)
            tmp = trabajo / "con_subtitulos.mp4"
            ok, err = quemar_subtitulos(final, tmp)
            if ok:
                shutil.move(str(tmp), str(destino))
            else:
                print("  No pude quemar los subtitulos:", err[-300:])
    if extras:
        try:
            if lineas:
                escribir_srt(lineas, destino.with_suffix(".srt"))
            portada(destino, destino.with_name(destino.stem + "_portada.jpg"))
            hoja_contactos(destino, destino.with_name(destino.stem + "_hoja.jpg"))
        except Exception as e:
            print("  Sin .srt/portada/hoja:", str(e)[-160:])
    return destino
