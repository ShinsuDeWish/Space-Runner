import math
import random

import pygame


def lerp_color(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Background:
    """Ciel martien, étoiles, soleil, montagnes en parallaxe et vent de poussière."""

    def __init__(self, width, height, ground_y):
        self.width = width
        self.height = height
        self.ground_y = ground_y
        self.time = 0

        self.sky = self._make_sky()
        self.sun = self._make_sun()

        self.stars = [
            (
                random.randint(0, width),
                random.randint(0, int(ground_y * 0.5)),
                random.choice([1, 1, 2]),
                random.uniform(0, math.tau),
            )
            for _ in range(70)
        ]

        # (couleur, hauteur de base, amplitude, facteur de vitesse)
        configs = [
            ((150, 70, 72), 190, 45, 0.04),
            ((125, 56, 60), 125, 38, 0.12),
            ((92, 40, 46), 70, 26, 0.30),
        ]

        self.layers = []
        self.offsets = []
        self.factors = []

        for color, base, amp, factor in configs:
            self.layers.append(self._make_layer(color, base, amp))
            self.offsets.append(0)
            self.factors.append(factor)

        # Traînées de vent
        self.wind = [self._new_wind(random.uniform(0, width)) for _ in range(14)]

    # --- Construction -------------------------------------------------

    def _make_sky(self):
        surf = pygame.Surface((self.width, self.ground_y))

        top = (24, 10, 38)
        mid = (140, 55, 62)
        bottom = (235, 140, 78)

        for y in range(self.ground_y):
            t = y / self.ground_y
            if t < 0.6:
                color = lerp_color(top, mid, t / 0.6)
            else:
                color = lerp_color(mid, bottom, (t - 0.6) / 0.4)
            pygame.draw.line(surf, color, (0, y), (self.width, y))

        return surf

    def _make_sun(self):
        size = 130
        surf = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)

        for r in range(size, 36, -4):
            alpha = int(110 * (1 - r / size) ** 1.4) + 4
            pygame.draw.circle(surf, (255, 170, 100, alpha), (size, size), r)

        pygame.draw.circle(surf, (255, 225, 170), (size, size), 34)
        return surf

    def _make_layer(self, color, base, amp):
        w = self.width
        surf = pygame.Surface((w, self.ground_y), pygame.SRCALPHA)

        # Somme de sinus à fréquences entières : le motif se répète sans coupure
        comps = [
            (k, weight, random.uniform(0, math.tau))
            for k, weight in ((1, 0.5), (2, 0.3), (3, 0.25), (5, 0.15), (8, 0.08))
        ]

        points = []
        for x in range(0, w + 1, 6):
            h = base + amp * sum(
                wt * math.sin(math.tau * k * x / w + ph) for k, wt, ph in comps
            )
            points.append((x, self.ground_y - h))

        points += [(w, self.ground_y), (0, self.ground_y)]
        pygame.draw.polygon(surf, color, points)
        return surf

    def _new_wind(self, x):
        return [
            x,
            random.uniform(self.ground_y * 0.45, self.ground_y - 8),
            random.uniform(0.6, 1.4),
            random.randint(20, 60),
        ]

    # --- Mise à jour / affichage -------------------------------------

    def update(self, speed, dt):
        self.time += dt

        for i, factor in enumerate(self.factors):
            self.offsets[i] = (self.offsets[i] + speed * factor * dt) % self.width

        for w in self.wind:
            w[0] -= (speed * 0.5 + 80) * w[2] * dt
            if w[0] + w[3] < 0:
                w[:] = self._new_wind(self.width + random.uniform(0, 200))

    def draw(self, screen):
        screen.blit(self.sky, (0, 0))

        # Étoiles (scintillement)
        for x, y, size, phase in self.stars:
            b = int(150 + 90 * math.sin(self.time * 2 + phase))
            pygame.draw.circle(screen, (b, b, min(b + 20, 255)), (x, y), size)

        # Soleil
        screen.blit(self.sun, (775 - 130, 200 - 130))

        # Montagnes
        for surf, off in zip(self.layers, self.offsets):
            off = int(off)
            screen.blit(surf, (-off, 0))
            screen.blit(surf, (self.width - off, 0))

        # Poussière emportée par le vent
        for x, y, _, length in self.wind:
            pygame.draw.line(
                screen, (236, 170, 125), (int(x), int(y)), (int(x + length), int(y)), 1
            )
