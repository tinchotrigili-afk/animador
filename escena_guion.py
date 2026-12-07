"""Escena de Manim controlada por un guion (sin IA). La usa motor.py automaticamente.
Lee 'pasos.json' (en la carpeta de trabajo) y dibuja personaje, objetos, globos y efectos.
"""
import json
import os
import textwrap
from manim import *
from personaje import *

# Manim mantiene el marco en 16:9 aunque se pida otra resolucion, asi que un video vertical
# saldria con bandas negras. Aca el marco se ajusta al aspecto real del archivo pedido.
if config.pixel_width and config.pixel_height:
    config.frame_height = 8.0
    config.frame_width = 8.0 * config.pixel_width / config.pixel_height

MIN_SEG = 32  # el video nunca dura menos que esto

POSICIONES = [(2.8, 0.3), (5.3, 0.3), (5.3, -1.2)]
# Escala horizontal del formato: 1.0 apaisado, 0.56 cuadrado, 0.32 vertical. La escena la fija
# al empezar y todo lo que se posiciona a lo ancho la respeta, para que el encuadre vertical no
# deje personajes ni objetos fuera de cuadro.
ESCALA = {"ex": 1.0}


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
        hoja = Polygon([-0.13, -0.18, 0], [0.13, -0.18, 0], [0.13, 0.95, 0], [0, 1.28, 0],
                       [-0.13, 0.95, 0], fill_color="#C0C7D1", fill_opacity=1,
                       stroke_color=BLACK, stroke_width=4)
        guarda = Rectangle(width=0.66, height=0.12, fill_color="#FFD166", fill_opacity=1,
                           stroke_color=BLACK, stroke_width=3).move_to([0, -0.26, 0])
        mango = Line([0, -0.32, 0], [0, -0.85, 0], color="#6B4226", stroke_width=12)
        pomo = Dot([0, -0.92, 0], radius=0.09, color="#FFD166")
        o = VGroup(hoja, guarda, mango, pomo)
        h = 1.9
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
    elif n in ("libro", "biblia"):
        es_biblia = n == "biblia"
        color = "#C1121F" if es_biblia else "#3A86FF"
        lomo = "#8C0F18" if es_biblia else "#2A6FDB"
        o = VGroup(Rectangle(width=1.25, height=1.7, fill_color=color, fill_opacity=1, **kw),
                   Rectangle(width=0.16, height=1.7, fill_color=lomo, fill_opacity=1,
                             stroke_width=0).move_to(LEFT * 0.545),
                   *[Line(LEFT * 0.34, RIGHT * 0.4, color="#F2F2F2", stroke_width=4)
                     .shift(UP * (0.36 - 0.24 * k)) for k in range(3)],
                   Rectangle(width=0.14, height=0.4, fill_color="#FFD166", fill_opacity=1,
                             stroke_color=BLACK, stroke_width=3).move_to(RIGHT * 0.33 + UP * 0.66))
        h = 1.7
    elif n == "paloma":
        cuerpo = Ellipse(width=1.1, height=0.68, fill_color=WHITE, fill_opacity=1, **kw).rotate(-0.12)
        cabeza = Circle(radius=0.29, fill_color=WHITE, fill_opacity=1, **kw).move_to(LEFT * 0.52 + UP * 0.24)
        cola = Polygon([0.5, 0.08, 0], [1.02, 0.26, 0], [0.96, -0.16, 0], fill_color="#E9ECEF",
                       fill_opacity=1, stroke_color=BLACK, stroke_width=3)
        ala = Ellipse(width=0.72, height=0.34, fill_color="#EDF0F2", fill_opacity=1,
                      stroke_color=BLACK, stroke_width=4).rotate(0.35).move_to(RIGHT * 0.05 + UP * 0.05)
        pico = Triangle(fill_color="#FFB703", fill_opacity=1, stroke_color=BLACK,
                        stroke_width=3).scale(0.11).rotate(-PI / 2).move_to(LEFT * 0.8 + UP * 0.16)
        rama = Line(LEFT * 0.5 + DOWN * 0.18, LEFT * 0.95 + DOWN * 0.4, color="#2E8B57", stroke_width=6)
        mirilla = Dot(LEFT * 0.62 + UP * 0.32, radius=0.05, color=BLACK)
        o = VGroup(cola, cuerpo, cabeza, ala, pico, rama, mirilla)
        h = 1.3
    elif n == "cruz":
        o = VGroup(Rectangle(width=0.22, height=1.75, fill_color="#8C5A1C", fill_opacity=1, **kw),
                   Rectangle(width=1.0, height=0.22, fill_color="#8C5A1C", fill_opacity=1, **kw)
                   .shift(UP * 0.38))
        h = 1.8
    elif n == "iglesia":
        o = VGroup(Rectangle(width=1.15, height=1.5, fill_color="#EDE0C8", fill_opacity=1, **kw)
                   .shift(UP * 0.5),
                   Triangle(fill_color="#B08968", fill_opacity=1, stroke_color=BLACK,
                            stroke_width=4).scale(0.85).move_to(UP * 1.6),
                   Rectangle(width=0.45, height=0.95, fill_color="#6B4226", fill_opacity=1,
                             stroke_color=BLACK, stroke_width=3).move_to(DOWN * 0.55),
                   Circle(radius=0.15, fill_color="#FFD166", fill_opacity=1,
                          stroke_color=BLACK, stroke_width=3).move_to(UP * 1.05))
        h = 2.6
    elif n == "microfono":
        o = VGroup(Ellipse(width=0.5, height=0.95, fill_color="#495057", fill_opacity=1, **kw)
                   .shift(UP * 0.6),
                   Arc(radius=0.62, start_angle=-PI / 2 - 0.9, angle=1.8, color=BLACK, stroke_width=6)
                   .shift(DOWN * 0.02),
                   Line(DOWN * 0.32, DOWN * 1.05, color=BLACK, stroke_width=8),
                   Ellipse(width=1.05, height=0.2, fill_color="#343A40", fill_opacity=1, **kw)
                   .move_to(DOWN * 1.1))
        h = 2.2
    elif n == "bandera":
        o = VGroup(Line(LEFT * 0.6 + DOWN * 1.1, LEFT * 0.6 + UP * 1.1, color="#6B4226", stroke_width=8),
                   Polygon([-0.6, 1.05, 0], [0.9, 0.75, 0], [0.75, 0.1, 0], [-0.6, 0.3, 0],
                           fill_color="#E63946", fill_opacity=1, stroke_color=BLACK, stroke_width=4))
        h = 2.2
    elif n == "mapa":
        o = VGroup(Rectangle(width=2.0, height=1.5, fill_color="#F1E3C4", fill_opacity=1, **kw),
                   Line(LEFT * 0.6 + DOWN * 0.5, RIGHT * 0.1 + UP * 0.15, color="#B08968", stroke_width=6),
                   Line(RIGHT * 0.1 + UP * 0.15, RIGHT * 0.7 + DOWN * 0.4, color="#B08968", stroke_width=6),
                   Star(n=4, outer_radius=0.18, inner_radius=0.07, fill_color="#E63946",
                        fill_opacity=1, stroke_width=0).move_to(RIGHT * 0.5 + UP * 0.4))
        h = 1.5
    elif n == "avion":
        o = VGroup(Ellipse(width=2.2, height=0.45, fill_color=WHITE, fill_opacity=1, **kw),
                   Triangle(fill_color="#8ECAE6", fill_opacity=1, stroke_color=BLACK, stroke_width=4)
                   .scale(0.55).rotate(PI / 2).move_to(LEFT * 0.15 + DOWN * 0.45),
                   Triangle(fill_color="#8ECAE6", fill_opacity=1, stroke_color=BLACK, stroke_width=3)
                   .scale(0.32).move_to(RIGHT * 0.9 + UP * 0.26),
                   *[Circle(radius=0.07, fill_color="#495057", fill_opacity=1, stroke_width=0)
                     .move_to(LEFT * (0.55 - 0.28 * k) + UP * 0.08) for k in range(3)])
        h = 1.6
    elif n == "computadora":
        o = VGroup(RoundedRectangle(corner_radius=0.1, width=2.1, height=1.3, fill_color="#343A40",
                                    fill_opacity=1, **kw).shift(UP * 0.4),
                   Rectangle(width=1.9, height=1.05, fill_color="#8ECAE6", fill_opacity=1,
                             stroke_width=0).shift(UP * 0.4),
                   Polygon([-0.5, -0.25, 0], [0.5, -0.25, 0], [0.8, -0.8, 0], [-0.8, -0.8, 0],
                           fill_color="#ADB5BD", fill_opacity=1, stroke_color=BLACK, stroke_width=4))
        h = 2.0
    elif n == "corazon":
        o = VGroup(Circle(radius=0.42, fill_color="#E63946", fill_opacity=1, stroke_color=BLACK,
                          stroke_width=4).move_to(LEFT * 0.32 + UP * 0.26),
                   Circle(radius=0.42, fill_color="#E63946", fill_opacity=1, stroke_color=BLACK,
                          stroke_width=4).move_to(RIGHT * 0.32 + UP * 0.26),
                   Polygon([-0.72, 0.2, 0], [0.72, 0.2, 0], [0, -0.8, 0], fill_color="#E63946",
                           fill_opacity=1, stroke_color=BLACK, stroke_width=4))
        h = 1.4
    elif n == "llave":
        o = VGroup(Circle(radius=0.36, stroke_color="#FFD166", stroke_width=11, fill_opacity=0),
                   Line(RIGHT * 0.34, RIGHT * 1.1, color="#FFD166", stroke_width=11),
                   Line(RIGHT * 1.1, RIGHT * 1.1 + DOWN * 0.26, color="#FFD166", stroke_width=11),
                   Line(RIGHT * 0.82, RIGHT * 0.82 + DOWN * 0.2, color="#FFD166", stroke_width=11))
        h = 1.2
    elif n == "puerta":
        o = VGroup(RoundedRectangle(corner_radius=0.06, width=1.3, height=2.1, fill_color="#9C6B3F",
                                    fill_opacity=1, **kw),
                   Dot(RIGHT * 0.42 + DOWN * 0.15, radius=0.08, color="#FFD166"))
        h = 2.2
    elif n == "arbol":
        o = VGroup(Rectangle(width=0.3, height=1.1, fill_color="#6B4226", fill_opacity=1, **kw)
                   .shift(DOWN * 0.6),
                   Circle(radius=0.85, fill_color="#6BCB77", fill_opacity=1, **kw).shift(UP * 0.35),
                   Circle(radius=0.55, fill_color="#57B865", fill_opacity=1, stroke_width=0)
                   .shift(LEFT * 0.6 + UP * 0.1),
                   Circle(radius=0.5, fill_color="#57B865", fill_opacity=1, stroke_width=0)
                   .shift(RIGHT * 0.6 + UP * 0.2))
        h = 2.2
    elif n == "flor":
        petalos = VGroup(*[Ellipse(width=0.42, height=0.62, fill_color="#F4A6C6", fill_opacity=1,
                                   stroke_color=BLACK, stroke_width=3).shift(UP * 0.45)
                           .rotate(a, about_point=ORIGIN) for a in np.arange(0, TAU, TAU / 5)])
        o = VGroup(Line(DOWN * 1.1, UP * 0.05, color="#2E8B57", stroke_width=7), petalos,
                   Dot(radius=0.16, color="#FFD166"))
        h = 1.8
    elif n == "reloj":
        o = VGroup(Circle(radius=0.85, fill_color=WHITE, fill_opacity=1, **kw),
                   Line(ORIGIN, UP * 0.55, color=BLACK, stroke_width=6),
                   Line(ORIGIN, RIGHT * 0.4, color=BLACK, stroke_width=6),
                   Dot(radius=0.06, color=BLACK))
        h = 1.8
    elif n == "carta":
        o = VGroup(Rectangle(width=1.8, height=1.2, fill_color="#FFFDF7", fill_opacity=1, **kw),
                   Line(LEFT * 0.9 + UP * 0.6, UP * 0.05, color="#9AA0A6", stroke_width=4),
                   Line(RIGHT * 0.9 + UP * 0.6, UP * 0.05, color="#9AA0A6", stroke_width=4))
        h = 1.4
    elif n == "barco":
        o = VGroup(Polygon([-1.0, 0.1, 0], [1.0, 0.1, 0], [0.65, -0.55, 0], [-0.65, -0.55, 0],
                           fill_color="#9C6B3F", fill_opacity=1, **kw),
                   Line(DOWN * 0.05, UP * 1.05, color="#6B4226", stroke_width=6),
                   Polygon([0.05, 0.95, 0], [0.05, 0.05, 0], [0.85, 0.15, 0], fill_color=WHITE,
                           fill_opacity=1, stroke_color=BLACK, stroke_width=4))
        h = 1.9
    elif n in ("montana", "montaña"):
        o = VGroup(Polygon([-1.2, -0.6, 0], [-0.35, 0.85, 0], [0.5, -0.6, 0], fill_color="#8D99AE",
                           fill_opacity=1, **kw),
                   Polygon([-0.72, 0.32, 0], [-0.35, 0.85, 0], [0.02, 0.28, 0], fill_color=WHITE,
                           fill_opacity=1, stroke_width=0),
                   Polygon([0.1, -0.6, 0], [0.85, 0.5, 0], [1.6, -0.6, 0], fill_color="#6C757D",
                           fill_opacity=1, **kw))
        h = 1.7
    elif n == "gente":
        figs = []
        for k, x in enumerate((-0.9, 0.0, 0.9)):
            color = ("#FFD166", "#8ECAE6", "#F4A261")[k]
            figs += [Circle(radius=0.22, fill_color=color, fill_opacity=1, stroke_color=BLACK,
                            stroke_width=4).move_to(RIGHT * x + UP * 0.7),
                     Line(RIGHT * x + UP * 0.45, RIGHT * x + DOWN * 0.55, color=BLACK, stroke_width=7),
                     Line(RIGHT * (x - 0.3) + UP * 0.15, RIGHT * (x + 0.3) + UP * 0.15,
                          color=BLACK, stroke_width=6)]
        o = VGroup(*figs)
        h = 1.9
    else:
        t = Text(nombre, font_size=34, color=BLACK)
        o = VGroup(RoundedRectangle(corner_radius=0.25, width=t.width + 0.7, height=t.height + 0.6,
                                    fill_color="#FFE066", fill_opacity=1, **kw), t)
        h = None
    if h:
        o.scale_to_fit_height(h)
    return o


