"""Escena de Manim controlada por un guion (sin IA). La usa motor.py automaticamente.
Lee 'pasos.json' (en la carpeta de trabajo) y dibuja personaje, objetos, globos y efectos.
"""
import json
import textwrap
from manim import *
from personaje import *

MIN_SEG = 32  # el video nunca dura menos que esto

POSICIONES = [(2.8, 0.3), (5.3, 0.3), (5.3, -1.2)]


def objeto(nombre):
    """Dibujos simples de caricatura. Si el nombre no existe, hace una caja con el nombre."""
    n = nombre.lower().strip()
    kw = dict(stroke_color=BLACK, stroke_width=GROSOR)
    if n == "tierra":
        o = VGroup(Circle(radius=1, fill_color="#3A86FF", fill_opacity=1, **kw),
                   Ellipse(width=0.8, height=0.5, fill_color="#6BCB77", fill_opacity=1,
                           stroke_width=0).move_to(LEFT * 0.3 + UP * 0.35),
                   Ellipse(width=0.5, height=0.7, fill_color="#6BCB77", fill_opacity=1,
                           stroke_width=0).move_to(RIGHT * 0.35 + DOWN * 0.2),
                   Ellipse(width=0.4, height=0.3, fill_color="#6BCB77", fill_opacity=1,
                           stroke_width=0).move_to(LEFT * 0.35 + DOWN * 0.5))
        h = 2.0
    elif n == "luna":
        o = VGroup(Circle(radius=0.7, fill_color="#D9D9D9", fill_opacity=1, **kw),
                   Circle(radius=0.12, fill_color="#B5B5B5", fill_opacity=1, stroke_width=0).move_to(LEFT * 0.25 + UP * 0.2),
                   Circle(radius=0.09, fill_color="#B5B5B5", fill_opacity=1, stroke_width=0).move_to(RIGHT * 0.22 + DOWN * 0.1),
                   Circle(radius=0.07, fill_color="#B5B5B5", fill_opacity=1, stroke_width=0).move_to(LEFT * 0.1 + DOWN * 0.3))
        h = 1.4
    elif n == "sol":
        rayos = VGroup(*[Line(UP * 0.9, UP * 1.3, color="#FFB703", stroke_width=8).rotate(a, about_point=ORIGIN)
                         for a in np.arange(0, TAU, TAU / 8)])
        o = VGroup(rayos, Circle(radius=0.7, fill_color="#FFE066", fill_opacity=1, **kw))
        h = 2.0
    elif n == "manzana":
        o = VGroup(Circle(radius=0.7, fill_color="#E63946", fill_opacity=1, **kw),
                   Line(UP * 0.65, UP * 0.95, color="#6B4226", stroke_width=8),
                   Ellipse(width=0.4, height=0.2, fill_color="#6BCB77", fill_opacity=1,
                           stroke_color=BLACK, stroke_width=3).move_to(UP * 0.85 + RIGHT * 0.25))
        h = 1.6
    elif n == "pelota":
        o = VGroup(Circle(radius=0.7, fill_color="#FF9F1C", fill_opacity=1, **kw),
                   Line(LEFT * 0.7, RIGHT * 0.7, color=BLACK, stroke_width=4),
                   Line(UP * 0.7, DOWN * 0.7, color=BLACK, stroke_width=4))
        h = 1.4
    elif n == "estrella":
        o = Star(n=5, outer_radius=0.9, inner_radius=0.4, fill_color="#FFE066", fill_opacity=1, **kw)
        h = 1.8
    elif n == "cohete":
        o = VGroup(Triangle(fill_color="#FF9F1C", fill_opacity=1, stroke_width=4, stroke_color=BLACK)
                   .scale(0.3).rotate(PI).move_to(DOWN * 1.15),
                   Ellipse(width=0.9, height=2.0, fill_color=WHITE, fill_opacity=1, **kw),
                   Triangle(fill_color="#E63946", fill_opacity=1, stroke_width=4, stroke_color=BLACK)
                   .scale(0.42).move_to(UP * 1.1),
                   Circle(radius=0.2, fill_color="#8ECAE6", fill_opacity=1, stroke_width=4, stroke_color=BLACK)
                   .move_to(UP * 0.2))
        h = 2.2
    elif n == "idea":
        o = VGroup(Circle(radius=0.6, fill_color="#FFE066", fill_opacity=1, **kw),
                   RoundedRectangle(corner_radius=0.08, width=0.5, height=0.3, fill_color="#9AA0A6",
                                    fill_opacity=1, stroke_width=4, stroke_color=BLACK).move_to(DOWN * 0.75))
        h = 1.6
    elif n == "nube":
        o = VGroup(*[Circle(radius=r, fill_color=WHITE, fill_opacity=1, **kw).shift(d)
                     for r, d in [(0.4, LEFT * 0.5), (0.55, ORIGIN), (0.4, RIGHT * 0.5)]])
        h = 1.2
    elif n == "flecha_abajo":
        o = Arrow(UP * 0.9, DOWN * 0.9, buff=0, color="#E63946", stroke_width=14)
        h = 1.8
    elif n == "flecha_arriba":
        o = Arrow(DOWN * 0.9, UP * 0.9, buff=0, color="#6BCB77", stroke_width=14)
        h = 1.8
    elif n == "cofre":
        o = VGroup(RoundedRectangle(corner_radius=0.1, width=1.8, height=1.1, fill_color="#9C6B3F",
                                    fill_opacity=1, **kw),
                   Line(LEFT * 0.9 + UP * 0.2, RIGHT * 0.9 + UP * 0.2, color=BLACK, stroke_width=5),
                   Rectangle(width=0.25, height=0.3, fill_color="#FFD166", fill_opacity=1,
                             stroke_color=BLACK, stroke_width=3).move_to(UP * 0.2))
        h = 1.4
    elif n == "medusa":
        serp = VGroup(*[ArcBetweenPoints(0.55 * np.array([np.cos(a), np.sin(a), 0]),
                                         1.05 * np.array([np.cos(a + 0.25), np.sin(a + 0.25), 0]),
                                         angle=1.2, color="#2E8B57", stroke_width=7)
                        for a in np.arange(0.2, PI, PI / 6)])
        cara = VGroup(Circle(radius=0.6, fill_color="#6BCB77", fill_opacity=1, **kw),
                      Circle(radius=0.16, fill_color=WHITE, fill_opacity=1, stroke_color=BLACK,
                             stroke_width=3).move_to(LEFT * 0.24 + UP * 0.1),
                      Circle(radius=0.16, fill_color=WHITE, fill_opacity=1, stroke_color=BLACK,
                             stroke_width=3).move_to(RIGHT * 0.24 + UP * 0.1),
                      Dot(LEFT * 0.24 + UP * 0.1, radius=0.06, color=BLACK),
                      Dot(RIGHT * 0.24 + UP * 0.1, radius=0.06, color=BLACK),
                      Line(LEFT * 0.2 + DOWN * 0.25, RIGHT * 0.2 + DOWN * 0.25, color=BLACK, stroke_width=5))
        o = VGroup(serp, cara)
        h = 2.0
    elif n == "espada":
        o = VGroup(Arc(radius=0.9, start_angle=-0.3, angle=1.5, stroke_color="#C0C7D1", stroke_width=10),
                   Line(DOWN * 0.1, DOWN * 0.5, color="#6B4226", stroke_width=10).shift(LEFT * 0.6 + DOWN * 0.45))
        h = 1.6
    elif n == "escudo":
        o = VGroup(Circle(radius=0.9, fill_color="#CD7F32", fill_opacity=1, **kw),
                   Circle(radius=0.6, fill_opacity=0, stroke_color="#8C5A1C", stroke_width=5),
                   Circle(radius=0.2, fill_color="#FFD166", fill_opacity=1, stroke_color=BLACK, stroke_width=3))
        h = 1.9
    elif n == "espejo":
        o = VGroup(Circle(radius=0.75, fill_color="#DDE7EE", fill_opacity=1, **kw),
                   Circle(radius=0.55, fill_color="#BFD7EA", fill_opacity=1, stroke_width=0),
                   Line(DOWN * 0.75, DOWN * 1.4, color="#6B4226", stroke_width=10))
        h = 2.2
    elif n == "casco":
        domo = Arc(radius=0.8, start_angle=0, angle=PI)
        domo.add_line_to(domo.get_start())
        domo.set_fill("#C0C7D1", 1)
        domo.set_stroke(BLACK, 6)
        o = VGroup(domo, Ellipse(width=0.5, height=0.17, fill_color=WHITE, fill_opacity=1,
                                 stroke_color=BLACK, stroke_width=3).rotate(0.4).move_to(LEFT * 0.85 + UP * 0.3))
        h = 1.2
    elif n in ("sandalias", "alas"):
        ala = VGroup(*[Ellipse(width=0.9, height=0.25, fill_color=WHITE, fill_opacity=1, stroke_color=BLACK,
                               stroke_width=3).rotate(0.3 + 0.2 * k).shift(UP * 0.18 * k + LEFT * 0.05 * k)
                       for k in range(4)])
        o = ala if n == "alas" else VGroup(Ellipse(width=1.2, height=0.35, fill_color="#9C6B3F",
                                                   fill_opacity=1, **kw).shift(DOWN * 0.3),
                                           ala.scale(0.8).shift(UP * 0.1 + LEFT * 0.3))
        h = 1.4
    elif n == "bolsa":
        o = VGroup(RoundedRectangle(corner_radius=0.25, width=1.3, height=1.4, fill_color="#9C6B3F",
                                    fill_opacity=1, **kw),
                   Triangle(fill_color="#7A4F2D", fill_opacity=1, stroke_color=BLACK,
                            stroke_width=4).rotate(PI).scale(0.55).move_to(UP * 0.45))
        h = 1.6
    elif n == "corona":
        o = Polygon([-0.7, -0.3, 0], [0.7, -0.3, 0], [0.7, 0.3, 0], [0.35, 0.0, 0], [0, 0.45, 0],
                    [-0.35, 0.0, 0], [-0.7, 0.3, 0], fill_color="#FFD166", fill_opacity=1, **kw)
        h = 1.1
    elif n == "piedra":
        o = Polygon([-0.9, -0.6, 0], [-0.6, 0.4, 0], [0, 0.8, 0], [0.7, 0.4, 0], [0.9, -0.6, 0],
                    fill_color="#8D99AE", fill_opacity=1, **kw)
        h = 1.4
    elif n == "monstruo":
        o = VGroup(Ellipse(width=2.8, height=1.5, fill_color="#2A9D8F", fill_opacity=1, **kw),
                   Triangle(fill_color="#1F7A70", fill_opacity=1, stroke_color=BLACK,
                            stroke_width=5).scale(0.5).move_to(UP * 0.95),
                   Circle(radius=0.2, fill_color=WHITE, fill_opacity=1, stroke_color=BLACK,
                          stroke_width=4).move_to(RIGHT * 0.6 + UP * 0.2),
                   Dot(RIGHT * 0.65 + UP * 0.2, radius=0.08, color=BLACK),
                   *[Triangle(fill_color=WHITE, fill_opacity=1, stroke_color=BLACK, stroke_width=3)
                     .rotate(PI).scale(0.12).move_to(RIGHT * (0.3 + 0.3 * k) + DOWN * 0.35) for k in range(3)])
        h = 1.9
    elif n == "rayo":
        o = Polygon([-0.2, 1.0, 0], [0.5, 1.0, 0], [0.1, 0.2, 0], [0.6, 0.2, 0], [-0.3, -1.0, 0],
                    [-0.1, -0.1, 0], [-0.6, -0.1, 0], fill_color="#FFE066", fill_opacity=1, **kw)
        h = 2.0
    elif n == "ojo":
        o = VGroup(Ellipse(width=1.3, height=0.9, fill_color=WHITE, fill_opacity=1, **kw),
                   Circle(radius=0.25, fill_color="#2A9D8F", fill_opacity=1, stroke_color=BLACK, stroke_width=3),
                   Dot(radius=0.1, color=BLACK))
        h = 1.0
    else:
        t = Text(nombre, font_size=34, color=BLACK)
        o = VGroup(RoundedRectangle(corner_radius=0.25, width=t.width + 0.7, height=t.height + 0.6,
                                    fill_color="#FFE066", fill_opacity=1, **kw), t)
        h = None
    if h:
        o.scale_to_fit_height(h)
    return o


