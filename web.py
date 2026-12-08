"""Web local del agente animador: una pagina en 127.0.0.1 para pedir el video sin menu.

No necesita internet ni dependencias nuevas (usa http.server de la biblioteca standard).
El render sigue corriendo en esta computadora con Manim y FFmpeg, por eso la pagina es
local: un servidor publico no puede renderizar Manim por vos.

    python web.py           (abre el navegador en http://127.0.0.1:8765)
"""
import contextlib
import io
import json
import pathlib
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = pathlib.Path(__file__).parent
sys.path.insert(0, str(BASE))

import agente          # noqa: E402  (abre .env y la memoria)
import motor           # noqa: E402
import proyectos       # noqa: E402

PUERTO = 8765
ESTADO = {"fase": "listo", "log": [], "video": None, "proyecto": None,
          "error": None, "inicio": None, "segundos": 0.0, "duracion_video": None,
          "opciones": {}}
_LOCK = threading.Lock()


class _Consola(io.TextIOBase):
    """Captura los print() del pipeline para mostrarlos en la pagina."""

    def write(self, texto):
        texto = str(texto)
        if not texto:
            return 0
        for linea in texto.replace("\r", "").splitlines():
            if linea.strip():
                with _LOCK:
                    ESTADO["log"].append(linea[:400])
                    del ESTADO["log"][:-200]
        return len(texto)

    def flush(self):
        pass


def _producir(opciones):
    with _LOCK:
        ESTADO.update(fase="generando", error=None, video=None, proyecto=None,
                      log=[], inicio=time.time(), segundos=0.0, duracion_video=None,
                      opciones=opciones)
    try:
        with contextlib.redirect_stdout(_Consola()):
            video, carpeta = agente.producir(
                opciones["idea"], formato=opciones.get("formato", "vertical"),
                estilo=opciones.get("estilo", "anime"), calidad=opciones.get("calidad", "m"),
                informarse=opciones.get("internet", True),
                duracion_minima=float(opciones.get("duracion", 18)),
                animacion=opciones.get("animacion", "pop"),
                parallax=bool(opciones.get("parallax", True)),
                planos_emocion=bool(opciones.get("planos", True)),
                subtitulos_estilo=opciones.get("subtitulos_estilo") or None,
                paleta=opciones.get("paleta") or None)
        dur = None
        try:
            vpath = carpeta / "video.mp4"
            if vpath.is_file():
                dur = round(motor.duracion(vpath), 1)
        except Exception:
            dur = None
        with _LOCK:
            ESTADO.update(fase="listo", video=f"/media/{carpeta.name}/video.mp4",
                          proyecto=carpeta.name, segundos=round(time.time() - ESTADO["inicio"], 1),
                          duracion_video=dur)
    except Exception as e:                                # el error se muestra tal cual
        with _LOCK:
            ESTADO.update(fase="error", error=str(e)[-900:],
                          segundos=round(time.time() - ESTADO["inicio"], 1),
                          duracion_video=None)


