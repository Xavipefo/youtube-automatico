
import math
import random
from PIL import Image, ImageDraw, ImageFont

ANCHO = 540
ALTO = 480

COLORES = [
    "#FACC15",  # Amarillo
    "#FB7185",  # Rosa
    "#4ADE80",  # Verde
    "#60A5FA",  # Azul
    "#C084FC",  # Morado
    "#FB923C",  # Naranja
]


class Minijuego:

    def __init__(self, duracion):
        self.duracion = max(float(duracion), 1.0)
        self.rng = random.Random()

        # Simulacion a 60 pasos por segundo
        self.dt = 1 / 60
        self.gravedad = 520.0
        self.radio = 11
        self.meta_y = 404.0

        self.bolas = []

        for i, color in enumerate(COLORES):
            self.bolas.append({
                "x": 75.0 + i * 77.0,
                "y": 78.0 + (i % 2) * 3,
                "vx": self.rng.uniform(-15, 15),
                "vy": 0.0,
                "color": color,
                "numero": i + 1,
                "llegada": None
            })

        # Obstaculos aleatorios
        self.obstaculos = []

        for fila, y in enumerate((158, 225, 292)):
            for col in range(4):

                x = (
                    78
                    + col * 128
                    + (64 if fila % 2 else 0)
                )

                if 30 < x < ANCHO - 30:
                    self.obstaculos.append((
                        float(x),
                        float(
                            y + self.rng.randint(-10, 10)
                        ),
                        15.0
                    ))

        self.simulado = 0.0
        self.ganador = None
        self.font = ImageFont.load_default()

    def _colision_estatica(
        self, bola, ox, oy, radio, rebote=0.78
    ):

        dx = bola["x"] - ox
        dy = bola["y"] - oy

        distancia = math.hypot(dx, dy)
        limite = self.radio + radio

        if distancia >= limite:
            return

        if distancia < 1e-8:
            nx, ny = 1.0, 0.0
        else:
            nx = dx / distancia
            ny = dy / distancia

        solape = limite - distancia

        bola["x"] += nx * solape
        bola["y"] += ny * solape

        velocidad_normal = (
            bola["vx"] * nx
            + bola["vy"] * ny
        )

        if velocidad_normal < 0:
            bola["vx"] -= (
                (1 + rebote)
                * velocidad_normal * nx
            )
            bola["vy"] -= (
                (1 + rebote)
                * velocidad_normal * ny
            )

    def _paso(self):
        dt = self.dt

        # Movimiento y choques con obstaculos
        for bola in self.bolas:

            if bola["llegada"] is not None:
                continue

            bola["vy"] += self.gravedad * dt

            bola["vx"] += (
                self.rng.uniform(-28, 28) * dt
            )

            bola["vx"] *= 0.999

            bola["x"] += bola["vx"] * dt
            bola["y"] += bola["vy"] * dt

            # Pared izquierda
            if bola["x"] < 15 + self.radio:
                bola["x"] = 15 + self.radio
                bola["vx"] = (
                    abs(bola["vx"]) * 0.8
                )

            # Pared derecha
            if bola["x"] > ANCHO - 15 - self.radio:
                bola["x"] = ANCHO - 15 - self.radio
                bola["vx"] = (
                    -abs(bola["vx"]) * 0.8
                )

            # Choques con los obstaculos
            for ox, oy, radio in self.obstaculos:
                self._colision_estatica(
                    bola, ox, oy, radio
                )

            # Llegada a meta
            if bola["y"] + self.radio >= self.meta_y:

                bola["y"] = (
                    self.meta_y - self.radio
                )

                bola["llegada"] = self.simulado

                if self.ganador is None:
                    self.ganador = bola["numero"]

        # Choques entre bolas
        for i in range(len(self.bolas)):

            a = self.bolas[i]

            if a["llegada"] is not None:
                continue

            for j in range(
                i + 1, len(self.bolas)
            ):

                b = self.bolas[j]

                if b["llegada"] is not None:
                    continue

                dx = b["x"] - a["x"]
                dy = b["y"] - a["y"]

                distancia = math.hypot(dx, dy)
                minimo = self.radio * 2

                if distancia >= minimo:
                    continue

                if distancia < 1e-8:
                    nx, ny = 1.0, 0.0
                else:
                    nx = dx / distancia
                    ny = dy / distancia

                correccion = (
                    minimo - distancia
                ) / 2

                a["x"] -= nx * correccion
                a["y"] -= ny * correccion

                b["x"] += nx * correccion
                b["y"] += ny * correccion

                relativa = (
                    (b["vx"] - a["vx"]) * nx
                    + (b["vy"] - a["vy"]) * ny
                )

                if relativa < 0:
                    impulso = (
                        -(1 + 0.82)
                        * relativa / 2
                    )

                    a["vx"] -= impulso * nx
                    a["vy"] -= impulso * ny

                    b["vx"] += impulso * nx
                    b["vy"] += impulso * ny

        self.simulado += dt

    def dibujar(self, tiempo):

        objetivo = min(
            max(float(tiempo), 0),
            self.duracion
        )

        # Avanzar la simulacion fisica
        while self.simulado + self.dt <= objetivo:
            self._paso()

        img = Image.new(
            "RGB",
            (ANCHO, ALTO),
            "#10182E"
        )

        d = ImageDraw.Draw(img)

        # Cuadricula de fondo
        for x in range(0, ANCHO, 30):
            d.line(
                (x, 0, x, ALTO),
                fill="#1C2944"
            )

        for y in range(0, ALTO, 30):
            d.line(
                (0, y, ANCHO, y),
                fill="#1C2944"
            )

        # Cabecera
        d.rounded_rectangle(
            (118, 10, 422, 43),
            radius=12,
            fill="#253454"
        )

        d.text(
            (ANCHO // 2, 27),
            "CARRERA DE BOLAS",
            anchor="mm",
            font=self.font,
            fill="#FACC15"
        )

        # Obstaculos
        for ox, oy, radio in self.obstaculos:

            d.ellipse(
                (
                    ox - radio,
                    oy - radio,
                    ox + radio,
                    oy + radio
                ),
                fill="#9F234D",
                outline="#FDA4AF",
                width=3
            )

        # Dibujar bolas
        for bola in self.bolas:

            x = bola["x"]
            y = bola["y"]
            r = self.radio

            d.ellipse(
                (x-r, y-r, x+r, y+r),
                fill=bola["color"],
                outline="white",
                width=2
            )

            d.text(
                (x, y),
                str(bola["numero"]),
                anchor="mm",
                font=self.font,
                fill="#0F172A"
            )

        # Linea de meta
        for x in range(16, ANCHO - 15, 20):
            d.rectangle(
                (
                    x,
                    self.meta_y,
                    x + 10,
                    self.meta_y + 12
                ),
                fill="white"
            )

        d.text(
            (ANCHO // 2, 434),
            "META",
            anchor="mm",
            font=self.font,
            fill="#4ADE80"
        )

        # Mostrar ganador
        if self.ganador is not None:

            d.rounded_rectangle(
                (115, 449, 425, 475),
                radius=10,
                fill="#253454"
            )

            d.text(
                (ANCHO // 2, 462),
                f"GANADORA: BOLA {self.ganador}",
                anchor="mm",
                font=self.font,
                fill="#FACC15"
            )

        return img
