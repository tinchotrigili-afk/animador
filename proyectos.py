"""Un proyecto por video: la idea, el guion, el manifest y el resultado viven juntos.

Antes cada salida era 'salidas/animacion_7.mp4' y no habia forma de saber que guion, que
voz o que formato la habia generado. Ahora cada video tiene su carpeta:

    proyectos/<slug>/
        guion.txt          (editable a mano)
        manifest.json      (idea, formato, estilo, calidad, fuente, fecha)
        video.mp4          (el resultado)
        video.srt          (subtitulos, para subir aparte)
        video_portada.jpg  (thumbnail)
        video_hoja.jpg     (grilla de fotogramas para revisar rapido)
"""
import json
import pathlib
import re
import time

BASE = pathlib.Path(__file__).parent
CARPETA = BASE / "proyectos"


def slug(idea, maximo=42):
    t = " ".join((idea or "").split()).strip().lower()
    t = re.sub(r"[^a-z0-9áéíóúñü ]+", "", t)
    t = re.sub(r"\s+", "-", t).strip("-")
    return t[:maximo].strip("-") or "video"


def crear(idea, formato="vertical", estilo="anime"):
    """Crea la carpeta del proyecto (sin pisar uno anterior con el mismo nombre)."""
    CARPETA.mkdir(exist_ok=True)
    base = slug(idea)
    carpeta = CARPETA / base
    n = 2
    while carpeta.exists():
        carpeta = CARPETA / f"{base}-{n}"
        n += 1
    carpeta.mkdir(parents=True)
    guardar_manifest(carpeta, {"idea": idea, "formato": formato, "estilo": estilo,
                               "creado": time.strftime("%Y-%m-%d %H:%M")})
    return carpeta


def guardar_manifest(carpeta, datos):
    carpeta = pathlib.Path(carpeta)
    ruta = carpeta / "manifest.json"
    actual = {}
    if ruta.exists():
        try:
            actual = json.loads(ruta.read_text(encoding="utf-8"))
        except Exception:
            actual = {}
    actual.update(datos)
    ruta.write_text(json.dumps(actual, ensure_ascii=False, indent=2), encoding="utf-8")
    return ruta


def leer_manifest(carpeta):
    ruta = pathlib.Path(carpeta) / "manifest.json"
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except Exception:
        return {}


def finalizar(carpeta, video, datos=None):
    """Deja el video como video.mp4 dentro del proyecto y anota lo que se hizo."""
    carpeta = pathlib.Path(carpeta)
    video = pathlib.Path(video)
    destino = carpeta / "video.mp4"
    if video.resolve() != destino.resolve():
        destino.write_bytes(video.read_bytes())
        video.unlink(missing_ok=True)
    info = {"video": "video.mp4", "terminado": time.strftime("%Y-%m-%d %H:%M")}
    info.update(datos or {})
    guardar_manifest(carpeta, info)
    return destino


def listar():
    """Proyectos con video terminado, el mas nuevo primero."""
    if not CARPETA.exists():
        return []
    out = []
    for carpeta in CARPETA.iterdir():
        if not carpeta.is_dir():
            continue
        video = carpeta / "video.mp4"
        if not video.exists():
            continue
        m = leer_manifest(carpeta)
        out.append({"id": carpeta.name, "idea": m.get("idea", carpeta.name),
                    "formato": m.get("formato", ""), "estilo": m.get("estilo", ""),
                    "fecha": m.get("terminado") or m.get("creado", ""),
                    "tamano_mb": round(video.stat().st_size / 1_048_576, 1)})
    out.sort(key=lambda p: p["fecha"], reverse=True)
    return out
