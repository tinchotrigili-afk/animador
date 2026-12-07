"""Busca informacion real en internet para el guion, sin IA, sin key y sin tokens.

Usa la API publica de Wikipedia en espanol. Si no hay internet o no encuentra nada,
devuelve None y el guionista sigue con su plantilla de siempre.
"""
import json
import pathlib
import re
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "agente-animador/1.0 (uso educativo, local)"
API = "https://es.wikipedia.org/w/api.php"
COMUNES = "https://commons.wikimedia.org/w/api.php"
REST = "https://es.wikipedia.org/api/rest_v1/page/summary/"
TIMEOUT = 12

# palabras que no aportan al buscar ni al comparar titulos
VACIAS = {"la", "el", "los", "las", "un", "una", "unos", "unas", "de", "del", "al", "a",
          "que", "qué", "como", "cómo", "es", "son", "por", "para", "y", "en", "con", "sin",
          "su", "sus", "lo", "se", "más", "mas", "muy", "funciona", "historia", "sobre",
          "quiero", "hacer", "video", "animacion", "animación", "explicar", "explicame",
          "explicame", "cuenta", "contame", "porque", "por qué", "tema",
          "hay", "era", "fue", "tiene", "tienen", "está", "esta", "esto", "estos", "estas",
          "ese", "esa", "aquel", "hace", "hacen", "sirve", "pasa"}

_CACHE = {}


def _get(url, intentos=3):
    for n in range(intentos):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429 and n < intentos - 1:      # limite de la API: espero y reintento
                time.sleep(1.5 * (n + 1))
                continue
            raise
    return None


def _normal(texto):
    t = (texto or "").lower()
    for a, b in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ñ", "n"),
                 ("ü", "u")):
        t = t.replace(a, b)
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", t).split())


def _claves(texto):
    return {p for p in _normal(texto).split() if p not in VACIAS and len(p) > 2}


def consulta_simple(consulta):
    """Lo que queda de la idea sin las palabras vacias: 'la historia de Perseo' -> 'perseo'."""
    claves = [p for p in _normal(consulta).split() if p not in VACIAS and len(p) > 2]
    return " ".join(claves) or (consulta or "").strip()


def candidatos(consulta, limite=5):
    """Titulos candidatos: primero la busqueda de Wikipedia (entiende frases hechas),
    y si no hay nada, el autocompletado."""
    titulos, enlaces = [], []
    try:
        url = (f"{API}?action=query&format=json&list=search&srlimit={limite}&srsearch="
               + urllib.parse.quote(consulta))
        titulos = [r["title"] for r in _get(url)["query"]["search"]]
    except Exception:
        titulos = []
    if not titulos:
        try:
            url = f"{API}?action=opensearch&format=json&limit={limite}&search=" + urllib.parse.quote(consulta)
            datos = _get(url)
            titulos = datos[1] if len(datos) > 1 else []
            enlaces = datos[3] if len(datos) > 3 else []
        except Exception:
            return []
    return list(zip(titulos, list(enlaces) + [""] * len(titulos)))


def resumen(titulo):
    """Primer parrafo del articulo (titulo, descripcion corta, extracto y enlace)."""
    if titulo in _CACHE:
        return _CACHE[titulo]
    s = _get(REST + urllib.parse.quote(titulo.replace(" ", "_")))
    datos = {"titulo": s.get("title", titulo), "descripcion": s.get("description", ""),
             "extracto": s.get("extract", ""),
             "url": (s.get("content_urls", {}).get("desktop", {}) or {}).get("page", ""),
             "imagen": (s.get("thumbnail", {}) or {}).get("source", "")}
    _CACHE[titulo] = datos
    return datos


def oraciones(texto):
    partes = re.split(r"(?<=[.!?])[)\]]?\s+", (texto or "").strip())
    return [p.strip() for p in partes if len(p.strip()) > 25]


FINALES = {"de", "del", "la", "el", "los", "las", "y", "e", "en", "para", "que", "con",
           "por", "al", "un", "una", "a", "o", "u", "como", "mas", "más", "su", "sus",
           "se", "lo", "es", "son", "fue", "era", "ha", "han"}


def recortar(frase, max_palabras=24):
    """Deja la frase corta sin cortarla a mitad de una idea: corta en una coma si puede,
    y si no, saca las palabras conectoras del final ('... se usan para la.' -> '... se usan.')."""
    palabras = frase.split()
    if len(palabras) <= max_palabras:
        return frase.strip()
    corte = " ".join(palabras[:max_palabras])
    for sep in (",", ";", ":"):
        i = corte.rfind(sep)
        if i > len(corte) * 0.45:
            return corte[:i].strip().rstrip(",;:") + "."
    while len(corte.split()) > 4 and corte.split()[-1].strip(".,;:!?¡¿").lower() in FINALES:
        corte = " ".join(corte.split()[:-1])
    return corte.rstrip(",;:") + "."


def puntaje(titulo, consulta):
    """Cuanto se parece el titulo del articulo a lo que se pidio. Sirve para no traer
    'Gravedad cuantica' cuando alguien pregunta por la gravedad a secas."""
    tw, qw = _claves(titulo), _claves(consulta)
    if not tw:
        return -99
    return 3 * len(tw & qw) - 2 * len(tw - qw)


