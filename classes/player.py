import pygame

from classes.animation import Animation


class Player:

    def __init__(self, ground_y=420):

        # Dimensions du personnage
        self.width = 42
        self.height = 75

        self.x = 100
        self.ground_y = ground_y
        self.y = ground_y - self.height

        # Physique (saut ≈ 117 px de haut, ≈ 0,72 s en l'air)
        self.velocity_y = 0
        self.gravity = 1800
        self.jump_force = -650

        self.is_jumping = False
        self.is_falling = False
        self.is_landing = False
        self.is_dead = False

        # Utilisé par le jeu pour les effets de poussière
        self.landed_this_frame = False

        # Chargement des animations
        self.animations = {

            "run": Animation(
                "assets/images/alien/run",
                80
            ),

            "jump": Animation(
                "assets/images/alien/jump",
                100,
                False
            ),

            "fall": Animation(
                "assets/images/alien/fall",
                120
            ),

            "land": Animation(
                "assets/images/alien/land",
                100,
                False
            ),

            "death": Animation(
                "assets/images/alien/death",
                150,
                False
            )
        }

        # Préparation des sprites
        for animation in self.animations.values():

            animation.frames = [
                pygame.transform.smoothscale(
                    image,
                    (self.width, self.height)
                )
                for image in animation.frames
            ]

        # Animation actuelle
        self.current_animation_name = "run"
        self.current_animation = self.animations["run"]

        # Hitbox plus petite que le sprite : (gauche, haut, droite, bas)
        self.hitbox_inset = (10, 8, 10, 4)
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.update_hitbox()

    def update_hitbox(self):
        left, top, right, bottom = self.hitbox_inset

        self.rect.x = int(self.x) + left
        self.rect.y = int(self.y) + top
        self.rect.width = self.width - left - right
        self.rect.height = self.height - top - bottom

    # Remise à zéro (évite de recharger toutes les images à chaque partie)
    def reset(self):

        self.y = self.ground_y - self.height
        self.velocity_y = 0

        self.is_jumping = False
        self.is_falling = False
        self.is_landing = False
        self.is_dead = False
        self.landed_this_frame = False

        self.current_animation_name = ""
        self.set_animation("run")

        self.update_hitbox()

    # Changement d'animation
    def set_animation(self, name):

        if self.current_animation_name != name:

            self.current_animation_name = name
            self.current_animation = self.animations[name]

            self.current_animation.reset()

    # Saut (renvoie True si le saut a bien eu lieu)
    def jump(self):

        # On peut sauter pendant l'atterrissage : le jeu reste réactif
        if (
            not self.is_jumping
            and not self.is_falling
            and not self.is_dead
        ):

            self.velocity_y = self.jump_force
            self.is_jumping = True
            self.is_landing = False

            self.set_animation("jump")

            return True

        return False

    # Mort
    def die(self):

        if self.is_dead:
            return

        self.is_dead = True

        self.is_jumping = False
        self.is_falling = False
        self.is_landing = False

        self.velocity_y = 0

        self.set_animation("death")

    # Mise à jour
    def update(self, dt):

        self.landed_this_frame = False

        # Gestion de la mort
        if self.is_dead:

            self.current_animation.update(dt)
            return

        # Gestion du saut et de la gravité
        if self.is_jumping or self.is_falling:

            self.velocity_y += self.gravity * dt
            self.y += self.velocity_y * dt

            # Le personnage commence à tomber
            if self.velocity_y >= 0 and self.is_jumping:

                self.is_jumping = False
                self.is_falling = True

                self.set_animation("fall")

            # Contact avec le sol
            if self.y + self.height >= self.ground_y:

                self.y = self.ground_y - self.height

                self.velocity_y = 0

                self.is_jumping = False
                self.is_falling = False
                self.is_landing = True
                self.landed_this_frame = True

                self.set_animation("land")

        # Actualisation de l'animation
        self.current_animation.update(dt)

        # Fin de l'atterrissage
        if self.is_landing:

            if self.current_animation.is_finished():

                self.is_landing = False

                self.set_animation("run")

        # Course
        elif not self.is_jumping and not self.is_falling:

            self.set_animation("run")

        self.update_hitbox()

    # Affichage
    def draw(self, screen):

        # Ombre qui rétrécit quand le personnage s'élève
        altitude = max(0, self.ground_y - (self.y + self.height))
        scale = max(0.35, 1 - altitude / 200)

        sw = int(self.width * 1.3 * scale)
        sh = max(int(9 * scale), 3)

        shadow = pygame.Surface((sw, sh), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 90), shadow.get_rect())
        screen.blit(
            shadow,
            (int(self.x + self.width / 2 - sw / 2), self.ground_y - sh // 2)
        )

        self.current_animation.draw(
            screen,
            int(self.x),
            int(self.y)
        )