LADOS_DEF = ["izquierda", "derecha", "centro"]
POS_UNO = [(2.8, 0.3), (5.3, 0.3), (5.3, -1.2)]       # un solo personaje: objetos a la derecha
PELO_DEF = ["#2B2B2B", "#5C3A21", "#C1440E", "#E9C46A"]
TRAJE_DEF = ["blanco", "azul", "naranja", "violeta"]
Y_CABEZA = 0.25                                       # altura de la cabeza en reposo (palitos)
Y_SOMBRA = -2.68                                      # donde cae la sombra
PLANOS = {"general": 1.0, "medio": 0.82, "cerrado": 0.68}   # escala del encuadre 2D (solo acercamientos)


def x_lado(lado, n):
    """Posicion horizontal segun el lado y la cantidad de personajes (mas juntos que antes)."""
    lado = (lado or "").lower()
    izq = {1: -5.0, 2: -2.7}.get(n, -3.9)
    if lado in ("izquierda", "izq"):
        return izq
    if lado in ("derecha", "der"):
        return 5.0 if n == 1 else -izq
    if lado == "centro":
        return 0.0
    return None


def ritmo(texto, emocion=""):
    """Ritmo de cada frase (contraste, no metronomo): pausa previa, entrada del globo, pausa
    posterior y enfasis. Dudas y preguntas respiran; los gritos y emociones fuertes entran rapido."""
    t = texto or ""
    pre, entrada, post, enfasis = 0.0, 0.25, 0.0, False
    if "..." in t or "…" in t:
        pre += 0.35
        post += 0.15
    if t.strip().endswith("?"):
        pre += 0.15
    if "!" in t:
        entrada, enfasis = 0.15, True
    if emocion in ("enojado", "sorpresa", "miedo", "risa"):
        entrada, enfasis = 0.15, True
    if emocion in ("triste", "pensando", "verguenza"):
        pre += 0.3
        post += 0.25
    return {"pre": pre, "entrada": entrada, "post": post, "enfasis": enfasis}


