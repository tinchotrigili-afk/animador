from manim import *

class Escena(Scene):
    def construct(self):
        cara = Circle(radius=1, color=YELLOW, fill_opacity=1)
        ojos = VGroup(Dot(LEFT*0.35 + UP*0.3, color=BLACK),
                      Dot(RIGHT*0.35 + UP*0.3, color=BLACK))
        boca = Arc(radius=0.5, start_angle=PI+0.4, angle=PI-0.8,
                   color=BLACK).shift(DOWN*0.1)
        personaje = VGroup(cara, ojos, boca)
        titulo = Text("Manim funciona").to_edge(UP)
        self.play(FadeIn(personaje, shift=UP), Write(titulo))
        self.play(personaje.animate.shift(RIGHT*3).scale(0.7))
        self.wait()
