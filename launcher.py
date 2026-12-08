"""
Lanceur du jeu : vérifie les mises à jour sur GitHub, les installe,
puis lance main.py.  Double-clique sur ce fichier (ou sur le .bat).
"""

import importlib.util
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk

import updater

BG = "#1b0f24"
PANEL = "#2a1738"
ACCENT = "#e8743b"
TEXT = "#ffe9d2"
MUTED = "#c9a58f"


class Launcher:

    def __init__(self):

        self.root = tk.Tk()
        self.root.title("Mars Runner - Lanceur")
        self.root.geometry("480x300")
        self.root.resizable(False, False)
        self.root.configure(bg=BG)

        self.messages = queue.Queue()

        tk.Label(
            self.root, text="MARS RUNNER", bg=BG, fg=ACCENT,
            font=("Helvetica", 28, "bold")
        ).pack(pady=(28, 4))

        tk.Label(
            self.root, text="Endless runner sur Mars", bg=BG, fg=MUTED,
            font=("Helvetica", 11)
        ).pack()

        self.status = tk.Label(
            self.root, text="", bg=BG, fg=TEXT,
            font=("Helvetica", 11), wraplength=420, height=3
        )
        self.status.pack(pady=(18, 6))

        self.progress = ttk.Progressbar(
            self.root, mode="indeterminate", length=380
        )
        self.progress.pack()

        buttons = tk.Frame(self.root, bg=BG)
        buttons.pack(pady=22)

        self.play_button = tk.Button(
            buttons, text="JOUER", command=self.play,
            bg=ACCENT, fg="white", activebackground="#ff8a4d",
            font=("Helvetica", 14, "bold"), relief="flat",
            width=12, pady=6, cursor="hand2"
        )
        self.play_button.grid(row=0, column=0, padx=8)

        self.update_button = tk.Button(
            buttons, text="Mises à jour", command=self.start_update,
            bg=PANEL, fg=TEXT, activebackground="#3a2250",
            font=("Helvetica", 11), relief="flat",
            width=14, pady=9, cursor="hand2"
        )
        self.update_button.grid(row=0, column=1, padx=8)

        self.root.after(100, self.poll)
        self.root.after(300, self.start_update)

    # --- Communication thread -> interface -------------------------------

    def say(self, text):
        self.messages.put(("status", text))

    def poll(self):

        try:
            while True:
                kind, value = self.messages.get_nowait()

                if kind == "status":
                    self.status.config(text=value)

                elif kind == "busy":
                    self.set_busy(value)

                elif kind == "hide":
                    self.root.withdraw()

                elif kind == "show":
                    self.root.deiconify()
                    self.root.lift()

        except queue.Empty:
            pass

        self.root.after(100, self.poll)

    def set_busy(self, busy):

        state = "disabled" if busy else "normal"
        self.play_button.config(state=state)
        self.update_button.config(state=state)

        if busy:
            self.progress.start(12)
        else:
            self.progress.stop()

    def run_in_thread(self, target):
        self.messages.put(("busy", True))
        threading.Thread(target=target, daemon=True).start()

    # --- Mise à jour ----------------------------------------------------

    def start_update(self):
        self.run_in_thread(self.update_worker)

    def update_worker(self):

        try:
            config = updater.load_config()
            updater.check_and_update(config, log=self.say)

        except updater.UpdateError as e:
            self.say(f"{e}\nTu peux quand même lancer le jeu.")

        except Exception as e:
            self.say(f"Erreur inattendue : {e}")

        finally:
            self.messages.put(("busy", False))

    # --- Lancement ------------------------------------------------------

    def play(self):
        self.run_in_thread(self.play_worker)

    def play_worker(self):

        try:
            main_file = updater.GAME_DIR / "main.py"

            if not main_file.exists():
                self.say("main.py est introuvable : lance d'abord une mise à jour.")
                return

            # Installe pygame si besoin
            if importlib.util.find_spec("pygame") is None:

                self.say("Installation de pygame (première fois seulement)…")

                result = subprocess.run(
                    [sys.executable, "-m", "pip", "install", "pygame"],
                    capture_output=True
                )

                if result.returncode != 0:
                    self.say("Impossible d'installer pygame.\nEssaie : pip install pygame")
                    return

            self.say("Lancement du jeu…")

            process = subprocess.Popen(
                [sys.executable, str(main_file)],
                cwd=str(updater.GAME_DIR)
            )

            # Le lanceur se cache pendant la partie…
            self.messages.put(("hide", None))
            process.wait()

            # …et revient quand le jeu se ferme (ÉCHAP / bouton Launcher)
            self.messages.put(("show", None))

            if process.returncode not in (0, None):
                self.say("Le jeu s'est fermé avec une erreur.")
            else:
                self.say("Bon retour ! Recherche de mises à jour…")
                self.update_worker()

        except Exception as e:
            self.messages.put(("show", None))
            self.say(f"Impossible de lancer le jeu : {e}")

        finally:
            self.messages.put(("busy", False))

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    Launcher().run()