class EscenaGuion(MovingCameraScene):
    def _t(self):
        try:
            return float(self.time)
        except Exception:
            return float(self.renderer.time)

    def construct(self):
        datos = json.load(open("pasos.json", encoding="utf-8"))
        pasos, cfg = datos["pasos"], datos.get("cfg", {})
        estilo = cfg.get("estilo", "caricatura")
        elenco = cfg.get("elenco") or [{"nombre": "_", "tez": "", "simbolo": "", "lado": ""}]
        ncast = len(elenco)
        varios = ncast > 1
        principal = elenco[0]["nombre"]
        tiempos = {}
        efectos = []                                   # sonidos que debe mezclar motor.py

        def registrar(tipo):
            efectos.append({"t": round(self._t(), 3), "tipo": tipo})

        SFX_HOOK["f"] = registrar

        fondo_tipo = cfg.get("fondo", "cielo")
        fondo_actual = crear_fondo(fondo_tipo)
        self.add(fondo_actual)
        SUELO["color"] = COLOR_SUELO.get(fondo_tipo, "#E0E0E0")
        FONDO_ESTADO["energia"] = 0.0
        FONDO_ESTADO["oscuro"] = fondo_tipo in ("cueva", "noche")
        # velos 2D que tiñen SOLO el fondo (quedan detras de personajes y sombras)
        velo = Rectangle(width=24, height=14, fill_color=BLACK, fill_opacity=0, stroke_width=0)
        velo_verde = Rectangle(width=24, height=14, fill_color="#2E8B57", fill_opacity=0, stroke_width=0)
        velo.set_z_index(-5)
        velo_verde.set_z_index(-5)
        self.add(velo, velo_verde)

        chars, slots, presentes = {}, {}, set()
        for k, d in enumerate(elenco):
            x = x_lado(d.get("lado"), ncast)
            if x is None:
                x = -5.0 if not varios else x_lado(LADOS_DEF[min(k, 2)], ncast)
            if estilo == "palitos":
                p = Palitos(tez=d.get("tez") or "clara", simbolo=d.get("simbolo", ""),
                            genero=d.get("genero", ""),
                            pelo=d.get("pelo") or PELO_DEF[k % len(PELO_DEF)],
                            ropa=d.get("ropa") or "griega",
                            traje=d.get("traje") or TRAJE_DEF[k % len(TRAJE_DEF)])
                p.shift(np.array([x, Y_CABEZA, 0]) - p.cabeza.get_center())
            else:
                piel = color_tez(d["tez"]) if d.get("tez") else PALETA["piel"]
                p = Personaje(color_piel=piel, color_ropa=cfg.get("color", PALETA["ropa"]))
                p.move_to(np.array([x, 0.2, 0]))
            chars[d["nombre"]] = p
            slots[d["nombre"]] = x

        estado = {"globo": None, "mirada_x": None, "lineas": 0,
                  "escala": 1.0, "cx": 0.0, "cy": 0.0, "sigue": None}
        objetos = {}
        sombras = {}

        # ---- sombras bajo los pies (solo palitos) ----
        def poner_sombra(n):
            if estilo != "palitos" or n in sombras:
                return
            sm = Ellipse(width=1.4, height=0.28, fill_color=BLACK, fill_opacity=0.25, stroke_width=0)
            sm.set_z_index(-1)
            sm.move_to(np.array([float(chars[n].cabeza.get_center()[0]), Y_SOMBRA, 0]))
            sombras[n] = sm
            self.add(sm)

        def quitar_sombra(n):
            sm = sombras.pop(n, None)
            if sm is not None:
                self.remove(sm)

        # ---- el fondo se mueve solo y reacciona a los personajes (se ejecuta en cada cuadro) ----
        reloj = {"T": 0.0}

        def maestro(dt):
            reloj["T"] += dt
            FONDO_ESTADO["energia"] = max(0.0, FONDO_ESTADO["energia"] - dt * 0.7)
            xs = [float(chars[n].cabeza.get_center()[0]) for n in presentes]
            FONDO_ESTADO["par"] = -0.05 * (sum(xs) / len(xs)) if xs else 0.0
            animar_fondo(fondo_actual, reloj["T"], dt)
            for n, sm in sombras.items():
                c = chars[n].cabeza.get_center()
                f = max(0.4, 1.0 - 0.18 * max(0.0, float(c[1]) - Y_CABEZA))
                sm.stretch_to_fit_width(1.4 * f)
                sm.move_to(np.array([float(c[0]), Y_SOMBRA, 0]))
                sm.set_fill(BLACK, opacity=0.25 * f)
            if estado["sigue"] in presentes:          # la camara acompana (paneo 2D suave) una embestida
                marco = self.camera.frame
                objetivo = float(np.clip(0.3 * float(chars[estado["sigue"]].cabeza.get_center()[0]), -0.8, 0.8))
                actual = float(marco.get_center()[0])
                marco.move_to(np.array([actual + (objetivo - actual) * min(1.0, dt * 6.0), estado["cy"], 0]))

        self.add_updater(maestro)

        def quien_es(n):
            return n if n in chars else principal

        def asegurar(n):
            if n not in presentes:
                chars[n].aparecer(self)
                chars[n].parpadear(self)
                presentes.add(n)
                poner_sombra(n)

        def destino_x(n, x):
            d = chars[n].get_center().copy()
            d[0] = x
            return d

        def quitar_globo():
            if estado["globo"] is not None:
                self.play(FadeOut(estado["globo"]), run_time=0.2)
                estado["globo"] = None

        # ---- encuadres 2D (solo traslacion y escala en el plano; sin profundidad) ----
        def anim_plano(esc, cx, cy, rate=smooth):
            marco = self.camera.frame
            factor = esc / estado["escala"]
            estado["escala"], estado["cx"], estado["cy"] = esc, cx, cy
            return marco.animate(rate_func=rate).scale(factor).move_to(np.array([cx, cy, 0]))

        def centro_plano(esc, n):
            """Centro del encuadre sobre un personaje, sin salirse del fondo (que es 12% mas grande)."""
            if esc >= 0.999:
                return 0.0, 0.0
            lim_x = 0.56 * config.frame_width - config.frame_width * esc / 2 - 0.05
            lim_y = 0.56 * config.frame_height - config.frame_height * esc / 2 - 0.05
            nombre = quien_es(n) if n else None
            if nombre in presentes:
                c = chars[nombre].cabeza.get_center()
                return (float(np.clip(c[0], -lim_x, lim_x)), float(np.clip(c[1] + 0.9, -lim_y, lim_y)))
            return 0.0, 0.0

        def plano(tipo, n=None, run_time=0.45):
            esc = PLANOS.get(tipo, 1.0)
            cx, cy = centro_plano(esc, n)
            if (abs(esc - estado["escala"]) < 1e-3 and abs(cx - estado["cx"]) < 1e-3
                    and abs(cy - estado["cy"]) < 1e-3):
                return
            self.play(anim_plano(esc, cx, cy), run_time=run_time)

        def plano_general():
            plano("general")

        def entrar_caminando(n, lado):
            plano_general()
            quitar_globo()
            x = x_lado(lado, ncast)
            if x is None:
                x = slots[n]
            if n in presentes:
                chars[n].caminar_a(self, destino_x(n, x), 2.0)
                slots[n] = x
                return
            p = chars[n]
            ini = -8.6 if x <= 0 else 8.6
            p.shift(RIGHT * (ini - p.cabeza.get_center()[0]))
            self.add(p)
            presentes.add(n)
            poner_sombra(n)
            p.caminar_a(self, destino_x(n, x), 2.2)
            slots[n] = x

        def salir_caminando(n, lado):
            if n not in presentes:
                return
            plano_general()
            quitar_globo()
            p = chars[n]
            x = x_lado(lado, ncast)
            fin = (-8.6 if (x if x is not None else slots[n]) <= 0 else 8.6)
            p.caminar_a(self, destino_x(n, fin), 2.0)
            quitar_sombra(n)
            self.remove(p)
            presentes.discard(n)

        def hacer_globo(texto, p):
            esc = estado["escala"]
            txt = "\n".join(textwrap.wrap(texto, 34 if esc >= 0.8 else 26)) or " "
            t = Text(txt, font_size=26, color=BLACK, line_spacing=0.9)
            caja = RoundedRectangle(corner_radius=0.3, width=t.width + 0.8, height=t.height + 0.6,
                                    fill_color=WHITE, fill_opacity=1, stroke_color=BLACK,
                                    stroke_width=5).move_to(t)
            cola = Triangle(fill_color=WHITE, fill_opacity=1, stroke_color=BLACK,
                            stroke_width=5).scale(0.18).rotate(PI)
            ancho, alto = caja.width, caja.height
            xc = float(p.cabeza.get_center()[0])
            mitad = config.frame_width / 2 * esc          # mitad visible del encuadre actual
            lo, hi = estado["cx"] - mitad + ancho / 2 + 0.2, estado["cx"] + mitad - ancho / 2 - 0.2
            cx = float(np.clip(xc, lo, hi)) if lo <= hi else float(estado["cx"])
            base = float(p.cabeza.get_top()[1]) + 0.55
            g = VGroup(caja, t)
            g.move_to(np.array([cx, base + alto / 2, 0]))
            cola.move_to(np.array([float(np.clip(xc, cx - ancho / 2 + 0.5, cx + ancho / 2 - 0.5)),
                                   base - 0.1, 0]))
            return VGroup(caja, cola, t)

        # ---- recursos de anime: lineas de enfoque, destello, temblor y empuje de encuadre ----
        def color_trazo():
            return WHITE if fondo_tipo in ("cueva", "noche") else BLACK

        def lineas_enfoque(c):
            rs = np.random.RandomState(3)
            dirs = [np.array([np.cos(a), np.sin(a), 0]) for a in np.linspace(0, TAU, 36, endpoint=False)]
            lineas = VGroup(*[Line(c + (1.6 + rs.uniform(0, 0.8)) * d, c + 7.0 * d,
                                   color=color_trazo(), stroke_width=3) for d in dirs])
            lineas.set_z_index(-5)
            return lineas

        def flash(color=WHITE):
            FONDO_ESTADO["energia"] = 1.0
            f = Rectangle(width=24, height=14, fill_color=color, fill_opacity=1, stroke_width=0)
            f.set_z_index(100)
            self.add(f)
            self.wait(0.06)
            self.play(FadeOut(f), run_time=0.15)

        def temblor():
            marco = self.camera.frame
            marco.save_state()
            for dx, dy in ((0.12, 0.08), (-0.2, -0.1), (0.16, 0.1), (-0.1, -0.06)):
                self.play(marco.animate(run_time=0.05).shift(np.array([dx, dy, 0])))
            self.play(Restore(marco), run_time=0.08)

        def dramatico(p, emo):
            """Momento dramatico 2D: golpe de escala en la cara, empuje del encuadre hacia el
            personaje, fondo oscurecido, lineas de enfoque e icono. El encuadre queda cerrado."""
            FONDO_ESTADO["energia"] = 1.0
            c = p.cabeza.get_center()
            enfoque = lineas_enfoque(c)
            self.play(p.cara.animate(rate_func=there_and_back, run_time=0.2).scale(1.18))
            cx, cy = centro_plano(PLANOS["medio"], quien_de(p))
            self.play(*p.emocion_anims(emo), FadeIn(enfoque), velo.animate.set_opacity(0.45),
                      anim_plano(PLANOS["medio"], cx, cy, ease_out_back), run_time=0.3)
            p.icono(self, ICONOS.get(emo, ""), 0.5)
            self.play(FadeOut(enfoque), velo.animate.set_opacity(0.0), run_time=0.3)

        def quien_de(p):
            for nombre, c in chars.items():
                if c is p:
                    return nombre
            return None

        def impacto(sfx_texto, n=None):
            """Golpe 2D: destello, pausa de impacto (hit-stop), temblor, onda y onomatopeya."""
            quitar_globo()
            if n in presentes:
                c = chars[n].cabeza.get_center() + np.array([1.2, 0.8, 0])
            else:
                c = np.array([0.0, 1.3, 0])
            registrar("impacto")
            flash()
            self.wait(0.1)
            temblor()
            golpe(self, sfx_texto, c)

        def decir(i, n, texto, seg, emocion="", con_icono=True, reset_pose=True):
            """Dialogo con ritmo variable: el globo nuevo entra mientras el anterior sale."""
            n = quien_es(n)
            asegurar(n)
            if not texto:
                quitar_globo()
                return
            p = chars[n]
            r = ritmo(texto, emocion)
            if r["pre"] > 0:
                self.wait(r["pre"])
            extra = []
            if hasattr(p, "emocion_anims") and (emocion or p._emocion != "neutra"):
                extra += p.emocion_anims(emocion or "neutra")
            if reset_pose and hasattr(p, "pose_anims") and any(abs(v) > 0.3 for v in p._ang.values()):
                extra += p.pose_anims("neutra", 0.25)
            if emocion in ("enojado", "sorpresa", "miedo"):
                FONDO_ESTADO["energia"] = max(FONDO_ESTADO["energia"], 0.7)
            if hasattr(p, "mirar_anims"):
                if estado["mirada_x"] is not None:     # todos miran el objeto recien mostrado
                    for o in presentes:
                        if hasattr(chars[o], "mirar_anims"):
                            ox = float(chars[o].cabeza.get_center()[0])
                            extra += chars[o].mirar_anims(RIGHT if estado["mirada_x"] > ox else LEFT)
                    estado["mirada_x"] = None
                else:                                   # el que habla y los demas se miran
                    otros = [chars[o] for o in presentes if o != n]
                    if otros:
                        px = float(p.cabeza.get_center()[0])
                        extra += p.mirar_anims(RIGHT if float(otros[0].cabeza.get_center()[0]) > px else LEFT)
                        for o in otros:
                            if hasattr(o, "mirar_anims"):
                                extra += o.mirar_anims(RIGHT if px > float(o.cabeza.get_center()[0]) else LEFT)
            g = hacer_globo(texto, p)
            anims = [FadeIn(g, scale=0.8)]
            if estado["globo"] is not None:
                anims.append(FadeOut(estado["globo"]))
            self.play(*anims, *extra, run_time=r["entrada"])
            estado["globo"] = g
            if emocion and con_icono and hasattr(p, "icono"):
                p.icono(self, ICONOS.get(emocion, ""), 0.3)
            tiempos[str(i)] = self._t()
            t0 = self._t()
            dur = max(0.8, seg - r["entrada"])
            if hasattr(p, "emocion_anims"):
                p.hablar(self, dur, enfasis=r["enfasis"])
            else:
                p.hablar(self, dur)
            estado["lineas"] += 1
            if estado["lineas"] % 3 == 0:               # parpadeo de vez en cuando
                p.parpadear(self)
            resto = seg - r["entrada"] - (self._t() - t0)
            if resto > 0.05:
                self.wait(resto)
            if r["post"] > 0:
                self.wait(r["post"])

        def narrar(i, texto, seg):
            plano_general()
            quitar_globo()
            t = Text("\n".join(textwrap.wrap(texto, 60)), font_size=26, color=WHITE)
            caja = RoundedRectangle(corner_radius=0.2, width=t.width + 0.6, height=t.height + 0.4,
                                    fill_color=BLACK, fill_opacity=0.75, stroke_width=0).move_to(t)
            g = VGroup(caja, t).to_edge(DOWN, buff=0.25)
            self.play(FadeIn(g), run_time=0.2)
            tiempos[str(i)] = self._t()
            self.wait(max(0.5, seg - 0.4))
            self.play(FadeOut(g), run_time=0.2)

        def x_libre():
            """Lugar para un objeto: el mas alejado de los personajes y de otros objetos."""
            xs = [float(chars[n].cabeza.get_center()[0]) for n in presentes]
            xs += [float(o.get_center()[0]) for o in objetos.values()]
            if not xs:
                return 0.0
            cands = (0.0, 2.4, -2.4, 3.4, -3.4, 4.8, -4.8)
            return max(cands, key=lambda c: min(abs(c - x) for x in xs))

        def destello(o):
            """Brillo de reflejo sobre un objeto liso (escudo, espejo)."""
            st = Star(n=4, outer_radius=0.35, inner_radius=0.08, fill_color=WHITE, fill_opacity=1,
                      stroke_width=0).move_to(o.get_center() + np.array([0.4, 0.5, 0]))
            st.set_z_index(55)
            registrar("ping")
            self.play(GrowFromCenter(st), run_time=0.12)
            self.play(FadeOut(st, scale=1.6), run_time=0.15)

        def mostrar(nombre):
            if nombre in objetos:
                return objetos[nombre]
            o = objeto(nombre)
            if varios:
                x, y = x_libre(), 0.4
            else:
                x, y = POS_UNO[min(len(objetos), len(POS_UNO) - 1)]
            o.move_to(RIGHT * x + UP * y)
            self.play(GrowFromCenter(o), run_time=0.7)
            objetos[nombre] = o
            estado["mirada_x"] = float(x)
            FONDO_ESTADO["energia"] = max(FONDO_ESTADO["energia"], 0.4)
            # reacciones del escenario ligadas a la historia (no efectos genericos)
            if nombre == "rayo":                       # Zeus: relampago dorado y temblor
                registrar("trueno")
                flash("#FFE066")
                temblor()
            elif nombre in ("espejo", "escudo"):       # superficie pulida: reflejo
                destello(o)
            elif nombre == "medusa":                   # la Gorgona tine el ambiente de verde
                self.play(velo_verde.animate.set_opacity(0.28), run_time=0.4)
            return o

        def efecto(nombre, ef):
            o = mostrar(nombre)
            c = o.get_center()
            if ef == "caer":
                self.play(o.animate(rate_func=ease_out_bounce, run_time=1.4).move_to([c[0], -1.5, 0]))
                FONDO_ESTADO["energia"] = max(FONDO_ESTADO["energia"], 0.5)
            elif ef == "orbitar":
                centro = objetos["tierra"].get_center() if "tierra" in objetos else RIGHT * (0.0 if varios else POS_UNO[0][0]) + UP * 0.4
                r = 2.4
                self.play(o.animate(run_time=0.5).move_to(centro + RIGHT * r))
                self.play(MoveAlongPath(o, Circle(radius=r, arc_center=centro), rate_func=linear, run_time=4))
            elif ef == "crecer":
                self.play(o.animate(rate_func=ease_out_back, run_time=0.8).scale(1.4))
            elif ef == "temblar":
                for dx in (0.15, -0.3, 0.3, -0.3, 0.15):
                    self.play(o.animate(run_time=0.08).shift(RIGHT * dx))
            elif ef == "girar":
                self.play(Rotate(o, angle=TAU, run_time=1.5, rate_func=smooth))
            elif ef == "subir":
                self.play(o.animate(rate_func=ease_out_back, run_time=1.6).shift(UP * 1.5))
            elif ef == "latir":
                self.play(o.animate(rate_func=there_and_back, run_time=0.7).scale(1.25))
            elif ef == "flotar":
                for _ in range(2):
                    self.play(o.animate(rate_func=there_and_back, run_time=0.9).shift(UP * 0.3))
            elif ef == "desaparecer":
                salida = [FadeOut(o)]
                if nombre == "medusa":
                    salida.append(velo_verde.animate.set_opacity(0.0))
                self.play(*salida, run_time=0.6)
                objetos.pop(nombre, None)
            else:
                self.play(Indicate(o))

        def emocionar(i, n, emo, texto, seg):
            """Emocion con momento dramatico: el encuadre se cierra sobre el personaje mientras
            habla y vuelve al plano anterior al terminar."""
            n = quien_es(n)
            asegurar(n)
            if hasattr(chars[n], "emocion_anims"):
                previo = (estado["escala"], estado["cx"], estado["cy"])
                dramatico(chars[n], emo)
                decir(i, n, texto, seg, emo, con_icono=False)
                if abs(previo[0] - estado["escala"]) > 1e-3 or abs(previo[1] - estado["cx"]) > 1e-3:
                    self.play(anim_plano(*previo), run_time=0.4)
            else:                                   # estilo caricatura
                chars[n].expresion(self, "sorpresa")
                decir(i, n, texto, seg)
                chars[n].expresion(self, "feliz")

        def cambiar_fondo(tipo_nuevo, tr="fundido"):
            """Transiciones: fundido (paso del tiempo), corte (accion) o barrido diagonal con
            los colores de la cenefa (cambio de lugar con energia)."""
            nonlocal fondo_actual, fondo_tipo
            plano_general()
            quitar_globo()
            nuevo = crear_fondo(tipo_nuevo)
            if tr == "barrido":
                banda = VGroup(
                    Rectangle(width=22, height=16, fill_color="#1D3557", fill_opacity=1, stroke_width=0),
                    Rectangle(width=0.2, height=16, fill_color="#FFD166", fill_opacity=1, stroke_width=0)
                    .move_to(np.array([10.3, 0, 0])),
                    Rectangle(width=0.45, height=16, fill_color="#FFD166", fill_opacity=1, stroke_width=0)
                    .move_to(np.array([10.9, 0, 0])))
                banda.rotate(0.25)                      # diagonal dentro del plano (2D)
                banda.set_z_index(90)
                banda.move_to(np.array([-24.0, 0, 0]))
                self.add(banda)
                registrar("whoosh")
                self.play(banda.animate(rate_func=ease_in_quad, run_time=0.35).move_to(np.array([0.0, 0, 0])))
                self.remove(fondo_actual)
                self.add(nuevo)
                self.play(banda.animate(rate_func=ease_out_quad, run_time=0.35).move_to(np.array([24.0, 0, 0])))
                self.remove(banda)
            elif tr == "corte":
                self.remove(fondo_actual)
                self.add(nuevo)
                f = Rectangle(width=24, height=14, fill_color=WHITE, fill_opacity=1, stroke_width=0)
                f.set_z_index(100)
                self.add(f)
                self.wait(0.05)
                self.play(FadeOut(f), run_time=0.1)
            else:
                self.play(FadeOut(fondo_actual), FadeIn(nuevo), run_time=0.8)
            fondo_actual, fondo_tipo = nuevo, tipo_nuevo
            SUELO["color"] = COLOR_SUELO.get(tipo_nuevo, "#E0E0E0")
            FONDO_ESTADO["oscuro"] = tipo_nuevo in ("cueva", "noche")

        for i, paso in enumerate(pasos):
            tipo, texto, seg = paso["tipo"], paso.get("texto", ""), paso.get("seg", 3.0)
            quien = paso.get("quien") or principal
            if tipo == "titulo":
                plano_general()
                t = Text(texto, font_size=46, color=color_trazo()).to_edge(UP, buff=0.85)
                arriba = greca().move_to(np.array([0, 3.72, 0]))
                abajo = greca().move_to(np.array([0, -3.72, 0]))
                self.play(Write(t), FadeIn(arriba, shift=DOWN * 0.3), FadeIn(abajo, shift=UP * 0.3), run_time=1.2)
                if not varios:
                    asegurar(principal)
                self.wait(1.0)
                self.play(FadeOut(t), FadeOut(arriba), FadeOut(abajo), run_time=0.4)
            elif tipo == "fondo":
                cambiar_fondo(paso.get("texto", "cielo"), paso.get("transicion", "fundido"))
            elif tipo == "pausa":                      # silencio dramatico: el cuadro respira
                self.wait(float(paso.get("dur", 0.5)))
            elif tipo == "plano":
                plano(paso.get("plano", "general"), paso.get("quien"))
            elif tipo == "pose":
                n = quien_es(quien)
                asegurar(n)
                if hasattr(chars[n], "pose"):
                    chars[n].pose(self, paso.get("pose", "neutra"), 0.2)
                decir(i, n, texto, seg, reset_pose=False)
            elif tipo == "entra":
                entrar_caminando(quien_es(quien), paso.get("lado", ""))
            elif tipo == "sale":
                salir_caminando(quien_es(quien), paso.get("lado", ""))
            elif tipo == "camina":
                n = quien_es(quien)
                asegurar(n)
                plano_general()
                quitar_globo()
                x = x_lado(paso.get("lado", ""), ncast)
                if x is None:
                    x = slots[n]
                chars[n].caminar_a(self, destino_x(n, x), 2.0)
                slots[n] = x
            elif tipo == "saluda":
                n = quien_es(quien)
                asegurar(n)
                if hasattr(chars[n], "saludar"):
                    chars[n].saludar(self)
                else:
                    chars[n].saltar(self, 1.0)
                decir(i, n, texto, seg)
            elif tipo == "petrifica":                  # de abajo hacia arriba, con grietas
                n = quien_es(quien)
                asegurar(n)
                quitar_globo()
                registrar("piedra")
                if hasattr(chars[n], "petrificar"):
                    chars[n].petrificar(self)
                    temblor()
                else:
                    self.play(chars[n].animate(run_time=1.2).set_color("#8D99AE"))
                self.wait(0.4)                         # se sostiene el momento antes de seguir
                decir(i, n, texto, seg)
            elif tipo in ("dice", "habla"):
                decir(i, quien, texto, seg, paso.get("emocion", ""))
            elif tipo == "narra":
                narrar(i, texto, seg)
            elif tipo == "muestra":
                asegurar(quien_es(quien))
                mostrar(paso["objeto"])
                decir(i, quien, texto, seg)
            elif tipo == "mueve":
                asegurar(quien_es(quien))
                efecto(paso["objeto"], paso.get("efecto", "brillar"))
                decir(i, quien, texto, seg)
            elif tipo == "salta":
                n = quien_es(quien)
                asegurar(n)
                chars[n].saltar(self, 1.2)
                decir(i, n, texto, seg)
            elif tipo == "emocion":
                emocionar(i, quien, paso.get("emocion", "sorpresa"), texto, seg)
            elif tipo == "sorpresa":
                emocionar(i, quien, "sorpresa", texto, seg)
            elif tipo == "embiste":
                n = quien_es(quien)
                asegurar(n)
                plano_general()
                quitar_globo()
                x = x_lado(paso.get("lado", ""), ncast)
                if x is None:
                    x = slots[n]
                if hasattr(chars[n], "embestida"):
                    estado["sigue"] = n                # la camara acompana el movimiento
                    chars[n].embestida(self, destino_x(n, x))
                    estado["sigue"] = None
                    self.play(self.camera.frame.animate(run_time=0.3).move_to(np.array([0.0, 0.0, 0.0])))
                else:
                    chars[n].caminar_a(self, destino_x(n, x), 1.0)
                slots[n] = x
            elif tipo == "poder":
                n = quien_es(quien)
                asegurar(n)
                quitar_globo()
                if hasattr(chars[n], "pose_poder"):
                    self.play(velo.animate.set_opacity(0.4), run_time=0.2)
                    chars[n].pose_poder(self)
                    self.play(velo.animate.set_opacity(0.0), run_time=0.25)
                    self.wait(0.3)                     # hold tras el poder
                decir(i, n, texto, seg)
            elif tipo == "impacto":
                impacto(paso.get("sfx") or "¡PUM!", paso.get("quien"))
                self.wait(0.3)
            elif tipo == "limpia":
                if objetos:
                    self.play(*[FadeOut(o) for o in objetos.values()], velo_verde.animate.set_opacity(0.0),
                              run_time=0.5)
                    objetos.clear()
            elif tipo == "fin":
                n = quien_es(quien)
                asegurar(n)
                chars[n].saltar(self, 1.0)
                decir(i, n, texto, seg)

        plano_general()
        if self._t() < MIN_SEG:
            self.wait(MIN_SEG - self._t())
        self.wait(1.5)
        self.remove_updater(maestro)
        SFX_HOOK["f"] = None
        json.dump(tiempos, open("tiempos.json", "w", encoding="utf-8"))
        json.dump(efectos, open("efectos.json", "w", encoding="utf-8"))
