
import pygame

from classes.animation import Animation


class Player:

    def __init__(self, ground_y=420):

        # Dimensions du personnage
        self.width = 42
        self.height = 75

        self.x = 100
        self.y = ground_y - self.height

        self.ground_y = ground_y

        # Physique
        self.velocity_y = 0
        self.gravity = 1800
        self.jump_force = -550

        self.is_jumping = False
        self.is_falling = False
        self.is_landing = False
        self.is_dead = False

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

        # Hitbox
        self.rect = pygame.Rect(
            self.x + 15,
            self.y + 15,
            70,
            90
        )

    # Changement d'animation
    def set_animation(self, name):

        if self.current_animation_name != name:

            self.current_animation_name = name
            self.current_animation = self.animations[name]

            self.current_animation.reset()

    # Saut
    def jump(self):

        if (
            not self.is_jumping
            and not self.is_falling
            and not self.is_landing
            and not self.is_dead
        ):

            self.velocity_y = self.jump_force
            self.is_jumping = True

            self.set_animation("jump")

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

        # Mise à jour de la hitbox
        self.rect.x = self.x + 15
        self.rect.y = int(self.y) + 15

    # Affichage
    def draw(self, screen):

        self.current_animation.draw(
            screen,
            self.x,
            int(self.y)
        )