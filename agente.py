"""Agente animador. Dos modos:
  1) Manim: idea -> codigo -> render -> (si falla, se corrige solo) -> tu puntaje -> memoria.
  2) Video con IA: idea -> guion de clips de 8 s con prompts (los generas en Flow/Gemini)
     -> unir clips con FFmpeg en un video de 30+ segundos.
"""
import os, re, sys, glob, shutil, sqlite3, subprocess, pathlib
from dotenv import load_dotenv
import json, urllib.error, urllib.request
import motor
import guionista
import investigar
import proyectos

load_dotenv()
BASE = pathlib.Path(__file__).parent
TRABAJO, SALIDAS = BASE / "trabajo", BASE / "salidas"
TRABAJO.mkdir(exist_ok=True); SALIDAS.mkdir(exist_ok=True)

# IA OPCIONAL. Por defecto el agente trabaja SIN IA: el guionista local arma los guiones
# y Manim dibuja. No pide tokens, ni key, ni internet.
# Si querés que la historia la escriba un modelo, el proyecto ya viene con Pollinations:
# gratis, sin cuenta, sin tarjeta y sin key. También sirven deepseek (con key y pago),
# gemini, ollama (local, sin internet) o anthropic.
PROVEEDOR = os.getenv("PROVEEDOR", "pollinations").lower()
cliente, MODELO, IA_DISPONIBLE, IA_ERROR = None, "", False, ""
DEEPSEEK_KEY = ""
DEEPSEEK_URL = os.getenv("DEEPSEEK_URL", "https://api.deepseek.com/chat/completions")
# API gratuita y anonima, compatible con OpenAI (una peticion por vez, 45 s de espera).
POLLINATIONS_URL = os.getenv("POLLINATIONS_URL", "https://text.pollinations.ai/v1/chat/completions")
MODELOS = []

if PROVEEDOR == "gemini":
    try:
        from google import genai
        from google.genai import types
        MODELO = os.getenv("MODELO", "gemini-3.8-flash")
        # Modelos gratuitos de respaldo: si uno esta saturado, se prueba el siguiente.
        _respaldo = "gemini-3.8-flash,gemini-3.7-flash,gemini-3.6-flash,gemini-3.5-flash," \
                    "gemini-3.5-flash-lite,gemini-3.1-flash-lite"
        for _m in [MODELO] + os.getenv("MODELOS", _respaldo).split(","):
            _m = _m.strip()
            if _m and _m not in MODELOS:
                MODELOS.append(_m)
        try:  # timeout de 90 s y sin reintentos internos (el agente reintenta por su cuenta)
            _opc = types.HttpOptions(timeout=90_000,
                                     retry_options=types.HttpRetryOptions(attempts=1))
        except Exception:
            _opc = types.HttpOptions(timeout=90_000)
        cliente = genai.Client(api_key=os.getenv("GEMINI_API_KEY"), http_options=_opc)
        IA_DISPONIBLE = os.getenv("GEMINI_API_KEY", "") not in ("", "pone_tu_key_aca")
        if not IA_DISPONIBLE:
            IA_ERROR = "falta GEMINI_API_KEY en el .env"
    except Exception as e:
        IA_ERROR = str(e)[-200:]
elif PROVEEDOR == "deepseek":
    # DeepSeek: API compatible con OpenAI, sin dependencias (se llama con urllib).
    DEEPSEEK_KEY = (os.getenv("DEEPSEEK_API_KEY") or os.getenv("DEEPSEEK_KEY") or "").strip()
    MODELO = (os.getenv("MODELO") or "deepseek-flash").strip()
    if not MODELO.startswith("deepseek"):        # el .env de Gemini deja su propio MODELO
        MODELO = "deepseek-flash"
    _respaldo = os.getenv("MODELOS", "deepseek-flash,deepseek-v4-pro")
    for _m in [MODELO] + _respaldo.split(","):
        _m = _m.strip()
        if _m.startswith("deepseek") and _m not in MODELOS:
            MODELOS.append(_m)
    IA_DISPONIBLE = DEEPSEEK_KEY not in ("", "pone_tu_key_aca", "tu_key")
    if not IA_DISPONIBLE:
        IA_ERROR = "falta DEEPSEEK_API_KEY en el .env"
elif PROVEEDOR in ("pollinations", "gratis", "free"):
    # IA gratis de verdad: no pide cuenta, ni key, ni tarjeta. Responde en el formato de
    # OpenAI. El servicio atiende las peticiones anonimas de a una y con 45 s entre medio,
    # pero el agente pide UN guion por video, asi que alcanza sin problema.
    PROVEEDOR = "pollinations"
    MODELO = (os.getenv("MODELO") or "openai-fast").strip()
    if not MODELO or MODELO.lower().startswith(("gemini", "deepseek", "claude")):
        MODELO = "openai-fast"                # el .env de otro proveedor deja su MODELO
    for _m in [MODELO] + os.getenv("MODELOS", "openai-fast,openai").split(","):
        _m = _m.strip()
        if _m and _m not in MODELOS:
            MODELOS.append(_m)
    IA_DISPONIBLE = True                      # sin key: si no hay internet, cae al guionista local
elif PROVEEDOR == "ollama":
    # Modelo local con Ollama (ollama.com): gratis, sin cupo y sin internet.
    MODELO = os.getenv("MODELO", "qwen2.5-coder:7b")
    MODELOS = [MODELO]
    IA_DISPONIBLE = True
