"""Verificacion del audio (sin Manim): efectos sintetizados, mezcla de voces y musica con ducking.
Ejecutar desde la carpeta del proyecto:    python verificar_audio.py
Necesita solo FFmpeg. Crea archivos temporales en la carpeta 'trabajo_audio'."""
import json, pathlib, subprocess, sys
import motor

T = pathlib.Path("trabajo_audio")
T.mkdir(exist_ok=True)
resultados = []


def ff(*args):
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-300:])


def streams(ruta):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(ruta)],
                       capture_output=True, text=True)
    return r.stdout.split()


def probar(nombre, fn):
    try:
        fn()
        resultados.append((nombre, True, ""))
    except Exception as e:
        resultados.append((nombre, False, f"{type(e).__name__}: {e}"))


video = T / "video.mp4"
ff("-f", "lavfi", "-i", "color=c=blue:s=320x180:d=12:r=15", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(video))
voz1, voz2, musica = T / "voz1.wav", T / "voz2.wav", T / "musica.wav"
ff("-f", "lavfi", "-i", "sine=f=220:d=3", str(voz1))
ff("-f", "lavfi", "-i", "sine=f=330:d=3", str(voz2))
ff("-f", "lavfi", "-i", "sine=f=110:d=5", str(musica))


def t_sfx():
    for tipo in motor.SFX_DEF:
        assert motor.generar_sfx(tipo, T) is not None, f"no se pudo generar el efecto '{tipo}'"


def t_solo_efectos():
    ef = [{"t": 1.0, "tipo": "whoosh"}, {"t": 3.0, "tipo": "impacto"}, {"t": 5.0, "tipo": "magia"}]
    ok, err = motor.mezclar_audio(video, {}, {}, ef, None, 0.2, T / "a.mp4", T)
    assert ok, err
    assert "audio" in streams(T / "a.mp4"), "la salida no tiene audio"


def t_voces_y_efectos():
    ok, err = motor.mezclar_audio(video, {0: voz1, 1: voz2}, {"0": 1.0, "1": 5.0},
                                  [{"t": 4.2, "tipo": "ping"}], None, 0.2, T / "b.mp4", T)
    assert ok, err
    assert "audio" in streams(T / "b.mp4")


def t_musica_con_ducking():
    ok, err = motor.mezclar_audio(video, {0: voz1}, {"0": 2.0}, [{"t": 6.0, "tipo": "trueno"}],
                                  musica, 0.2, T / "c.mp4", T)
    assert ok, err
    assert "audio" in streams(T / "c.mp4")
    d = motor.duracion(T / "c.mp4")
    assert abs(d - 12.0) < 0.6, f"duracion inesperada: {d}"


def t_solo_musica():
    ok, err = motor.mezclar_audio(video, {}, {}, [], musica, 0.2, T / "d.mp4", T)
    assert ok, err


probar("efectos de sonido sintetizados (6)", t_sfx)
probar("solo efectos", t_solo_efectos)
probar("voces + efectos", t_voces_y_efectos)
probar("voces + efectos + musica con ducking", t_musica_con_ducking)
probar("solo musica", t_solo_musica)

print("\n=== VERIFICACION DE AUDIO ===")
for n, ok, err in resultados:
    print(("OK    " if ok else "FALLO ") + n + ("" if ok else "  ->  " + err))
print(f"\n{sum(1 for _, ok, _ in resultados if ok)} de {len(resultados)} pruebas OK")
sys.exit(0 if all(ok for _, ok, _ in resultados) else 1)
