import math
import random
from pathlib import Path

import pygame

from classes.player import Player
from classes.obstacle import Obstacle
from classes.ground import Ground
from classes.background import Background
from classes.particles import ParticleSystem
from classes.settings import Settings
from classes import ui
from classes.ui import Fonts, Menu

BASE_SPEED = 350
MAX_SPEED = 800
SHAKE_DURATION = 0.35
COUNTDOWN_STEP = 0.6
SAVE_FILE = Path(__file__).resolve().parent.parent / "highscore.txt"

# False : ÉCHAP ouvre le menu pause (qui contient "Retour launcher").
# True  : ÉCHAP pendant la partie quitte directement vers le launcher.
ESC_QUITS_DIRECTLY = False

JUMP_KEYS = (pygame.K_SPACE, pygame.K_UP, pygame.K_w)


def onoff(value):
    return "OUI" if value else "NON"


class Game:

    def __init__(self):

        pygame.init()

        self.settings = Settings()

        # Fenêtre (SCALED : redimensionnement propre + plein écran F11)
        self.width = 900
        self.height = 500

        flags = getattr(pygame, "SCALED", 0)
        if self.settings["fullscreen"]:
            flags |= pygame.FULLSCREEN

        try:
            self.screen = pygame.display.set_mode((self.width, self.height), flags)
        except pygame.error:
            self.screen = pygame.display.set_mode((self.width, self.height))

        pygame.display.set_caption("Mars Runner")

        self.canvas = pygame.Surface((self.width, self.height))
        self.layer = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        self.dim = pygame.Surface((self.width, self.height))
        self.dim.fill((12, 5, 22))
        self.strip = pygame.Surface((self.width, 80), pygame.SRCALPHA)
        self.strip.fill((10, 4, 18, 150))

        self.clock = pygame.time.Clock()

        self.fonts = Fonts()
        self.logo = ui.make_logo(self.fonts)
        self.vignette = ui.make_vignette(self.width, self.height)

        # Décor et personnage
        self.ground = Ground(self.width, self.height)
        self.background = Background(self.width, self.height, self.ground.y)
        self.particles = ParticleSystem()
        self.player = Player(ground_y=self.ground.y)
        self.obstacles = []

        self.high_score = self.load_high_score()
        self.new_record = False

        # États : menu, options, countdown, playing, paused, game_over
        self.state = "menu"
        self.state_time = 0
        self.options_return = "menu"
        self.backdrop = None

        self.running = True
        self.time = 0

        # Transition (fondu noir)
        self.fade = 0.0
        self.fade_dir = 0
        self.fade_callback = None

        self.build_menus()
        self.reset_run()
        self.set_state("menu")

    # --- Menus ----------------------------------------------------------

    def build_menus(self):

        cx = self.width // 2
        cy = self.height // 2

        self.main_menu = Menu([
            ("JOUER", self.start_game),
            ("OPTIONS", lambda: self.open_options("menu")),
            ("LAUNCHER", self.quit_to_launcher),
        ], cx, 232, 320)

        self.pause_panel = pygame.Rect(0, 0, 400, 410)
        self.pause_panel.center = (cx, cy)

        self.pause_menu = Menu([
            ("REPRENDRE", self.resume),
            ("RECOMMENCER", self.restart),
            ("OPTIONS", lambda: self.open_options("paused")),
            ("MENU PRINCIPAL", self.go_main_menu),
            ("RETOUR LAUNCHER", self.quit_to_launcher),
        ], cx, self.pause_panel.top + 92, 330)

        self.options_panel = pygame.Rect(0, 0, 540, 410)
        self.options_panel.center = (cx, cy)

        s = self.settings
        self.options_menu = Menu([
            (lambda: f"Tremblement : {onoff(s['screen_shake'])}",
             lambda: self.toggle_setting("screen_shake")),
            (lambda: f"Particules : {onoff(s['particles'])}",
             lambda: self.toggle_setting("particles")),
            (lambda: f"Compteur FPS : {onoff(s['show_fps'])}",
             lambda: self.toggle_setting("show_fps")),
            (lambda: f"Plein écran : {onoff(s['fullscreen'])}",
             lambda: self.toggle_setting("fullscreen")),
            ("RETOUR", self.close_options),
        ], cx, self.options_panel.top + 92, 420)

        self.gameover_panel = pygame.Rect(0, 0, 480, 410)
        self.gameover_panel.center = (cx, cy)

        self.gameover_menu = Menu([
            ("REJOUER", self.restart),
            ("MENU PRINCIPAL", self.go_main_menu),
            ("LAUNCHER", self.quit_to_launcher),
        ], cx, self.gameover_panel.top + 222, 330)

    def menu_for_state(self):
        return {
            "menu": self.main_menu,
            "options": self.options_menu,
            "paused": self.pause_menu,
            "game_over": self.gameover_menu,
        }.get(self.state)

    def active_menu(self):
        # Après la mort, on laisse 0,9 s avant d'accepter les touches
        # pour éviter de valider un bouton par accident.
        if self.state == "game_over" and self.go_timer < 0.9:
            return None
        return self.menu_for_state()

    # --- Sauvegarde -----------------------------------------------------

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

    def toggle_setting(self, key):
        self.settings.toggle(key)

        if key == "fullscreen":
            try:
                pygame.display.toggle_fullscreen()
            except pygame.error:
                pass

    # --- États et transitions ------------------------------------------

    def set_state(self, state):
        self.state = state
        self.state_time = 0
        pygame.mouse.set_visible(state not in ("playing", "countdown"))

    def transition(self, callback):
        if self.fade_dir == 0:
            self.fade_callback = callback
            self.fade_dir = 1

    def update_fade(self, dt):

        if self.fade_dir == 1:
            self.fade += dt / 0.22

            if self.fade >= 1:
                self.fade = 1
                self.fade_dir = -1

                if self.fade_callback:
                    callback, self.fade_callback = self.fade_callback, None
                    callback()

        elif self.fade_dir == -1:
            self.fade -= dt / 0.22

            if self.fade <= 0:
                self.fade = 0
                self.fade_dir = 0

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

        self.go_timer = 0
        self.go_flash = 0
        self.hint_timer = 4.0
        self.countdown_time = 0

    def begin_countdown(self):
        self.countdown_time = 0
        self.backdrop = None
        self.set_state("countdown")

    def _begin_run(self):
        self.reset_run()
        self.begin_countdown()

    def _to_menu(self):
        self.reset_run()
        self.backdrop = None
        self.main_menu.reset()
        self.set_state("menu")

    def _quit(self):
        self.running = False

    # Actions des boutons
    def start_game(self):
        self.transition(self._begin_run)

    def restart(self):
        self.transition(self._begin_run)

    def resume(self):
        self.begin_countdown()

    def go_main_menu(self):
        self.transition(self._to_menu)

    def quit_to_launcher(self):
        self.transition(self._quit)

    def pause(self):
        if self.state in ("playing", "countdown"):
            # Décor seul (sans score ni textes) puis flou
            scene = pygame.Surface((self.width, self.height))
            self.draw_world(scene)
            self.backdrop = ui.blur(scene)
            self.pause_menu.reset()
            self.set_state("paused")

    def open_options(self, origin):
        self.options_return = origin
        self.options_menu.reset()
        self.set_state("options")

    def close_options(self):
        self.set_state(self.options_return)

    def on_escape(self):

        state = self.state

        if state == "menu":
            self.quit_to_launcher()

        elif state == "options":
            self.close_options()

        elif state in ("playing", "countdown"):
            if ESC_QUITS_DIRECTLY:
                self.quit_to_launcher()
            else:
                self.pause()

        elif state == "paused":
            self.resume()

        elif state == "game_over" and self.go_timer > 0.3:
            self.go_main_menu()

    # --- Jeu -------------------------------------------------------------

    def spawn_obstacle(self):
        self.obstacles.append(Obstacle(self.width, self.ground.y))

    def next_spawn_interval(self):
        # Écart minimum = durée d'un saut + marge : toujours franchissable.
        air_time = 2 * abs(self.player.jump_force) / self.player.gravity
        return air_time + 160 / self.speed + random.uniform(0, 0.9)

    def emit_dust(self, x, y, count=1):
        if self.settings["particles"]:
            self.particles.emit_dust(x, y, count, self.speed)

    def try_jump(self):
        if self.player.jump():
            self.emit_dust(self.player.x + self.player.width / 2,
                           self.ground.y, 6)

    def on_collision(self):

        self.player.die()
        self.set_state("game_over")
        self.go_timer = 0
        self.gameover_menu.reset(delay=0.9)

        self.shake = SHAKE_DURATION if self.settings["screen_shake"] else 0

        if self.settings["particles"]:
            self.particles.emit_burst(
                self.player.rect.centerx, self.player.rect.centery, 32
            )

        if int(self.score) > self.high_score:
            self.high_score = int(self.score)
            self.new_record = True
            self.save_high_score()

    # --- Événements -------------------------------------------------------

    def handle_events(self):

        focus_lost = getattr(pygame, "WINDOWFOCUSLOST", -1)

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                self.running = False
                continue

            if event.type == focus_lost:
                self.pause()
                continue

            if self.fade_dir == 1:
                continue

            if event.type == pygame.KEYDOWN:

                if event.key == pygame.K_F11:
                    self.toggle_setting("fullscreen")
                    continue

                if event.key == pygame.K_ESCAPE:
                    self.on_escape()
                    continue

                if event.key == pygame.K_p:
                    if self.state == "playing":
                        self.pause()
                    elif self.state == "paused":
                        self.resume()
                    continue

                if event.key == pygame.K_r and self.state == "game_over" \
                        and self.go_timer > 0.9:
                    self.restart()
                    continue

            menu = self.active_menu()

            if menu is not None:
                menu.handle_event(event)
                continue

            if self.state == "playing":

                if event.type == pygame.KEYDOWN and event.key in JUMP_KEYS:
                    self.try_jump()

                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.try_jump()

    # --- Mise à jour ------------------------------------------------------

    def update(self, dt):

        self.time += dt
        self.state_time += dt
        self.update_fade(dt)

        menu = self.menu_for_state()
        if menu is not None:
            menu.update(dt)

        state = self.state

        # Jeu figé derrière le menu pause
        if state == "paused" or (
            state == "options" and self.options_return == "paused"
        ):
            return

        # Décor animé derrière le menu principal
        if state == "menu" or state == "options":
            self.background.update(150, dt)
            self.ground.update(150, dt)
            self.player.update(dt)
            return

        if state == "countdown":

            self.player.update(dt)
            self.countdown_time += dt

            if self.countdown_time >= 3 * COUNTDOWN_STEP:
                self.go_flash = 0.7
                self.set_state("playing")

            return

        if state == "game_over":

            self.go_timer += dt
            self.player.update(dt)
            self.particles.update(dt)
            self.shake = max(0, self.shake - dt)
            return

        # --- En jeu ---

        self.go_flash = max(0, self.go_flash - dt)
        self.hint_timer = max(0, self.hint_timer - dt)

        self.player.update(dt)

        if self.player.landed_this_frame:
            self.emit_dust(self.player.x + self.player.width / 2,
                           self.ground.y, 8)

        self.background.update(self.speed, dt)
        self.ground.update(self.speed, dt)

        # Poussière sous les pieds
        if not self.player.is_jumping and not self.player.is_falling:

            self.dust_timer += dt

            if self.dust_timer >= 0.07:
                self.dust_timer = 0
                self.emit_dust(self.player.x + 8, self.ground.y, 1)

        # Obstacles
        self.spawn_timer += dt

        if self.spawn_timer >= self.spawn_interval:
            self.spawn_obstacle()
            self.spawn_timer = 0
            self.spawn_interval = self.next_spawn_interval()

        for obstacle in self.obstacles:
            obstacle.update(self.speed, dt)

        self.obstacles = [o for o in self.obstacles if not o.is_off_screen()]

        for obstacle in self.obstacles:
            if self.player.rect.colliderect(obstacle.rect):
                self.on_collision()
                break

        self.speed = min(self.speed + 8 * dt, MAX_SPEED)
        self.score += self.speed * dt / 20

        self.particles.update(dt)

    # --- Affichage : briques ---------------------------------------------

    def dim_overlay(self, surface, alpha):
        self.dim.set_alpha(alpha)
        surface.blit(self.dim, (0, 0))

    def draw_world(self, surface):
        self.background.draw(surface)
        self.ground.draw(surface)

        for obstacle in self.obstacles:
            obstacle.draw(surface)

        self.player.draw(surface)
        self.particles.draw(surface)

    def draw_modal(self, age, draw_fn):
        """Dessine un panneau sur un calque, avec apparition en fondu + glissement."""

        p = ui.ease_out_cubic(age / 0.28)

        self.layer.fill((0, 0, 0, 0))
        draw_fn(self.layer)

        self.layer.set_alpha(int(255 * p))
        self.canvas.blit(self.layer, (0, int((1 - p) * 22)))

    def draw_title_bar(self, surface, panel, text, top, bottom):
        cx = panel.centerx

        title = ui.title_surface(self.fonts.h1, text, top, bottom, px=3)
        surface.blit(title, title.get_rect(center=(cx, panel.top + 46)))

        pygame.draw.line(surface, (255, 150, 80),
                         (cx - 70, panel.top + 80), (cx + 70, panel.top + 80), 3)

    # --- Affichage : écrans ----------------------------------------------

    def draw_hud(self, surface):

        f = self.fonts
        left = pygame.Rect(16, 14, 230, 78)
        ui.draw_panel(surface, left, radius=14, alpha=175)

        ui.draw_text(surface, "SCORE", f.small, ui.MUTED,
                     (left.x + 18, left.y + 9), "topleft", outline=None)
        ui.draw_text(surface, f"{int(self.score):05d}", f.h2, ui.TEXT,
                     (left.x + 18, left.y + 24), "topleft")

        bar = pygame.Rect(left.x + 18, left.bottom - 18, left.w - 36, 8)
        ratio = ui.clamp((self.speed - BASE_SPEED) / (MAX_SPEED - BASE_SPEED))

        pygame.draw.rect(surface, (22, 10, 32), bar, border_radius=4)
        fill = pygame.Rect(bar.x, bar.y, max(8, int(bar.w * ratio)), bar.h)
        pygame.draw.rect(surface, ui.speed_color(ratio), fill, border_radius=4)

        right = pygame.Rect(self.width - 16 - 190, 14, 190, 54)
        ui.draw_panel(surface, right, radius=14, alpha=175)

        beating = self.high_score > 0 and int(self.score) > self.high_score
        best = max(self.high_score, int(self.score))

        ui.draw_text(surface, "RECORD", f.small, ui.GOLD if beating else ui.MUTED,
                     (right.x + 18, right.y + 9), "topleft", outline=None)
        ui.draw_text(surface, f"{best:05d}", f.h3,
                     ui.GOLD if beating else ui.TEXT,
                     (right.x + 18, right.y + 24), "topleft")

        if self.settings["show_fps"]:
            ui.draw_text(surface, f"{int(self.clock.get_fps())} FPS", f.small,
                         (210, 210, 210), (self.width // 2, 10), "midtop")

    def draw_countdown(self, surface):

        step = min(int(self.countdown_time / COUNTDOWN_STEP), 2)
        local = (self.countdown_time - step * COUNTDOWN_STEP) / COUNTDOWN_STEP

        img = ui.title_surface(
            self.fonts.title, str(3 - step),
            (255, 236, 184), (240, 110, 50), glow=(255, 140, 60),
        )

        scale = 1.6 - 0.6 * ui.ease_out_cubic(local * 2)
        alpha = int(255 * (1 - ui.clamp((local - 0.7) / 0.3)))

        ui.blit_scaled(surface, img, (self.width // 2, 190), scale, alpha)

    def draw_go(self, surface):

        local = 1 - self.go_flash / 0.7

        img = ui.title_surface(
            self.fonts.title, "GO !",
            (200, 255, 190), (60, 190, 110), glow=(90, 230, 130),
        )

        scale = 1.0 + 0.5 * local
        alpha = int(255 * (1 - ui.clamp((local - 0.4) / 0.6)))

        ui.blit_scaled(surface, img, (self.width // 2, 190), scale, alpha)

    def draw_main_menu(self, surface):

        f = self.fonts
        cx = self.width // 2
        bob = math.sin(self.time * 2) * 5

        surface.blit(self.strip, (0, self.ground.y))

        ui.draw_spaced(surface, "COURSE INFINIE SUR MARS", f.small,
                       (255, 215, 170), (cx, 58 + bob / 2), spacing=6)

        surface.blit(self.logo, self.logo.get_rect(center=(cx, 128 + bob)))

        self.main_menu.draw(surface, f, self.time)

        if self.high_score > 0:
            y = 444
            ui.draw_star(surface, (cx - 78, y), 9, ui.GOLD)
            ui.draw_text(surface, f"RECORD  {self.high_score:05d}", f.body,
                         ui.GOLD, (cx, y))

        ui.draw_text(
            surface,
            "FLÈCHES / SOURIS : NAVIGUER   •   ENTRÉE : VALIDER   •   ÉCHAP : LAUNCHER",
            f.small, (235, 205, 185), (cx, 474), outline=OUTLINE_DARK,
        )

    def draw_pause_panel(self, surface):
        ui.draw_panel(surface, self.pause_panel)
        self.draw_title_bar(surface, self.pause_panel, "PAUSE",
                            (255, 228, 170), (240, 110, 50))
        self.pause_menu.draw(surface, self.fonts, self.time)

    def draw_options_panel(self, surface):
        panel = self.options_panel
        ui.draw_panel(surface, panel)
        self.draw_title_bar(surface, panel, "OPTIONS",
                            (255, 228, 170), (240, 110, 50))
        self.options_menu.draw(surface, self.fonts, self.time)
        ui.draw_text(surface, "F11 : PLEIN ÉCRAN   •   ÉCHAP : RETOUR",
                     self.fonts.small, ui.MUTED,
                     (panel.centerx, panel.bottom - 24), outline=None)

    def draw_gameover_panel(self, surface):

        f = self.fonts
        panel = self.gameover_panel
        cx = panel.centerx

        ui.draw_panel(surface, panel)

        title = ui.title_surface(
            f.h1, "GAME OVER", (255, 135, 125), (205, 40, 55),
            glow=(255, 60, 60), px=3,
        )
        surface.blit(title, title.get_rect(center=(cx, panel.top + 50)))

        # Score qui s'incrémente
        progress = ui.ease_out_cubic((self.go_timer - 0.5) / 0.9)
        shown = int(self.score * progress)

        ui.draw_text(surface, "SCORE", f.small, ui.MUTED,
                     (cx, panel.top + 96), outline=None)
        ui.draw_text(surface, f"{shown:05d}", f.h0, ui.TEXT,
                     (cx, panel.top + 136), px=3)

        # Record
        y = panel.top + 186

        if self.new_record:
            pulse = (math.sin(self.time * 6) + 1) / 2
            color = ui.lerp_color(ui.GOLD, (255, 246, 175), pulse)
            rect = ui.draw_text(surface, "NOUVEAU RECORD !", f.h3, color, (cx, y))
            ui.draw_star(surface, (rect.left - 20, y), 10, color)
            ui.draw_star(surface, (rect.right + 20, y), 10, color)
        else:
            ui.draw_text(surface, f"RECORD  {self.high_score:05d}", f.body,
                         ui.MUTED, (cx, y))

        self.gameover_menu.draw(surface, f, self.time)

    # --- Affichage : image complète ----------------------------------------

    def draw(self):

        canvas = self.canvas
        state = self.state

        frozen = self.backdrop is not None and (
            state == "paused"
            or (state == "options" and self.options_return == "paused")
        )

        if frozen:
            canvas.blit(self.backdrop, (0, 0))
            self.dim_overlay(canvas, 110)

        else:
            self.draw_world(canvas)

            if state in ("playing", "countdown", "game_over"):
                self.draw_hud(canvas)

        if state == "menu":
            self.dim_overlay(canvas, 55)
            self.draw_main_menu(canvas)

        elif state == "options":
            if not frozen:
                self.dim_overlay(canvas, 150)
            self.draw_modal(self.state_time, self.draw_options_panel)

        elif state == "paused":
            self.draw_modal(self.state_time, self.draw_pause_panel)

        elif state == "countdown":
            self.draw_countdown(canvas)

        elif state == "playing":

            if self.go_flash > 0:
                self.draw_go(canvas)

            if self.hint_timer > 0:
                ui.draw_text(
                    canvas, "ESPACE / CLIC : SAUTER   •   ÉCHAP : PAUSE",
                    self.fonts.small, (255, 235, 215),
                    (self.width // 2, 462), outline=OUTLINE_DARK,
                    alpha=int(255 * ui.clamp(self.hint_timer)),
                )

        elif state == "game_over":
            self.dim_overlay(canvas, int(140 * ui.clamp(self.go_timer / 0.5)))

            if self.go_timer > 0.5:
                self.draw_modal(self.go_timer - 0.5, self.draw_gameover_panel)

        # Tremblement d'écran
        offset = (0, 0)

        if self.shake > 0:
            amp = max(1, int(10 * self.shake / SHAKE_DURATION))
            offset = (random.randint(-amp, amp), random.randint(-amp, amp))

        self.screen.fill((0, 0, 0))
        self.screen.blit(canvas, offset)

        # Vignette et fondu de transition
        self.screen.blit(self.vignette, (0, 0))

        if self.fade > 0:
            self.dim.set_alpha(int(255 * self.fade))
            self.screen.blit(self.dim, (0, 0))

        pygame.display.flip()

    # --- Boucle principale ------------------------------------------------

    def run(self):

        while self.running:

            dt = min(self.clock.tick(60) / 1000, 0.05)

            self.handle_events()
            self.update(dt)
            self.draw()

        pygame.quit()

OUTLINE_DARK = (20, 8, 20)
