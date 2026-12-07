import random

import pygame


def make_rock(w, h):
    surf = pygame.Surface((w, h), pygame.SRCALPHA)

    def j(v):
        return int(v + random.uniform(-0.04, 0.04) * max(w, h))

    pts = [
        (0, h),
        (j(w * 0.05), j(h * 0.55)),
        (j(w * 0.25), j(h * 0.15)),
        (j(w * 0.55), 1),
        (j(w * 0.85), j(h * 0.3)),
        (w - 1, j(h * 0.7)),
        (w - 1, h),
    ]

    pygame.draw.polygon(surf, (98, 52, 50), pts)
    # Face éclairée
    pygame.draw.polygon(surf, (150, 88, 76), [pts[1], pts[2], pts[3], (int(w * 0.45), int(h * 0.6))])
    pygame.draw.polygon(surf, (52, 26, 30), pts, 2)
    return surf


def make_crystal(w, h):
    surf = pygame.Surface((w, h), pygame.SRCALPHA)

    # (centre, largeur, hauteur) en proportion
    spikes = [(0.22, 0.45, 0.6), (0.5, 0.5, 1.0), (0.78, 0.42, 0.7)]

    for cx, sw, sh in spikes:
        tip = (int(cx * w), int(h - sh * h))
        left = (int((cx - sw / 2) * w), h - 1)
        right = (int((cx + sw / 2) * w), h - 1)
        mid = (int(cx * w), h - 1)

        pygame.draw.polygon(surf, (70, 190, 220), [tip, left, mid])
        pygame.draw.polygon(surf, (40, 120, 175), [tip, mid, right])
        pygame.draw.polygon(surf, (20, 60, 100), [tip, left, right], 2)

    return surf


class Obstacle:

    def __init__(self, x, ground_y):
        self.kind = random.choice(["rock", "crystal"])

        if self.kind == "rock":
            self.width = random.randint(34, 54)
            self.height = random.randint(32, 60)
            self.image = make_rock(self.width, self.height)
        else:
            self.width = random.randint(36, 52)
            self.height = random.randint(48, 76)
            self.image = make_crystal(self.width, self.height)

        self.x = x
        self.y = ground_y - self.height

        # Hitbox légèrement plus petite que le dessin (plus juste pour le joueur)
        self.inset_x = int(self.width * 0.18)
        self.inset_top = int(self.height * 0.12)

        self.rect = pygame.Rect(
            int(self.x) + self.inset_x,
            self.y + self.inset_top,
            self.width - 2 * self.inset_x,
            self.height - self.inset_top,
        )

    def update(self, speed, dt):
        self.x -= speed * dt
        self.rect.x = int(self.x) + self.inset_x

    def draw(self, screen):
        # Ombre au sol
        shadow = pygame.Surface((self.width + 10, 8), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 80), shadow.get_rect())
        screen.blit(shadow, (int(self.x) - 5, self.y + self.height - 4))

        screen.blit(self.image, (int(self.x), self.y))

    def is_off_screen(self):
        return self.x + self.width < 0