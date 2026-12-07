"""Caja de herramientas de caricatura para Manim (la usa el agente automaticamente).
Personaje reutilizable con parpadeo, habla, salto con squash & stretch, globos de dialogo
y fondos. Importar con: from personaje import *
"""
from manim import *
import numpy as np
import manim.utils.rate_functions as _rf

# `from manim import *` no siempre trae todas las curvas ease_*; las traemos a mano.
# Como este archivo se importa con `from personaje import *`, tambien quedan
# disponibles para el codigo que escribe el agente.
for _nombre in ("smooth", "linear", "there_and_back", "ease_in_quad", "ease_out_quad",
                "ease_in_out_quad", "ease_in_sine", "ease_out_sine", "ease_in_out_sine",
                "ease_out_back", "ease_in_back", "ease_in_out_back", "ease_out_bounce",
                "ease_in_cubic", "ease_out_cubic", "ease_in_out_cubic", "ease_in_expo", "ease_out_expo",
                "ease_in_out_expo", "rush_from", "rush_into"):
    globals()[_nombre] = getattr(_rf, _nombre, _rf.smooth)

PALETA = {"piel": "#FFD166", "ropa": "#4D96FF", "acento": "#FF6B6B",
          "verde": "#6BCB77", "cielo": "#BDE6FF", "suelo": "#8BD17C",
          "oscuro": "#2B2D42"}
# Paleta calida opcional (arena de sumo, madera, terracota). No cambia los videos viejos:
# solo se usa cuando el guion pide 'paleta: calida' o el estilo 'caricatura' la activa.
PALETA_CALIDA = {"piel": "#E8B27A", "ropa": "#8C3B2E", "acento": "#E07A5F",
                 "crema": "#F2E3C6", "terracota": "#C05A3E", "oliva": "#7A7A3F",
                 "carbon": "#2B211D", "vino": "#6B2737", "madera": "#7A4B2A"}
# Paleta oscura basada en el video de referencia (yakuza/sumo): fondos negros, trajes
# oscuros, piel tostada, acentos amarillos. Solo se usa con 'paleta: oscuro'.
PALETA_OSCURA = {"piel": "#E5C39D", "ropa": "#2B2B2B", "acento": "#FFFF00",
                 "crema": "#C8C3B4", "terracota": "#806040", "oliva": "#4A4A4A",
                 "carbon": "#1B1412", "vino": "#000040", "madera": "#6B3F24"}
GROSOR = 6  # contorno grueso = estilo caricatura


class Personaje(VGroup):
    """Personaje con cabeza, ojos, boca y cuerpo. Se mueve como un solo objeto."""

    def __init__(self, color_piel=PALETA["piel"], color_ropa=PALETA["ropa"], **kw):
        super().__init__(**kw)
        self.cuerpo = RoundedRectangle(
            corner_radius=0.4, width=1.4, height=1.5, fill_color=color_ropa,
            fill_opacity=1, stroke_color=BLACK, stroke_width=GROSOR).shift(DOWN * 1.35)
        self.cabeza = Circle(
            radius=0.95, fill_color=color_piel, fill_opacity=1,
            stroke_color=BLACK, stroke_width=GROSOR)
        self.ojo_i = self._ojo(LEFT * 0.38 + UP * 0.2)
        self.ojo_d = self._ojo(RIGHT * 0.38 + UP * 0.2)
        self.pupila_i = Dot(radius=0.09, color=BLACK).move_to(self.ojo_i)
        self.pupila_d = Dot(radius=0.09, color=BLACK).move_to(self.ojo_d)
        self.ojos = VGroup(self.ojo_i, self.ojo_d, self.pupila_i, self.pupila_d)
        self.mejillas = VGroup(
            Circle(radius=0.12, fill_color=PALETA["acento"], fill_opacity=0.5, stroke_width=0)
            .move_to(LEFT * 0.62 + DOWN * 0.2),
            Circle(radius=0.12, fill_color=PALETA["acento"], fill_opacity=0.5, stroke_width=0)
            .move_to(RIGHT * 0.62 + DOWN * 0.2))
        self.boca = self._boca("feliz")
        self.add(self.cuerpo, self.cabeza, self.mejillas, self.ojos, self.boca)

    @staticmethod
    def _ojo(pos):
        return Circle(radius=0.22, fill_color=WHITE, fill_opacity=1,
                      stroke_color=BLACK, stroke_width=4).move_to(pos)

    def _boca(self, tipo):
        pos = DOWN * 0.38
        if tipo == "abierta":
            m = Ellipse(width=0.42, height=0.34, fill_color="#8B1E3F",
                        fill_opacity=1, stroke_color=BLACK, stroke_width=4)
        elif tipo == "sorpresa":
            m = Ellipse(width=0.26, height=0.3, fill_color="#8B1E3F",
                        fill_opacity=1, stroke_color=BLACK, stroke_width=4)
        elif tipo == "triste":
            m = Arc(radius=0.3, start_angle=PI * 0.2, angle=PI * 0.6,
                    stroke_color=BLACK, stroke_width=5).rotate(PI)
        else:  # feliz
            m = Arc(radius=0.3, start_angle=PI * 1.2, angle=PI * 0.6,
                    stroke_color=BLACK, stroke_width=5)
        return m.move_to(self.cabeza.get_center() + pos)

    # ---------- acciones (reciben la escena y la reproducen) ----------
    def parpadear(self, escena):
        escena.play(self.ojos.animate(rate_func=there_and_back, run_time=0.25)
                    .stretch(0.1, 1))

    def expresion(self, escena, tipo="feliz", run_time=0.25):
        nueva = self._boca(tipo)
        nueva.move_to(self.cabeza.get_center() + DOWN * 0.38)
        escena.play(Transform(self.boca, nueva), run_time=run_time)

    def hablar(self, escena, segundos=2.0):
        """Abre y cierra la boca durante `segundos` en UNA sola animacion."""
        segundos = max(0.5, segundos)
        ciclos = max(1, int(segundos / 0.35))
        self.expresion(escena, "abierta", 0.15)
        escena.play(self.boca.animate(
            rate_func=lambda t: float(np.sin(t * PI * ciclos) ** 2),
            run_time=segundos).stretch(0.3, 1))
        self.expresion(escena, "feliz", 0.15)

    def mirar(self, escena, direccion=RIGHT):
        escena.play(self.pupila_i.animate.move_to(self.ojo_i.get_center() + direccion * 0.09),
                    self.pupila_d.animate.move_to(self.ojo_d.get_center() + direccion * 0.09),
                    run_time=0.3)

    def aparecer(self, escena, desde=DOWN):
        """Entrada con rebote."""
        destino = self.get_center()
        self.shift(desde * 4)
        escena.add(self)
        escena.play(self.animate(rate_func=ease_out_bounce, run_time=0.9).move_to(destino))

    def caminar_a(self, escena, punto, segundos=2.0):
        """Camina con un pequeno rebote vertical."""
        pasos = max(1, int(segundos / 0.5))
        origen = self.get_center()
        for i in range(1, pasos + 1):
            x = origen + (np.array(punto) - origen) * (i / pasos)
            escena.play(self.animate(rate_func=ease_out_quad, run_time=0.25)
                        .move_to(x + UP * 0.12))
            escena.play(self.animate(rate_func=ease_in_quad, run_time=0.25).move_to(x))

    def saltar(self, escena, altura=1.6):
        """Salto con anticipacion, estirar al subir y aplastar al aterrizar."""
        escena.play(self.animate(rate_func=smooth, run_time=0.25)
                    .stretch(0.82, 1, about_edge=DOWN))                       # anticipacion
        escena.play(self.animate(rate_func=ease_out_quad, run_time=0.4)
                    .stretch(1.25, 1, about_edge=DOWN).shift(UP * altura))     # sube estirado
        escena.play(self.animate(rate_func=ease_in_quad, run_time=0.35)
                    .stretch(0.88, 1, about_edge=DOWN).shift(DOWN * altura))   # cae
        escena.play(self.animate(rate_func=ease_out_bounce, run_time=0.3)
                    .stretch(1.0 / (0.82 * 1.25 * 0.88), 1, about_edge=DOWN))  # recupera forma


def globo(texto, junto_a, lado=UP, font_size=30):
    """Globo de dialogo. Usar saltos de linea (\\n) y maximo ~35 caracteres por linea."""
    t = Text(texto, font_size=font_size, color=BLACK)
    caja = RoundedRectangle(corner_radius=0.3, width=t.width + 0.8, height=t.height + 0.6,
                            fill_color=WHITE, fill_opacity=1, stroke_color=BLACK,
                            stroke_width=5).move_to(t)
    cola = Triangle(fill_color=WHITE, fill_opacity=1, stroke_color=BLACK,
                    stroke_width=5).scale(0.18).rotate(PI)
    cola.next_to(caja, DOWN, buff=-0.04).shift(LEFT * 0.6)
    g = VGroup(caja, cola, t)
    g.next_to(junto_a, lado, buff=0.15)
    return g


def color_tez(nombre=None):
    """Tez de la piel: clara, marron o negra (tambien acepta un color hex como #AA8866)."""
    alias = {"blanca": "clara", "piel": "clara", "morena": "marron", "marrón": "marron",
             "oscura": "negra", "negro": "negra", "marron": "marron", "clara": "clara", "negra": "negra"}
    tez = {"clara": "#FFDDB8", "marron": "#9C6B3F", "negra": "#5A3A29"}
    n = (nombre or "clara").strip().lower()
    if n.startswith("#"):
        return n
    return tez[alias.get(n, "clara")]


FONDO_ESTADO = {"energia": 0.0, "par": 0.0, "oscuro": False,
                "parallax": True, "cam": 0.0}   # cam: centro de camara para el parallax por capas
SUELO = {"color": "#E0E0E0"}                    # color del polvo segun el escenario
COLOR_SUELO = {"cielo": "#CFE8B0", "ciudad": "#D9D9D9", "mar": "#CFE9FF", "costa": "#EAD9A6",
               "isla": "#CFE8B0", "templo": "#E5D8B5", "palacio": "#E5D8B5", "cueva": "#7A7E99",
               "iglesia": "#E3D6BC", "plaza": "#CFCABF", "noche": "#A8DADC",
               "ring": "#B98A5A", "arena": "#B98A5A", "estadio": "#B98A5A"}