# Arranques que dejan la frase colgando: si no dice de quien habla, no sirve narrada sola.
# Ojo: los articulos ('el', 'la') NO van aca; una definicion como "La fotosintesis es..."
# se entiende sola y es justo la frase que hay que narrar.
HUERFANAS_1 = {"su", "sus", "ella", "ellos", "ellas", "este", "esta", "esto", "estos",
               "estas", "ese", "esa", "eso", "esos", "esas", "aquel", "aquella", "aquello",
               "tambien", "ademas", "asi", "alli", "ahi", "entonces", "luego", "despues",
               "finalmente", "incluso", "solo", "aqui", "ahora"}
HUERFANAS_2 = {"por eso", "sin embargo", "no obstante", "en cambio", "de este modo",
               "de esta forma", "de este hecho", "por lo tanto", "es decir", "al mismo tiempo",
               "a partir de", "a causa de", "debido a"}


def _huerfana(frase):
    """True si la frase no se entiende sola (empieza con 'Su...', 'Tambien...', 'Por eso...')."""
    palabras = _normal(frase).split()
    if not palabras:
        return True
    if palabras[0] in HUERFANAS_1:
        return True
    return len(palabras) > 1 and f"{palabras[0]} {palabras[1]}" in HUERFANAS_2


def _sirve(frase, consulta):
    """Filtro de calidad para narrar en voz alta: se entiende sola, es corta y no tiene
    palabras tecnicas imposibles de decir (mas de 15 letras)."""
    if len(frase.split()) < 6:
        return False
    if _huerfana(frase):
        return False
    if any(len(re.sub(r"[^A-Za-zÁÉÍÓÚÑáéíóúñ]", "", w)) > 15 for w in frase.split()):
        return False
    return True


def _peso(frase, consulta):
    """Cuanto aporta la frase al tema pedido: palabras de la consulta y nombres propios."""
    claves = _claves(consulta)
    n = len(claves & _claves(frase))
    propios = sum(1 for w in frase.split() if w[:1].isupper())
    largo = len(frase.split())
    return 3 * n + min(propios, 3) - abs(largo - 14) * 0.1


VERBOS_EVENTO = ("fue", "viaj", "visit", "fund", "cre", "elig", "renunci", "escrib", "public",
                 "inaugur", "firm", "declar", "anunci", "lleg", "part", "mur", "naci", "recib",
                 "impuls", "orden", "constru", "dirig", "presid", "asumi", "dej", "volv",
                 "denunci", "pid", "logr", "consig", "bautiz", "nombr", "traslad", "regres",
                 "viaja", "llega", "firma", "declara", "anuncia", "present", "encabez")


def texto_articulo(titulo, maximo=24000):
    """Texto plano del articulo completo (no solo la introduccion): ahi estan los hechos."""
    url = (f"{API}?action=query&format=json&prop=extracts&explaintext=1&redirects=1&titles="
           + urllib.parse.quote(titulo))
    paginas = (((_get(url) or {}).get("query") or {}).get("pages") or {})
    for p in paginas.values():
        return (p.get("extract") or "")[:maximo]
    return ""


def _evento(frase):
    """Devuelve el hecho limpio si sirve para contar una historia (fecha + verbo, sin definiciones).
    Si no sirve, devuelve None."""
    limpio = re.sub(r"\s*\([^)]*\)", "", frase or "")
    limpio = " ".join(limpio.split())
    n = _normal(limpio)
    palabras = n.split()
    if not re.search(r"\b(1[5-9]\d\d|20\d\d)\b", frase or ""):
        return None
    if not any(w.startswith(VERBOS_EVENTO) for w in palabras):
        return None
    if any(x in n for x in ("en latin", "nombre secular", "en italiano", "se conoce", "se denomina",
                            "tambien conocido", "esta considerado", "el termino")):
        return None
    if len(palabras) < 6 or len(palabras) > 32:
        return None
    return limpio


def relato(titulo, maximo=8):
    """Hechos del articulo en orden cronologico: son los puntos de la trama del guion."""
    texto = texto_articulo(titulo)
    if not texto:
        return []
    eventos = []
    for o in oraciones(texto):
        limpio = _evento(o)
        if limpio:
            eventos.append(recortar(limpio, 22))

    def ano(f):
        m = re.search(r"\b(1[5-9]\d\d|20\d\d)\b", f)
        return int(m.group(1)) if m else 9999

    vistos, salida = set(), []
    for f in sorted(eventos, key=ano):
        clave = _normal(f)[:50]
        if clave in vistos:
            continue
        vistos.add(clave)
        salida.append(f)
        if len(salida) >= maximo:
            break
    return salida


