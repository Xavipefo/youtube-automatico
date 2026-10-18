
import math
import random
from PIL import Image, ImageDraw, ImageFont

ANCHO = 540
ALTO = 480

COLORES = [
    "#FACC15",
    "#FB7185",
    "#4ADE80",
    "#60A5FA",
    "#C084FC",
    "#FB923C",
]


class Minijuego:

    def __init__(self, duracion):

        self.duracion = max(float(duracion), 1.0)
        self.rng = random.Random()

        self.dt = 1 / 60
        self.radio = 11

        # Circuito largo
        self.niveles = 20
        self.espacio_nivel = 180
        self.altura_pista = (
            self.niveles * self.espacio_nivel
        )

        self.meta_y = self.altura_pista + 120

        # Gravedad y velocidad
        self.gravedad = 430.0
        self.velocidad_maxima = 270.0

        self.bolas = []

        for i, color in enumerate(COLORES):
            self.bolas.append({
                "x": 75.0 + i * 77,
                "y": 80.0,
                "vx": self.rng.uniform(-20, 20),
                "vy": 0.0,
                "color": color,
                "numero": i + 1,
                "llegada": None
            })

        # Obstaculos del circuito
        self.obstaculos = []

        for nivel in range(self.niveles):

            base_y = (
                180 + nivel * self.espacio_nivel
            )

            for columna in range(4):

                x = (
                    75 + columna * 125
                    + (50 if nivel % 2 else 0)
                )

                if x < ANCHO - 25:
                    self.obstaculos.append((
                        float(x),
                        float(
                            base_y
                            + self.rng.randint(-20, 20)
                        ),
                        17.0
                    ))

        self.simulado = 0.0
        self.ganador = None
        self.font = ImageFont.load_default()

        # Guardar estado de la carrera
        self.ultimo_tiempo = 0.0

    def _colision_obstaculo(
        self, bola, ox, oy, radio
    ):

        dx = bola["x"] - ox
        dy = bola["y"] - oy

        distancia = math.hypot(dx, dy)
        minimo = self.radio + radio

        if distancia >= minimo:
            return

        if distancia < 0.00001:
            nx, ny = 1.0, 0.0
        else:
            nx = dx / distancia
            ny = dy / distancia

        solape = minimo - distancia

        bola["x"] += nx * solape
        bola["y"] += ny * solape

        vn = (
            bola["vx"] * nx
            + bola["vy"] * ny
        )

        if vn < 0:
            bola["vx"] -= 1.75 * vn * nx
            bola["vy"] -= 1.75 * vn * ny

    def _colision_bolas(self):

        for i in range(len(self.bolas)):

            a = self.bolas[i]

            if a["llegada"] is not None:
                continue

            for j in range(i + 1, len(self.bolas)):

                b = self.bolas[j]

                if b["llegada"] is not None:
                    continue

                dx = b["x"] - a["x"]
                dy = b["y"] - a["y"]

                distancia = math.hypot(dx, dy)
                minimo = self.radio * 2

                if distancia >= minimo:
                    continue

                if distancia < 0.00001:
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
                        -1.8 * relativa / 2
                    )

                    a["vx"] -= impulso * nx
                    a["vy"] -= impulso * ny

                    b["vx"] += impulso * nx
                    b["vy"] += impulso * ny

    def _paso(self):

        dt = self.dt

        for bola in self.bolas:

            if bola["llegada"] is not None:
                continue

            # Gravedad
            bola["vy"] += self.gravedad * dt

            # Pequeñas variaciones horizontales
            bola["vx"] += (
                self.rng.uniform(-35, 35) * dt
            )

            # Limitar velocidad
            velocidad = math.hypot(
                bola["vx"], bola["vy"]
            )

            if velocidad > self.velocidad_maxima:
                factor = (
                    self.velocidad_maxima / velocidad
                )
                bola["vx"] *= factor
                bola["vy"] *= factor

            bola["x"] += bola["vx"] * dt
            bola["y"] += bola["vy"] * dt

            # Paredes
            if bola["x"] < 25:
                bola["x"] = 25
                bola["vx"] = abs(
                    bola["vx"]
                ) * 0.8

            if bola["x"] > ANCHO - 25:
                bola["x"] = ANCHO - 25
                bola["vx"] = -abs(
                    bola["vx"]
                ) * 0.8

            # Obstaculos cercanos
            for ox, oy, radio in self.obstaculos:

                if abs(bola["y"] - oy) < 45:
                    self._colision_obstaculo(
                        bola, ox, oy, radio
                    )

            # Meta
            if bola["y"] >= self.meta_y:

                bola["y"] = self.meta_y
                bola["llegada"] = self.simulado

                if self.ganador is None:
                    self.ganador = bola["numero"]

        self._colision_bolas()

        self.simulado += dt

    def dibujar(self, tiempo):

        tiempo = max(
            0.0,
            min(float(tiempo), self.duracion)
        )

        # Adaptar el tiempo del juego al audio.
        # Esta primera version usa un factor fijo.
        factor_tiempo = 1.0

        objetivo = tiempo * factor_tiempo

        while self.simulado + self.dt <= objetivo:
            self._paso()

        # Camara siguiendo al grupo
        activas = [
            b for b in self.bolas
            if b["llegada"] is None
        ]

        if activas:
            lider_y = max(
                b["y"] for b in activas
            )
        else:
            lider_y = self.meta_y

        camara_y = max(
            0,
            lider_y - ALTO * 0.40
        )

        camara_y = min(
            camara_y,
            self.meta_y - ALTO + 65
        )

        img = Image.new(
            "RGB",
            (ANCHO, ALTO),
            "#10182E"
        )

        d = ImageDraw.Draw(img)

        # Fondo desplazandose
        inicio_grid = int(
            camara_y // 30
        ) * 30

        for x in range(0, ANCHO, 30):
            d.line(
                (x, 0, x, ALTO),
                fill="#1C2944"
            )

        for y in range(
            inicio_grid,
            int(camara_y + ALTO) + 30,
            30
        ):

            sy = y - camara_y

            d.line(
                (0, sy, ANCHO, sy),
                fill="#1C2944"
            )

        # Obstaculos visibles
        for ox, oy, radio in self.obstaculos:

            sy = oy - camara_y

            if -30 < sy < ALTO + 30:

                d.ellipse(
                    (
                        ox - radio,
                        sy - radio,
                        ox + radio,
                        sy + radio
                    ),
                    fill="#9F234D",
                    outline="#FDA4AF",
                    width=3
                )

        # Bolas
        for bola in self.bolas:

            x = bola["x"]
            y = bola["y"] - camara_y
            r = self.radio

            if -25 < y < ALTO + 25:

                d.ellipse(
                    (
                        x-r, y-r,
                        x+r, y+r
                    ),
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

        # Meta
        meta_pantalla = (
            self.meta_y - camara_y
        )

        if -20 < meta_pantalla < ALTO:

            for x in range(20, ANCHO - 20, 20):
                d.rectangle(
                    (
                        x,
                        meta_pantalla,
                        x + 10,
                        meta_pantalla + 12
                    ),
                    fill="white"
                )

        # Cabecera fija
        d.rounded_rectangle(
            (95, 10, 445, 44),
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

        # Progreso del lider
        progreso = min(
            1.0,
            lider_y / self.meta_y
        )

        d.rounded_rectangle(
            (25, 451, 515, 467),
            radius=7,
            fill="#334155"
        )

        d.rounded_rectangle(
            (
                25, 451,
                25 + max(
                    1, int(490 * progreso)
                ),
                467
            ),
            radius=7,
            fill="#22D3EE"
        )

        if self.ganador is not None:

            d.rounded_rectangle(
                (135, 50, 405, 80),
                radius=10,
                fill="#253454"
            )

            d.text(
                (ANCHO // 2, 65),
                f"GANA BOLA {self.ganador}",
                anchor="mm",
                font=self.font,
                fill="#FACC15"
            )

        return img