def fondo_ia(ruta, W, H):
    """Fondo de anime dibujado por la IA gratis (Pollinations), con un paneo lento tipo Ken Burns.
    Si la imagen no se puede leer devuelve None y la escena dibuja el decorado de siempre."""
    try:
        foto = ImageMobject(str(ruta))
        if float(foto.height) <= 0 or float(foto.width) <= 0:
            return None
        foto.scale_to_fit_height(H * 1.12)          # tapa el cuadro entero y sobra para moverlo
        if foto.width < W * 1.12:
            foto.scale_to_fit_width(W * 1.12)
        foto.move_to(ORIGIN)
    except Exception:
        return None
    foto.set_z_index(-10)
    g = Group(foto)
    g.animaciones = [{"tipo": "kenburns", "m": foto, "fase": 0.6}]
    g.set_z_index(-10)
    return g


LADOS_DEF = ["izquierda", "derecha", "centro"]
POS_UNO = [(2.8, 0.3), (5.3, 0.3), (5.3, -1.2)]       # un solo personaje: objetos a la derecha
PELO_DEF = ["#2B2B2B", "#5C3A21", "#C1440E", "#E9C46A"]
TRAJE_DEF = ["blanco", "azul", "naranja", "violeta"]
TRAJE_DEF_CALIDO = ["crema", "terracota", "oliva", "carbon", "vino"]
TRAJE_DEF_OSCURO = ["negro", "gris", "azul_oscuro", "carbon", "vino"]
Y_CABEZA = 0.25                                       # altura de la cabeza en reposo (palitos)
Y_SOMBRA = -2.68                                      # donde cae la sombra
# 'rostro' es un plano cerrado explicito (no automatico): se usa para un momento clave.
PLANOS = {"general": 1.0, "medio": 0.82, "cerrado": 0.68, "rostro": 0.55}


