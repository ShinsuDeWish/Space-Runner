import pygame
import random

from classes.player import Player
from classes.obstacle import Obstacle
from classes.ground import Ground


class Game:

    def __init__(self):

        pygame.init()

        # Fenêtre
        self.width = 900
        self.height = 500

        self.screen = pygame.display.set_mode(
            (self.width, self.height)
        )

        pygame.display.set_caption("Endless Runner - Mars")

        self.clock = pygame.time.Clock()

        self.font = pygame.font.Font(None, 40)

        # Sol
        self.ground = Ground(
            self.width,
            self.height
        )

        # Personnage
        self.player = Player(
            ground_y=self.ground.y
        )

        # Obstacles
        self.obstacles = []

        self.speed = 350

        self.spawn_timer = 0
        self.spawn_interval = 1.5

        # Score
        self.score = 0

        # État du jeu
        self.game_over = False
        self.running = True

    # Création des obstacles
    def spawn_obstacle(self):

        obstacle = Obstacle(
            self.width,
            self.ground.y
        )

        self.obstacles.append(obstacle)

    # Gestion des événements
    def handle_events(self):

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                self.running = False

            if event.type == pygame.KEYDOWN:

                if event.key == pygame.K_SPACE:

                    if not self.game_over:
                        self.player.jump()

                if event.key == pygame.K_r:

                    if self.game_over:
                        self.restart()

    # Mise à jour
    def update(self, dt):

        # Animation de mort
        if self.game_over:

            self.player.update(dt)
            return

        # Personnage
        self.player.update(dt)

        # Sol
        self.ground.update(
            self.speed,
            dt
        )

        # Apparition des obstacles
        self.spawn_timer += dt

        if self.spawn_timer >= self.spawn_interval:

            self.spawn_obstacle()

            self.spawn_timer = 0

            self.spawn_interval = random.uniform(1.0, 1.7)

        # Déplacement des obstacles
        for obstacle in self.obstacles:

            obstacle.update(
                self.speed,
                dt
            )

        # Suppression des obstacles hors écran
        self.obstacles = [
            obstacle for obstacle in self.obstacles
            if not obstacle.is_off_screen()
        ]

        # Collisions
        for obstacle in self.obstacles:

            if self.player.rect.colliderect(obstacle.rect):

                self.player.die()
                self.game_over = True

                break

        # Difficulté
        self.speed += 8 * dt

        # Score
        self.score += 10 * dt

    # Affichage
    def draw(self):

        # Arrière-plan temporaire
        self.screen.fill((235, 240, 250))

        # Sol
        self.ground.draw(self.screen)

        # Obstacles
        for obstacle in self.obstacles:

            obstacle.draw(self.screen)

        # Personnage
        self.player.draw(self.screen)

        # Score
        score_text = self.font.render(
            f"Score : {int(self.score)}",
            True,
            (20, 20, 20)
        )

        self.screen.blit(
            score_text,
            (20, 20)
        )

        # Game Over
        if self.game_over:

            game_over_text = self.font.render(
                "GAME OVER",
                True,
                (220, 40, 40)
            )

            restart_text = self.font.render(
                "Appuie sur R pour recommencer",
                True,
                (20, 20, 20)
            )

            self.screen.blit(
                game_over_text,
                (self.width // 2 - 100, 180)
            )

            self.screen.blit(
                restart_text,
                (self.width // 2 - 210, 230)
            )

        pygame.display.flip()

    # Redémarrage
    def restart(self):

        self.player = Player(
            ground_y=self.ground.y
        )

        self.obstacles.clear()

        self.speed = 350

        self.spawn_timer = 0
        self.spawn_interval = 1.5

        self.score = 0

        self.game_over = False

    # Boucle principale
    def run(self):

        while self.running:

            dt = self.clock.tick(60) / 1000

            self.handle_events()

            self.update(dt)

            self.draw()

        pygame.quit()