def crear_fondo(tipo="cielo"):
    """Escenarios de caricatura con movimiento: cielo, ciudad, mar, costa, isla, templo,
    palacio, cueva, noche, iglesia y plaza. El grupo devuelto trae la lista .animaciones (ver
    animar_fondo)."""
    w, h = config.frame_width, config.frame_height
    sx = w / 14.2222 if w < 14.0 else 1.0     # en vertical/cuadrado el decorado se comprime a lo ancho
    t = (tipo or "cielo").lower().strip()
    sh = h * 0.22                      # alto del suelo
    y_suelo = -h / 2 + sh              # borde superior del suelo
    anims = []
    rs = np.random.RandomState(11)

    def rect(ancho, alto, color, x=0.0, y=0.0, borde=0):
        return Rectangle(width=ancho, height=alto, fill_color=color, fill_opacity=1,
                         stroke_color=BLACK, stroke_width=borde).move_to([x, y, 0])

    def base(cielo, suelo):
        return [rect(w * 1.12, h * 1.12, cielo), rect(w * 1.12, sh + 0.6, suelo, 0, -h / 2 + sh / 2 - 0.3)]

    def sol(x=6.0, y=3.0, color="#FFE066", rayos_c="#FFB703"):
        c0 = np.array([x, y, 0])
        circ = Circle(radius=0.6, fill_color=color, fill_opacity=1, stroke_color=BLACK,
                      stroke_width=GROSOR).move_to(c0)
        rayos = VGroup(*[Line(c0 + 0.85 * d, c0 + 1.15 * d, color=rayos_c, stroke_width=6)
                         for d in [np.array([np.cos(a), np.sin(a), 0]) for a in np.arange(0, TAU, TAU / 8)]])
        anims.append({"tipo": "rayos", "m": rayos, "centro": c0})
        anims.append({"tipo": "sol", "m": circ, "w0": 1.2})
        return [rayos, circ]

    def nube(x, y, v=0.2):
        n = VGroup(*[Circle(radius=r, fill_color=WHITE, fill_opacity=1, stroke_width=0).shift(d)
                     for r, d in [(0.35, LEFT * 0.4), (0.45, ORIGIN), (0.35, RIGHT * 0.4)]]).move_to([x, y, 0])
        anims.append({"tipo": "nube", "m": n, "x0": x, "y": y, "v": v})
        return n

    def pajaros(n=3):
        out = []
        for k in range(n):
            x0, y0 = rs.uniform(-7, 7), 1.8 + rs.uniform(0, 1.6)
            b = VGroup(Arc(radius=0.2, start_angle=PI * 0.15, angle=PI * 0.55, color=BLACK,
                           stroke_width=4).shift(LEFT * 0.17),
                       Arc(radius=0.2, start_angle=PI * 0.3, angle=PI * 0.55, color=BLACK,
                           stroke_width=4).shift(RIGHT * 0.17)).move_to([x0, y0, 0])
            anims.append({"tipo": "pajaro", "m": b, "x0": x0, "y0": y0, "v": 0.5 + rs.uniform(0, 0.5),
                          "fase": rs.uniform(0, 6), "h0": b.height})
            out.append(b)
        return out

    def olas(xs, y):
        out = []
        for k, x in enumerate(xs):
            a = Arc(radius=0.45, start_angle=PI * 0.15, angle=PI * 0.7, stroke_color=WHITE,
                    stroke_width=4).move_to([x, y, 0])
            anims.append({"tipo": "ola", "m": a, "x0": x, "y0": y, "fase": k * 1.3})
            out.append(a)
        return out

    def antorcha(x, y=0.9):
        palo = rect(0.12, 0.5, "#6B4226", x, y - 0.3, 3)
        gota = [np.array(p) for p in [(0, 0.35, 0), (0.15, 0.0, 0), (0.1, -0.2, 0), (0, -0.25, 0),
                                      (-0.1, -0.2, 0), (-0.15, 0.0, 0)]]
        llama = VGroup(Polygon(*gota, fill_color="#FF9F1C", fill_opacity=1, stroke_color="#E63946",
                               stroke_width=3),
                       Polygon(*[0.5 * g for g in gota], fill_color="#FFE066", fill_opacity=1,
                               stroke_width=0)).move_to([x, y + 0.2, 0])
        anims.append({"tipo": "llama", "m": llama, "h0": llama.height, "fase": rs.uniform(0, 6)})
        return [palo, llama]

    if t == "ciudad":
        piezas = base("#CDE7F0", "#B8BCC4")
        for x, alto, color in [(-5.3, 4.0, "#E9C46A"), (-1.8, 4.8, "#F4A261"),
                               (1.8, 3.6, "#B5838D"), (5.3, 4.4, "#8ECAE6")]:
            piezas.append(rect(3.3, alto, color, x, y_suelo + alto / 2, 4))
            for fx in (-0.8, 0.8):
                for fy in (0.9, 2.0):
                    if fy < alto - 0.6:
                        piezas.append(rect(0.8, 0.8, "#8ECAE6" if color != "#8ECAE6" else "#FFFFFF",
                                           x + fx, y_suelo + fy, 3))
        piezas.append(rect(w * 1.12, 0.5, "#7D8597", 0, -h / 2 + 0.25))
        piezas += [rect(0.9, 0.1, WHITE, k, -h / 2 + 0.25) for k in (-6, -3, 0, 3, 6)]
        for x0, v, color in ((-6.0, 1.4, "#E63946"), (2.0, 0.9, "#3A86FF")):
            auto = VGroup(RoundedRectangle(corner_radius=0.08, width=0.9, height=0.28, fill_color=color,
                                           fill_opacity=1, stroke_color=BLACK, stroke_width=3),
                          RoundedRectangle(corner_radius=0.06, width=0.5, height=0.2, fill_color="#CDE7F0",
                                           fill_opacity=1, stroke_color=BLACK, stroke_width=3).shift(UP * 0.2),
                          Circle(radius=0.1, fill_color=BLACK, fill_opacity=1, stroke_width=0).shift(LEFT * 0.28 + DOWN * 0.14),
                          Circle(radius=0.1, fill_color=BLACK, fill_opacity=1, stroke_width=0).shift(RIGHT * 0.28 + DOWN * 0.14)
                          ).move_to([x0, -h / 2 + 0.3, 0])
            anims.append({"tipo": "coche", "m": auto, "x0": x0, "y": -h / 2 + 0.3, "v": v})
            piezas.append(auto)
    elif t == "mar":
        piezas = [rect(w * 1.12, h * 1.12, "#BDE6FF")] + sol() + [nube(-3, 2.6, 0.18), nube(3.5, 3.0, 0.12)]
        piezas.append(rect(w * 1.12, h * 0.55, "#3A86FF", 0, -h / 2 + h * 0.275))
        piezas += olas([-5, -2.5, 0, 2.5, 5.5], -0.5) + olas([-4, -1, 3, 6], -1.4)
        piezas += pajaros(2)
        piezas.append(rect(w * 1.12, sh + 0.6, "#9C6B3F", 0, -h / 2 + sh / 2 - 0.3))        # cubierta de madera (balsa)
        piezas += [Line([x, -h / 2, 0], [x, y_suelo, 0], color="#6B4226", stroke_width=4)
                   for x in np.arange(-6.5, 7, 1.6)]
    elif t in ("costa", "isla"):
        piezas = [rect(w * 1.12, h * 1.12, "#BDE6FF")] + sol() + [nube(-4, 2.4, 0.15), nube(1, 3.0, 0.1)]
        piezas += [rect(w * 1.12, 1.3, "#3A86FF", 0, y_suelo + 0.65),
                   rect(w * 1.12, sh + 0.6, "#F4D58D" if t == "costa" else "#6BCB77", 0, -h / 2 + sh / 2 - 0.3)]
        piezas += olas([-5, -1, 3, 6], y_suelo + 0.7) + pajaros(3)
        if t == "isla":
            piezas += [rect(0.35, 2.2, "#6B4226", 6.2, y_suelo + 1.1, 4),
                       Circle(radius=0.9, fill_color="#6BCB77", fill_opacity=1, stroke_color=BLACK,
                              stroke_width=5).move_to([6.2, y_suelo + 2.5, 0])]
    elif t in ("templo", "palacio"):
        piezas = base("#F6E8C3", "#D9C9A3")
        piezas.append(rect(w * 1.12, 0.9, "#EADBB5", 0, h / 2 - 0.45, 5))
        xs = (-6.2, -3.0, 3.0, 6.2) if t == "templo" else (-6.2, 6.2)
        for x in xs:
            piezas.append(rect(0.9, h - 0.9 - sh, WHITE, x, y_suelo + (h - 0.9 - sh) / 2, 5))
        for x in (-6.2, 6.2):
            piezas += antorcha(x)
        if t == "palacio":
            piezas.append(rect(2.4, sh, "#C1121F", 0, -h / 2 + sh / 2, 4))
    elif t == "cueva":
        piezas = base("#2B2D42", "#1F2033")
        piezas += [Triangle(fill_color="#3D405B", fill_opacity=1, stroke_color=BLACK,
                            stroke_width=4).rotate(PI).scale(0.6 + 0.2 * (k % 3)).move_to([x, h / 2 - 0.6, 0])
                   for k, x in enumerate(np.arange(-6.5, 7, 1.9))]
        piezas += [Circle(radius=0.5, fill_color="#3D405B", fill_opacity=1, stroke_color=BLACK,
                          stroke_width=4).move_to([x, -h / 2 + 0.2, 0]) for x in (-6, -2, 3.5, 6.5)]
        for _ in range(14):     # motas de polvo flotando
            x0, y0 = rs.uniform(-7, 7), rs.uniform(-3, 3)
            m = Dot([x0, y0, 0], radius=0.04, color="#CDB4DB")
            anims.append({"tipo": "mota", "m": m, "x0": x0, "y0": y0,
                          "v": 0.15 + rs.uniform(0, 0.2), "fase": rs.uniform(0, 6)})
            piezas.append(m)
    elif t == "noche":
        piezas = base("#14213D", "#2D6A4F")
        for _ in range(40):
            e = Dot([rs.uniform(-7, 7), rs.uniform(0.5, 3.8), 0], radius=0.04, color="#FFE066")
            anims.append({"tipo": "estrella", "m": e, "fase": rs.uniform(0, 6)})
            piezas.append(e)
        luna = Circle(radius=0.55, fill_color="#F8F9FA", fill_opacity=1, stroke_color=BLACK,
                      stroke_width=GROSOR).move_to([5.8, 3.0, 0])
        anims.append({"tipo": "sol", "m": luna, "w0": 1.1})
        piezas.append(luna)
    elif t == "iglesia":
        piezas = base("#EFE3C8", "#C9B99B")
        # ventana en arco con vitral: el circulo de arriba queda tapado por el cuerpo del ventanal
        # sx comprime el decorado en vertical: se pre-compensa el ancho para que la ventana no quede flaca
        ancho_v = min(1.9, w * 0.40) / sx if sx < 0.99 else min(1.9, w * 0.40)
        alto_v = h * 0.30
        cuerpo_v = Rectangle(width=ancho_v, height=alto_v, fill_color="#3B3F7A", fill_opacity=1,
                             stroke_color=BLACK, stroke_width=6)
        # el arco se dibuja ya ovalado: en vertical la compresion de sx lo volveria a redondear
        u = ancho_v * sx if sx < 0.99 else ancho_v
        cima = Ellipse(width=ancho_v, height=u, fill_color="#3B3F7A", fill_opacity=1, stroke_width=0)
        cima.move_to(cuerpo_v.get_top())
        paneles = VGroup(
            Ellipse(width=ancho_v * 0.5, height=u * 0.5, fill_color="#FFB703", fill_opacity=1,
                    stroke_width=0).move_to(cima.get_center() + UP * u * 0.2),
            Rectangle(width=ancho_v * 0.16, height=alto_v * 0.66, fill_color="#E63946",
                      fill_opacity=1, stroke_width=0)
            .move_to(cuerpo_v.get_center() + LEFT * ancho_v * 0.24),
            Rectangle(width=ancho_v * 0.16, height=alto_v * 0.66, fill_color="#2E8B57",
                      fill_opacity=1, stroke_width=0)
            .move_to(cuerpo_v.get_center() + RIGHT * ancho_v * 0.24),
            Rectangle(width=ancho_v * 0.12, height=alto_v * 0.5, fill_color="#8ECAE6",
                      fill_opacity=1, stroke_width=0).move_to(cuerpo_v.get_center()))
        vitral = VGroup(cima, cuerpo_v, paneles).move_to([0, y_suelo + h * 0.5, 0])
        anims.append({"tipo": "sol", "m": vitral, "w0": ancho_v})
        piezas.append(vitral)
        for x in (-w * 0.42, w * 0.42):                          # velas que tiemblan
            piezas += antorcha(x, y=y_suelo + 1.1)
        piezas.append(rect(w * 1.08, 0.26, "#8C7250", 0, y_suelo + 0.55, 4))   # banco / escalon
        piezas.append(rect(w * 1.12, 0.4, "#6B4F2A", 0, y_suelo + 0.2, 4))
    elif t in ("ring", "arena", "estadio"):
        # Arena cubierta de sumo: gradas oscuras, publico simple y estatico, ring de madera
        # con borde de paja y un halo calido. Se dibuja con el ancho real del marco (no se
        # comprime con sx) para que el ring ocupe todo el vertical.
        rs_p = np.random.RandomState(21)
        gp = [rect(w * 1.12, h * 1.12, "#1B1412"),
              Ellipse(width=w * 0.98, height=2.9, fill_color="#7A4A2E", fill_opacity=0.5,
                      stroke_width=0).move_to([0, -0.35, 0])]
        for yy, col in ((0.30, "#2A1D1A"), (1.30, "#33231E"), (2.30, "#3B2822")):
            gp.append(rect(w * 1.12, 1.05, col, 0, yy, 0))
        # publico: tres filas de cabezas y hombros, sin updaters (es decorado estatico)
        pieles = ("#C98E5A", "#A9713F", "#E0B07A", "#8A5A36", "#D19A63")
        ropas = ("#4A2F27", "#3A2C26", "#5A3A2E", "#2B211D", "#6B2737")
        for fila, (yy, paso, rad) in enumerate(((0.28, 0.205, 0.085),
                                                (1.28, 0.225, 0.075),
                                                (2.28, 0.255, 0.062))):
            x = -w / 2 - 0.12
            while x < w / 2 + 0.12:
                xx = x + rs_p.uniform(-0.035, 0.035)
                piel = pieles[rs_p.randint(len(pieles))]
                ropa = ropas[rs_p.randint(len(ropas))]
                gp.append(RoundedRectangle(corner_radius=rad * 0.7, width=rad * 2.7,
                                           height=rad * 2.3, fill_color=ropa, fill_opacity=1,
                                           stroke_width=0).move_to([xx, yy - rad * 1.8, 0]))
                gp.append(Circle(radius=rad, fill_color=piel, fill_opacity=1,
                                 stroke_color="#120D0C", stroke_width=1.5).move_to([xx, yy, 0]))
                if fila == 0:      # solo la fila de adelante lleva ojos: menos ruido visual
                    gp += [Dot([xx - rad * 0.34, yy + rad * 0.12, 0], radius=rad * 0.13, color="#120D0C"),
                           Dot([xx + rad * 0.34, yy + rad * 0.12, 0], radius=rad * 0.13, color="#120D0C")]
                x += paso
        # ring: plataforma de madera, tablas, borde de paja y remate inferior
        gp.append(rect(w * 1.16, 1.05, "#6B3F24", 0, -2.95, 4))
        gp.append(rect(w * 1.16, 0.22, "#4A2A18", 0, -3.44, 4))
        for xx in np.linspace(-w / 2, w / 2, 13):
            gp.append(Line([xx, -3.42, 0], [xx, -2.52, 0], color="#4A2A18", stroke_width=3))
        gp.append(Ellipse(width=w * 1.08, height=0.52, fill_color="#8A5630", fill_opacity=1,
                          stroke_color=BLACK, stroke_width=5).move_to([0, -2.46, 0]))
        gp.append(Ellipse(width=w * 1.02, height=0.38, stroke_color="#D9B26A", stroke_width=15,
                          fill_opacity=0).move_to([0, -2.44, 0]))
        for k, xx in enumerate(np.linspace(-w * 0.46, w * 0.46, 9)):
            gp.append(Line([xx, -2.38, 0], [xx + 0.10, -2.58, 0],
                           color="#E7C98A", stroke_width=3))
        # luces calidas del techo, fuera del encuadre del medio
        for xx in (-w * 0.36, w * 0.36):
            gp.append(Circle(radius=0.22, fill_color="#FFD166", fill_opacity=0.65,
                             stroke_width=0).move_to([xx, h / 2 - 0.25, 0]))
            gp.append(Polygon([xx - 0.22, h / 2 - 0.25, 0], [xx + 0.22, h / 2 - 0.25, 0],
                              [xx + 0.55, 0.6, 0], [xx - 0.55, 0.6, 0],
                              fill_color="#FFD166", fill_opacity=0.07, stroke_width=0))
        piezas = [VGroup(*gp)]
    elif t == "plaza":
        piezas = base("#BDE6FF", "#C8C2B6")
        for x, alto, color in [(-w * 0.39, 2.6, "#E9C46A"), (-w * 0.19, 3.2, "#F4A261"),
                               (w * 0.19, 2.8, "#B5838D"), (w * 0.39, 3.4, "#8ECAE6")]:
            piezas.append(rect(w * 0.18, alto, color, x, y_suelo + alto / 2, 4))
        piezas += [nube(-w * 0.28, 2.8, 0.16), nube(w * 0.18, 3.2, 0.1)] + pajaros(2)
        piezas.append(rect(w * 0.03, 1.0, "#ADB5BD", 0, y_suelo + 0.5, 4))
        agua = Ellipse(width=min(2.0, w * 0.4), height=0.35, fill_color="#3A86FF", fill_opacity=1,
                       stroke_color=BLACK, stroke_width=3).move_to([0, y_suelo + 1.0, 0])
        anims.append({"tipo": "ola", "m": agua, "x0": 0.0, "y0": y_suelo + 1.0, "fase": 0.0})
        piezas.append(agua)
    else:  # cielo
        piezas = base(PALETA["cielo"], PALETA["suelo"]) + sol() + [nube(-4, 2.2, 0.2), nube(0.5, 2.7, 0.14),
                                                                   nube(5, 1.8, 0.1)] + pajaros(3)
    g = VGroup(*piezas)
    if abs(sx - 1.0) > 1e-3:
        for q in piezas:
            if getattr(q, "width", 0) < w * 1.04:      # todo menos los fondos a pantalla completa
                q.scale(np.array([sx, 1.0, 1.0]))
        for a in anims:
            if "x0" in a:
                a["x0"] = a["x0"] * sx
            if "centro" in a:
                a["centro"] = np.array([a["centro"][0] * sx, a["centro"][1], 0])
            if "w0" in a:
                a["w0"] = a["w0"] * sx
    g.set_z_index(-10)
    g.animaciones = anims
    return g


