import math
import random

import pygame


class Particle:

    def __init__(self, x, y, vx, vy, life, size, color, gravity):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.life = life
        self.max_life = life
        self.size = size
        self.color = color
        self.gravity = gravity

    def update(self, dt):
        self.life -= dt
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, screen):
        ratio = max(self.life / self.max_life, 0)
        radius = max(int(self.size * ratio), 1)
        pygame.draw.circle(
            screen, self.color, (int(self.x), int(self.y)), radius
        )


class ParticleSystem:
    """Poussière martienne et explosion de mort."""

    def __init__(self):
        self.particles = []

    def emit_dust(self, x, y, count=1, speed=0):
        for _ in range(count):
            self.particles.append(Particle(
                x + random.uniform(-4, 4),
                y - random.uniform(0, 4),
                random.uniform(-90, -20) - speed * 0.15,
                random.uniform(-90, -20),
                random.uniform(0.3, 0.6),
                random.uniform(3, 6),
                (205, 130, 90),
                200,
            ))

    def emit_burst(self, x, y, count=30):
        colors = [(255, 190, 80), (240, 110, 50), (255, 240, 200), (200, 70, 50)]
        for _ in range(count):
            angle = random.uniform(0, math.tau)
            speed = random.uniform(80, 380)
            self.particles.append(Particle(
                x, y,
                math.cos(angle) * speed,
                math.sin(angle) * speed - 120,
                random.uniform(0.5, 1.0),
                random.uniform(4, 8),
                random.choice(colors),
                700,
            ))

    def update(self, dt):
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]

    def draw(self, screen):
        for p in self.particles:
            p.draw(screen)

    def clear(self):
        self.particles.clear()