elif PROVEEDOR == "anthropic":
    try:
        import anthropic
        MODELO = os.getenv("MODELO", "claude-sonnet-5-5")
        MODELOS = [MODELO]
        cliente = anthropic.Anthropic()  # lee ANTHROPIC_API_KEY del entorno
        IA_DISPONIBLE = True
    except Exception as e:
        IA_ERROR = str(e)[-200:]
else:
    PROVEEDOR = "local"

db = sqlite3.connect(BASE / "memoria.db")
db.execute("""CREATE TABLE IF NOT EXISTS proyectos(
    id INTEGER PRIMARY KEY, idea TEXT, codigo TEXT, video TEXT, puntaje INT)""")

db.execute("""CREATE TABLE IF NOT EXISTS guiones(
    id INTEGER PRIMARY KEY, idea TEXT, guion TEXT, archivo TEXT, puntaje INT)""")

SISTEMA = """Sos un animador de caricaturas experto en Manim Community Edition (Python).
Tu unico trabajo: escribir UNA escena que explique la idea con una caricatura de buen
diseno de animacion. Devolve SOLO el codigo Python dentro de un bloque ```python.

HERRAMIENTAS (ya existen, importalas arriba con `from manim import *` y `from personaje import *`):
- Personaje(color_piel=PALETA["piel"], color_ropa=PALETA["ropa"]): personaje de caricatura.
  Metodos (todos reciben self como `escena`):
    p.aparecer(self)            entra con rebote (despues de p.move_to(...))
    p.parpadear(self)           parpadeo (usalo cada 3-4 s para que parezca vivo)
    p.hablar(self, segundos)    mueve la boca mientras habla
    p.expresion(self, "feliz"|"abierta"|"sorpresa"|"triste")
    p.mirar(self, RIGHT|LEFT|UP|DOWN)
    p.caminar_a(self, punto, segundos)
    p.saltar(self, altura)      salto con squash & stretch
- globo(texto, junto_a=p, lado=UP): globo de dialogo. Maximo 35 caracteres por linea, usa \n.
  Se muestra con self.play(FadeIn(g, scale=0.8)) y se quita con FadeOut.
- fondo(self): fondo de caricatura (cielo, sol, nubes, suelo). Llamalo primero.
- PALETA (piel, ropa, acento, verde, cielo, suelo, oscuro) y GROSOR (contorno).

PRINCIPIOS DE ANIMACION (obligatorios):
- Easing: nada de movimientos lineales. Usa rate_func=smooth, ease_out_back o ease_in_out_sine
  para elegancia, y ease_out_bounce para efectos graciosos. Cada animacion dura 0.5 a 3 s.
- Anticipacion y remate: antes de un movimiento grande, un gesto previo; al terminar, un
  parpadeo, una expresion o un salto chico (nunca dejes al personaje congelado).
- Escalonado: varios objetos entran con LaggedStart(..., lag_ratio=0.2), no todos juntos.
- Texto: Write() para texto, Create() para formas, FadeIn(shift=UP*0.3) para entradas suaves.
- Cada idea de la explicacion se muestra con una FORMA dibujada (flechas, circulos, planetas,
  objetos hechos con formas simples), no solo con texto.
- Un solo personaje principal, siempre el mismo, y paleta limitada a PALETA.
- Todo dentro del cuadro: nada de objetos fuera de pantalla ni superpuestos al globo.

REGLAS TECNICAS:
- Una sola clase llamada Escena(Scene). Texto en espanol con Text (nunca MathTex ni Tex).
- No uses archivos externos ni imagenes. No uses nada que no este en esta lista o en Manim CE.
- DURACION: entre 35 y 45 segundos (NUNCA menos de 30). Armalo en 6 a 8 partes de unos
  5 segundos: intro, 4-5 pasos de la explicacion, resumen y cierre.
- Siempre termina con self.wait(2)."""

SISTEMA_PLAN = """Sos director de animacion de caricaturas explicativas (35-45 segundos).
Escribi un PLAN corto (maximo 12 lineas) para la idea del usuario, en espanol:
- Personaje: nombre y personalidad en una linea.
- 6 a 8 partes, cada una con: segundos, lo que se ve dibujado, que dice el personaje
  (maximo 12 palabras), la emocion y un gag o detalle de animacion (rebote, salto, parpadeo,
  sorpresa). Cada parte avanza la explicacion y la ultima la resume."""

import time

_idx = 0  # modelo actual dentro de MODELOS

def llm(prompt: str, sistema: str = SISTEMA, intentos: int = 14) -> str:
    """Llama al modelo, SOLO si hay IA configurada. Si esta saturado, prueba el siguiente."""
    global _idx
    if not IA_DISPONIBLE:
        raise RuntimeError(f"No hay IA configurada (PROVEEDOR={PROVEEDOR}). "
                           "El agente funciona sin IA con guionista.py.")
    for i in range(intentos):
        modelo = MODELOS[_idx % len(MODELOS)]
        try:
            return _llm(prompt, sistema, modelo)
        except Exception as e:
            msg = str(e)
            reintentable = any(c in msg for c in (
                "503", "429", "404", "UNAVAILABLE", "RESOURCE_EXHAUSTED", "NOT_FOUND",
                "overloaded", "timed out", "Timeout", "timeout", "DEADLINE"))
            if not reintentable or i == intentos - 1:
                raise
            _idx += 1
            if len(MODELOS) > 1:
                nuevo = MODELOS[_idx % len(MODELOS)]
                print(f"  {modelo} no respondio (saturado o sin cupo). Pruebo con {nuevo}...")
            if _idx % len(MODELOS) == 0:
                print("  Todos los modelos ocupados, espero 30 s y sigo...")
                time.sleep(30)
            elif len(MODELOS) == 1:
                print("  Reintento en 20 s...")
                time.sleep(20)