def x_lado(lado, n):
    """Posicion horizontal segun el lado y la cantidad de personajes (mas juntos que antes)."""
    lado = (lado or "").lower()
    ex = ESCALA["ex"]
    izq = {1: -5.0, 2: -2.7}.get(n, -3.9)
    if lado in ("izquierda", "izq"):
        return izq * ex
    if lado in ("derecha", "der"):
        return (5.0 if n == 1 else -izq) * ex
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
        estilo = str(cfg.get("estilo", "caricatura")).strip().lower()
        paleta = str(cfg.get("paleta", "")).strip().lower()
        # La paleta calida es opt-in, pero el estilo caricatura la usa por defecto para que
        # la arena y la piel tengan el tono de las referencias.
        calida = paleta in ("calida", "cálida", "warm", "arena") or (not paleta and estilo == "caricatura")
        oscuro = paleta in ("oscuro", "dark", "yakuza", "sumo")
        if oscuro:
            trajes_def = TRAJE_DEF_OSCURO
        elif calida:
            trajes_def = TRAJE_DEF_CALIDO
        else:
            trajes_def = TRAJE_DEF
        W, H = config.frame_width, config.frame_height
        EX = W / 14.2222                 # 1.0 apaisado | 0.56 cuadrado | 0.32 vertical
        ESCALA["ex"] = EX
        ANGOSTO = EX < 0.72
        con_subs = bool(cfg.get("subtitulos", True))
        parallax = bool(cfg.get("parallax", True))
        planos_emocion = bool(cfg.get("planos_emocion", True))
        anim_preset = str(cfg.get("animacion", "pop")).strip().lower()
        trans_def = str(cfg.get("transicion", "fundido")).strip().lower()

        def entrada(o, preset=None):
            """Entradas con las mismas familias que usan los editores de video (CapCut y compania):
            fundido, zoom, deslizar, rebote, girar y pop. Cambia el preset y todo el video cambia
            de ritmo sin tocar el guion."""
            p = (preset or anim_preset or "pop").lower()
            # Entradas con "ease out": arrancan rapido y frenan largo, como las curvas que usan
            # los editores. Con el smooth de Manim el objeto y el golpe se sentian parejos.
            suave = {"rate_func": ease_out_cubic}
            if p == "fundido":
                return FadeIn(o, **suave)
            if p in ("zoom", "escala"):
                return FadeIn(o, scale=0.35, **suave)
            if p in ("deslizar", "slide"):
                return FadeIn(o, shift=RIGHT * 1.8, **suave)
            if p in ("rebote", "bounce"):
                return GrowFromCenter(o, rate_func=ease_out_bounce)
            if p == "girar":
                o.rotate(-PI / 2)
                return Rotate(o, PI / 2, rate_func=ease_out_back)
            if p == "maquina":
                return FadeIn(o, shift=UP * 0.15, **suave)
            return GrowFromCenter(o, **suave)            # pop (por defecto)
        pos_uno = [(x * EX, y) for x, y in POS_UNO]
        elenco = cfg.get("elenco") or [{"nombre": "_", "tez": "", "simbolo": "", "lado": ""}]
        ncast = len(elenco)
        varios = ncast > 1
        principal = elenco[0]["nombre"]
        tiempos = {}
        pals = {k: (p.get("palabras") or None) for k, p in enumerate(pasos)}   # lip sync por paso
        efectos = []                                   # sonidos que debe mezclar motor.py

        def registrar(tipo):
            efectos.append({"t": round(self._t(), 3), "tipo": tipo})

        SFX_HOOK["f"] = registrar

        fondo_tipo = cfg.get("fondo", "cielo")
        mapa_ia = {str(k).lower(): v for k, v in (cfg.get("fondos_ia") or {}).items()
                   if v and os.path.exists(str(v))}

        def hacer_fondo(tipo):
            """Fondo de anime hecho por la IA gratis si existe; si no, el decorado dibujado."""
            nombre_fondo = str(tipo or "").strip().lower()
            # La arena se dibuja siempre: un fondo IA con publico quedaria borroso e
            # inconsistente entre escenas, y ademas tarda en generarse.
            if nombre_fondo in ("ring", "arena", "estadio"):
                return crear_fondo(nombre_fondo)
            ruta = mapa_ia.get(nombre_fondo)
            if ruta:
                g = fondo_ia(ruta, W, H)
                if g is not None:
                    return g
            return crear_fondo(tipo)

        fondo_actual = hacer_fondo(fondo_tipo)
        self.add(fondo_actual)
        SUELO["color"] = COLOR_SUELO.get(fondo_tipo, "#E0E0E0")
        FONDO_ESTADO["energia"] = 0.0
        FONDO_ESTADO["oscuro"] = fondo_tipo in ("cueva", "noche", "ring", "arena", "estadio")
        FONDO_ESTADO["parallax"] = parallax
        FONDO_ESTADO["cam"] = 0.0
        # velos 2D que tiñen SOLO el fondo (quedan detras de personajes y sombras)
        velo = Rectangle(width=24, height=14, fill_color=BLACK, fill_opacity=0, stroke_width=0)
        velo_verde = Rectangle(width=24, height=14, fill_color="#2E8B57", fill_opacity=0, stroke_width=0)
        velo.set_z_index(-5)
        velo_verde.set_z_index(-5)
        self.add(velo, velo_verde)

        # Rotulo de continuidad ("DIA 8/15") fijo arriba, como en las referencias.
        dia = str(cfg.get("dia") or cfg.get("capítulo") or cfg.get("capitulo") or "").strip()
        if dia:
            etiqueta = Text(dia.upper(), font_size=28 if ANGOSTO else 38, color=WHITE,
                            weight="BOLD", font="Arial")
            etiqueta.set_stroke(BLACK, 3)
            linea_izq = Line(LEFT * 0.34, RIGHT * 0.34, color=WHITE, stroke_width=4)
            linea_izq.next_to(etiqueta, LEFT, buff=0.20)
            linea_der = linea_izq.copy().next_to(etiqueta, RIGHT, buff=0.20)
            grupo_dia = VGroup(linea_izq, etiqueta, linea_der).move_to([0, H / 2 - 0.52, 0])
            grupo_dia.set_z_index(80)
            alto_dia = float(grupo_dia.height)

            def _fijar_dia(m):
                """Mantiene el rotulo en el borde superior aunque la camara haga zoom."""
                marco = self.camera.frame
                esc = float(marco.height) / H
                m.set_height(alto_dia * esc)
                m.move_to(np.array([float(marco.get_center()[0]),
                                    float(marco.get_center()[1]) + float(marco.height) / 2 - 0.52 * esc, 0]))

            grupo_dia.add_updater(_fijar_dia)
            self.add(grupo_dia)

        chars, slots, presentes = {}, {}, set()
        for k, d in enumerate(elenco):
            x = x_lado(d.get("lado"), ncast)
            if x is None:
                x = -5.0 * EX if not varios else x_lado(LADOS_DEF[min(k, 2)], ncast)
            if estilo in ("palitos", "anime", "caricatura"):
                p = Palitos(tez=d.get("tez") or "clara", simbolo=d.get("simbolo", ""),
                            genero=d.get("genero", ""),
                            pelo=d.get("pelo") or PELO_DEF[k % len(PELO_DEF)],
                            ropa=d.get("ropa") or "griega",
                            traje=d.get("traje") or trajes_def[k % len(trajes_def)],
                            anime=(estilo == "anime"), caricatura=(estilo == "caricatura"),
                            calida=calida, oscuro=oscuro, sumo=bool(d.get("sumo")))
                p.shift(np.array([x, Y_CABEZA, 0]) - p.cabeza.get_center())
            else:
                piel = color_tez(d["tez"]) if d.get("tez") else PALETA["piel"]
                p = Personaje(color_piel=piel, color_ropa=cfg.get("color", PALETA["ropa"]))
                p.move_to(np.array([x, 0.2, 0]))
            chars[d["nombre"]] = p
            slots[d["nombre"]] = x

        estado = {"globo": None, "mirada_x": None, "lineas": 0,
                  "escala": 1.0, "cx": 0.0, "cy": 0.0, "sigue": None, "base": 1.0}
        objetos = {}
        sombras = {}

        # ---- sombras bajo los pies (solo palitos) ----
        def poner_sombra(n):
            if estilo not in ("palitos", "anime") or n in sombras:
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
            FONDO_ESTADO["cam"] = float(self.camera.frame.get_center()[0])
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
                # El +0.9 nacio para dejarle lugar al globo sobre la cabeza. En vertical con
                # subtitulos no hay globo: bajamos el centro para que la cara quede en el tercio
                # alto y el cuerpo entre completo, sin medio cuadro de aire arriba.
                sube = -0.75 if (ANGOSTO and con_subs) else 0.9
                return (float(np.clip(c[0], -lim_x, lim_x)),
                        float(np.clip(c[1] + sube, -lim_y, lim_y)))
            return 0.0, 0.0

        def plano(tipo, n=None, run_time=0.45):
            esc = PLANOS.get(tipo, 1.0)
            cx, cy = centro_plano(esc, n)
            estado["base"] = esc              # los empujones de corte se miden desde aca
            if (abs(esc - estado["escala"]) < 1e-3 and abs(cx - estado["cx"]) < 1e-3
                    and abs(cy - estado["cy"]) < 1e-3):
                return
            self.play(anim_plano(esc, cx, cy), run_time=run_time)

        def empujon(f=0.97, run_time=0.24):
            """Corte seco tipo TikTok: cierra el encuadre un 3 % de un golpe. Se mide desde el
            encuadre base, asi que diez dialogos seguidos no terminan en primer plano."""
            self.play(anim_plano(estado["base"] * f, estado["cx"], estado["cy"],
                                 ease_out_quad), run_time=run_time)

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
            ini = -W * 0.61 if x <= 0 else W * 0.61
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
            fin = (-W * 0.61 if (x if x is not None else slots[n]) <= 0 else W * 0.61)
            p.caminar_a(self, destino_x(n, fin), 2.0)
            quitar_sombra(n)
            self.remove(p)
            presentes.discard(n)

        def hacer_globo(texto, p):
            esc = estado["escala"]
            ancho_txt = 22 if ANGOSTO else (34 if esc >= 0.8 else 26)
            fsize = 20 if ANGOSTO else 26
            txt = "\n".join(textwrap.wrap(texto, ancho_txt)) or " "
            t = Text(txt, font_size=fsize, color=BLACK, line_spacing=0.9)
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
            estado["base"] = PLANOS["medio"]     # el plano cerrado se sostiene durante la frase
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
            # Momento emocional: plano medio breve sobre el que habla, solo si no venimos ya de
            # un plano cerrado. La camara vuelve al encuadre anterior al terminar la frase.
            breve = None
            if (planos_emocion and emocion in ("enojado", "miedo", "sorpresa")
                    and estado["escala"] > PLANOS["medio"] + 0.02):
                breve = (estado["escala"], estado["cx"], estado["cy"], estado["base"])
                plano("medio", n, 0.35)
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
            empujon()                                   # golpe de encuadre antes de hablar
            # En vertical el subtitulo quemado ya dice la frase: un globo taparia las caras y
            # repetiria el texto. Se conserva para horizontal/cuadrado y para videos sin subs.
            g = None if (ANGOSTO and con_subs) else hacer_globo(texto, p)
            anims = [FadeIn(g, scale=0.8)] if g is not None else []
            if estado["globo"] is not None:
                anims.append(FadeOut(estado["globo"]))
            if anims or extra:
                self.play(*anims, *extra, run_time=r["entrada"])
            else:
                self.wait(r["entrada"])                  # el beat, ahora sin globo de por medio
            estado["globo"] = g
            if emocion and con_icono and hasattr(p, "icono"):
                p.icono(self, ICONOS.get(emocion, ""), 0.3)
            tiempos[str(i)] = self._t()
            t0 = self._t()
            dur = max(0.8, seg - r["entrada"])
            if hasattr(p, "emocion_anims"):
                p.hablar(self, dur, enfasis=r["enfasis"], palabras=pals.get(i))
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
            if breve is not None:
                self.play(anim_plano(breve[0], breve[1], breve[2]), run_time=0.4)
                estado["base"] = breve[3]

        def narrar(i, texto, seg):
            plano_general()
            quitar_globo()
            g = None
            # con subtitulos quemados el texto ya se ve abajo: la placa lo repetiria y taparia
            # las caras en vertical, asi que solo se dibuja cuando el video va sin subtitulos.
            if not con_subs:
                t = Text("\n".join(textwrap.wrap(texto, 34 if ANGOSTO else 60)),
                         font_size=20 if ANGOSTO else 26, color=WHITE)
                caja = RoundedRectangle(corner_radius=0.2, width=t.width + 0.6, height=t.height + 0.4,
                                        fill_color=BLACK, fill_opacity=0.75, stroke_width=0).move_to(t)
                g = VGroup(caja, t)
                if ANGOSTO:
                    g.move_to(np.array([0, H / 2 - g.height / 2 - 0.35, 0]))
                else:
                    g.to_edge(DOWN, buff=0.35)
                self.play(FadeIn(g), run_time=0.2)
            tiempos[str(i)] = self._t()
            # Un unico movimiento lento por frase (5 % de acercamiento, ease in-out): el
            # encuadre respira sin cortes automaticos ni saltos que mareen.
            # Con placa de texto hay dos fundidos de 0,2 s; sin placa el plano dura toda la frase
            # (si no, la frase siguiente arrancaba antes de que terminara la voz anterior).
            total, base = max(0.5, seg - (0.4 if g is not None else 0.05)), estado["base"]
            cx, cy = estado["cx"], estado["cy"]
            self.play(anim_plano(base * 0.95, cx, cy, smooth), run_time=total)
            if g is not None:
                self.play(FadeOut(g), run_time=0.2)

        def titulo_cinetico(texto):
            """Tipografia cinetica: las palabras entran una por una con un subrayado de acento,
            el recurso que usan los editores de video de redes."""
            palabras = [w for w in (texto or "").split() if w]
            if not palabras:
                return
            tam = 34 if ANGOSTO else 46
            piezas = VGroup(*[Text(w, font_size=tam, color=color_trazo(), weight="BOLD", font="Arial") for w in palabras])
            piezas.arrange(RIGHT, buff=0.16)
            if piezas.width > W * 0.9:
                piezas.scale(W * 0.9 / piezas.width)
            piezas.move_to(np.array([0, H / 2 - 1.05, 0]))
            sub = Line(piezas.get_left() + DOWN * 0.32, piezas.get_right() + DOWN * 0.32,
                       color="#FFD166", stroke_width=7)
            guarda_arr = greca(ancho=W * 1.02, unidad=0.42 if ANGOSTO else 0.5)
            guarda_arr.move_to(np.array([0, H / 2 - 0.18, 0]))
            guarda_ab = greca(ancho=W * 1.02, unidad=0.42 if ANGOSTO else 0.5)
            guarda_ab.move_to(np.array([0, -H / 2 + 0.18, 0]))
            self.play(FadeIn(guarda_arr, shift=DOWN * 0.25), FadeIn(guarda_ab, shift=UP * 0.25),
                      run_time=0.25)
            if anim_preset in ("deslizar", "slide"):
                entradas = [FadeIn(q, shift=RIGHT * 0.7) for q in piezas]
            elif anim_preset == "fundido":
                entradas = [FadeIn(q) for q in piezas]
            else:                                        # pop / zoom / rebote: palabra por palabra
                entradas = [FadeIn(q, scale=0.55, shift=UP * 0.25) for q in piezas]
            # rapido: el gancho tiene que dejar entrar la voz en menos de 2 s
            self.play(LaggedStart(*entradas, lag_ratio=0.16), run_time=0.5)
            self.play(Create(sub), run_time=0.18)
            self.wait(0.2)
            self.play(*[FadeOut(q, shift=UP * 0.2) for q in piezas], FadeOut(sub),
                      FadeOut(guarda_arr), FadeOut(guarda_ab), run_time=0.25)

        def x_libre():
            """Lugar para un objeto: el mas alejado de los personajes y de otros objetos."""
            xs = [float(chars[n].cabeza.get_center()[0]) for n in presentes]
            xs += [float(o.get_center()[0]) for o in objetos.values()]
            if not xs:
                return 0.0
            cands = tuple(v * EX for v in (0.0, 2.4, -2.4, 3.4, -3.4, 4.8, -4.8))
            return max(cands, key=lambda c: min(abs(c - x) for x in xs))

        def banda_alta(o):
            """Vertical: el objeto vive sobre las cabezas, en una fila de dos como maximo.
            A media altura tapaba a los personajes y abajo se comia la franja de subtitulos."""
            o.scale_to_fit_width(min(float(o.width), W * 0.38))
            if float(o.height) > H * 0.26:
                o.scale_to_fit_height(H * 0.26)
            mover = []
            if objetos:                   # el que ya estaba se corre a la izquierda
                for q in objetos.values():
                    mover.append(q.animate.move_to(np.array([-W * 0.21, 1.05 + float(q.height) / 2, 0])))
                return W * 0.21, 1.05 + float(o.height) / 2, mover
            return 0.0, 1.05 + float(o.height) / 2, mover

        def destello(o):
            """Brillo de reflejo sobre un objeto liso (escudo, espejo)."""
            st = Star(n=4, outer_radius=0.35, inner_radius=0.08, fill_color=WHITE, fill_opacity=1,
                      stroke_width=0).move_to(o.get_center() + np.array([0.4, 0.5, 0]))
            st.set_z_index(55)
            registrar("ping")
            self.play(GrowFromCenter(st), run_time=0.12)
            self.play(FadeOut(st, scale=1.6), run_time=0.15)

        LIM_OBJ = 2 if ANGOSTO else 3      # objetos a la vez: mas que eso tapa la escena

        def retirar(nombre, run_time=0.3):
            """Saca un objeto del cuadro: los objetos no se quedan pegados hasta el final.
            La salida es mas corta que la entrada y acelera al irse (ease in), sin arrastre."""
            o = objetos.pop(nombre, None)
            if o is None:
                return
            salida = [FadeOut(o, shift=DOWN * 0.3, scale=0.9, rate_func=ease_in_cubic)]
            if nombre == "medusa":
                salida.append(velo_verde.animate.set_opacity(0.0))
            self.play(*salida, run_time=run_time)

        def vuelve_mas_adelante(nombre, desde):
            """True si ese objeto se usa otra vez despues de este paso (si no, se va al terminar)."""
            n = str(nombre or "").lower()
            for q in pasos[desde + 1:]:
                if q.get("tipo") == "limpia":
                    return False
                if str(q.get("objeto") or "").lower() == n:
                    return True
                if q.get("archivo") and os.path.basename(
                        str(q["archivo"]).replace("\\", "/")) == n.lstrip("@"):
                    return True
            return False

        def limpiar_objetos(desde, run_time=0.28):
            """Al terminar la frase se van los objetos que la historia no vuelve a nombrar."""
            for nombre in list(objetos):
                if not vuelve_mas_adelante(nombre, desde):
                    retirar(nombre, run_time)

        def mostrar(nombre):
            if nombre in objetos:
                return objetos[nombre]
            o = objeto(nombre)
            while len(objetos) >= LIM_OBJ:       # el mas viejo se va antes de que entre el nuevo
                retirar(next(iter(objetos)), 0.25)
            mover = []
            if ANGOSTO:
                x, y, mover = banda_alta(o)
            elif varios:
                x, y = x_libre(), 0.4
            else:
                x, y = pos_uno[min(len(objetos), len(pos_uno) - 1)]
            o.move_to(RIGHT * x + UP * y)
            medio = float(o.width) / 2                       # que entre entero, sin cortarse en el borde
            if medio > W / 2 - 0.2:
                o.scale_to_fit_width(W * 0.8)
                medio = float(o.width) / 2
            o.move_to(np.array([float(np.clip(x, -W / 2 + medio + 0.2, W / 2 - medio - 0.2)), y, 0]))
            self.play(entrada(o), *mover, run_time=0.7)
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

        def mostrar_imagen(ruta):
            """Muestra una foto real (bajada de internet) como un objeto mas del cuadro."""
            if not ruta:
                return None
            clave = "@" + os.path.basename(str(ruta).replace("\\", "/"))
            if clave in objetos:
                return objetos[clave]
            try:
                foto = ImageMobject(str(ruta))
                if float(foto.height) <= 0 or float(foto.width) <= 0:
                    return None
            except Exception:
                return None
            foto.scale_to_fit_height(1.9 if ANGOSTO else 2.8)
            if foto.width > W * 0.58:
                foto.scale_to_fit_width(W * 0.58)
            marco = SurroundingRectangle(foto, color=WHITE, stroke_width=7, buff=0.05)
            atras = RoundedRectangle(corner_radius=0.06, width=foto.width + 0.28,
                                     height=foto.height + 0.28, fill_color=BLACK,
                                     fill_opacity=0.3, stroke_width=0)
            g = Group(atras, foto, marco)        # Group: las fotos no entran en un VGroup
            while len(objetos) >= LIM_OBJ:
                retirar(next(iter(objetos)), 0.25)
            mover = []
            if ANGOSTO:
                x, y, mover = banda_alta(g)
            elif varios:
                x, y = x_libre(), 0.4
            else:
                x, y = pos_uno[min(len(objetos), len(pos_uno) - 1)]
            g.move_to(RIGHT * x + UP * y)
            medio = float(g.width) / 2                       # la foto entera, nunca cortada
            if medio > W / 2 - 0.25:
                g.scale_to_fit_width(W * 0.86)
                medio = float(g.width) / 2
            g.move_to(np.array([float(np.clip(x, -W / 2 + medio + 0.25, W / 2 - medio - 0.25)), y, 0]))
            self.play(FadeIn(g), *mover, run_time=0.7)
            objetos[clave] = g
            estado["mirada_x"] = float(x)
            FONDO_ESTADO["energia"] = max(FONDO_ESTADO["energia"], 0.4)
            return g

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
                base_previa = estado["base"]
                dramatico(chars[n], emo)
                decir(i, n, texto, seg, emo, con_icono=False)
                if abs(previo[0] - estado["escala"]) > 1e-3 or abs(previo[1] - estado["cx"]) > 1e-3:
                    self.play(anim_plano(*previo), run_time=0.4)
                estado["base"] = base_previa       # los empujones vuelven a medirse desde el plano real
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
            if objetos:                       # cambio de lugar: los objetos viejos no viajan
                self.play(*[FadeOut(o, shift=DOWN * 0.2) for o in objetos.values()],
                          run_time=0.3)
                objetos.clear()
                estado["mirada_x"] = None
            nuevo = hacer_fondo(tipo_nuevo)
            if tr in ("zoom", "acercar"):
                self.play(FadeOut(fondo_actual, scale=1.35), FadeIn(nuevo, scale=0.8), run_time=0.7)
            elif tr in ("deslizar", "slide"):
                ancho = config.frame_width * 1.15
                nuevo.shift(RIGHT * ancho)
                self.add(nuevo)
                self.play(fondo_actual.animate(rate_func=ease_in_out_sine, run_time=0.7)
                          .shift(LEFT * ancho),
                          nuevo.animate(rate_func=ease_in_out_sine, run_time=0.7)
                          .shift(LEFT * ancho))
                self.remove(fondo_actual)
            elif tr in ("circulo", "iris"):
                iris = Circle(radius=0.15, fill_color=BLACK, fill_opacity=1, stroke_width=0)
                iris.set_z_index(95)
                self.add(iris)
                self.play(iris.animate(rate_func=ease_in_quad, run_time=0.35).scale(70))
                self.remove(fondo_actual)
                self.add(nuevo)
                self.play(iris.animate(rate_func=ease_out_quad, run_time=0.35).scale(1 / 70).set_opacity(0))
                self.remove(iris)
            elif tr == "barrido":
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
            FONDO_ESTADO["oscuro"] = tipo_nuevo in ("cueva", "noche", "ring", "arena", "estadio")

        # En vertical el gancho no puede arrancar con el escenario vacio: si el guion abre
        # narrando, el protagonista ya esta en escena desde el primer segundo.
        if ANGOSTO and pasos and pasos[0].get("tipo") == "narra" and principal in chars:
            asegurar(principal)

        for i, paso in enumerate(pasos):
            tipo, texto, seg = paso["tipo"], paso.get("texto", ""), paso.get("seg", 3.0)
            quien = paso.get("quien") or principal
            if tipo == "titulo":
                plano_general()
                titulo_cinetico(texto)
                if not varios:
                    asegurar(principal)
                self.wait(0.3)
            elif tipo == "fondo":
                cambiar_fondo(paso.get("texto", "cielo"),
                              paso.get("transicion") or trans_def)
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
                limpiar_objetos(i)
            elif tipo == "mueve":
                asegurar(quien_es(quien))
                efecto(paso["objeto"], paso.get("efecto", "brillar"))
                decir(i, quien, texto, seg)
                limpiar_objetos(i)
            elif tipo == "imagen":
                asegurar(quien_es(quien))
                mostrar_imagen(paso.get("archivo"))
                decir(i, quien, texto, seg)
                limpiar_objetos(i)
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
        try:
            min_seg = float(cfg.get("duracion_minima", MIN_SEG))
        except (TypeError, ValueError):
            min_seg = MIN_SEG
        # Si el guion es corto el video se estira hasta la duracion minima, pero con un zoom muy
        # lento en vez de un cuadro congelado (eso era lo que se veia "trabado").
        while min_seg - self._t() > 0.25:
            tramo = min(4.0, min_seg - self._t())
            estado["base"] *= 0.985
            self.play(anim_plano(estado["base"], estado["cx"], estado["cy"], smooth),
                      run_time=tramo)
        # Cierre activo: un ultimo acercamiento lento evita el cuadro congelado del final.
        estado["base"] *= 0.99
        self.play(anim_plano(estado["base"], estado["cx"], estado["cy"], smooth), run_time=0.9)
        self.remove_updater(maestro)
        SFX_HOOK["f"] = None
        json.dump(tiempos, open("tiempos.json", "w", encoding="utf-8"))
        json.dump(efectos, open("efectos.json", "w", encoding="utf-8"))
