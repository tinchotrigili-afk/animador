"""Motor propio: convierte un guion de texto en animacion con Manim, SIN depender de ninguna IA.
Pasos: leer guion -> (voz con edge-tts, opcional) -> render con Manim -> mezclar la voz
sincronizada con cada frase -> video final.
No importa manim: corre en el proceso del agente y llama a Manim por linea de comandos.
"""
import glob, json, os, pathlib, re, shutil, subprocess, sys

OBJETOS = ["tierra", "luna", "sol", "manzana", "pelota", "estrella", "cohete", "idea", "nube",
           "flecha_abajo", "flecha_arriba", "cofre", "medusa", "espada", "escudo", "espejo", "casco",
           "sandalias", "alas", "bolsa", "corona", "piedra", "monstruo", "rayo", "ojo"]
EFECTOS = ["caer", "orbitar", "crecer", "temblar", "girar", "subir", "latir", "flotar", "brillar",
           "desaparecer"]
EMOCIONES = ["neutra", "feliz", "risa", "triste", "enojado", "sorpresa", "miedo", "pensando", "verguenza"]
_EMO_RE = re.compile(r"^(.+?)\s*\((\w+)\)$")
FONDOS = ["cielo", "ciudad", "mar", "costa", "isla", "templo", "palacio", "cueva", "noche"]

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
    Instrucciones: estilo, fondo, color, personaje, titulo, Nombre (habla), dice, narra,
    entra, sale, camina, saluda, salta, sorpresa, petrifica, muestra, mueve, limpia, fin.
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
             "lado": partes[3].lower() if len(partes) > 3 else "", "voz": "", "genero": "", "pelo": "", "ropa": "", "traje": ""}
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


def sintetizar(texto: str, destino: pathlib.Path, voz: str):
    r = subprocess.run([sys.executable, "-m", "edge_tts", "--voice", voz, "--text", texto,
                        "--write-media", str(destino)],
                       capture_output=True, text=True, timeout=180)
    return (r.returncode == 0 and destino.exists()), (r.stderr or r.stdout)[-300:]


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
        filtros.append(f"{partes[0]}apad[out]")
    else:
        filtros.append("".join(partes) + f"amix=inputs={len(partes)}:normalize=0:dropout_transition=0,apad[out]")
    r = subprocess.run(["ffmpeg", "-y", *entradas, "-filter_complex", ";".join(filtros),
                        "-map", "0:v", "-map", "[out]", "-t", f"{dv:.2f}",
                        "-c:v", "copy", "-c:a", "aac", str(destino)],
                       capture_output=True, text=True)
    return r.returncode == 0, r.stderr[-600:]


def crear_animacion(ruta_guion, base, trabajo, salidas, con_voz=True, calidad="m",
                    voz="es-AR-ElenaNeural"):
    base, trabajo, salidas = map(pathlib.Path, (base, trabajo, salidas))
    pasos, cfg = parsear(pathlib.Path(ruta_guion).read_text(encoding="utf-8"))
    if not any(p["tipo"] != "titulo" for p in pasos):
        raise ValueError("El guion esta vacio o no tiene lineas validas (ej: 'dice: Hola').")
    trabajo.mkdir(exist_ok=True)
    salidas.mkdir(exist_ok=True)
    for f in trabajo.glob("voz_*.mp3"):
        f.unlink()

    voces = {}
    elenco = cfg.get("elenco", [])
    voz_de = {d["nombre"]: d["voz"] for d in elenco}
    for i, p in enumerate(pasos):
        texto = p.get("texto", "")
        if p["tipo"] in ("titulo", "fondo") or not texto:
            p["seg"] = 2.5
            continue
        seg = max(1.8, len(texto.split()) * 0.4)
        if con_voz:
            mp3 = trabajo / f"voz_{i}.mp3"
            if p["tipo"] == "narra":
                voz_p = voz
            else:
                quien = p.get("quien") or (elenco[0]["nombre"] if elenco else None)
                voz_p = voz_de.get(quien, voz)
            ok, err = sintetizar(texto, mp3, voz_p)
            if not ok and voz_p != voz:      # si esa voz falla, probamos con la voz por defecto
                ok, err = sintetizar(texto, mp3, voz)
            if ok:
                seg = duracion(mp3) + 0.1
                voces[i] = mp3
            else:
                print("  No pude generar la voz (sigo sin audio):", err.strip()[-150:])
                con_voz, voces = False, {}
        p["seg"] = seg

    (trabajo / "pasos.json").write_text(json.dumps({"cfg": cfg, "pasos": pasos}, ensure_ascii=False),
                                        encoding="utf-8")
    (trabajo / "escena_motor.py").write_text(
        "from escena_guion import EscenaGuion\n\nclass Escena(EscenaGuion):\n    pass\n",
        encoding="utf-8")
    for nombre in ("personaje.py", "escena_guion.py"):
        shutil.copy(base / nombre, trabajo / nombre)
    for f in ("tiempos.json", "efectos.json"):
        (trabajo / f).unlink(missing_ok=True)

    print("  Renderizando con Manim (puede tardar unos minutos)...")
    r = subprocess.run(["manim", f"-q{calidad}", "escena_motor.py", "Escena",
                        "--media_dir", str(trabajo)],
                       capture_output=True, text=True, timeout=7200, cwd=str(trabajo),
                       env={**os.environ, "PYTHONPATH": str(trabajo)})
    videos = glob.glob(str(trabajo / "videos" / "escena_motor" / "*" / "Escena.mp4"))
    if r.returncode != 0 or not videos:
        (trabajo / "ultimo_error.txt").write_text(r.stderr or r.stdout, encoding="utf-8")
        raise RuntimeError("Fallo el render de Manim:\n" + (r.stderr or r.stdout)[-1200:])
    video = max(videos, key=os.path.getmtime)

    n = len(list(salidas.glob("animacion_*.mp4"))) + 1
    destino = salidas / f"animacion_{n}.mp4"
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
    if voces or efectos or musica:
        ok, err = mezclar_audio(video, voces, tiempos, efectos, musica, cfg.get("musica_vol", 0.18),
                                destino, trabajo)
        if ok:
            return destino
        print("  No pude mezclar el audio, dejo el video sin sonido:", err[-300:])
    shutil.copy(video, destino)
    return destino
