import pygame
from pathlib import Path


class Animation:

    def __init__(
        self,
        folder: str,
        frame_duration: int = 100,
        loop: bool = True
    ):

        self.folder = Path(folder)

        if not self.folder.is_absolute():
            self.folder = (
                Path(__file__).resolve().parent.parent / self.folder
            )

        self.frame_duration = frame_duration
        self.loop = loop

        self.frames = []

        self.current_frame = 0
        self.timer = 0
        self.finished = False

        self.load_frames()

    # Chargement des images
    def load_frames(self):

        if not self.folder.exists():
            raise FileNotFoundError(
                f"Dossier introuvable : {self.folder}"
            )

        files = sorted(
            self.folder.glob("*.png"),
            # Les nombres sont triés avant les noms, sans mélanger int et str
            key=lambda f: (0, int(f.stem), "") if f.stem.isdigit() else (1, 0, f.stem)
        )

        if not files:
            raise ValueError(
                f"Aucune image trouvée dans {self.folder}"
            )

        for file in files:

            image = pygame.image.load(
                str(file)
            ).convert_alpha()

            self.frames.append(image)

        print(
            f"[ANIMATION] {self.folder.name} : "
            f"{len(self.frames)} images chargées"
        )

    # Actualisation
    def update(self, dt):

        # Une animation en boucle d'une seule image n'a rien à faire,
        # mais une animation NON bouclée (ex : "land") doit quand même
        # se terminer, sinon le personnage reste bloqué.
        if self.finished or (len(self.frames) <= 1 and self.loop):
            return

        self.timer += dt * 1000

        while self.timer >= self.frame_duration:

            self.timer -= self.frame_duration
            self.current_frame += 1

            if self.current_frame >= len(self.frames):

                if self.loop:
                    self.current_frame = 0

                else:
                    self.current_frame = len(self.frames) - 1
                    self.finished = True
                    self.timer = 0
                    break

    # Affichage
    def draw(self, screen, x, y, size=None):

        image = self.get_current_frame()

        if size:
            image = pygame.transform.smoothscale(
                image,
                size
            )

        screen.blit(image, (x, y))

    # Image actuelle
    def get_current_frame(self):

        return self.frames[self.current_frame]

    # Réinitialisation
    def reset(self):

        self.current_frame = 0
        self.timer = 0
        self.finished = False

    # Vérification de fin
    def is_finished(self):

        return self.finished

    # Nombre d'images
    def get_frame_count(self):

        return len(self.frames)