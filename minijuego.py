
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

        # Configuracion de fisica
        self.dt = 1 / 60
        self.radio = 11
        self.gravedad = 430.0
        self.velocidad_maxima = 280.0

        # Circuito
        self.niveles = 24
        self.espacio_nivel = 190
        self.meta_y = (
            180 + self.niveles * self.espacio_nivel
        )

        # Crear bolas
        self.bolas = []

        for i, color in enumerate(COLORES):
            self.bolas.append({
                "x": 75.0 + i * 77,
                "y": 78.0,
                "vx": self.rng.uniform(-25, 25),
                "vy": 0.0,
                "color": color,
                "numero": i + 1,
                "llegada": None
            })

        # Crear obstaculos
        self.obstaculos = []
        self.rampas = []
        self.poligonos = []

        for nivel in range(self.niveles):

            base = (
                160 + nivel * self.espacio_nivel
            )

            # Rampas alternadas
            if nivel % 2 == 0:
                rampa = (
                    20, base,
                    330, base + 45
                )
            else:
                rampa = (
                    520, base,
                    210, base + 45
                )

            self.rampas.append(rampa)

            # Obstaculos circulares
            for _ in range(4):

                x = self.rng.randint(45, 495)
                y = (
                    base
                    + self.rng.randint(60, 150)
                )
                radio = self.rng.randint(12, 24)

                self.obstaculos.append((
                    float(x),
                    float(y),
                    float(radio)
                ))

            # Poligonos irregulares
            cx = self.rng.randint(110, 430)
            cy = base + 110

            puntos = []

            for i in range(5):

                angulo = (
                    2 * math.pi * i / 5
                )

                radio = self.rng.randint(15, 30)

                puntos.append((
                    cx + math.cos(angulo) * radio,
                    cy + math.sin(angulo) * radio
                ))

            self.poligonos.append(puntos)

        self.simulado = 0.0
        self.ganador = None
        self.font = ImageFont.load_default()

        # Camara cinematografica
        self.camara_y = 0.0
        self.camara_velocidad = 0.0
        self.camara_ultimo_tiempo = 0.0

        # Ajustes de camara
        self.camara_suavidad = 4.0
        self.camara_velocidad_maxima = 350.0

    # --------------------------------
    # COLISION CONTRA CIRCULOS
    # --------------------------------

    def _colision_circulo(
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
            bola["vx"] -= 1.8 * vn * nx
            bola["vy"] -= 1.8 * vn * ny

    # --------------------------------
    # COLISION CONTRA SEGMENTOS
    # --------------------------------

    def _colision_segmento(
        self, bola, x1, y1, x2, y2
    ):

        dx = x2 - x1
        dy = y2 - y1

        longitud2 = dx * dx + dy * dy

        if longitud2 == 0:
            return

        t = (
            (bola["x"] - x1) * dx
            + (bola["y"] - y1) * dy
        ) / longitud2

        t = max(0, min(1, t))

        px = x1 + t * dx
        py = y1 + t * dy

        self._colision_circulo(
            bola, px, py, 5
        )

    # --------------------------------
    # COLISION ENTRE BOLAS
    # --------------------------------

    def _colision_bolas(self):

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

    # --------------------------------
    # SIMULACION DE FISICA
    # --------------------------------

    def _paso(self):

        dt = self.dt

        for bola in self.bolas:

            if bola["llegada"] is not None:
                continue

            bola["vy"] += (
                self.gravedad * dt
            )

            bola["vx"] += (
                self.rng.uniform(-30, 30) * dt
            )

            velocidad = math.hypot(
                bola["vx"],
                bola["vy"]
            )

            if velocidad > self.velocidad_maxima:

                factor = (
                    self.velocidad_maxima
                    / velocidad
                )

                bola["vx"] *= factor
                bola["vy"] *= factor

            bola["x"] += bola["vx"] * dt
            bola["y"] += bola["vy"] * dt

            # Pared izquierda
            if bola["x"] < 25:

                bola["x"] = 25

                bola["vx"] = (
                    abs(bola["vx"]) * 0.8
                )

            # Pared derecha
            if bola["x"] > ANCHO - 25:

                bola["x"] = ANCHO - 25

                bola["vx"] = (
                    -abs(bola["vx"]) * 0.8
                )

            # Circulos
            for ox, oy, radio in self.obstaculos:

                if abs(
                    bola["y"] - oy
                ) < 60:

                    self._colision_circulo(
                        bola, ox, oy, radio
                    )

            # Rampas
            for x1, y1, x2, y2 in self.rampas:

                if (
                    min(y1, y2) - 25
                    <= bola["y"]
                    <= max(y1, y2) + 25
                ):

                    self._colision_segmento(
                        bola,
                        x1, y1,
                        x2, y2
                    )

            # Poligonos
            for puntos in self.poligonos:

                centro_y = sum(
                    p[1] for p in puntos
                ) / len(puntos)

                if abs(
                    bola["y"] - centro_y
                ) > 65:
                    continue

                for i in range(len(puntos)):

                    x1, y1 = puntos[i]

                    x2, y2 = puntos[
                        (i + 1) % len(puntos)
                    ]

                    self._colision_segmento(
                        bola,
                        x1, y1,
                        x2, y2
                    )

            # Llegada a meta
            if bola["y"] >= self.meta_y:

                bola["y"] = self.meta_y

                bola["llegada"] = (
                    self.simulado
                )

                if self.ganador is None:
                    self.ganador = (
                        bola["numero"]
                    )

        self._colision_bolas()

        self.simulado += dt

    # --------------------------------
    # CAMARA SUAVE
    # --------------------------------

    def _actualizar_camara(self, tiempo):

        activas = [
            b for b in self.bolas
            if b["llegada"] is None
        ]

        if activas:

            posiciones = sorted(
                [b["y"] for b in activas],
                reverse=True
            )

            lider_y = posiciones[0]

            # Posicion media de las 3 primeras
            primeras = posiciones[:3]

            centro_carrera = (
                sum(primeras) / len(primeras)
            )

            # Seguir al lider y al grupo
            objetivo_y = (
                0.65 * lider_y
                + 0.35 * centro_carrera
            )

        else:

            lider_y = self.meta_y
            objetivo_y = self.meta_y

        # Mantener bolas en pantalla
        objetivo_camara = (
            objetivo_y - ALTO * 0.40
        )

        limite_camara = max(
            0.0,
            self.meta_y - ALTO + 65
        )

        objetivo_camara = max(
            0.0,
            min(
                objetivo_camara,
                limite_camara
            )
        )

        # Tiempo entre fotogramas
        delta = max(
            0.0,
            tiempo - self.camara_ultimo_tiempo
        )

        self.camara_ultimo_tiempo = tiempo

        # Suavizado exponencial
        factor = (
            1.0
            - math.exp(
                -self.camara_suavidad * delta
            )
        )

        desplazamiento = (
            objetivo_camara - self.camara_y
        ) * factor

        # Limite de velocidad
        max_desplazamiento = (
            self.camara_velocidad_maxima
            * delta
        )

        desplazamiento = max(
            -max_desplazamiento,
            min(
                desplazamiento,
                max_desplazamiento
            )
        )

        self.camara_y += desplazamiento

        self.camara_y = max(
            0.0,
            min(
                self.camara_y,
                limite_camara
            )
        )

        return self.camara_y, lider_y

    # --------------------------------
    # DIBUJAR FOTOGRAMA
    # --------------------------------

    def dibujar(self, tiempo):

        objetivo = min(
            max(float(tiempo), 0.0),
            self.duracion
        )

        # Avanzar fisica
        while (
            self.simulado + self.dt
            <= objetivo + 1e-9
        ):
            self._paso()

        # Actualizar camara
        camara_y, lider_y = (
            self._actualizar_camara(objetivo)
        )

        img = Image.new(
            "RGB",
            (ANCHO, ALTO),
            "#10182E"
        )

        d = ImageDraw.Draw(img)

        # Cuadricula vertical
        for x in range(0, ANCHO, 30):

            d.line(
                (x, 0, x, ALTO),
                fill="#1C2944"
            )

        # Cuadricula horizontal
        inicio_grid = (
            int(camara_y // 30) * 30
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

        # Dibujar rampas
        for x1, y1, x2, y2 in self.rampas:

            if (
                max(y1, y2) < camara_y - 30
                or min(y1, y2)
                > camara_y + ALTO + 30
            ):
                continue

            d.line(
                (
                    x1, y1 - camara_y,
                    x2, y2 - camara_y
                ),
                fill="#22D3EE",
                width=10
            )

        # Dibujar circulos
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

        # Dibujar poligonos
        for puntos in self.poligonos:

            transformados = [
                (x, y - camara_y)
                for x, y in puntos
            ]

            if any(
                -40 < y < ALTO + 40
                for x, y in transformados
            ):

                d.polygon(
                    transformados,
                    fill="#6D28D9"
                )

                d.line(
                    transformados
                    + [transformados[0]],
                    fill="#C4B5FD",
                    width=3
                )

        # Dibujar bolas
        for bola in self.bolas:

            x = bola["x"]
            y = bola["y"] - camara_y
            r = self.radio

            if -25 < y < ALTO + 25:

                d.ellipse(
                    (
                        x - r,
                        y - r,
                        x + r,
                        y + r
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

        # Dibujar meta
        meta_pantalla = (
            self.meta_y - camara_y
        )

        if (
            -20 < meta_pantalla < ALTO
        ):

            for x in range(
                20, ANCHO - 20, 20
            ):

                d.rectangle(
                    (
                        x,
                        meta_pantalla,
                        x + 10,
                        meta_pantalla + 12
                    ),
                    fill="white"
                )

        # Cabecera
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

        # Barra de progreso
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
                25,
                451,
                25 + max(
                    1,
                    int(490 * progreso)
                ),
                467
            ),
            radius=7,
            fill="#22D3EE"
        )

        # Mostrar ganador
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