def animar_fondo(g, T, dt):
    """Mueve el fondo en cada cuadro: nubes, olas, sol, estrellas, llamas, pajaros, coches...
    Reacciona a FONDO_ESTADO: 'energia' (dramas, saltos) y 'par' (parallax segun donde estan los personajes)."""
    e, par = FONDO_ESTADO["energia"], FONDO_ESTADO["par"]
    # Parallax por capas: cuando la camara se desplaza, el decorado se corre una fraccion de lo
    # que se corren los personajes. Cada capa tiene su profundidad: nubes lejos, olas y coches cerca.
    cam = float(FONDO_ESTADO.get("cam", 0.0)) if FONDO_ESTADO.get("parallax", True) else 0.0
    semiancho = config.frame_width * 0.66      # los elementos que se repiten respetan el ancho del formato
    for a in getattr(g, "animaciones", []):
        tp, m = a["tipo"], a["m"]
        if tp == "nube":
            x = ((a["x0"] + a["v"] * T + semiancho) % (2 * semiancho)) - semiancho
            m.move_to(np.array([x + par * 0.6 + cam * 0.12, a["y"], 0]))
        elif tp == "ola":
            m.move_to(np.array([a["x0"] + 0.3 * np.sin(T * 0.8 + a["fase"]) + par * 0.3 + cam * 0.35,
                                a["y0"] + 0.07 * np.sin(T * 1.6 + a["fase"]), 0]))
        elif tp == "sol":
            m.scale_to_fit_width(a["w0"] * (1 + 0.04 * np.sin(T * 1.5) + 0.08 * e))
        elif tp == "rayos":
            m.rotate(dt * (0.35 + 0.8 * e), about_point=a["centro"])
        elif tp == "estrella":
            m.set_opacity(float(np.clip(0.35 + 0.65 * (0.5 + 0.5 * np.sin(T * (2 + 4 * e) + a["fase"])), 0, 1)))
        elif tp == "llama":
            m.scale_to_fit_height(a["h0"] * (1 + 0.15 * np.sin(T * 9 + a["fase"]) + 0.5 * e))
        elif tp == "pajaro":
            a["x"] = a.get("x", a["x0"]) + a["v"] * (1 + 4 * e) * dt
            if a["x"] > semiancho:
                a["x"] = -semiancho
            m.move_to(np.array([a["x"] + par * 0.8 + cam * 0.2,
                                a["y0"] + 0.2 * np.sin(T * 2 + a["fase"]) + 0.8 * e, 0]))
            m.stretch_to_fit_height(a["h0"] * (0.5 + 0.5 * abs(np.sin(T * 6 + a["fase"]))) + 0.01)
        elif tp == "mota":
            y = ((a["y0"] + a["v"] * T + 4) % 8.0) - 4
            m.move_to(np.array([a["x0"] + 0.15 * np.sin(T + a["fase"]) + cam * 0.30, y, 0]))
        elif tp == "coche":
            x = ((a["x0"] + a["v"] * T + semiancho) % (2 * semiancho)) - semiancho
            m.move_to(np.array([x + cam * 0.45, a["y"], 0]))
        elif tp == "kenburns":     # fondo de la IA: deriva lenta, sin saltos
            m.move_to(np.array([0.14 * np.sin(T * 0.17 + a["fase"]) + par * 0.25 + cam * 0.22,
                                0.20 * np.sin(T * 0.12 + a["fase"] * 1.7), 0]))