PAGINA = """<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Agente animador</title>
<style>
:root{--bg:#0f1115;--panel:#171a21;--linea:#262b36;--txt:#e8eaf0;--suave:#8b93a7;--acc:#ffd166;--ok:#4cc38a;--mal:#ff6b6b}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);font:15px/1.5 system-ui,Segoe UI,Roboto,sans-serif}
main{max-width:1080px;margin:0 auto;padding:28px 20px 60px}
h1{font-size:24px;margin:0 0 4px}
p.sub{color:var(--suave);margin:0 0 22px}
.grid{display:grid;grid-template-columns:380px 1fr;gap:20px;align-items:start}
@media(max-width:860px){.grid{grid-template-columns:1fr}}
.card{background:var(--panel);border:1px solid var(--linea);border-radius:14px;padding:18px}
label{display:block;font-size:12px;text-transform:uppercase;letter-spacing:.08em;color:var(--suave);margin:14px 0 6px}
label:first-of-type{margin-top:0}
textarea,input,select{width:100%;background:#0d0f14;color:var(--txt);border:1px solid var(--linea);
 border-radius:9px;padding:10px 12px;font:inherit}
textarea{min-height:82px;resize:vertical}
.fila{display:grid;grid-template-columns:1fr 1fr;gap:10px}
button{margin-top:18px;width:100%;background:var(--acc);color:#111;border:0;border-radius:10px;
 padding:12px;font-weight:700;font-size:15px;cursor:pointer}
button:disabled{opacity:.5;cursor:progress}
.estado{display:flex;align-items:center;gap:10px;margin-bottom:12px;font-size:14px;color:var(--suave)}
.punto{width:9px;height:9px;border-radius:50%;background:var(--suave)}
.punto.generando{background:var(--acc);animation:pulso 1.2s infinite}
.punto.listo{background:var(--ok)} .punto.error{background:var(--mal)}
.progreso{height:6px;background:#0d0f14;border:1px solid var(--linea);border-radius:999px;
  overflow:hidden;margin:8px 0 4px;display:none}
.progreso.activo{display:block}
.progreso .barra{height:100%;width:30%;background:linear-gradient(90deg,var(--acc),#ffe8a3);
  border-radius:999px;animation:deslizar 1.4s ease-in-out infinite}
@keyframes deslizar{0%{transform:translateX(-100%)}100%{transform:translateX(400%)}}
.tiempo{font-size:12px;color:var(--suave);text-align:right;margin-bottom:6px}
@keyframes pulso{50%{opacity:.3}}
video{width:100%;max-height:62vh;border-radius:12px;background:#000;display:none}
pre{background:#0b0d11;border:1px solid var(--linea);border-radius:10px;padding:12px;height:230px;
 overflow:auto;font-size:12px;color:#b9c0d0;white-space:pre-wrap;margin:12px 0 0}
.hist{margin-top:14px;font-size:13px;color:var(--suave)}
.hist a{color:var(--txt);text-decoration:none}
.hist li{margin:4px 0}
.err{color:var(--mal);white-space:pre-wrap;font-size:13px}
.dl{display:none;margin-top:10px;text-align:center;font-size:13px}
.dl a{color:var(--acc)}
.demo{margin-top:20px}
.demo h2{font-size:18px;margin:0 0 6px}
.demo video{display:block;width:auto;max-width:100%;max-height:520px;margin:0 auto}
</style></head><body><main>
<h1>Agente animador</h1>
<p class="sub">Idea &rarr; guion &rarr; voz &rarr; animación con subtítulos. Corre en esta computadora.</p>
<div class="grid">
 <form class="card" id="f">
  <label for="idea">Idea del video</label>
  <textarea id="idea" placeholder="la historia de perseo"></textarea>
  <div class="fila">
   <div><label for="formato">Formato</label><select id="formato">
     <option value="vertical">Vertical 9:16</option>
     <option value="cuadrado">Cuadrado 1:1</option>
     <option value="horizontal">Horizontal 16:9</option></select></div>
   <div><label for="estilo">Estilo</label><select id="estilo">
     <option value="anime">Anime</option><option value="palitos">Palitos</option>
     <option value="caricatura">Caricatura (nueva)</option></select></div>
  </div>
  <label for="paleta">Paleta</label><select id="paleta">
    <option value="">Automática (fría en anime/palitos)</option>
    <option value="calida">Cálida (arena / terracota)</option>
    <option value="oscuro">Oscura (yakuza / sumo, estilo video)</option>
  </select>
  <label for="animacion">Animación</label><select id="animacion">
    <option value="pop" selected>Pop (aparece con rebote)</option>
    <option value="zoom">Zoom (crece desde el centro)</option>
    <option value="fundido">Fundido (suave)</option>
    <option value="deslizar">Deslizar (entra de costado)</option>
    <option value="rebote">Rebote (cae y bota)</option>
    <option value="girar">Girar (giro al entrar)</option>
  </select>
  <div class="fila">
   <div><label for="subtitulos_estilo">Subtítulos</label><select id="subtitulos_estilo">
     <option value="">Automático</option>
     <option value="tiktok">TikTok (3 palabras)</option>
     <option value="redes">Redes (palabra en amarillo)</option>
     <option value="caja">Caja negra</option>
     <option value="grande">Grande</option></select></div>
   <div><label for="planos">Cámara</label><select id="planos">
     <option value="si" selected>Plano medio en emociones</option>
     <option value="no">Siempre plano general</option></select></div>
  </div>
  <label><input type="checkbox" id="parallax" checked style="width:auto;margin-right:8px">Parallax sutil del fondo</label>
  <div class="fila">
   <div><label for="calidad">Calidad</label><select id="calidad">
     <option value="b">Borrador (rápido)</option>
     <option value="m" selected>720p</option>
     <option value="h">1080p</option></select></div>
   <div><label for="duracion">Duración mínima</label><input id="duracion" type="number" value="18" min="8" max="180"></div>
  </div>
  <label><input type="checkbox" id="internet" checked style="width:auto;margin-right:8px">Buscar datos reales (Tavily / Wikipedia)</label>
  <button id="b">Generar video</button>
  <button id="reset" type="button" style="background:#262b36;color:var(--txt);margin-top:8px">Nuevo / limpiar</button>
 </form>
 <section class="card">
  <div class="estado"><span id="p" class="punto listo"></span><span id="t">Listo para generar</span></div>
  <div class="progreso" id="prog"><div class="barra"></div></div>
  <div class="tiempo" id="tiempo"></div>
  <video id="v" controls playsinline></video>
  <div class="dl" id="dl"></div>
  <div class="err" id="e"></div>
  <pre id="log">Acá va el progreso del render.</pre>
  <div class="hist" id="h"></div>
 </section>
</div>
<section class="card demo">
  <h2>Muestra del motor</h2>
  <p class="sub">Render vertical de prueba: arena de sumo, estilo caricatura, paleta cálida y subtítulos en su franja.</p>
  <video controls playsinline poster="/demo/hoja.jpg" src="/demo/video.mp4"></video>
  <div class="dl" style="display:block"><a href="/demo/video.mp4">video.mp4</a> · <a href="/demo/video.srt">subtítulos</a> · <a href="/demo/hoja.jpg">hoja de fotogramas</a></div>
</section>
</main>
<script>
const $ = id => document.getElementById(id);
let ocupado = false;
function fmtSeg(x){ x = Math.max(0, Math.round(x||0)); const m = Math.floor(x/60); const ss = x % 60; return m + ':' + (ss<10?'0':'') + ss; }
async function estado(){
  const r = await fetch('/api/estado'); const s = await r.json();
  $('p').className = 'punto ' + s.fase;
  const prog = $('prog');
  if (s.fase === 'generando'){ prog.classList.add('activo');
    $('t').textContent = 'Generando… ' + fmtSeg(s.segundos);
    $('tiempo').textContent = 'Tiempo transcurrido: ' + fmtSeg(s.segundos);
  } else { prog.classList.remove('activo');
    $('tiempo').textContent = s.duracion_video ? 'Duración del video: ' + fmtSeg(s.duracion_video) : '';
    $('t').textContent = s.fase === 'error' ? 'Falló el render' : s.video ? 'Video listo' : 'Listo para generar';
  }
  $('log').textContent = s.log.join('\\n') || 'Acá va el progreso del render.';
  $('log').scrollTop = $('log').scrollHeight;
  $('e').textContent = s.error || '';
  if (s.video && $('v').dataset.src !== s.video){
    $('v').dataset.src = s.video; $('v').src = s.video; $('v').style.display = 'block';
    $('v').autoplay = true;
    $('dl').style.display = 'block';
    $('dl').innerHTML = '<a href="' + s.video + '" download>Descargar video.mp4</a> · ' +
                        '<a href="' + s.video.replace('video.mp4','video.srt') + '" download>subtítulos .srt</a> · ' +
                        '<a href="' + s.video.replace('video.mp4','video_portada.jpg') + '" download>portada</a>';
  }
  ocupado = s.fase === 'generando';
  $('b').disabled = ocupado;
}
$('f').onsubmit = async ev => {
  ev.preventDefault();
  if (ocupado) return;
  const idea = $('idea').value.trim();
  if (!idea){ $('idea').focus(); return; }
  const r = await fetch('/api/generar', {method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({idea, formato:$('formato').value, estilo:$('estilo').value,
      animacion:$('animacion').value, calidad:$('calidad').value, duracion:$('duracion').value,
      subtitulos_estilo:$('subtitulos_estilo').value, planos:$('planos').value === 'si',
      paleta:$('paleta').value, parallax:$('parallax').checked, internet:$('internet').checked})});
  if (r.status === 409) { alert('Ya hay un video generándose. Esperá a que termine.'); return; }
  $('e').textContent=''; $('v').style.display='none'; $('dl').style.display='none';
  estado();
};
async function historial(){
  const r = await fetch('/api/proyectos'); const p = await r.json();
  $('h').innerHTML = p.length ? '<b>Anteriores</b><ul>' + p.slice(0,8).map(x =>
    '<li><a href="/media/' + x.id + '/video.mp4" target="_blank">' + x.idea + '</a> · ' +
    x.formato + ' · ' + x.fecha + '</li>').join('') + '</ul>' : '';
}
$('reset').onclick = () => {
  $('v').style.display='none'; $('v').src=''; $('v').dataset.src='';
  $('dl').style.display='none'; $('e').textContent='';
  $('log').textContent='Acá va el progreso del render.';
  $('tiempo').textContent='';
};
estado(); historial();
setInterval(() => { estado(); if (!ocupado) historial(); }, 1000);
</script></body></html>
"""


