import random

import pygame


class Ground:

    def __init__(self, width, height):
        self.width = width
        self.height = height

        self.y = 420
        self.offset = 0

        self.surface = self._build()

    def _build(self):
        w = self.width
        h = self.height - self.y
        surf = pygame.Surface((w, h))

        # Dégradé de terre martienne
        for yy in range(h):
            t = yy / max(h - 1, 1)
            color = (int(150 - 60 * t), int(68 - 28 * t), int(46 - 18 * t))
            pygame.draw.line(surf, color, (0, yy), (w, yy))

        # Bord supérieur lumineux
        pygame.draw.rect(surf, (186, 98, 60), (0, 0, w, 6))
        pygame.draw.rect(surf, (222, 134, 86), (0, 0, w, 2))

        # Cailloux (gardés loin des bords pour que le motif se répète bien)
        rng = random.Random(7)
        for _ in range(45):
            x = rng.randint(12, w - 12)
            y = rng.randint(12, h - 4)
            r = rng.randint(2, 5)
            dark = rng.random() < 0.6
            color = (78, 34, 30) if dark else (190, 104, 70)
            pygame.draw.ellipse(surf, color, (x, y, r * 2 + 2, r + 1))

        # Petites fissures
        for _ in range(10):
            x = rng.randint(20, w - 40)
            y = rng.randint(14, h - 8)
            pygame.draw.line(surf, (70, 30, 28), (x, y), (x + rng.randint(10, 24), y + rng.randint(-2, 3)), 1)

        return surf

    def update(self, speed, dt):
        self.offset = (self.offset + speed * dt) % self.width

    def draw(self, screen):
        off = int(self.offset)
        screen.blit(self.surface, (-off, self.y))
        screen.blit(self.surface, (self.width - off, self.y))