def fondo(escena, tipo="cielo"):
    """Agrega un fondo a la escena (compatible con las escenas anteriores)."""
    f = crear_fondo(tipo)
    escena.add(f)
    return f


# ---------------------------------------------------------------------------
# Estilo PALITOS (stickman) con emociones, rasgos de hombre/mujer y movimiento natural.
# ---------------------------------------------------------------------------
PELOS = {"negro": "#2B2B2B", "castano": "#5C3A21", "castaño": "#5C3A21", "rubio": "#E9C46A",
         "rojo": "#C1440E", "blanco": "#F1F1F1", "gris": "#9AA0A6", "azul": "#3A86FF",
         "rosa": "#F28482"}


def color_pelo(nombre, defecto="#2B2B2B"):
    n = (nombre or "").strip().lower()
    if n.startswith("#"):
        return n
    return PELOS.get(n, defecto)


# emocion -> (boca, (ceja izq: y exterior, y interior), (ceja der: ...), opacidad del rubor)
EXPR = {
    "neutra":    ("neutra",    (0.30, 0.30), (0.30, 0.30), 0.0),
    "feliz":     ("feliz",     (0.35, 0.37), (0.35, 0.37), 0.35),
    "risa":      ("risa",      (0.42, 0.42), (0.42, 0.42), 0.5),
    "triste":    ("triste",    (0.24, 0.40), (0.24, 0.40), 0.0),
    "enojado":   ("enojado",   (0.42, 0.20), (0.42, 0.20), 0.0),
    "sorpresa":  ("sorpresa",  (0.48, 0.48), (0.48, 0.48), 0.0),
    "miedo":     ("miedo",     (0.40, 0.52), (0.40, 0.52), 0.0),
    "pensando":  ("pensando",  (0.42, 0.42), (0.28, 0.32), 0.0),
    "verguenza": ("verguenza", (0.26, 0.38), (0.26, 0.38), 0.7),
}
# icono de emocion estilo manga que aparece junto a la cabeza
ICONOS = {"sorpresa": "exclamacion", "enojado": "vena", "miedo": "gota",
          "verguenza": "gota", "pensando": "pregunta", "risa": "brillos"}


SFX_HOOK = {"f": None}   # la escena registra aqui una funcion que anota cuando debe sonar cada efecto


def sfx(tipo):
    """Avisa a la escena que en este instante suena un efecto (whoosh, impacto, magia, ping...)."""
    f = SFX_HOOK["f"]
    if f is not None:
        f(tipo)


# Poses clave: giro (radianes, antihorario) de cada extremidad respecto a su articulacion.
# pi/pd = pierna izquierda/derecha, bi/bd = brazo izquierdo/derecho.
POSES = {
    "neutra":   {"pi": 0.0,   "pd": 0.0,  "bi": 0.0,  "bd": 0.0},
    "guardia":  {"pi": -0.35, "pd": 0.35, "bi": -1.1, "bd": 1.1},
    "ataque":   {"pi": -0.55, "pd": 0.55, "bi": -0.5, "bd": 2.2},
    "victoria": {"pi": -0.2,  "pd": 0.2,  "bi": -2.5, "bd": 2.5},
    "susto":    {"pi": 0.15,  "pd": -0.15, "bi": -1.5, "bd": 1.5},
    # Poses de sumo / arena: empuje a dos manos, guardia baja y celebracion.
    "empuje":   {"pi": -0.65, "pd": 0.65, "bi": -1.50, "bd": 1.50},
    "sumo":     {"pi": -0.80, "pd": 0.80, "bi": -1.90, "bd": 1.90},
    "celebracion": {"pi": -0.25, "pd": 0.25, "bi": -2.65, "bd": 2.65},
    "senalar":  {"pi": -0.15, "pd": 0.15, "bi": -0.2, "bd": 1.95},
}


def racha_velocidad(c, d, n=9, largo=3.2):
    """Lineas de velocidad 2D horizontales, detras de algo que se mueve hacia el lado d (+1 o -1)."""
    rs = np.random.RandomState(5)
    color = WHITE if FONDO_ESTADO["oscuro"] else BLACK
    lineas = []
    for _ in range(n):
        y = float(c[1]) + rs.uniform(-1.4, 1.2)
        x0 = float(c[0]) + d * rs.uniform(0.3, 1.0)
        lineas.append(Line(np.array([x0, y, 0]), np.array([x0 + d * rs.uniform(1.2, largo), y, 0]),
                           color=color, stroke_width=float(rs.uniform(2, 5))))
    g = VGroup(*lineas)
    g.set_z_index(-0.5)
    return g


def golpe(escena, sfx, centro, color="#FFE066"):
    """Impacto 2D: onda expansiva + onomatopeya que 'salta' con rebote y se desvanece."""
    anillo = Circle(radius=0.25, stroke_color=color, stroke_width=12, fill_opacity=0).move_to(centro)
    anillo.set_z_index(5)
    t = Text(sfx, font_size=84, color=color, weight="BOLD", font="Arial")
    t.set_stroke(BLACK, 6)
    t.set_z_index(60)
    t.move_to(centro)
    t.scale(0.3).rotate(-0.12)                   # rotacion dentro del plano de la pantalla (2D)
    escena.add(anillo, t)
    escena.play(anillo.animate(rate_func=ease_out_quad, run_time=0.4).scale(3.2 / 0.25).set_opacity(0),
                t.animate(rate_func=ease_out_back, run_time=0.25).scale(1 / 0.3).rotate(0.12))
    escena.remove(anillo)
    escena.wait(0.35)
    escena.play(FadeOut(t, scale=1.2), run_time=0.2)


def greca(ancho=15.0, unidad=0.5, color="#FFD166"):
    """Cenefa griega (meandro) 2D para titulos: una guarda repetida sobre una linea base."""
    base = [(0, 0), (0, 1), (0.8, 1), (0.8, 0.25), (0.3, 0.25), (0.3, 0.65), (0.55, 0.65)]
    n = int(ancho / unidad) + 1
    piezas = []
    for k in range(n):
        m = VMobject()
        m.set_points_as_corners([np.array([(px + k) * unidad, py * unidad, 0]) for px, py in base])
        m.set_stroke(color, 5)
        piezas.append(m)
    piezas.append(Line(np.array([0, 0, 0]), np.array([n * unidad, 0, 0]), color=color, stroke_width=5))
    g = VGroup(*piezas)
    g.move_to(ORIGIN)
    return g


TRAJES = {"blanco": ("#F8F1E3", "#3A86FF"), "azul": ("#8ECAE6", "#1D3557"), "rojo": ("#E56B6F", "#FFD166"),
          "verde": ("#95D5B2", "#1B4332"), "naranja": ("#F4A261", "#7F5539"),
          "violeta": ("#CDB4DB", "#6A4C93"), "amarillo": ("#FFE066", "#9C6B3F"),
          # calidos, para la arena / el estilo caricatura
          "crema": ("#F2E3C6", "#8C3B2E"), "terracota": ("#C05A3E", "#2B211D"),
          "oliva": ("#8A8A4A", "#2B211D"), "carbon": ("#3A2C26", "#D9B26A"),
          "vino": ("#6B2737", "#D9B26A"),
          # oscuros, para la paleta 'oscuro' (yakuza/sumo)
          "negro": ("#2B2B2B", "#FFFF00"), "gris": ("#4A4A4A", "#FFFFFF"),
          "azul_oscuro": ("#000040", "#FFFFFF")}


