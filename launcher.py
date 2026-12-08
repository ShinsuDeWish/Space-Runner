"""
Launcher de Mars Runner (pygame, même style que les menus du jeu).

- Plein écran par défaut (F11 ou l'icône en haut à droite pour le quitter).
- Vérifie et installe les mises à jour GitHub au démarrage.
- JOUER lance le jeu DANS LA MÊME FENÊTRE (aucun nouveau processus Python).
- ÉCHAP dans le jeu ramène ici.
"""

import importlib
import math
import os
import sys
import threading
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent


def report_crash(context="Le launcher a rencontré une erreur"):
    """Écrit error.log et affiche l'erreur (pythonw n'a pas de console)."""

    details = traceback.format_exc()

    try:
        (HERE / "error.log").write_text(details, encoding="utf-8")
    except OSError:
        pass

    lines = details.strip().splitlines()
    message = (
        f"{context} :\n\n{lines[-1] if lines else 'Erreur inconnue'}"
        "\n\nDétails complets dans error.log"
    )

    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, message, "Mars Runner", 0x10)
        except Exception:
            pass
    else:
        print(message)


try:
    try:
        import pygame
    except ImportError:
        import subprocess
        subprocess.run([sys.executable, "-m", "pip", "install", "pygame"])
        import pygame

    import updater
    from classes import ui
    from classes.background import Background
    from classes.ground import Ground
    from classes.settings import Settings
    from classes.ui import Fonts, Menu

except Exception:
    report_crash("Impossible de démarrer (fichiers ou pygame manquants ?)")
    sys.exit(1)