class Handler(BaseHTTPRequestHandler):
    server_version = "AgenteAnimador/1.0"

    def _enviar(self, codigo, cuerpo, tipo="application/json", extra=None):
        datos = cuerpo if isinstance(cuerpo, bytes) else str(cuerpo).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo + ("; charset=utf-8" if tipo.startswith("text") else ""))
        self.send_header("Content-Length", str(len(datos)))
        for clave, valor in (extra or {}).items():
            self.send_header(clave, valor)
        self.end_headers()
        self.wfile.write(datos)

    def do_GET(self):
        ruta = self.path.split("?")[0]
        if ruta in ("/", "/index.html"):
            return self._enviar(200, PAGINA.encode("utf-8"), "text/html")
        if ruta == "/api/estado":
            with _LOCK:
                datos = dict(ESTADO)
                if datos["fase"] == "generando" and datos["inicio"]:
                    datos["segundos"] = round(time.time() - datos["inicio"], 1)
            return self._enviar(200, json.dumps(datos, ensure_ascii=False))
        if ruta == "/api/proyectos":
            return self._enviar(200, json.dumps(proyectos.listar(), ensure_ascii=False))
        if ruta.startswith("/media/"):
            return self._media(ruta[len("/media/"):])
        if ruta.startswith("/demo/"):
            return self._demo(ruta[len("/demo/"):])
        return self._enviar(404, json.dumps({"error": "no encontrado"}))

    def _media(self, relativo):
        partes = [p for p in relativo.split("/") if p and p not in (".", "..")]
        if len(partes) != 2:
            return self._enviar(400, json.dumps({"error": "ruta invalida"}))
        archivo = proyectos.CARPETA / partes[0] / partes[1]
        if not archivo.is_file():
            return self._enviar(404, json.dumps({"error": "no existe"}))
        tipos = {".mp4": "video/mp4", ".srt": "text/plain", ".jpg": "image/jpeg", ".json": "application/json"}
        return self._enviar(200, archivo.read_bytes(), tipos.get(archivo.suffix.lower(), "application/octet-stream"))

    def _demo(self, nombre):
        """Muestra fija del render de prueba, sin exponer el resto de la carpeta salidas."""
        mapa = {"video.mp4": ("prueba_arena.mp4", "video/mp4"),
                "video.srt": ("prueba_arena.srt", "text/plain"),
                "hoja.jpg": ("prueba_arena_hoja.jpg", "image/jpeg"),
                "portada.jpg": ("prueba_arena_portada.jpg", "image/jpeg")}
        if nombre not in mapa:
            return self._enviar(404, json.dumps({"error": "no encontrado"}))
        archivo = BASE / "salidas" / mapa[nombre][0]
        if not archivo.is_file():
            return self._enviar(404, json.dumps({"error": "no existe"}))
        return self._enviar(200, archivo.read_bytes(), mapa[nombre][1], {"Cache-Control": "no-store"})

    def do_POST(self):
        if self.path.split("?")[0] != "/api/generar":
            return self._enviar(404, json.dumps({"error": "no encontrado"}))
        with _LOCK:
            if ESTADO["fase"] == "generando":
                return self._enviar(409, json.dumps({"error": "ocupado"}))
        largo = int(self.headers.get("Content-Length") or 0)
        try:
            opciones = json.loads(self.rfile.read(largo).decode("utf-8") or "{}")
        except Exception:
            return self._enviar(400, json.dumps({"error": "json invalido"}))
        if not str(opciones.get("idea", "")).strip():
            return self._enviar(400, json.dumps({"error": "falta la idea"}))
        threading.Thread(target=_producir, args=(opciones,), daemon=True).start()
        return self._enviar(202, json.dumps({"ok": True}))

    def log_message(self, formato, *args):        # consola limpia: el log va a la pagina
        pass


def servir(puerto=PUERTO, abrir=True):
    url = f"http://127.0.0.1:{puerto}"
    print(f"  Web local en {url}   (Ctrl+C para cerrar)")
    if abrir:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    servidor = ThreadingHTTPServer(("127.0.0.1", puerto), Handler)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\n  Cerrado.")
    finally:
        servidor.server_close()


if __name__ == "__main__":
    servir(int(sys.argv[1]) if len(sys.argv) > 1 else PUERTO)
