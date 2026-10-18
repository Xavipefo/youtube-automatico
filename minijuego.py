
import math
import random
from PIL import Image, ImageDraw, ImageFont

ANCHO = 540
ALTO = 480

class Minijuego:
    def __init__(self, duracion):
        self.duracion = max(duracion, 1)
        self.semilla = random.randrange(1000000)
        rng = random.Random(self.semilla)

        self.obstaculos = []
        for i in range(9):
            x = 65 + i * 51
            y = rng.randint(105, 350)
            radio = rng.randint(12, 22)
            self.obstaculos.append((x, y, radio))

        self.color_bola = rng.choice([
            "#FACC15", "#FB7185", "#4ADE80"
        ])

    def dibujar(self, tiempo):
        img = Image.new("RGB", (ANCHO, ALTO), "#10182E")
        d = ImageDraw.Draw(img)

        # Fondo cuadriculado
        for x in range(0, ANCHO, 30):
            d.line((x, 0, x, ALTO), fill="#1C2944")
        for y in range(0, ALTO, 30):
            d.line((0, y, ANCHO, y), fill="#1C2944")

        # Cabecera del juego
        d.rounded_rectangle(
            (95, 12, 445, 52),
            radius=15,
            fill="#253454"
        )
        d.text(
            (160, 24),
            "SIGUE LA BOLA",
            fill="#FACC15"
        )

        # Obstaculos
        for x, y, radio in self.obstaculos:
            d.ellipse(
                (x-radio, y-radio, x+radio, y+radio),
                fill="#F43F5E",
                outline="#FDA4AF",
                width=3
            )

        # Movimiento continuo
        progreso = min(
            1.0, max(0.0, tiempo / self.duracion)
        )

        x = 25 + progreso * (ANCHO - 50)
        y = (
            250
            + 95 * math.sin(progreso * math.pi * 7)
            + 25 * math.sin(progreso * math.pi * 17)
        )

        # Estela luminosa
        for i in range(7, 0, -1):
            p = max(0, progreso - i * 0.004)
            tx = 25 + p * (ANCHO - 50)
            ty = (
                250
                + 95 * math.sin(p * math.pi * 7)
                + 25 * math.sin(p * math.pi * 17)
            )
            r = max(2, 12 - i)
            d.ellipse(
                (tx-r, ty-r, tx+r, ty+r),
                fill="#426D89"
            )

        # Bola principal
        r = 15
        d.ellipse(
            (x-r, y-r, x+r, y+r),
            fill=self.color_bola,
            outline="white",
            width=2
        )
        d.ellipse(
            (x-7, y-9, x-2, y-4),
            fill="white"
        )

        # Barra de progreso
        d.rounded_rectangle(
            (25, 420, 515, 440),
            radius=8,
            fill="#334155"
        )
        d.rounded_rectangle(
            (25, 420, 25 + max(1, int(490*progreso)), 440),
            radius=8,
            fill="#22D3EE"
        )

        if progreso >= 0.99:
            d.text((205, 455), "META!", fill="#4ADE80")

        return img