def _chat_openai(url, key, modelo, prompt, sistema, nombre):
    """POST /chat/completions, el formato de OpenAI. Sirve para DeepSeek, Pollinations y
    cualquier servicio compatible: solo cambian la URL y la key."""
    pedido = {"model": modelo, "stream": False, "temperature": 0.8, "max_tokens": 4000,
              "messages": [{"role": "system", "content": sistema},
                           {"role": "user", "content": prompt}]}
    if "deepseek" in url:            # respuestas directas: mas baratas y alcanza para un guion
        pedido["thinking"] = {"type": "disabled"}
    cuerpo = json.dumps(pedido, ensure_ascii=False).encode("utf-8")
    cabeceras = {"Content-Type": "application/json", "Accept": "application/json"}
    if key:
        cabeceras["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(url, data=cuerpo, headers=cabeceras)
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            datos = json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        detalle = e.read().decode("utf-8", "replace")[-300:]
        if e.code == 402:            # Pollinations: cupo anonimo agotado, hay que esperar
            raise RuntimeError(f"{nombre} sin cupo por ahora (402): {detalle}")
        raise RuntimeError(f"{nombre} respondio {e.code}: {detalle}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"no pude conectar con {nombre}: {e.reason}")
    texto = ((datos.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    if not texto.strip():
        raise RuntimeError(f"{nombre} respondio vacio")
    return texto


def _deepseek(prompt: str, sistema: str, modelo: str) -> str:
    return _chat_openai(DEEPSEEK_URL, DEEPSEEK_KEY, modelo, prompt, sistema, "DeepSeek")


def _pollinations(prompt: str, sistema: str, modelo: str) -> str:
    """Gratis y sin key: peticiones anonimas, de a una y con 45 s de espera entre medio."""
    return _chat_openai(POLLINATIONS_URL, "", modelo, prompt, sistema, "Pollinations")


def _llm(prompt: str, sistema: str, modelo: str) -> str:
    if PROVEEDOR == "deepseek":
        return _deepseek(prompt, sistema, modelo)
    if PROVEEDOR == "pollinations":
        return _pollinations(prompt, sistema, modelo)
    if PROVEEDOR == "ollama":
        cuerpo = json.dumps({"model": modelo, "stream": False, "messages": [
            {"role": "system", "content": sistema},
            {"role": "user", "content": prompt}]}).encode("utf-8")
        req = urllib.request.Request("http://localhost:11434/api/chat", data=cuerpo,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=1800) as resp:
            return json.loads(resp.read().decode("utf-8"))["message"]["content"]
    if PROVEEDOR == "gemini":
        r = cliente.models.generate_content(
            model=modelo, contents=prompt,
            config=types.GenerateContentConfig(system_instruction=sistema))
        return r.text
    r = cliente.messages.create(
        model=modelo, max_tokens=4000, system=sistema,
        messages=[{"role": "user", "content": prompt}])
    return r.content[0].text

def extraer_codigo(texto: str) -> str:
    m = re.search(r"```python\n(.*?)```", texto, re.S)
    return (m.group(1) if m else texto).strip()

def ejemplos_que_te_gustaron(n=2) -> str:
    filas = db.execute("SELECT idea, codigo FROM proyectos WHERE puntaje=1 "
                       "ORDER BY id DESC LIMIT ?", (n,)).fetchall()
    if not filas:
        return ""
    txt = "\nEjemplos de animaciones que al usuario le gustaron (imitá el estilo):\n"
    for idea, codigo in filas:
        txt += f"\n# Idea: {idea}\n{codigo}\n"
    return txt

CALIDAD = os.getenv("CALIDAD", "m")  # l = rapido (480p30), m = bueno (720p30), h = 1080p60

def renderizar(codigo: str):
    archivo = TRABAJO / "escena.py"
    archivo.write_text(codigo, encoding="utf-8")
    shutil.copy(BASE / "personaje.py", TRABAJO / "personaje.py")
    entorno = {**os.environ, "PYTHONPATH": str(TRABAJO)}
    r = subprocess.run(
        ["manim", f"-q{CALIDAD}", "escena.py", "Escena", "--media_dir", str(TRABAJO)],
        capture_output=True, text=True, timeout=1200, cwd=str(TRABAJO), env=entorno)
    if r.returncode != 0:
        return None, (r.stderr or r.stdout)[-1500:]
    videos = glob.glob(str(TRABAJO / "videos" / "escena" / "*" / "Escena.mp4"))
    return (videos[0], "") if videos else (None, "No se encontro el mp4 generado")

MIN_SEG = 30

def duracion(video: str) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", video],
        capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0

PLAN_ACTUAL = ""

def crear(idea: str, comentario: str = "", codigo_previo: str = "", intentos: int = 5):
    global PLAN_ACTUAL
    plan = ""
    if not codigo_previo:
        print("  Armando el plan de animacion...")
        plan = llm(f"Idea: {idea}", SISTEMA_PLAN).strip()
        print("\n" + plan + "\n")
        PLAN_ACTUAL = plan
    prompt = f"Explicá con una caricatura animada: {idea}\n"
    if plan:
        prompt += f"\nPLAN a seguir:\n{plan}\n"
    prompt += ejemplos_que_te_gustaron()
    if comentario and codigo_previo:
        prompt += f"\nVersion anterior:\n{codigo_previo}\nCambios que pide el usuario: {comentario}"
    error, codigo, corto = "", "", None
    for i in range(1, intentos + 1):
        if error:
            prompt += f"\n\nTu codigo anterior:\n{codigo}\n\nProblema, corregilo:\n{error}"
        codigo = extraer_codigo(llm(prompt))
        print(f"  Intento {i}/{intentos}: renderizando...")
        video, error = renderizar(codigo)
        if not video:
            print("  Fallo, el agente lee el error y se corrige.")
            print("  --- error de Manim ---\n" + error[-700:] + "\n  ----------------------")
            (TRABAJO / "ultimo_error.txt").write_text(error, encoding="utf-8")
            continue
        seg = duracion(video)
        print(f"  Duracion: {seg:.1f} s")
        if seg >= MIN_SEG:
            return codigo, video
        corto = (codigo, video)
        error = (f"El video dura solo {seg:.0f} segundos y debe durar minimo {MIN_SEG}. "
                 "Agrega mas partes a la explicacion, animaciones mas lentas (run_time 3) "
                 "y self.wait(2) despues de cada texto, hasta llegar a 35-45 segundos.")
        print("  Muy corto, el agente lo alarga.")
    if corto:
        print(f"  Aviso: no llego a {MIN_SEG} s, te dejo la version mas larga que salio.")
        return corto
    raise RuntimeError("No logro renderizar:\n" + error)

def guardar(idea, codigo, video, puntaje):
    destino = SALIDAS / f"{db.execute('SELECT COUNT(*) FROM proyectos').fetchone()[0] + 1}.mp4"
    shutil.copy(video, destino)
    db.execute("INSERT INTO proyectos(idea,codigo,video,puntaje) VALUES(?,?,?,?)",
               (idea, codigo, str(destino), puntaje))
    db.commit()
    return destino

# ---------------- Voz en off (gratis, edge-tts) ----------------
VOZ = os.getenv("VOZ", "es-AR-ElenaNeural")   # otras: es-AR-TomasNeural, es-MX-DaliaNeural
SIN_VOZ = os.getenv("SIN_VOZ", "") == "1"      # SIN_VOZ=1 para dejar el video mudo

SISTEMA_NARRACION = """Sos narrador de videos explicativos para publico general.
Escribi la narracion en espanol rioplatense (con voseo), natural y amable.
Reglas: entre 85 y 105 palabras (unos 35-40 segundos hablado), una o dos frases por
cada parte del plan, sin titulos, sin numeros de lista, sin emojis y sin acotaciones
entre parentesis. Devolve solo el texto que se lee en voz alta."""

def sintetizar(texto: str, destino: pathlib.Path):
    r = subprocess.run(
        [sys.executable, "-m", "edge_tts", "--voice", VOZ, "--text", texto,
         "--write-media", str(destino)],
        capture_output=True, text=True, timeout=180)
    return (r.returncode == 0 and destino.exists()), (r.stderr or r.stdout)[-500:]

def mezclar(video: str, audio: str, destino: pathlib.Path):
    dv, da = duracion(video), duracion(audio)
    total = max(dv, da + 0.5)
    filtro = f"[0:v]tpad=stop_mode=clone:stop_duration={total - dv:.2f}[v]"
    r = subprocess.run(
        ["ffmpeg", "-y", "-i", video, "-i", audio, "-filter_complex", filtro,
         "-map", "[v]", "-map", "1:a", "-af", "apad", "-t", f"{total:.2f}",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(destino)],
        capture_output=True, text=True)
    return r.returncode == 0, r.stderr[-500:]

def agregar_voz(idea: str, video: str) -> str:
    """Escribe la narracion, la convierte en voz y la mezcla con el video."""
    if SIN_VOZ or not PLAN_ACTUAL:
        return video
    try:
        print("  Escribiendo la narracion...")
        texto = llm(f"Idea: {idea}\n\nPLAN:\n{PLAN_ACTUAL}", SISTEMA_NARRACION).strip()
        print("   " + texto.replace("\n", "\n   "))
        mp3 = TRABAJO / "voz.mp3"
        ok, err = sintetizar(texto, mp3)
        if not ok:
            print("  No pude generar la voz (el video queda sin audio):\n  " + err)
            return video
        destino = TRABAJO / "con_voz.mp4"
        ok, err = mezclar(video, str(mp3), destino)
        if not ok:
            print("  No pude mezclar el audio:\n  " + err)
            return video
        return str(destino)
    except Exception as e:
        print("  Sin voz por un error:", str(e)[-300:])
        return video

# ---------------- Modo 2: video con IA (guion de clips) ----------------
CLIP_SEG = 8
N_CLIPS = 5  # 5 x 8 s = 40 s (siempre supera los 30 s)

SISTEMA_GUION = f"""Sos guionista de videos explicativos con dibujos animados,
hechos con un generador de video con IA (clips de {CLIP_SEG} segundos).
Escribi un guion de EXACTAMENTE {N_CLIPS} clips, en este formato Markdown:

# Titulo del video
## Personaje y estilo
(Descripcion visual detallada del personaje y del estilo: colores, forma, ropa,
tipo de dibujo. Se reutiliza igual en todos los clips.)
## Clip 1 (0-{CLIP_SEG} s)
**Prompt:** (en ingles, 3 a 5 frases: copia ENTERA la descripcion del personaje,
describe la accion, el fondo y la camara. Termina con: "2D cartoon style, no text,
no letters, no subtitles".)
**Narracion (espanol):** (1 o 2 frases cortas para agregar como voz o subtitulo)
(...y asi hasta el Clip {N_CLIPS})

Reglas: cada clip continua la historia del anterior; el ultimo clip cierra con un
resumen. Un solo personaje y un solo estilo en todo el video. Sin texto dentro de
la imagen (los generadores de video escriben mal)."""

def ejemplos_guiones(n=1) -> str:
    filas = db.execute("SELECT idea, guion FROM guiones WHERE puntaje=1 "
                       "ORDER BY id DESC LIMIT ?", (n,)).fetchall()
    if not filas:
        return ""
    return "\nEjemplo de guion que le gusto al usuario (imita el estilo):\n" + \
           "\n".join(f"# Idea: {i}\n{g}" for i, g in filas)

def crear_guion(idea: str, comentario: str = "", guion_previo: str = "") -> str:
    prompt = f"Idea del video: {idea}\n{ejemplos_guiones()}"
    if comentario and guion_previo:
        prompt += f"\nGuion anterior:\n{guion_previo}\nCambios que pide el usuario: {comentario}"
    return llm(prompt, SISTEMA_GUION).strip()

def guardar_guion(idea, guion, puntaje):
    n = db.execute("SELECT COUNT(*) FROM guiones").fetchone()[0] + 1
    archivo = SALIDAS / f"guion_{n}.md"
    archivo.write_text(guion, encoding="utf-8")
    db.execute("INSERT INTO guiones(idea,guion,archivo,puntaje) VALUES(?,?,?,?)",
               (idea, guion, str(archivo), puntaje))
    db.commit()
    return archivo

def modo_guion():
    idea = input("\nQue querés explicar en el video? > ").strip()
    if not idea:
        return
    if not IA_DISPONIBLE:      # sin IA: el guion de clips se arma con la plantilla local
        guion = guionista.guion_clips(idea, n_clips=N_CLIPS, seg=CLIP_SEG)
        print("\n" + guion + "\n")
        archivo = guardar_guion(idea, guion, 1)
        print(f"  Guion guardado en {archivo}")
        print(f"  Ahora generá cada clip (de {CLIP_SEG} s) en Flow o en la app de Gemini con su Prompt,\n"
              "  guardalos en la carpeta 'clips' como 01.mp4, 02.mp4... y elegí la opcion 3 del menu.")
        return
    guion, comentario = "", ""
    while True:
        guion = crear_guion(idea, comentario, guion)
        print("\n" + guion + "\n")
        r = input("Te gusto? (s = si / n = no / o escribi que cambiar) > ").strip()
        if r.lower() == "s":
            archivo = guardar_guion(idea, guion, 1)
            print(f"\n  Guion guardado en {archivo}")
            print(f"  Ahora generá cada clip (de {CLIP_SEG} s) en Flow o en la app de Gemini con su Prompt,")
            print("  guardalos en la carpeta 'clips' como 01.mp4, 02.mp4... y elegí la opcion 3 del menu.")
            break
        if r.lower() == "n":
            guardar_guion(idea, guion, 0); break
        comentario = r

def unir_clips():
    carpeta = BASE / "clips"
    carpeta.mkdir(exist_ok=True)
    clips = sorted(carpeta.glob("*.mp4"))
    if not clips:
        print(f"\n  No hay clips. Pone tus .mp4 en {carpeta} (01.mp4, 02.mp4...) y volve a probar.")
        return
    lista = carpeta / "lista.txt"
    lista.write_text("".join(f"file '{c.name}'\n" for c in clips), encoding="utf-8")
    destino = SALIDAS / "video_final.mp4"
    r = subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lista),
         "-c:v", "libx264", "-c:a", "aac", "-pix_fmt", "yuv420p", str(destino)],
        capture_output=True, text=True)
    if r.returncode != 0:
        print("\n  FFmpeg fallo (los clips pueden tener distinta resolucion):\n", r.stderr[-800:])
        return
    seg = duracion(str(destino))
    print(f"\n  Listo: {destino}  ({len(clips)} clips, {seg:.1f} s)")
    if seg < MIN_SEG:
        print(f"  Aviso: dura menos de {MIN_SEG} s. Genera mas clips y volve a unir.")

# ---------------- Modo 1: Manim ----------------
def modo_manim():
    if not IA_DISPONIBLE:
        print("\n  Esta opcion usa IA y no hay ninguna configurada" +
              (f" ({IA_ERROR})." if IA_ERROR else "."))
        print("  Sigo con el motor propio, que hace el video completo sin tokens.")
        return modo_idea()
    while True:
        idea = input("\nQue querés explicar? (Enter para volver) > ").strip()
        if not idea:
            break
        codigo, video, comentario = "", None, ""
        while True:
            codigo, video = crear(idea, comentario, codigo)
            video = agregar_voz(idea, video)
            print(f"  Listo: {video}")
            r = input("Te gusto? (s = si / n = no / o escribi que cambiar) > ").strip()
            if r.lower() == "s":
                print("  Guardado:", guardar(idea, codigo, video, 1)); break
            if r.lower() == "n":
                guardar(idea, codigo, video, 0); break
            comentario = r  # pidio un cambio concreto: reintenta con ese feedback

# ---------------- Modo 4: motor propio (no depende de IA para animar) ----------------
GUIONES = BASE / "guiones"

SISTEMA_DSL = f"""Sos guionista de episodios animados con personajes de palitos (stickman).
Escribi un guion en este formato EXACTO, una instruccion por linea, sin explicaciones ni
bloques de codigo. Las lineas que empiezan con # son comentarios.

estilo: caricatura          (caricatura = cara simple y calida; tambien anime o palitos)
formato: vertical           (horizontal para YouTube, vertical para Reels/TikTok/Shorts, cuadrado)
subtitulos: si              (si: subtitulos sincronizados quemados, estilo redes; no: sin subtitulos)
ritmo: normal              (normal, rapido o lento: velocidad de la voz del narrador)
paleta: calida            (opcional: calida para arena/terracota; oscuro para yakuza/sumo; vacio = fria)
dia: DÍA 8/15             (opcional: rotulo fijo arriba, como en las referencias)
fondo: (uno de: {", ".join(motor.FONDOS)})
personaje: Nombre | tez | simbolo | lado | voz=elena | genero=mujer | pelo=castano | ritmo=rapido | tono=grave
   tez: clara, marron o negra. simbolo: SOLO el protagonista lleva uno (alas, casco, escudo o
   espada); los demas lo dejan vacio. lado: izquierda, centro o derecha. voces: elena, tomas, dalia, jorge.
   genero: mujer u hombre (la mujer lleva pelo largo, lazo y falda; el hombre pelo corto).
   pelo: negro, castano, rubio, rojo, gris, blanco, azul o rosa.
      ropa: griega (tunica, por defecto), moderna o ninguna. traje: blanco, azul, rojo, verde, naranja, violeta, amarillo, crema, terracota, oliva, carbon o vino. cuerpo=sumo para un luchador.
titulo: (titulo del episodio)
narra: (texto del narrador, sin globo)
Nombre: (frase que dice ese personaje)
Nombre (emocion): (frase con emocion; emociones: {", ".join(motor.EMOCIONES)})
emocion: Nombre | tipo | frase   (momento dramatico con zoom, solo 2 o 3 por episodio)
entra: Nombre | lado          sale: Nombre | lado          camina: Nombre | lado
saluda: Nombre                salta: Nombre | frase        sorpresa: Nombre | frase
petrifica: Nombre | frase
fondo: (cambia de escenario a mitad del episodio)
muestra: objeto | frase | Nombre          mueve: objeto efecto | frase | Nombre
limpia:
pausa: 0.6                      (silencio dramatico; usala antes de un golpe o una revelacion)
plano: Nombre | cerrado         (acerca el encuadre: medio, cerrado o rostro; 'plano: general' vuelve)
pose: Nombre | ataque | frase   (poses: guardia, ataque, victoria, susto, empuje, sumo, celebracion, senalar, neutra)
embiste: Nombre | lado          poder: Nombre | frase          impacto: ¡ZAS! | Nombre
fondo: lugar | barrido          (transiciones: fundido = tiempo, corte = accion, barrido = cambio de lugar)
fin: Nombre | frase final

Objetos: {", ".join(motor.OBJETOS)} (cualquier otro nombre se dibuja como una caja con ese texto).
Efectos: {", ".join(motor.EFECTOS)}.
Reglas: espanol claro; entre 14 y 22 lineas; cada frase de 8 a 22 palabras; maximo 3 personajes;
la cara de los personajes no lleva adornos; usa 'narra:' para el contexto y 'Nombre:' para dialogos;
usa 'limpia:' entre objetos; cerra con 'fin:'. Solo las lineas del guion."""

def extraer_dsl(texto: str) -> str:
    texto = re.sub(r"```\w*", "", texto)
    return "\n".join(l.strip() for l in texto.splitlines() if l.strip()).strip() + "\n"

def modo_motor():
    GUIONES.mkdir(exist_ok=True)
    archivos = sorted(GUIONES.glob("*.txt"))
    print("\n  Guiones en la carpeta 'guiones':")
    for n, a in enumerate(archivos, 1):
        print(f"   {n}) {a.name}")
    print("   n) Que la IA escriba un guion nuevo")
    op = input("Elegi una opcion > ").strip().lower()
    if op == "n":
        idea = input("Que querés explicar? > ").strip()
        if not idea:
            return
        formato = elegir_formato("horizontal")
        estilo = elegir_estilo("anime")
        datos = buscar_datos(idea)
        texto = escribir_guion(idea, formato, datos=datos, estilo=estilo)
        nombre = re.sub(r"\W+", "_", idea.lower()).strip("_")[:30] or "guion"
        ruta = GUIONES / f"{nombre}.txt"
        ruta.write_text(texto, encoding="utf-8")
        print("\n" + texto)
        print(f"  Guardado en {ruta}. Podés editarlo con el bloc de notas.")
        if input("Renderizar ahora? (s/n) > ").strip().lower() != "s":
            return
    elif op.isdigit() and 1 <= int(op) <= len(archivos):
        ruta = archivos[int(op) - 1]
    else:
        return
    formato = elegir_formato("horizontal")
    video = motor.crear_animacion(ruta, BASE, TRABAJO, SALIDAS, con_voz=not SIN_VOZ,
                                  calidad=CALIDAD, voz=VOZ, formato=formato)
    print(f"\n  Listo: {video}")


def elegir_formato(defecto="vertical"):
    print("  Formato:  h) horizontal 16:9   v) vertical 9:16 (Reels/TikTok)   c) cuadrado 1:1")
    op = input(f"Elegi formato (Enter = {defecto}) > ").strip().lower()
    return {"h": "horizontal", "v": "vertical", "c": "cuadrado"}.get(op, defecto)


def elegir_estilo(defecto="anime"):
    print("  Estilo:  a) anime (ojos grandes, pelo en puntas)   p) palitos (linea simple)")
    op = input(f"Elegi estilo (Enter = {defecto}) > ").strip().lower()
    return {"a": "anime", "anime": "anime", "p": "palitos", "palitos": "palitos"}.get(op, defecto)


def buscar_datos(idea):
    """Pregunta si buscar en internet y devuelve lo encontrado (o None). Sin IA ni tokens."""
    r = input("  Buscar informacion en internet? (s/n, Enter = si) > ").strip().lower()
    if r in ("n", "no"):
        return None
    print("  Buscando en Wikipedia...")
    datos = investigar.buscar(idea)
    if not datos:
        print("  No encontre nada (o no hay internet). Sigo con el guion de plantilla.")
        return None
    print(f"  Encontre: {datos['titulo']} - {datos['descripcion'] or 'sin descripcion'}")
    return datos


def escribir_guion(idea, formato, datos=None, estilo="anime", animacion="pop",
                   duracion_minima=18, carpeta_imagenes=None):
    """El guion del motor: con IA si hay una configurada (DeepSeek, Gemini, Ollama) y si no,
    con el guionista local. La IA escribe el mismo formato de texto, se valida con motor.parsear
    y, si viene incompleto, se sigue con la plantilla: el video no se corta por la IA."""
    if IA_DISPONIBLE:
        print(f"  Armando el guion con IA ({PROVEEDOR}, modelo {MODELO})...")
        try:
            texto = guionista.desde_idea_ia(
                idea, formato, duracion_minima=duracion_minima, datos=datos, estilo=estilo,
                animacion=animacion, carpeta_imagenes=carpeta_imagenes, llm=llm)
            print("  Guion de la IA listo.")
            return texto
        except Exception as e:
            print("  La IA no devolvio un guion usable:", str(e)[-300:])
            print("  Sigo con el guionista local (sin IA).")
    elif PROVEEDOR != "local":
        print(f"  IA no configurada ({IA_ERROR}); uso el guionista local.")
    print("  Armando el guion (sin IA, sin tokens)...")
    return guionista.desde_idea(idea, formato, duracion_minima=duracion_minima, datos=datos,
                                estilo=estilo, animacion=animacion,
                                carpeta_imagenes=carpeta_imagenes)


def producir(idea, formato="vertical", estilo="anime", calidad=None, informarse=True, paleta=None,
             duracion_minima=18, animacion="pop", parallax=True, planos_emocion=True,
             subtitulos_estilo=None):
    """Idea -> investigacion -> guion -> voz -> video, todo en la carpeta del proyecto.
    Lo usan el menu, la web local y el modo lote (una sola ruta de codigo para los tres)."""
    datos = None
    if informarse:
        print("  Buscando informacion real en Wikipedia...")
        datos = investigar.buscar(idea)
        if datos:
            print(f"  Fuente: {datos['titulo']} - {datos.get('descripcion') or 'sin descripcion'}")
            for otra in (datos.get("fuentes") or [])[:3]:
                print(f"    {otra}")
        else:
            print("  No encontre datos (o no hay internet): sigo con la plantilla del tema.")
    carpeta = proyectos.crear(idea, formato, estilo)
    texto = escribir_guion(idea, formato, datos=datos, estilo=estilo, animacion=animacion,
                           duracion_minima=duracion_minima,
                           carpeta_imagenes=carpeta / "imagenes")
    if paleta and not re.search(r"^paleta\s*:", texto, re.M):
        texto = f"paleta: {paleta}\n" + texto
    guion = carpeta / "guion.txt"
    guion.write_text(texto, encoding="utf-8")
    print(texto)
    video = motor.crear_animacion(guion, BASE, TRABAJO, carpeta, con_voz=not SIN_VOZ,
                                  calidad=calidad or CALIDAD, voz=VOZ, formato=formato,
                                  nombre_salida="video.mp4", extras=True,
                                  parallax=parallax, planos_emocion=planos_emocion,
                                  subtitulos_estilo=subtitulos_estilo, paleta=paleta)
    proyectos.finalizar(carpeta, video, {"formato": formato, "estilo": estilo,
                                         "animacion": animacion,
                                         "parallax": bool(parallax),
                                         "planos_emocion": bool(planos_emocion),
                                         "subtitulos_estilo": subtitulos_estilo or "automático",
                                         "paleta": paleta or "auto",
                                         "calidad": calidad or CALIDAD,
                                         "fuente": (datos or {}).get("url", ""),
                                         "oraciones": (datos or {}).get("oraciones", [])})
    print(f"  Proyecto: {carpeta}")
    return video, carpeta


def modo_idea():
    """Una idea -> guion -> video final, en un solo paso y sin IA (guionista local)."""
    idea = input("\nQue video querés? (una linea) > ").strip()
    if not idea:
        return
    formato = elegir_formato("vertical")
    estilo = elegir_estilo("anime")
    r = input("  Duracion minima en segundos (Enter = 18) > ").strip()
    try:
        duracion = float(r.replace(",", ".")) if r else 18.0
    except ValueError:
        duracion = 18.0
    video, carpeta = producir(idea, formato, estilo, CALIDAD, True, duracion)
    print(f"\n  Listo: {video}")
    print(f"  Proyecto: {carpeta}")

def lote(archivos, opciones=None):
    """Renderiza varios guiones seguidos (una saga completa de una sentada)."""
    opciones = opciones or object()
    rutas = []
    for patron in archivos:
        encontrados = sorted(glob.glob(str(BASE / patron))) or sorted(glob.glob(patron))
        rutas += [r for r in encontrados if r not in rutas]
    if not rutas:
        print("  No encontre guiones con esos nombres.")
        return
    hechos, fallos = [], []
    for k, ruta in enumerate(rutas, 1):
        nombre = pathlib.Path(ruta).stem
        print(f"\n=== {k}/{len(rutas)}: {nombre} ===")
        try:
            texto = pathlib.Path(ruta).read_text(encoding="utf-8")
            formato = getattr(opciones, "formato", None)
            estilo = getattr(opciones, "estilo", None)
            carpeta = proyectos.crear(nombre, formato or "", estilo or "")
            guion = carpeta / "guion.txt"
            guion.write_text(texto, encoding="utf-8")
            video = motor.crear_animacion(guion, BASE, TRABAJO, carpeta, con_voz=not SIN_VOZ,
                                          calidad=getattr(opciones, "calidad", None) or CALIDAD,
                                          voz=VOZ, formato=formato, nombre_salida="video.mp4")
            proyectos.finalizar(carpeta, video, {"origen": str(ruta)})
            hechos.append(video)
            print(f"  OK: {video}")
        except Exception as e:
            fallos.append((nombre, str(e)[-200:]))
            print("  FALLO:", str(e)[-300:])
    print(f"\n  Terminados {len(hechos)} de {len(rutas)}.")
    for nombre, error in fallos:
        print(f"   - {nombre}: {error}")
    return hechos


def cli(argv):
    """Uso por linea de comandos (sin menu) y arranque de la web local."""
    import argparse
    p = argparse.ArgumentParser(prog="agente.py", description="Agente animador")
    p.add_argument("idea", nargs="?", help="idea del video (o usar --idea)")
    p.add_argument("--idea", dest="idea_opt", help="idea del video")
    p.add_argument("--formato", default=None, choices=["vertical", "horizontal", "cuadrado"])
    p.add_argument("--estilo", default=None, choices=["anime", "palitos"])
    p.add_argument("--animacion", default="pop",
                   choices=["pop", "zoom", "fundido", "deslizar", "rebote", "girar"])
    p.add_argument("--calidad", default=None, choices=["b", "l", "m", "h"])
    p.add_argument("--duracion", type=float, default=18, help="duracion minima en segundos")
    p.add_argument("--sin-internet", action="store_true", help="no buscar en Wikipedia")
    p.add_argument("--lote", nargs="+", metavar="GUION", help="renderizar varios guiones")
    p.add_argument("--web", action="store_true", help="abrir la web local")
    p.add_argument("--puerto", type=int, default=8765)
    a = p.parse_args(argv)
    if a.web:
        import web
        return web.servir(a.puerto)
    if a.lote:
        return lote(a.lote, a)
    idea = a.idea_opt or a.idea
    if not idea:
        return main()
    video, carpeta = producir(idea, a.formato or "vertical", a.estilo or "anime", a.calidad,
                              not a.sin_internet, a.duracion, a.animacion)
    print(f"\n  Listo: {video}")
    return video


def main():
    print("Agente animador")
    while True:
        print("\n  1) Animacion con Manim usando IA (opcional; sin IA pasa al motor propio)")
        print("  2) Guion de clips de 8 s para un generador de video (sin IA)")
        print("  3) Unir mis clips en un video final")
        print("  4) Animacion con motor propio (guion de texto, no depende de IA)")
        print("  5) Video completo desde una idea (sin IA, sin tokens: guion + voz + subtitulos)")
        print("  6) Abrir la web local (formulario, progreso y descarga)")
        print("  7) Hacer varios videos de una vez (todos los guiones de la carpeta)")
        print("  0) Salir")
        op = input("Elegi una opcion > ").strip()
        if op in ("0", "salir", ""):
            break
        try:
            if op == "1": modo_manim()
            elif op == "2": modo_guion()
            elif op == "3": unir_clips()
            elif op == "4": modo_motor()
            elif op == "5": modo_idea()
            elif op == "6":
                import web
                web.servir()
            elif op == "7":
                GUIONES.mkdir(exist_ok=True)
                lote([str(GUIONES / "*.txt")])
        except KeyboardInterrupt:
            print("\n  Cancelado.")
        except Exception as e:
            print("\n  Error:", str(e)[-900:])
            print("  Volve a intentar en un rato o pegame este mensaje.")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        cli(sys.argv[1:])
    else:
        main()
