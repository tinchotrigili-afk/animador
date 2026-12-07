"""Verificacion con Manim REAL (2D estricto). Ejecutar desde la carpeta del proyecto:

    manim -ql verificar_manim.py Verificar

Prueba cada funcion por separado y al final imprime OK / FALLO por cada una, y guarda
el resultado en verificacion.txt. El video que genera no sirve para nada: es solo un chequeo.
Si algo dice FALLO, copiame ese renglon (y el error que aparece arriba) para corregirlo.
"""
import traceback
import numpy as np
from manim import *
from personaje import *


class Verificar(MovingCameraScene):
    def construct(self):
        resultados = []

        def limpiar():
            if self.mobjects:
                self.remove(*self.mobjects)

        def probar(nombre, fn):
            try:
                fn()
                resultados.append((nombre, True, ""))
            except Exception as e:
                traceback.print_exc()
                resultados.append((nombre, False, f"{type(e).__name__}: {e}"))
            finally:
                limpiar()

        def nuevo(genero="mujer", ropa="griega", traje="blanco", simbolo="alas"):
            p = Palitos(tez="marron", simbolo=simbolo, genero=genero, pelo="negro", ropa=ropa, traje=traje)
            p.shift(np.array([0.0, 0.25, 0.0]) - p.cabeza.get_center())
            return p

        def t_solo_2d():
            assert not isinstance(self, ThreeDScene), "la escena es 3D"
            p = nuevo()
            assert np.allclose(p.get_all_points()[:, 2], 0), "hay puntos con z distinto de 0"

        def t_copia_anidada():
            p = nuevo()
            c = p.copy()
            assert c.cabeza is not p.cabeza, "copy() no duplico la cabeza"
            assert c.cabeza in c.get_family(), "el atributo 'cabeza' de la copia no apunta a su propia familia"
            assert len(c.submobjects) == len(p.submobjects) == 7, "estructura distinta tras copiar"

        def t_vestimentas():
            for g in ("mujer", "hombre", ""):
                for r in ("griega", "moderna", "ninguna"):
                    nuevo(g, r)

        def t_fondos():
            for tipo in ("cielo", "ciudad", "mar", "costa", "isla", "templo", "palacio", "cueva", "noche"):
                g = crear_fondo(tipo)
                self.add(g)
                for k in range(3):
                    animar_fondo(g, 0.2 * k, 0.2)
                self.remove(g)

        def t_updater_de_escena():
            cuenta = {"n": 0}

            def f(dt):
                cuenta["n"] += 1

            self.add_updater(f)
            self.wait(0.3)
            self.remove_updater(f)
            assert cuenta["n"] > 0, "el updater de escena no se ejecuto"

        def t_temblor_de_camara():
            marco = self.camera.frame
            marco.save_state()
            self.play(marco.animate(run_time=0.1).shift(np.array([0.2, 0.1, 0.0])))
            self.play(Restore(marco), run_time=0.1)

        def t_emociones_e_iconos():
            p = nuevo()
            self.add(p)
            for e in EXPR:
                p.emocion(self, e, 0.12)
            for ic in ("exclamacion", "pregunta", "gota", "vena", "brillos", "corazon"):
                p.icono(self, ic, 0.05)

        def t_hablar_mirar_parpadear():
            p = nuevo()
            self.add(p)
            p.hablar(self, 0.8)
            p.mirar(self, LEFT)
            p.parpadear(self)

        def t_caminar():
            p = nuevo()
            self.add(p)
            p.caminar_a(self, np.array([2.0, 0.0, 0.0]), 1.0)
            assert abs(float(p.cabeza.get_center()[0]) - 2.0) < 0.05, "no llego al destino"

        def t_saltar_squash_stretch():
            p = nuevo()
            self.add(p)
            h0, y0 = p.height, float(p.cabeza.get_center()[1])
            p.saltar(self, 1.0)
            assert abs(p.height - h0) < 0.05 * h0, "no recupero la altura tras el salto"
            assert abs(float(p.cabeza.get_center()[1]) - y0) < 0.05, "no volvio al suelo"

        def t_saludar():
            p = nuevo()
            self.add(p)
            p.saludar(self)

        def t_embestida():
            p = nuevo()
            self.add(p)
            w0, h0 = p.width, p.height
            p.embestida(self, np.array([2.5, 0.0, 0.0]))
            assert abs(float(p.cabeza.get_center()[0]) - 2.5) < 0.1, "la embestida no llego al destino"
            assert abs(p.height - h0) < 0.05 * h0, "no recupero la altura tras la embestida"

        def t_pose_de_poder():
            p = nuevo()
            self.add(p)
            h0 = p.height
            p.pose_poder(self)
            assert abs(p.height - h0) < 0.05 * h0, "no recupero la altura tras la pose"

        def t_petrificar():
            p = nuevo()
            self.add(p)
            p.petrificar(self)

        def t_golpe_onomatopeya():
            golpe(self, "¡ZAS!", np.array([0.0, 1.0, 0.0]))

        def t_greca():
            g = greca()
            self.play(FadeIn(g, shift=DOWN * 0.3), run_time=0.2)
            self.play(FadeOut(g), run_time=0.1)

        def t_velo_y_texto():
            velo = Rectangle(width=24, height=14, fill_color=BLACK, fill_opacity=0, stroke_width=0)
            self.add(velo)
            self.play(velo.animate.set_opacity(0.4), run_time=0.1)
            t = Text("¡Ñandú! áéíóú", weight="BOLD", font="Arial")
            self.play(FadeIn(t), run_time=0.1)

        def t_plano_2d():
            marco = self.camera.frame
            w0 = marco.width
            self.play(marco.animate(run_time=0.2).scale(0.8).move_to(np.array([1.0, 0.5, 0.0])))
            assert abs(marco.width - 0.8 * w0) < 0.05 * w0, "el encuadre no se acerco"
            self.play(marco.animate(run_time=0.2).scale(1 / 0.8).move_to(np.array([0.0, 0.0, 0.0])))
            assert abs(marco.width - w0) < 0.05 * w0, "no volvio al plano general"
            assert abs(float(marco.get_center()[0])) < 0.05, "no volvio al centro"

        def t_camara_sigue():
            p = nuevo()
            self.add(p)
            marco = self.camera.frame

            def sigue(dt):
                x = float(np.clip(0.3 * float(p.cabeza.get_center()[0]), -0.8, 0.8))
                marco.move_to(np.array([x, 0.0, 0.0]))

            self.add_updater(sigue)
            p.caminar_a(self, np.array([4.0, 0.0, 0.0]), 1.0)
            self.remove_updater(sigue)
            assert float(marco.get_center()[0]) > 0.3, "la camara no acompano al personaje"
            self.play(marco.animate(run_time=0.2).move_to(np.array([0.0, 0.0, 0.0])))

        def t_poses_clave():
            p = nuevo()
            self.add(p)
            for nom in POSES:
                p.pose(self, nom, 0.12)
            p.pose(self, "neutra", 0.12)
            assert all(abs(v) < 1e-6 for v in p._ang.values()), "las poses no vuelven a neutra"
            for b in (p.brazo_i, p.brazo_d):       # la rotacion real no deforma el brazo
                v = b[0].get_end() - b[0].get_start()
                assert abs(float(np.linalg.norm(v)) - 0.9014) < 0.05, "el brazo cambio de largo"

        def t_hablar_con_enfasis():
            p = nuevo()
            self.add(p)
            p.hablar(self, 0.8, enfasis=True)
            p.hablar(self, 0.8, enfasis=False)
            for b in (p.brazo_i, p.brazo_d):
                v = b[0].get_end() - b[0].get_start()
                assert abs(float(np.linalg.norm(v)) - 0.9014) < 0.05, "el brazo no volvio a su forma"

        def t_barrido():
            banda = VGroup(Rectangle(width=22, height=16, fill_color="#1D3557", fill_opacity=1, stroke_width=0),
                           Rectangle(width=0.2, height=16, fill_color="#FFD166", fill_opacity=1,
                                     stroke_width=0).move_to(np.array([10.3, 0, 0])))
            banda.rotate(0.25)
            banda.move_to(np.array([-24.0, 0, 0]))
            self.add(banda)
            self.play(banda.animate(rate_func=ease_in_quad, run_time=0.2).move_to(np.array([0.0, 0.0, 0.0])))
            self.play(banda.animate(rate_func=ease_out_quad, run_time=0.2).move_to(np.array([24.0, 0.0, 0.0])))
            assert np.allclose(banda.get_all_points()[:, 2], 0), "el barrido salio del plano 2D"
            self.remove(banda)

        def t_sonidos_enganchados():
            regs = []
            SFX_HOOK["f"] = lambda tipo: regs.append(tipo)
            try:
                p = nuevo()
                self.add(p)
                p.icono(self, "exclamacion", 0.05)
                p.embestida(self, np.array([1.5, 0.0, 0.0]))
            finally:
                SFX_HOOK["f"] = None
            assert "ping" in regs and "whoosh" in regs, f"sonidos registrados: {regs}"

        def t_ritmo_variable():
            from escena_guion import ritmo
            normal, grito, duda = ritmo("Hola.", ""), ritmo("¡Basta!", "enojado"), ritmo("Bueno... no se.", "pensando")
            assert grito["entrada"] < normal["entrada"] and grito["enfasis"], "el grito no entra mas rapido"
            assert duda["pre"] > normal["pre"], "la duda no respira"

        pruebas = [
            ("solo 2D (sin z, sin ThreeDScene)", t_solo_2d),
            ("copy() de grupos anidados", t_copia_anidada),
            ("vestimentas y generos", t_vestimentas),
            ("9 fondos animados", t_fondos),
            ("updater de escena (add/remove_updater)", t_updater_de_escena),
            ("temblor de camara (save_state/Restore)", t_temblor_de_camara),
            ("emociones e iconos", t_emociones_e_iconos),
            ("hablar / mirar / parpadear", t_hablar_mirar_parpadear),
            ("caminar con polvo", t_caminar),
            ("saltar (squash & stretch)", t_saltar_squash_stretch),
            ("saludar (Rotate)", t_saludar),
            ("embestida (lineas de velocidad)", t_embestida),
            ("pose de poder (aura)", t_pose_de_poder),
            ("petrificar", t_petrificar),
            ("golpe + onomatopeya", t_golpe_onomatopeya),
            ("greca griega", t_greca),
            ("velo y texto en negrita", t_velo_y_texto),
            ("encuadre 2D (escala + traslacion)", t_plano_2d),
            ("camara que acompana (updater de escena)", t_camara_sigue),
            ("poses clave (rotacion real)", t_poses_clave),
            ("hablar con enfasis", t_hablar_con_enfasis),
            ("transicion en barrido", t_barrido),
            ("sonidos enganchados a las acciones", t_sonidos_enganchados),
            ("ritmo variable", t_ritmo_variable),
        ]
        for nombre, fn in pruebas:
            probar(nombre, fn)

        lineas = [("OK    " if ok else "FALLO ") + n + ("" if ok else "  ->  " + err) for n, ok, err in resultados]
        resumen = "\n=== RESULTADOS DE VERIFICACION ===\n" + "\n".join(lineas) + \
                  f"\n\n{sum(1 for _, ok, _ in resultados if ok)} de {len(resultados)} pruebas OK\n"
        print(resumen)
        open("verificacion.txt", "w", encoding="utf-8").write(resumen)
        self.wait(0.1)