class Palitos(VGroup):
    R = 0.6
    I_CUERPO, I_PIERNA_I, I_PIERNA_D, I_ROPA, I_BRAZO_I, I_BRAZO_D, I_CARA = 0, 1, 2, 3, 4, 5, 6

    def __init__(self, tez="clara", simbolo="", genero="", pelo="", ropa="griega", traje="",
                 anime=False, caricatura=False, calida=False, oscuro=False, sumo=False, **kw):
        super().__init__(**kw)
        R = self.R
        self.anime = bool(anime)
        self.caricatura = bool(caricatura)
        self.calida = bool(calida)
        self.oscuro = bool(oscuro)
        self.sumo = bool(sumo)
        genero = (genero or "").strip().lower()
        pelo_c = color_pelo(pelo)
        linea = dict(color=BLACK, stroke_width=GROSOR)
        hombro = DOWN * (R + 0.2)
        cadera = DOWN * (R + 0.9)
        tipo_ropa = (ropa or "griega").strip().lower()
        fill, borde = TRAJES.get((traje or "").strip().lower(), TRAJES["blanco"])
        piel = color_tez(tez)
        if self.calida:
            # Solo para la arena / caricatura: piel tostada y calida, sin tocar el estilo anime.
            n_tez = (tez or "clara").strip().lower()
            piel = {"clara": "#E8B27A", "morena": "#B87A4B", "marron": "#B87A4B",
                    "marrón": "#B87A4B", "negra": "#7A533A"}.get(n_tez, piel)
        if self.oscuro:
            # Paleta oscura (yakuza/sumo): piel tostada suave, como en el video de referencia.
            n_tez = (tez or "clara").strip().lower()
            piel = {"clara": "#E5C39D", "morena": "#B87A4B", "marron": "#806040",
                    "marrón": "#806040", "negra": "#5A3A29"}.get(n_tez, piel)

        def hueso(p0, p1):
            """Linea invisible: marca la articulacion (pivote de las rotaciones) sin dibujarse.
            El primer elemento de cada extremidad tiene que ser una Line: pose_anims, saludar,
            pose_poder y _pose rotan alrededor de parte[0].get_start()."""
            return Line(np.array(p0, dtype=float), np.array(p1, dtype=float),
                        stroke_opacity=0, stroke_width=0)

        def miembro(p0, p1, a0, a1, color):
            """Forma de un miembro (brazo o pierna) que se afina de la articulacion a la punta.
            Es lo que hace que el personaje se lea como dibujo recortado y no como palito."""
            p0, p1 = np.array(p0, dtype=float), np.array(p1, dtype=float)
            d = p1 - p0
            largo = float(np.linalg.norm(d)) or 1e-6
            u = d / largo
            perp = np.array([-u[1], u[0], 0.0])
            return Polygon(p0 + perp * a0, p1 + perp * a1, p1 - perp * a1, p0 - perp * a0,
                           fill_color=color, fill_opacity=1, stroke_color=BLACK, stroke_width=5)

        if anime or caricatura or sumo:
            # --- cuerpo de dibujo animado: cuello, hombros y torso con volumen ---
            cuello = RoundedRectangle(corner_radius=0.07, width=0.22, height=0.28,
                                      fill_color=piel, fill_opacity=1, stroke_color=BLACK,
                                      stroke_width=4).move_to(DOWN * (R + 0.02))
            hx = 0.48 if sumo else 0.34          # hombros mas anchos en el luchador
            wx = 0.58 if sumo else 0.29          # cintura / panza
            torso = Polygon(np.array([-hx, -(R + 0.22), 0]), np.array([hx, -(R + 0.22), 0]),
                            np.array([wx, -(R + 0.95), 0]), np.array([-wx, -(R + 0.95), 0]),
                            fill_color=piel if sumo else fill, fill_opacity=1,
                            stroke_color=BLACK, stroke_width=5)
            if sumo:
                panza = Ellipse(width=1.16, height=0.98, fill_color=piel, fill_opacity=1,
                                stroke_color=BLACK, stroke_width=5).move_to(DOWN * (R + 0.72))
                self.cuerpo = VGroup(cuello, torso, panza)
            else:
                self.cuerpo = VGroup(cuello, torso)

            gr = 1.45 if sumo else 1.0          # brazos y piernas mas gruesos en el luchador

            def brazo(lado):
                hom = np.array([lado * (0.40 if sumo else 0.30), -(R + 0.20), 0])
                codo = hom + np.array([lado * 0.06, -0.42, 0])
                mano_p = codo + np.array([lado * 0.05, -0.38, 0])
                piezas = [hueso(hom, codo),
                          miembro(hom, codo, 0.085 * gr, 0.072 * gr, piel),   # brazo
                          miembro(codo, mano_p, 0.072 * gr, 0.058 * gr, piel),  # antebrazo
                          Circle(radius=0.060 * gr, fill_color=piel, fill_opacity=1,
                                 stroke_width=0).move_to(codo),            # codo sin reborde
                          Ellipse(width=0.13 * gr, height=0.16 * gr, fill_color=piel, fill_opacity=1,
                                  stroke_color=BLACK, stroke_width=4).move_to(mano_p)]  # mano
                return VGroup(*piezas)

            def pierna(lado):
                cad = np.array([lado * (0.23 if sumo else 0.17), -(R + 0.90), 0])
                rodilla = cad + np.array([lado * 0.03, -0.60, 0])
                tobillo = rodilla + np.array([lado * 0.02, -0.54, 0])
                pie = VGroup(Ellipse(width=0.30 * gr, height=0.15 * gr, fill_color=piel, fill_opacity=1,
                                     stroke_color=BLACK, stroke_width=4)
                             .move_to(tobillo + np.array([lado * 0.07, -0.08, 0])),
                             Line(tobillo + np.array([lado * 0.07 - 0.13, -0.14, 0]),
                                  tobillo + np.array([lado * 0.07 + 0.13, -0.14, 0]),
                                  color=BLACK, stroke_width=4))                 # sandalia
                return VGroup(hueso(cad, rodilla),
                              miembro(cad, rodilla, 0.092 * gr, 0.076 * gr, piel),   # muslo
                              miembro(rodilla, tobillo, 0.076 * gr, 0.062 * gr, piel),  # pantorrilla
                              Circle(radius=0.068 * gr, fill_color=piel, fill_opacity=1,
                                     stroke_width=0).move_to(rodilla),
                              pie)
        else:
            self.cuerpo = Line(DOWN * R, cadera, **linea)

            def brazo(lado):
                fin = hombro + np.array([lado * 0.3, -0.85, 0])
                return VGroup(Line(hombro, fin, **linea), Dot(fin, radius=0.1, color=BLACK))

            def pierna(lado):
                fin = cadera + np.array([lado * 0.32, -1.25, 0])
                pie = Ellipse(width=0.5, height=0.2, fill_color=BLACK, fill_opacity=1,
                              stroke_width=0).move_to(fin + np.array([0.12, -0.05, 0]))
                return VGroup(Line(cadera, fin, **linea), pie)

        self.brazo_i, self.brazo_d = brazo(-1), brazo(1)
        self.pierna_i, self.pierna_d = pierna(-1), pierna(1)
        # manos y pies por nombre: el indice dentro del grupo cambia segun el estilo
        self._manos = (self.brazo_i[-1], self.brazo_d[-1])
        self._pies = (self.pierna_i[-1], self.pierna_d[-1])

        # --- cara ---
        self.cabeza = Circle(radius=R, fill_color=piel, fill_opacity=1,
                             stroke_color=BLACK, stroke_width=GROSOR)
        if anime:
            # ojo de anime: ovalo alto, iris de color, dos brillos y pestana gruesa arriba
            r_ojo, sep, ojo_y = 0.185, 0.285, -0.02
            self.ojo_i = Ellipse(width=r_ojo * 1.6, height=r_ojo * 2.0, fill_color=WHITE,
                                 fill_opacity=1, stroke_color=BLACK, stroke_width=4
                                 ).move_to(LEFT * sep + UP * ojo_y)
            self.ojo_d = Ellipse(width=r_ojo * 1.6, height=r_ojo * 2.0, fill_color=WHITE,
                                 fill_opacity=1, stroke_color=BLACK, stroke_width=4
                                 ).move_to(RIGHT * sep + UP * ojo_y)

            def pupila(ojo):
                return VGroup(Circle(radius=0.105, fill_color="#7A4E2D", fill_opacity=1,
                                     stroke_color=BLACK, stroke_width=2),
                              Dot(radius=0.052, color=BLACK),
                              Dot(radius=0.030, color=WHITE).shift(UP * 0.055 + LEFT * 0.035),
                              Dot(radius=0.018, color=WHITE).shift(DOWN * 0.045 + RIGHT * 0.045)
                              ).move_to(ojo)

            self.pupila_i, self.pupila_d = pupila(self.ojo_i), pupila(self.ojo_d)
            self.ojos_extra = VGroup()
            for lado in (-1, 1):
                # pestana = parpado superior: un arco por ENCIMA del ojo. Si se apoya sobre el
                # contorno del ojo entero parece un anillo de anteojos.
                self.ojos_extra.add(Arc(radius=r_ojo * 1.10, start_angle=np.radians(38),
                                        angle=np.radians(104),
                                        arc_center=np.array([lado * sep, ojo_y, 0]),
                                        stroke_color=BLACK, stroke_width=7))
        elif caricatura:
            # Ojo de caricatura: blanco redondo, pupila de punto y una ceja muy gruesa encima.
            r_ojo, sep, ojo_y = 0.205, 0.245, -0.02
            self.ojo_i = Circle(radius=r_ojo, fill_color=WHITE, fill_opacity=1,
                                stroke_color=BLACK, stroke_width=4
                                ).move_to(LEFT * sep + UP * ojo_y)
            self.ojo_d = Circle(radius=r_ojo, fill_color=WHITE, fill_opacity=1,
                                stroke_color=BLACK, stroke_width=4
                                ).move_to(RIGHT * sep + UP * ojo_y)

            def pupila(ojo):
                return VGroup(Dot(radius=0.082, color=BLACK),
                              Dot(radius=0.026, color=WHITE).shift(UP * 0.025 + RIGHT * 0.03)
                              ).move_to(ojo)

            self.pupila_i, self.pupila_d = pupila(self.ojo_i), pupila(self.ojo_d)
        else:
            r_ojo = 0.17
            sep = 0.22
            self.ojo_i = Circle(radius=r_ojo, fill_color=WHITE, fill_opacity=1, stroke_color=BLACK,
                                stroke_width=4).move_to(LEFT * sep)
            self.ojo_d = Circle(radius=r_ojo, fill_color=WHITE, fill_opacity=1, stroke_color=BLACK,
                                stroke_width=4).move_to(RIGHT * sep)

            def pupila(ojo):
                rp = 0.065
                return VGroup(Dot(radius=rp, color=BLACK),
                              Dot(radius=rp * 0.4, color=WHITE).shift(UP * rp * 0.4 + RIGHT * rp * 0.4)
                              ).move_to(ojo)

            self.pupila_i, self.pupila_d = pupila(self.ojo_i), pupila(self.ojo_d)
        partes_ojos = [self.ojo_i, self.ojo_d, self.pupila_i, self.pupila_d]
        if anime:
            partes_ojos.append(self.ojos_extra)
        elif genero in ("mujer", "femenino", "f"):   # pestanas
            for lado in (-1, 1):
                base = np.array([lado * 0.36, 0.09, 0])
                partes_ojos += [Line(base, base + np.array([lado * 0.1, 0.1, 0]), color=BLACK, stroke_width=4),
                                Line(base + np.array([0.0, -0.07, 0]),
                                     base + np.array([lado * 0.11, -0.03, 0]), color=BLACK, stroke_width=4)]
        self.ojos = VGroup(*partes_ojos)
        self.rubor = VGroup(*[Ellipse(width=0.22, height=0.12, fill_color="#F28482", fill_opacity=0,
                                      stroke_width=0).move_to(np.array([lado * 0.38, -0.12, 0]))
                              for lado in (-1, 1)])
        self._emocion = "neutra"
        self.cejas = self._cejas("neutra")
        self.boca = self._boca("neutra")
        # nariz minima (un trazo), como en el anime: sin ella la cara parece una mascara
        self.nariz = VGroup()
        if anime or caricatura:
            self.nariz = Line(np.array([-0.005, -0.14, 0]), np.array([0.03, -0.185, 0]),
                              stroke_color=BLACK, stroke_width=2.5)

        # --- pelo y ropa (rasgos de hombre / mujer) ---
        pelo_frente, ropa_p = [], []
        mujer = genero in ("mujer", "femenino", "f")
        hombre = genero in ("hombre", "masculino", "m")

        def pelo_anime():
            """Pelo estilo anime: una masa que abraza el craneo, mechones en punta hacia arriba
            y flequillo sobre la frente. Antes la masa iba a radio 1.14 con una cabeza de 0.6,
            asi que quedaba como una corona flotando por encima de la cara."""
            piezas = []
            ang = np.linspace(np.radians(6), np.radians(174), 23)
            borde = [0.655 * np.array([np.cos(a), np.sin(a), 0]) for a in ang]
            for k in (3, 9, 15):                      # contorno apenas irregular, no geometrico
                borde[k] = borde[k] * 1.055
            interior = [0.26 * np.array([np.cos(a), np.sin(a), 0]) for a in ang][::-1]
            piezas.append(Polygon(*borde, *interior, fill_color=pelo_c, fill_opacity=1,
                                  stroke_color=BLACK, stroke_width=5))
            # dos mechones laterales apenas hacia afuera (antes eran cinco picos: parecian corona)
            for a, largo, ancho in ((np.radians(30), 0.09, 0.08), (np.radians(150), 0.09, 0.08)):
                base = 0.60 * np.array([np.cos(a), np.sin(a), 0])
                perp = np.array([-np.sin(a), np.cos(a), 0])
                punta = (0.60 + largo) * np.array([np.cos(a + 0.06), np.sin(a + 0.06), 0])
                piezas.append(Polygon(base - perp * ancho, base + perp * ancho, punta,
                                      fill_color=pelo_c, fill_opacity=1, stroke_color=BLACK,
                                      stroke_width=4))
            # flequillo: tres mechones redondeados que caen sobre la frente (puntas sobre las cejas)
            for dx, ancho, alto, giro in ((-0.26, 0.24, 0.50, 0.12), (0.0, 0.26, 0.46, -0.05),
                                          (0.26, 0.22, 0.52, -0.12)):
                # sin contorno: los mechones se funden con la masa y solo se ve el borde
                # festoneado contra la frente (con contorno parecian salchichas)
                piezas.append(Ellipse(width=ancho, height=alto, fill_color=pelo_c, fill_opacity=1,
                                      stroke_width=0)
                              .rotate(giro).move_to(np.array([dx, 0.41, 0])))
            return piezas

        if anime:                                         # pelo estilo anime
            pelo_frente += pelo_anime()
            if mujer:
                for lado in (-1, 1):
                    ropa_p.append(Ellipse(width=0.42, height=1.95, fill_color=pelo_c, fill_opacity=1,
                                          stroke_color=BLACK, stroke_width=5).move_to(
                                              np.array([lado * 0.60, -0.62, 0])))
        elif caricatura:                                  # casquete simple, sin picos de anime
            angulos = np.linspace(np.radians(10), np.radians(170), 17)
            borde = [0.635 * np.array([np.cos(a), np.sin(a), 0]) for a in angulos]
            pelo_frente.append(Polygon(*borde, fill_color=pelo_c, fill_opacity=1,
                                       stroke_color=BLACK, stroke_width=5))
            if mujer:
                for lado in (-1, 1):
                    pelo_frente.append(Ellipse(width=0.30, height=1.15, fill_color=pelo_c,
                                               fill_opacity=1, stroke_color=BLACK, stroke_width=5)
                                       .move_to(np.array([lado * 0.58, -0.42, 0])))
            if sumo:      # moño de luchador, el detalle que ancla la referencia
                pelo_frente.append(VGroup(
                    Line(np.array([0.0, 0.60, 0]), np.array([0.0, 0.72, 0]),
                         color=BLACK, stroke_width=5),
                    Ellipse(width=0.24, height=0.13, fill_color=pelo_c, fill_opacity=1,
                            stroke_color=BLACK, stroke_width=4).move_to([0.0, 0.74, 0])))
        elif hombre:                                      # pelo corto en puntas
            angulos = np.linspace(np.radians(40), np.radians(140), 9)
            pts = [(0.98 if k % 2 else 0.66) * np.array([np.cos(a), np.sin(a), 0])
                   for k, a in enumerate(angulos)]
            pelo_frente.append(Polygon(*pts, fill_color=pelo_c, fill_opacity=1,
                                       stroke_color=BLACK, stroke_width=5))
        elif mujer:                                       # pelo largo, flequillo y lazo
            for lado in (-1, 1):
                ropa_p.append(Ellipse(width=0.45, height=1.5, fill_color=pelo_c, fill_opacity=1,
                                      stroke_color=BLACK, stroke_width=5).move_to(
                                          np.array([lado * 0.58, -0.55, 0])))
            angulos = np.linspace(np.radians(38), np.radians(142), 11)
            pelo_frente.append(Polygon(*[0.68 * np.array([np.cos(a), np.sin(a), 0]) for a in angulos],
                                       fill_color=pelo_c, fill_opacity=1, stroke_color=BLACK, stroke_width=5))
            pelo_frente.append(VGroup(
                Triangle(fill_color="#E56B6F", fill_opacity=1, stroke_color=BLACK, stroke_width=3)
                .scale(0.14).rotate(-PI / 2).move_to(np.array([0.30, 0.66, 0])),
                Triangle(fill_color="#E56B6F", fill_opacity=1, stroke_color=BLACK, stroke_width=3)
                .scale(0.14).rotate(PI / 2).move_to(np.array([0.56, 0.66, 0])),
                Dot(np.array([0.43, 0.66, 0]), radius=0.06, color="#B23A48")))
        # vestimenta: griega (tunica con cinturon y cenefa), moderna (pollera) o ninguna
        if sumo:
            # mawashi: banda de tela sobre la panza, con el nudo adelante
            ropa_p.append(RoundedRectangle(corner_radius=0.06, width=1.08, height=0.32,
                                           fill_color=fill, fill_opacity=1, stroke_color=BLACK,
                                           stroke_width=5).move_to(DOWN * (R + 0.78)))
            ropa_p.append(Line(np.array([-0.52, -(R + 0.62), 0]), np.array([0.52, -(R + 0.62), 0]),
                               color=borde, stroke_width=6))
            ropa_p.append(Circle(radius=0.07, fill_color=borde, fill_opacity=1,
                                 stroke_color=BLACK, stroke_width=3).move_to(DOWN * (R + 0.78)))
        elif tipo_ropa == "griega" and (mujer or hombre):
            largo = -(R + 1.75) if mujer else -(R + 1.35)
            ancho = 0.62 if mujer else 0.5
            cint = -(R + 0.6)
            ropa_p.append(Polygon(np.array([-0.30, -(R + 0.22), 0]), np.array([0.30, -(R + 0.22), 0]),
                                  np.array([0.28, cint, 0]), np.array([ancho, largo, 0]),
                                  np.array([-ancho, largo, 0]), np.array([-0.28, cint, 0]),
                                  fill_color=fill, fill_opacity=1, stroke_color=BLACK, stroke_width=5))
            ropa_p.append(Line(np.array([-0.28, cint, 0]), np.array([0.28, cint, 0]), color="#FFD166", stroke_width=7))
            ropa_p.append(Line(np.array([-ancho + 0.03, largo + 0.04, 0]), np.array([ancho - 0.03, largo + 0.04, 0]),
                               color=borde, stroke_width=8))
            for dx in (-0.12, 0.12):
                ropa_p.append(Line(np.array([dx, cint - 0.05, 0]), np.array([dx * 1.8, largo + 0.12, 0]),
                                   color=borde, stroke_width=3))
        elif tipo_ropa == "moderna" and mujer:
            ropa_p.append(Polygon(np.array([-0.22, -(R + 0.9), 0]), np.array([0.22, -(R + 0.9), 0]),
                                  np.array([0.62, -(R + 1.5), 0]), np.array([-0.62, -(R + 1.5), 0]),
                                  fill_color="#E56B6F", fill_opacity=1, stroke_color=BLACK, stroke_width=5))
        if not ropa_p:   # marcador invisible para que la estructura sea siempre la misma
            ropa_p.append(Dot(ORIGIN, radius=0.001, fill_opacity=0, stroke_width=0))
        self.ropa = VGroup(*ropa_p)
        if anime:      # las cejas van debajo del pelo, para que solo asome la punta interna
            self.cara = VGroup(self.cabeza, self.cejas, *pelo_frente, self.rubor, self.ojos,
                               self.nariz, self.boca)
        else:
            self.cara = VGroup(self.cabeza, *pelo_frente, self.rubor, self.ojos, self.nariz,
                               self.cejas, self.boca)
        # orden de dibujo: cuerpo, piernas, ropa (cubre las piernas), brazos (sobre la ropa), cara
        self.add(self.cuerpo, self.pierna_i, self.pierna_d, self.ropa, self.brazo_i, self.brazo_d, self.cara)
        self._ang = {"pi": 0.0, "pd": 0.0, "bi": 0.0, "bd": 0.0}
        self._dy = 0.0
        self._gesto = 0
        self._simbolos(simbolo)

    # ---- diseno ----
    def _boca(self, tipo):
        c = self.cabeza.get_center() + DOWN * 0.27
        rojo = "#7A1F3D"
        if self.caricatura:
            # Boca minima: una linea o un arco chico, como en el dibujo de referencia.
            if tipo in ("abierta", "risa"):
                m = Ellipse(width=0.26 if tipo == "risa" else 0.22, height=0.18 if tipo == "risa" else 0.13,
                            fill_color=rojo, fill_opacity=1, stroke_color=BLACK, stroke_width=4)
            elif tipo == "sorpresa":
                m = Ellipse(width=0.12, height=0.16, fill_color=rojo, fill_opacity=1,
                            stroke_color=BLACK, stroke_width=4)
            elif tipo == "miedo":
                m = Ellipse(width=0.22, height=0.10, fill_color=rojo, fill_opacity=1,
                            stroke_color=BLACK, stroke_width=4)
            elif tipo in ("triste", "enojado"):
                m = Arc(radius=0.16, start_angle=PI * 0.25, angle=PI * 0.5,
                        stroke_color=BLACK, stroke_width=6)
            elif tipo in ("feliz", "verguenza"):
                m = Arc(radius=0.16, start_angle=PI * 1.25, angle=PI * 0.5,
                        stroke_color=BLACK, stroke_width=6)
            elif tipo == "pensando":
                m = Line(LEFT * 0.07, RIGHT * 0.13, color=BLACK, stroke_width=6)
            else:
                m = Line(LEFT * 0.12, RIGHT * 0.12, color=BLACK, stroke_width=6)
            return m.move_to(c)
        if tipo in ("abierta", "risa"):
            m = Ellipse(width=0.42 if tipo == "risa" else 0.3, height=0.3 if tipo == "risa" else 0.24,
                        fill_color=rojo, fill_opacity=1, stroke_color=BLACK, stroke_width=4)
        elif tipo == "sorpresa":
            m = Ellipse(width=0.18, height=0.24, fill_color=rojo, fill_opacity=1,
                        stroke_color=BLACK, stroke_width=4)
        elif tipo == "miedo":
            m = Ellipse(width=0.32, height=0.14, fill_color=rojo, fill_opacity=1,
                        stroke_color=BLACK, stroke_width=4)
        elif tipo in ("triste", "enojado"):
            m = Arc(radius=0.2 if tipo == "triste" else 0.15, start_angle=PI * 0.25, angle=PI * 0.5,
                    stroke_color=BLACK, stroke_width=5)
        elif tipo in ("feliz", "verguenza"):
            m = Arc(radius=0.2 if tipo == "feliz" else 0.14, start_angle=PI * 1.25, angle=PI * 0.5,
                    stroke_color=BLACK, stroke_width=5)
        elif tipo == "pensando":
            m = Line(LEFT * 0.08, RIGHT * 0.16, color=BLACK, stroke_width=5)
        else:  # neutra
            m = Line(LEFT * 0.14, RIGHT * 0.14, color=BLACK, stroke_width=5)
        if self.anime:          # boca chica, como en el anime
            m.scale(0.85)
        return m.move_to(c)

    def _cejas(self, tipo):
        _, izq, der, _ = EXPR.get(tipo, EXPR["neutra"])
        c = self.cabeza.get_center()
        # en anime la frente es corta: las cejas van pegadas a los ojos, apenas asomando
        # por debajo del flequillo (el pelo se dibuja encima y les tapa la punta de afuera)
        dy = -0.15 if self.anime else (-0.06 if self.caricatura else 0.0)
        grosor = 9 if self.caricatura else 5

        def ceja(lado, ext, inte):
            return Line(c + np.array([lado * 0.38, ext + dy, 0]),
                        c + np.array([lado * 0.08, inte + dy, 0]),
                        color=BLACK, stroke_width=grosor)

        return VGroup(ceja(-1, *izq), ceja(1, *der))

    def _simbolos(self, texto):
        R = self.R
        for sim in [x.strip().lower() for x in (texto or "").replace(",", "+").split("+") if x.strip()]:
            if sim in ("alas", "sandalias"):          # sandalias aladas en los pies
                for pierna, pie_m in zip((self.pierna_i, self.pierna_d), self._pies):
                    pie = pie_m.get_center()
                    pierna.add(VGroup(*[
                        Ellipse(width=0.42, height=0.13, fill_color=WHITE, fill_opacity=1,
                                stroke_color=BLACK, stroke_width=3).rotate(ang)
                        .move_to(pie + LEFT * (0.22 + 0.04 * k) + UP * (0.1 + 0.09 * k))
                        for k, ang in enumerate((0.25, 0.5, 0.75))]))
            elif sim == "casco":                       # casco con ala
                c = self.cabeza.get_center()
                domo = Arc(radius=R + 0.04, start_angle=PI * 0.1, angle=PI * 0.8, arc_center=c)
                domo.add_line_to(domo.get_start())
                domo.set_fill("#C0C7D1", 1)
                domo.set_stroke(BLACK, 5)
                ala = Ellipse(width=0.4, height=0.14, fill_color=WHITE, fill_opacity=1,
                              stroke_color=BLACK, stroke_width=3).rotate(0.4).move_to(c + LEFT * 0.62 + UP * 0.38)
                self.cara.add(domo, ala)
            elif sim == "escudo":                      # escudo de bronce en la mano izquierda
                mano = self._manos[0].get_center()
                self.brazo_i.add(VGroup(
                    Circle(radius=0.42, fill_color="#CD7F32", fill_opacity=1, stroke_color=BLACK, stroke_width=5),
                    Circle(radius=0.2, fill_opacity=0, stroke_color="#8C5A1C", stroke_width=4)
                ).move_to(mano + LEFT * 0.12))
            elif sim == "espada":                      # espada curva (hoz) en la mano derecha
                mano = self._manos[1].get_center()
                self.brazo_d.add(Arc(radius=0.6, start_angle=-PI * 0.1, angle=PI * 0.6,
                                     stroke_color="#C0C7D1", stroke_width=8).move_to(mano + UP * 0.4 + RIGHT * 0.12))

    # ---- emociones ----
    def emocion_anims(self, tipo="neutra"):
        """Animaciones (sin reproducir) que llevan la cara a una emocion."""
        tipo = tipo if tipo in EXPR else "neutra"
        boca_t, _, _, rubor = EXPR[tipo]
        self._emocion = tipo
        return [Transform(self.boca, self._boca(boca_t)), Transform(self.cejas, self._cejas(tipo)),
                self.rubor.animate.set_opacity(rubor)]

    def emocion(self, escena, tipo="neutra", run_time=0.3, extra=()):
        escena.play(*self.emocion_anims(tipo), *extra, run_time=run_time)

    def expresion(self, escena, tipo="feliz", run_time=0.25):   # nombre antiguo, mismo efecto
        self.emocion(escena, tipo, run_time)

    def icono(self, escena, tipo, mantener=0.6):
        """Simbolo de emocion estilo manga junto a la cabeza (exclamacion, vena, gota...)."""
        if not tipo:
            return
        borde = dict(stroke_color=BLACK, stroke_width=3)
        if tipo == "exclamacion":
            ic = Text("!", font_size=64, color="#E63946", weight="BOLD", font="Arial")
        elif tipo == "pregunta":
            ic = Text("?", font_size=64, color="#3A86FF", weight="BOLD", font="Arial")
        elif tipo == "gota":
            ic = VGroup(Circle(radius=0.12, fill_color="#8ECAE6", fill_opacity=1, **borde),
                        Triangle(fill_color="#8ECAE6", fill_opacity=1, **borde).scale(0.11).shift(UP * 0.16))
        elif tipo == "vena":
            ic = VGroup(*[Arc(radius=0.13, start_angle=a, angle=PI / 2, color="#E63946", stroke_width=6)
                          .shift(0.1 * np.array([np.cos(a + PI / 4), np.sin(a + PI / 4), 0]))
                          for a in (0, PI / 2, PI, 3 * PI / 2)])
        elif tipo == "brillos":
            ic = VGroup(Star(n=4, outer_radius=0.24, inner_radius=0.07, fill_color="#FFE066",
                             fill_opacity=1, **borde),
                        Star(n=4, outer_radius=0.14, inner_radius=0.04, fill_color="#FFE066",
                             fill_opacity=1, **borde).shift(RIGHT * 0.3 + DOWN * 0.22))
        elif tipo == "corazon":
            ic = VGroup(Circle(radius=0.1, fill_color="#E63946", fill_opacity=1, stroke_width=0).shift(LEFT * 0.09 + UP * 0.03),
                        Circle(radius=0.1, fill_color="#E63946", fill_opacity=1, stroke_width=0).shift(RIGHT * 0.09 + UP * 0.03),
                        Triangle(fill_color="#E63946", fill_opacity=1, stroke_width=0).rotate(PI).scale(0.2).shift(DOWN * 0.05))
        else:
            return
        ic.move_to(self.cabeza.get_center() + np.array([0.95, 0.35, 0]))
        sfx("ping")
        escena.play(GrowFromCenter(ic), run_time=0.25)
        escena.wait(mantener)
        escena.play(FadeOut(ic), run_time=0.2)

    # ---- acciones (reciben la escena) ----
    def parpadear(self, escena):
        escena.play(self.ojos.animate(rate_func=there_and_back, run_time=0.25).stretch(0.1, 1))

    def mirar_anims(self, direccion=RIGHT):
        # en anime el iris es grande: se mueve menos para no salirse del ojo
        d = direccion * (0.035 if self.anime else 0.06)
        return [self.pupila_i.animate.move_to(self.ojo_i.get_center() + d),
                self.pupila_d.animate.move_to(self.ojo_d.get_center() + d)]

    def mirar(self, escena, direccion=RIGHT):
        escena.play(*self.mirar_anims(direccion), run_time=0.3)

    def pose_anims(self, nombre, run_time=0.2):
        """Animaciones (sin reproducir) que llevan brazos y piernas a una pose clave."""
        objetivo = POSES.get(nombre, POSES["neutra"])
        anims = []
        for clave, idx in (("pi", self.I_PIERNA_I), ("pd", self.I_PIERNA_D),
                           ("bi", self.I_BRAZO_I), ("bd", self.I_BRAZO_D)):
            delta = objetivo[clave] - self._ang[clave]
            if abs(delta) > 1e-3:
                parte = self.submobjects[idx]
                anims.append(Rotate(parte, angle=delta, about_point=parte[0].get_start(), run_time=run_time))
                self._ang[clave] = objetivo[clave]
        return anims

    def pose(self, escena, nombre, run_time=0.2):
        anims = self.pose_anims(nombre, run_time)
        if anims:
            escena.play(*anims)

    def hablar(self, escena, segundos=2.0, enfasis=False, palabras=None):
        """Boca + gesto con un brazo. Si recibe 'palabras' (tiempos de edge-tts), la boca se
        abre exactamente en cada palabra: el personaje parece que dice lo que suena.
        Con enfasis el gesto es mas amplio y rapido (frases con '!' o emociones fuertes)."""
        segundos = max(0.6, segundos)
        escena.play(Transform(self.boca, self._boca("abierta")), run_time=0.12)
        centro = self.boca.get_center().copy()
        marcas = [(float(a), float(b)) for _, a, b in (palabras or []) if float(b) > float(a)]
        self._gesto = 1 - self._gesto
        brazo, signo = (self.brazo_d, 1) if self._gesto else (self.brazo_i, -1)
        # Rotate es una rotacion real (con .animate.rotate el brazo se acortaria a mitad de camino)
        gesto = Rotate(brazo, angle=signo * (1.5 if enfasis else 0.9), about_point=brazo[0].get_start(),
                       rate_func=there_and_back, run_time=min(0.8 if enfasis else 1.2, segundos * 0.7))
        reloj = getattr(escena, "_t", None)
        if marcas and reloj and marcas[-1][1] <= segundos + 0.4:
            # dos bocas ya armadas: abierta y entreabierta. 'become' copia los puntos
            # (posicion absoluta), asi no se acumula el estiramiento cuadro a cuadro.
            base_abierta = self._boca("abierta").move_to(centro)
            base_cerrada = base_abierta.copy().stretch(0.25, 1).move_to(centro)

            def _boca_sincronizada(m):
                t = reloj() - t0
                abierta = any(a - 0.02 <= t <= b + 0.04 for a, b in marcas)
                m.become(base_abierta if abierta else base_cerrada)
            t0 = reloj()
            escena.play(gesto, UpdateFromFunc(self.boca, _boca_sincronizada, run_time=segundos),
                        run_time=segundos)
        else:                                  # sin tiempos (voz por linea de comandos): ciclo generico
            ciclos = max(1, int(segundos / 0.35))
            escena.play(self.boca.animate(rate_func=lambda t: float(np.sin(t * PI * ciclos) ** 2),
                                          run_time=segundos).stretch(0.3, 1), gesto, run_time=segundos)
        escena.play(Transform(self.boca, self._boca(EXPR.get(self._emocion, EXPR["neutra"])[0])),
                    run_time=0.12)

    def aparecer(self, escena, desde=DOWN):
        """Entrada limpia: aparece con un fundido y una subida corta con frenada suave.
        Antes caia desde 4 unidades con rebote, que en cada escena se leia como un golpe."""
        destino = self.get_center()
        self.shift(desde * 1.2).set_opacity(0)
        escena.add(self)
        escena.play(self.animate(rate_func=ease_out_cubic, run_time=0.55)
                    .move_to(destino).set_opacity(1))

    def _polvo(self, escena):
        """Nubecitas de polvo en los pies (el color depende del escenario)."""
        puffs = []
        for pie in self._pies:
            c = pie.get_center() + np.array([0, -0.08, 0])
            for dx in (-0.12, 0.1):
                puffs.append(Circle(radius=0.08, fill_color=SUELO["color"], fill_opacity=0.8,
                                    stroke_width=0).move_to(c + np.array([dx, 0.02, 0])))
        escena.add(*puffs)
        return puffs

    @staticmethod
    def _desvanecer(puffs):
        return [FadeOut(c, shift=UP * 0.25, scale=1.8) for c in puffs]

    def saltar(self, escena, altura=1.2):
        """Squash & stretch 2D: se comprime, se estira al impulsarse, cae, se aplasta y recupera."""
        escena.play(self.animate(rate_func=smooth, run_time=0.22).stretch(0.88, 1, about_edge=DOWN))
        escena.play(self.animate(rate_func=ease_out_quad, run_time=0.38)
                    .stretch(1.12 / 0.88, 1, about_edge=DOWN).shift(UP * altura))
        escena.play(self.animate(rate_func=ease_in_quad, run_time=0.32)
                    .stretch(1 / 1.12, 1, about_edge=DOWN).shift(DOWN * altura))
        FONDO_ESTADO["energia"] = max(FONDO_ESTADO["energia"], 0.6)     # el fondo reacciona
        puffs = self._polvo(escena)
        escena.play(self.animate(rate_func=there_and_back, run_time=0.3).stretch(0.86, 1, about_edge=DOWN),
                    *self._desvanecer(puffs))

    def saludar(self, escena):
        brazo = self.brazo_d
        hombro = brazo[0].get_start()
        escena.play(Rotate(brazo, angle=2.3, about_point=hombro, run_time=0.3))
        for giro in (0.5, -0.5, 0.5, -0.5):
            escena.play(Rotate(brazo, angle=giro, about_point=hombro, run_time=0.2))
        escena.play(Rotate(brazo, angle=-2.3, about_point=hombro, run_time=0.3))

    def embestida(self, escena, punto, segundos=0.4):
        """Carrera explosiva 2D: anticipacion hacia atras, arrancada estirada con lineas de
        velocidad, frenazo con polvo y recuperacion."""
        dx = float(punto[0] - self.cabeza.get_center()[0])
        d = 1.0 if dx >= 0 else -1.0
        self.pose(escena, "guardia", 0.15)                       # pose clave 1: preparacion
        escena.play(self.animate(rate_func=smooth, run_time=0.25)
                    .shift(LEFT * d * 0.25).stretch(0.9, 1, about_edge=DOWN))   # anticipacion
        racha = racha_velocidad(self.get_center(), -d)
        escena.add(racha)
        sfx("whoosh")
        FONDO_ESTADO["energia"] = 1.0
        escena.play(self.animate(rate_func=ease_out_expo, run_time=segundos)
                    .shift(RIGHT * (dx + d * 0.25)).stretch(1.12, 0),
                    FadeOut(racha, shift=LEFT * d * 1.5, run_time=segundos))
        puffs = self._polvo(escena)
        escena.play(self.animate(rate_func=smooth, run_time=0.2)
                    .stretch(1 / 1.12, 0).stretch(1 / 0.9, 1, about_edge=DOWN),
                    *self._desvanecer(puffs))
        self.pose(escena, "ataque", 0.1)                         # pose clave 2: golpe
        escena.wait(0.25)                                        # 'hold': se sostiene la pose antes del impacto

    def pose_poder(self, escena):
        """Pose de poder 2D: se agacha, se estira con los brazos en alto y un aura dorada/azul
        pulsa detras mientras suben chispas."""
        c = self.get_center()
        rs = np.random.RandomState(9)
        FONDO_ESTADO["energia"] = 1.0
        aura = VGroup(*[Ellipse(width=2.2 + 0.7 * k, height=4.2 + 0.8 * k, fill_color=col, fill_opacity=op,
                                stroke_width=0)
                        for k, (col, op) in enumerate((("#FFE066", 0.22), ("#FFB703", 0.14), ("#3A86FF", 0.10)))]
                       ).move_to(c)
        aura.set_z_index(-0.5)
        chispas = VGroup(*[Star(n=4, outer_radius=0.13, inner_radius=0.04, fill_color="#FFE066",
                                fill_opacity=1, stroke_width=0)
                           .move_to(c + np.array([rs.uniform(-1.0, 1.0), rs.uniform(-1.8, 1.0), 0]))
                           for _ in range(8)])
        escena.play(self.animate(rate_func=smooth, run_time=0.25).stretch(0.9, 1, about_edge=DOWN))
        escena.add(aura, chispas)
        sfx("magia")
        escena.play(self.animate(rate_func=ease_out_back, run_time=0.3).stretch(1.1 / 0.9, 1, about_edge=DOWN),
                    FadeIn(aura, scale=0.6))
        hi, hd = self.brazo_i[0].get_start(), self.brazo_d[0].get_start()
        escena.play(Rotate(self.brazo_i, angle=-2.4, about_point=hi, run_time=0.25),
                    Rotate(self.brazo_d, angle=2.4, about_point=hd, run_time=0.25))
        escena.play(aura.animate(rate_func=there_and_back, run_time=0.5).scale(1.2),
                    chispas.animate(run_time=1.0).shift(UP * 1.5).set_opacity(0))
        escena.play(aura.animate(rate_func=there_and_back, run_time=0.5).scale(1.2))
        escena.play(Rotate(self.brazo_i, angle=2.4, about_point=hi, run_time=0.25),
                    Rotate(self.brazo_d, angle=-2.4, about_point=hd, run_time=0.25),
                    FadeOut(aura))
        escena.remove(chispas)
        escena.play(self.animate(rate_func=smooth, run_time=0.2).stretch(1 / 1.1, 1, about_edge=DOWN))

    def petrificar(self, escena):
        """Se convierte en piedra de abajo hacia arriba (piernas, cuerpo, cara) y le salen grietas."""
        gris, t = "#8D99AE", 0.35
        escena.play(self.pierna_i.animate(run_time=t).set_color(gris),
                    self.pierna_d.animate(run_time=t).set_color(gris))
        escena.play(*[m.animate(run_time=t).set_color(gris)
                      for m in (self.ropa, self.cuerpo, self.brazo_i, self.brazo_d)])
        escena.play(self.cara.animate(run_time=t).set_color(gris))
        c = self.cabeza.get_center()
        grietas = VGroup()
        for pts in (((-0.10, 0.55), (0.0, 0.25), (-0.12, 0.05), (0.02, -0.2)),
                    ((0.30, 0.40), (0.15, 0.20), (0.25, 0.0))):
            g = VMobject()
            g.set_points_as_corners([c + np.array([x, y, 0]) for x, y in pts])
            g.set_stroke(BLACK, 3)
            grietas.add(g)
        escena.play(FadeIn(grietas), run_time=0.2)

    def _pose(self, dx, ang_p, ang_b, dy=0.0):
        """Copia del personaje desplazada y con piernas/brazos en el angulo pedido."""
        t = self.copy()
        t.shift(dx + UP * (dy - self._dy))
        objetivos = (("pi", self.I_PIERNA_I, ang_p), ("pd", self.I_PIERNA_D, -ang_p),
                     ("bi", self.I_BRAZO_I, -ang_b), ("bd", self.I_BRAZO_D, ang_b))
        for clave, idx, nuevo in objetivos:
            parte = t.submobjects[idx]
            parte.rotate(nuevo - self._ang[clave], about_point=parte[0].get_start())
        return t, {k: n for k, _, n in objetivos}

    def caminar_a(self, escena, punto, segundos=2.0):
        """Camina moviendo piernas y brazos, con rebote del cuerpo y polvo en cada paso."""
        dx_total = float(punto[0] - self.cabeza.get_center()[0])
        pasos = max(1, int(round(segundos / 0.45)))
        pend = []
        for i in range(pasos):
            fase = 1 if i % 2 == 0 else -1
            dy = 0.07 if i % 2 == 0 else 0.0
            t, nuevos = self._pose(RIGHT * dx_total / pasos, 0.5 * fase, 0.4 * fase, dy)
            escena.play(Transform(self, t), *self._desvanecer(pend), run_time=0.45, rate_func=linear)
            self._ang.update(nuevos)
            self._dy = dy
            pend = self._polvo(escena) if i % 2 == 1 else []
        t, nuevos = self._pose(ORIGIN, 0, 0, 0.0)
        escena.play(Transform(self, t), *self._desvanecer(pend), run_time=0.25)
        self._ang.update(nuevos)
        self._dy = 0.0