class Launcher:

    def __init__(self):

        pygame.init()

        self.settings = Settings()

        self.width = 900
        self.height = 500

        # SCALED : la fenêtre s'adapte à l'écran en gardant les proportions
        flags = getattr(pygame, "SCALED", 0)
        if self.settings["fullscreen"]:
            flags |= pygame.FULLSCREEN

        try:
            self.screen = pygame.display.set_mode((self.width, self.height), flags)
        except Exception:
            self.screen = pygame.display.set_mode((self.width, self.height))

        pygame.display.set_caption("Mars Runner - Launcher")

        self.clock = pygame.time.Clock()
        self.fonts = Fonts()
        self.logo = ui.make_logo(self.fonts)
        self.vignette = ui.make_vignette(self.width, self.height)

        self.dim = pygame.Surface((self.width, self.height))
        self.dim.fill((12, 5, 22))
        self.strip = pygame.Surface((self.width, 80), pygame.SRCALPHA)
        self.strip.fill((10, 4, 18, 150))

        self.ground = Ground(self.width, self.height)
        self.background = Background(self.width, self.height, self.ground.y)

        self.running = True
        self.time = 0

        # Fondu d'entrée
        self.fade = 1.0
        self.fade_dir = -1
        self.fade_callback = None

        # État de la mise à jour : ("busy" | "ok" | "info" | "error", ligne 1, ligne 2)
        self.busy = False
        self.status = ("busy", "Démarrage…", "")

        cx = self.width // 2

        self.menu = Menu([
            ("JOUER", self.play, self.can_play),
            ("MISES À JOUR", self.start_update, lambda: not self.busy),
            ("QUITTER", self.quit),
        ], cx, 258, 330)

        self.fs_rect = pygame.Rect(self.width - 58, 14, 44, 44)

        self.start_update()

    # --- Mise à jour (dans un thread, sans bloquer l'affichage) ------------

    def game_present(self):
        game_dir = updater.GAME_DIR
        return (game_dir / "main.py").exists() and (game_dir / "classes" / "game.py").exists()

    def can_play(self):
        return not self.busy and self.game_present()

    def version_text(self):
        sha = updater.get_local_sha()
        return f"Version installée : {sha[:7]}" if sha else "Version : non enregistrée"

    def set_status(self, kind, line1, line2=None):
        if line2 is None:
            line2 = self.version_text()
        self.status = (kind, line1, line2)

    def start_update(self):
        if self.busy:
            return

        self.busy = True
        self.set_status("busy", "Recherche de mises à jour…")
        threading.Thread(target=self._update_worker, daemon=True).start()

    def _update_worker(self):

        def log(message):
            if message.startswith(("Le jeu est à jour", "Mise à jour installée")):
                kind = "ok"
            elif message.startswith("Dossier git"):
                kind = "info"
            else:
                kind = "busy"
            self.set_status(kind, message)

        try:
            updater.check_and_update(updater.load_config(), log=log)

        except updater.UpdateError as e:
            hint = "Tu peux quand même jouer." if self.game_present() else ""
            self.set_status("error", str(e), hint)

        except Exception as e:
            self.set_status("error", "Erreur inattendue pendant la mise à jour", str(e))

        finally:
            self.busy = False

    # --- Actions ---------------------------------------------------------

    def transition(self, callback):
        if self.fade_dir == 0:
            self.fade_callback = callback
            self.fade_dir = 1

    def play(self):
        self.transition(self._launch_game)

    def quit(self):
        self.transition(self._stop)

    def _stop(self):
        self.running = False

    def toggle_fullscreen(self):
        self.settings.toggle("fullscreen")

        try:
            pygame.display.toggle_fullscreen()
        except pygame.error:
            pass

    def _launch_game(self):
        """Lance le jeu dans la fenêtre actuelle, puis revient ici."""

        reason = "launcher"

        try:
            # On recharge les modules du jeu : une mise à jour a pu les modifier.
            for name in [n for n in sys.modules
                         if n == "classes" or n.startswith("classes.")]:
                del sys.modules[name]

            importlib.invalidate_caches()

            from classes.game import Game

            game = Game(screen=self.screen, fade_in=True)
            reason = game.run()

        except Exception:
            details = traceback.format_exc()

            try:
                (updater.GAME_DIR / "error.log").write_text(details, encoding="utf-8")
            except OSError:
                pass

            last_line = details.strip().splitlines()[-1]
            self.set_status("error", "Le jeu a rencontré une erreur",
                            f"{last_line[:70]}  (détails : error.log)")

        # De retour dans le launcher
        pygame.display.set_caption("Mars Runner - Launcher")
        pygame.mouse.set_visible(True)
        pygame.event.clear()
        self.settings.load()
        self.menu.reset()

        if reason == "quit":
            self.running = False
        elif self.status[0] != "error":
            self.start_update()

    # --- Événements / mise à jour ---------------------------------------------

    def handle_events(self):

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                self.running = False
                continue

            if self.fade_dir == 1:
                continue

            if event.type == pygame.KEYDOWN:

                if event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                    continue

                if event.key == pygame.K_ESCAPE:
                    self.quit()
                    continue

            if (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                    and self.fs_rect.collidepoint(event.pos)):
                self.toggle_fullscreen()
                continue

            self.menu.handle_event(event)

    def update(self, dt):

        self.time += dt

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

        self.menu.update(dt)
        self.background.update(120, dt)
        self.ground.update(120, dt)

    # --- Affichage ----------------------------------------------------------------

    def draw_status_card(self, surface):

        kind, line1, line2 = self.status
        f = self.fonts

        card = pygame.Rect(0, 0, 560, 74)
        card.midtop = (self.width // 2, 168)

        ui.draw_panel(surface, card, radius=14, alpha=205)

        # Icône d'état
        icon = (card.x + 38, card.centery - 4)

        if kind == "busy":
            rect = pygame.Rect(0, 0, 26, 26)
            rect.center = icon
            start = self.time * 5
            pygame.draw.arc(surface, ui.ORANGE, rect, start, start + 4.4, 4)

        else:
            color = {"ok": (90, 220, 120), "info": ui.GOLD, "error": (240, 90, 80)}[kind]
            pygame.draw.circle(surface, color, icon, 14)

            if kind == "ok":
                pygame.draw.lines(surface, (20, 40, 25), False,
                                  [(icon[0] - 6, icon[1]), (icon[0] - 2, icon[1] + 5),
                                   (icon[0] + 6, icon[1] - 5)], 3)
            else:
                pygame.draw.line(surface, (40, 20, 20),
                                 (icon[0], icon[1] - 7), (icon[0], icon[1] + 1), 3)
                pygame.draw.circle(surface, (40, 20, 20), (icon[0], icon[1] + 6), 2)

        ui.draw_text(surface, line1, f.body, ui.TEXT,
                     (card.x + 70, card.y + 12), "topleft", outline=None)
        ui.draw_text(surface, line2, f.small, ui.MUTED,
                     (card.x + 70, card.y + 38), "topleft", outline=None)

        # Barre de progression animée
        if kind == "busy":
            track = pygame.Rect(card.x + 20, card.bottom - 13, card.w - 40, 5)
            pygame.draw.rect(surface, (22, 10, 32), track, border_radius=3)

            seg = 130
            x = track.x - seg + (self.time * 300) % (track.w + seg)
            part = track.clip(pygame.Rect(int(x), track.y, seg, track.h))

            if part.w > 0:
                pygame.draw.rect(surface, ui.ORANGE, part, border_radius=3)

    def draw_fullscreen_icon(self, surface):

        r = self.fs_rect
        hover = r.collidepoint(pygame.mouse.get_pos())

        ui.draw_panel(surface, r, radius=12, alpha=225 if hover else 175)

        color = (255, 236, 190) if hover else (222, 190, 170)
        cx, cy = r.center
        fullscreen = self.settings["fullscreen"]

        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            if fullscreen:
                # Réduire : coins tournés vers l'intérieur
                corner = (cx + sx * 4, cy + sy * 4)
                a = (corner[0] + sx * 7, corner[1])
                b = (corner[0], corner[1] + sy * 7)
            else:
                # Agrandir : coins aux extrémités
                corner = (cx + sx * 10, cy + sy * 10)
                a = (corner[0] - sx * 7, corner[1])
                b = (corner[0], corner[1] - sy * 7)

            pygame.draw.lines(surface, color, False, [a, corner, b], 3)

    def draw(self):

        s = self.screen
        f = self.fonts
        cx = self.width // 2
        bob = math.sin(self.time * 2) * 5

        self.background.draw(s)
        self.ground.draw(s)

        self.dim.set_alpha(55)
        s.blit(self.dim, (0, 0))
        s.blit(self.strip, (0, self.ground.y))

        ui.draw_spaced(s, "LANCEUR", f.small, (255, 215, 170),
                       (cx, 40 + bob / 2), spacing=8)
        s.blit(self.logo, self.logo.get_rect(center=(cx, 98 + bob)))

        self.draw_status_card(s)
        self.menu.draw(s, f, self.time)
        self.draw_fullscreen_icon(s)

        ui.draw_text(s, "ENTRÉE : VALIDER   •   F11 : PLEIN ÉCRAN   •   ÉCHAP : QUITTER",
                     f.small, (235, 205, 185), (cx, 474), outline=(20, 8, 20))

        s.blit(self.vignette, (0, 0))

        if self.fade > 0:
            self.dim.set_alpha(int(255 * self.fade))
            s.blit(self.dim, (0, 0))

        pygame.display.flip()

    def run(self):

        while self.running:

            dt = min(self.clock.tick(60) / 1000, 0.05)

            self.handle_events()
            self.update(dt)
            self.draw()

        pygame.quit()


def main():
    try:
        Launcher().run()

    except Exception:
        report_crash()

        try:
            pygame.quit()
        except Exception:
            pass

        sys.exit(1)


if __name__ == "__main__":
    main()
