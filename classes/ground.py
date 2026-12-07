import pygame


class Ground:

    def __init__(self, width, height):
        self.width = width
        self.height = height

        self.y = 420
        self.offset = 0

    def update(self, speed, dt):
        self.offset -= speed * dt

        if self.offset <= -40:
            self.offset += 40

    def draw(self, screen):
        pygame.draw.rect(
            screen,
            (80, 80, 80),
            (0, self.y, self.width, self.height)
        )

        for x in range(-40, self.width + 40, 40):
            pygame.draw.line(
                screen,
                (120, 120, 120),
                (x + self.offset, self.y),
                (x + self.offset, self.y + 10),
                2
            )