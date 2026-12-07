import pygame
import random


class Obstacle:

    def __init__(self, x, ground_y):
        self.width = random.randint(25, 45)
        self.height = random.randint(35, 75)

        self.x = x
        self.y = ground_y - self.height

        self.rect = pygame.Rect(
            self.x,
            self.y,
            self.width,
            self.height
        )

    def update(self, speed, dt):
        self.x -= speed * dt
        self.rect.x = int(self.x)

    def draw(self, screen):
        pygame.draw.rect(
            screen,
            (220, 60, 60),
            self.rect,
            border_radius=5
        )

    def is_off_screen(self):
        return self.x + self.width < 0