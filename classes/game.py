import math
import random
from pathlib import Path

import pygame

from classes.player import Player
from classes.obstacle import Obstacle
from classes.ground import Ground
from classes.background import Background
from classes.particles import ParticleSystem

BASE_SPEED = 350
MAX_SPEED = 800
SHAKE_DURATION = 0.35
SAVE_FILE = Path(__file__).resolve().parent.parent / "highscore.txt"


class Game:

    def __init__(self):

        pygame.init()

        # Fenêtre
        self.width = 900
        self.height = 500

        self.screen = pygame.display.set_mode(
            (self.width, self.height)
        )

        # Toute la scène est dessinée ici, puis copiée (avec tremblement) à l'écran
        self.canvas = pygame.Surface((self.width, self.height))

        pygame.display.set_caption("Endless Runner - Mars")

        self.clock = pygame.time.Clock()

        self.font_title = pygame.font.Font(None, 90)
        self.font = pygame.font.Font(None, 40)
        self.font_small = pygame.font.Font(None, 28)

        # Décor
        self.ground = Ground(self.width, self.height)
        self.background = Background(self.width, self.height, self.ground.y)
        self.particles = ParticleSystem()

        # Personnage (chargé une seule fois)
        self.player = Player(ground_y=self.ground.y)

        self.obstacles = []

        self.high_score = self.load_high_score()
        self.new_record = False

        # États : "menu", "playing", "paused", "game_over"
        self.state = "menu"
        self.running = True

        self.time = 0
        self.reset_run()

    # --- Sauvegarde du meilleur score ---------------------------------

    def load_high_score(self):
        try:
            return int(SAVE_FILE.read_text().strip())
        except (OSError, ValueError):
            return 0

    def save_high_score(self):
        try:
            SAVE_FILE.write_text(str(self.high_score))
        except OSError:
            pass

    # --- Partie -----------------------------------------------------------

    def reset_run(self):

        self.player.reset()
        self.obstacles.clear()
        self.particles.clear()

        self.speed = BASE_SPEED

        self.spawn_timer = 0
        self.spawn_interval = 1.5

        self.dust_timer = 0
        self.shake = 0

        self.score = 0
        self.new_record = False

    def start(self):
        self.reset_run()
        self.state = "playing"

    def restart(self):
        self.start()

    # Création des obstacles
    def spawn_obstacle(self):

        obstacle = Obstacle(
            self.width,
            self.ground.y
        )

        self.obstacles.append(obstacle)

    def next_spawn_interval(self):
        # Écart minimum = distance parcourue pendant un saut + marge,
        # pour que les obstacles restent toujours franchissables.
        air_time = 2 * abs(self.player.jump_force) / self.player.gravity
        return air_time + 160 / self.speed + random.uniform(0, 0.9)

    def try_jump(self):
        if self.player.jump():
            self.particles.emit_dust(
                self.player.x + self.player.width / 2,
                self.ground.y,
                6,
                self.speed
            )

    def game_over(self):
        self.state = "game_over"
        self.player.die()
        self.shake = SHAKE_DURATION

        self.particles.emit_burst(
            self.player.rect.centerx,
            self.player.rect.centery,
            32
        )

        if int(self.score) > self.high_score:
            self.high_score = int(self.score)
            self.new_record = True
            self.save_high_score()

    # --- Événements -------------------------------------------------------

    def handle_events(self):

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                self.running = False

            if event.type != pygame.KEYDOWN:
                continue

            if event.key == pygame.K_ESCAPE:
                self.running = False

            elif event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):

                if self.state == "menu":
                    self.start()

                elif self.state == "playing":
                    self.try_jump()

            elif event.key in (pygame.K_r, pygame.K_RETURN):

                if self.state == "game_over":
                    self.restart()

            elif event.key == pygame.K_p:

                if self.state == "playing":
                    self.state = "paused"

                elif self.state == "paused":
                    self.state = "playing"

    # --- Mise à jour ------------------------------------------------------

    def update(self, dt):

        self.time += dt

        if self.state == "paused":
            return

        # Écran titre : le décor défile doucement
        if self.state == "menu":

            self.background.update(150, dt)
            self.ground.update(150, dt)
            self.player.update(dt)
            return

        # Animation de mort
        if self.state == "game_over":

            self.player.update(dt)
            self.particles.update(dt)
            self.shake = max(0, self.shake - dt)
            return

        # --- En jeu ---

        self.player.update(dt)

        if self.player.landed_this_frame:
            self.particles.emit_dust(
                self.player.x + self.player.width / 2,
                self.ground.y,
                8,
                self.speed
            )

        self.background.update(self.speed, dt)
        self.ground.update(self.speed, dt)

        # Poussière sous les pieds quand il court
        if not self.player.is_jumping and not self.player.is_falling:

            self.dust_timer += dt

            if self.dust_timer >= 0.07:
                self.dust_timer = 0
                self.particles.emit_dust(
                    self.player.x + 8,
                    self.ground.y,
                    1,
                    self.speed
                )

        # Apparition des obstacles
        self.spawn_timer += dt

        if self.spawn_timer >= self.spawn_interval:

            self.spawn_obstacle()

            self.spawn_timer = 0
            self.spawn_interval = self.next_spawn_interval()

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

                self.game_over()
                break

        # Difficulté (plafonnée)
        self.speed = min(self.speed + 8 * dt, MAX_SPEED)

        # Score basé sur la distance parcourue
        self.score += self.speed * dt / 20

        self.particles.update(dt)

    # --- Affichage --------------------------------------------------------

    def draw_text(self, surface, text, font, color, center):

        shadow = font.render(text, True, (0, 0, 0))
        surface.blit(
            shadow,
            shadow.get_rect(center=(center[0] + 2, center[1] + 2))
        )

        image = font.render(text, True, color)
        surface.blit(image, image.get_rect(center=center))

    def draw_panel(self, surface, rect, alpha=120):

        panel = pygame.Surface(rect.size, pygame.SRCALPHA)

        pygame.draw.rect(
            panel,
            (10, 5, 20, alpha),
            panel.get_rect(),
            border_radius=12
        )

        surface.blit(panel, rect.topleft)

    def draw_hud(self, surface):

        left = pygame.Rect(15, 15, 210, 44)
        right = pygame.Rect(self.width - 245, 15, 230, 44)

        self.draw_panel(surface, left)
        self.draw_panel(surface, right)

        score = self.font.render(
            f"SCORE  {int(self.score):05d}", True, (255, 235, 200)
        )
        best = self.font_small.render(
            f"MEILLEUR  {self.high_score:05d}", True, (255, 200, 120)
        )

        surface.blit(score, score.get_rect(midleft=(left.x + 14, left.centery)))
        surface.blit(best, best.get_rect(midleft=(right.x + 14, right.centery)))

    def draw_overlay(self, surface, alpha=150):

        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((10, 5, 20, alpha))
        surface.blit(overlay, (0, 0))

    def draw(self):

        canvas = self.canvas

        self.background.draw(canvas)
        self.ground.draw(canvas)

        for obstacle in self.obstacles:
            obstacle.draw(canvas)

        self.player.draw(canvas)
        self.particles.draw(canvas)

        cx = self.width // 2

        if self.state == "menu":

            self.draw_overlay(canvas, 90)

            self.draw_text(canvas, "MARS RUNNER", self.font_title, (255, 170, 90), (cx, 150))

            # Texte clignotant
            if math.sin(self.time * 4) > -0.3:
                self.draw_text(
                    canvas, "Appuie sur ESPACE pour commencer",
                    self.font, (255, 240, 220), (cx, 230)
                )

            self.draw_text(
                canvas, "ESPACE / HAUT : sauter   |   P : pause   |   ÉCHAP : quitter",
                self.font_small, (230, 200, 180), (cx, 280)
            )

        else:

            self.draw_hud(canvas)

        if self.state == "paused":

            self.draw_overlay(canvas, 130)
            self.draw_text(canvas, "PAUSE", self.font_title, (255, 240, 220), (cx, 220))
            self.draw_text(canvas, "Appuie sur P pour reprendre", self.font, (230, 200, 180), (cx, 280))

        if self.state == "game_over":

            self.draw_overlay(canvas, 140)

            self.draw_text(canvas, "GAME OVER", self.font_title, (235, 70, 70), (cx, 150))
            self.draw_text(canvas, f"Score : {int(self.score)}", self.font, (255, 240, 220), (cx, 215))

            if self.new_record:
                self.draw_text(canvas, "Nouveau record !", self.font, (255, 215, 90), (cx, 255))

            self.draw_text(
                canvas, "Appuie sur R pour recommencer",
                self.font_small, (230, 200, 180), (cx, 305)
            )

        # Tremblement d'écran à la mort
        offset = (0, 0)

        if self.shake > 0:
            amplitude = max(1, int(10 * self.shake / SHAKE_DURATION))
            offset = (
                random.randint(-amplitude, amplitude),
                random.randint(-amplitude, amplitude)
            )

        self.screen.fill((0, 0, 0))
        self.screen.blit(canvas, offset)

        pygame.display.flip()

    # --- Boucle principale ------------------------------------------------

    def run(self):

        while self.running:

            # On limite dt pour éviter les "sauts" si la fenêtre est déplacée
            dt = min(self.clock.tick(60) / 1000, 0.05)

            self.handle_events()

            self.update(dt)

            self.draw()

        pygame.quit()