def buscar(consulta, max_oraciones=4, max_palabras=24):
    """Devuelve {'titulo','descripcion','oraciones','url','fuentes'} o None.
    Junta frases de hasta tres articulos, descarta las que no se entienden solas y las ordena
    por lo que aportan al tema (asi el guion no arranca con 'Su recuerdo aun permanece...')."""
    if consulta in _CACHE:
        return _CACHE[consulta]
    simple = consulta_simple(consulta)
    titulos = []
    for q in (consulta, simple):
        for t, _ in candidatos(q, 6):
            if t not in titulos:
                titulos.append(t)
    articulos = []
    # primero se ordena por parecido del titulo (sin red) y recien despues se piden los resumenes
    for titulo in sorted(titulos, key=lambda t: -puntaje(t, consulta))[:3]:
        try:
            datos = resumen(titulo)
        except Exception:
            time.sleep(0.4)
            continue
        crudas = [recortar(o, max_palabras) for o in oraciones(datos["extracto"])]
        buenas = [f for f in crudas if _sirve(f, consulta)]
        if crudas:
            articulos.append((puntaje(titulo, consulta), datos, buenas, crudas))
        time.sleep(0.2)
    if not articulos:
        _CACHE[consulta] = None
        return None
    articulos.sort(key=lambda a: -a[0])
    principal = articulos[0][1]
    elegidas, vistas = [], set()
    # 1) el articulo principal manda: sus frases son las del tema pedido.
    for f in (articulos[0][2] or articulos[0][3]):
        clave = _normal(f)[:60]
        if clave not in vistas:
            vistas.add(clave)
            elegidas.append(f)
        if len(elegidas) >= max_oraciones:
            break
    # 2) solo si el principal quedo corto se completa con otras fuentes, y solo con frases
    #    que nombren el tema (asi no se cuela 'Perseo de Macedonia' hablando del heroe).
    if len(elegidas) < 3:
        claves = _claves(consulta)
        for _, _, buenas, crudas in articulos[1:]:
            for f in (buenas or crudas):
                if not (claves & _claves(f)):
                    continue
                clave = _normal(f)[:60]
                if clave in vistas:
                    continue
                vistas.add(clave)
                elegidas.append(f)
                if len(elegidas) >= max_oraciones:
                    break
            if len(elegidas) >= max_oraciones:
                break
    elegidas.sort(key=lambda f: -_peso(f, consulta))
    primero = elegidas[0] if elegidas else ""
    if primero and _huerfana(primero):         # la primera frase siempre tiene que ubicar el tema
        elegidas = [f for f in elegidas if not _huerfana(f)] or elegidas
    if len(elegidas) < 2:
        _CACHE[consulta] = None
        return None
    relatos = []
    try:                     # hechos con fecha del cuerpo del articulo (para la historia)
        relatos = relato(principal.get("titulo") or consulta)
    except Exception:
        relatos = []
    datos = dict(principal, oraciones=elegidas[:max_oraciones], relato=relatos,
                 fuentes=[a[1].get("url") for a in articulos if a[1].get("url")])
    _CACHE[consulta] = datos
    return datos

def _bajar(url, destino):
    """Baja una imagen a disco. Falla si lo que vuelve no parece una foto."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=TIMEOUT * 2) as r:
        datos = r.read()
    if len(datos) < 4000:
        raise ValueError("imagen vacia")
    destino.write_bytes(datos)
    return destino


def imagenes(consulta, n=3, destino=None, ancho=900):
    """Baja hasta n fotos reales del tema desde Wikimedia Commons (sin key ni tokens).
    Devuelve las rutas absolutas; si no hay internet devuelve [] y el guion sigue sin fotos."""
    if not consulta:
        return []
    carpeta = pathlib.Path(destino or (pathlib.Path(__file__).parent / "trabajo" / "imagenes"))
    carpeta.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", _normal(consulta)).strip("-")[:40] or "tema"
    ya = sorted(carpeta.glob(f"{slug}-*"))
    if len(ya) >= n:
        return [str(p.resolve()) for p in ya[:n]]

    urls = []
    try:
        url = (f"{COMUNES}?action=query&format=json&generator=search&gsrnamespace=6"
               f"&gsrlimit={max(n * 4, 8)}&gsrsearch="
               + urllib.parse.quote(f"{consulta} filetype:bitmap")
               + f"&prop=imageinfo&iiprop=url|mime&iiurlwidth={ancho}")
        paginas = ((_get(url) or {}).get("query") or {}).get("pages") or {}
        for p in paginas.values():
            info = (p.get("imageinfo") or [{}])[0]
            if info.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
                continue          # fuera svg y dibujos vectoriales: no entran en el cuadro
            u = info.get("thumburl") or info.get("url")
            if u:
                urls.append(u)
    except Exception:
        pass

    if not urls:                       # sin resultados: al menos la foto del articulo
        try:
            for titulo, _ in candidatos(consulta, 2):
                foto = resumen(titulo).get("imagen")
                if foto:
                    urls.append(foto)
                    break
        except Exception:
            pass

    salidas = []
    for u in urls:
        if len(salidas) >= n:
            break
        base = f"{slug}-{len(salidas) + 1}"
        ext = ".png" if u.lower().split("?")[0].endswith(".png") else ".jpg"
        ruta = carpeta / (base + ext)
        try:
            _bajar(u, ruta)
            salidas.append(str(ruta.resolve()))
        except Exception:
            ruta.unlink(missing_ok=True)
            continue
    return salidas
