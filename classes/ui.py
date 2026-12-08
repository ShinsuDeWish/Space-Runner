"""
Boîte à outils d'interface : polices, textes avec contour, panneaux,
boutons animés et menus navigables au clavier et à la souris.
"""

import math

import pygame

# --- Palette ---------------------------------------------------------------

TEXT = (255, 240, 224)
MUTED = (205, 170, 152)
GOLD = (255, 205, 90)
ORANGE = (255, 150, 70)
OUTLINE = (30, 10, 26)


# --- Utilitaires -----------------------------------------------------------

def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def lerp_color(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def ease_out_cubic(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def speed_color(ratio):
    green, orange, red = (90, 220, 120), (255, 170, 60), (235, 70, 70)
    if ratio < 0.5:
        return lerp_color(green, orange, ratio * 2)
    return lerp_color(orange, red, (ratio - 0.5) * 2)


def _offsets(px):
    return [
        (dx, dy)
        for dx in range(-px, px + 1)
        for dy in range(-px, px + 1)
        if (dx or dy) and dx * dx + dy * dy <= px * px + 1
    ]


# --- Polices ---------------------------------------------------------------

class Fonts:

    NAMES = "bahnschrift,segoeui,helveticaneue,arial,dejavusans,liberationsans"

    def __init__(self):

        def make(size, bold=True):
            return pygame.font.SysFont(self.NAMES, size, bold=bold)

        self.title = make(88)
        self.h0 = make(72)
        self.h1 = make(50)
        self.h2 = make(36)
        self.h3 = make(26)
        self.body = make(22)
        self.small = make(17)


# --- Texte -----------------------------------------------------------------

_text_cache = {}
_title_cache = {}


def text_surface(font, text, color, outline=OUTLINE, px=2):
    key = (id(font), text, color, outline, px)
    surf = _text_cache.get(key)

    if surf is not None:
        return surf

    if len(_text_cache) > 400:
        _text_cache.clear()

    base = font.render(text, True, color)

    if outline is None:
        surf = base
    else:
        surf = pygame.Surface(
            (base.get_width() + px * 2, base.get_height() + px * 2 + 1),
            pygame.SRCALPHA,
        )
        edge = font.render(text, True, outline)

        for dx, dy in _offsets(px):
            surf.blit(edge, (px + dx, px + dy + 1))

        surf.blit(base, (px, px))

    _text_cache[key] = surf
    return surf


def draw_text(surface, text, font, color, pos, anchor="center",
              outline=OUTLINE, px=2, alpha=255):

    surf = text_surface(font, text, color, outline, px)

    if alpha < 255:
        surf = surf.copy()
        surf.set_alpha(alpha)

    rect = surf.get_rect(**{anchor: pos})
    surface.blit(surf, rect)
    return rect


def draw_spaced(surface, text, font, color, center, spacing=4,
                outline=OUTLINE, px=1):
    """Texte avec espacement entre les lettres."""

    parts = [text_surface(font, ch, color, outline, px) for ch in text]
    total = sum(p.get_width() for p in parts) + spacing * (len(parts) - 1)
    x = center[0] - total // 2

    for p in parts:
        surface.blit(p, (x, center[1] - p.get_height() // 2))
        x += p.get_width() + spacing


def title_surface(font, text, top, bottom, outline=(46, 14, 34), px=3,
                  glow=None):
    """Titre en dégradé vertical, avec contour et halo lumineux optionnels."""

    key = (id(font), text, top, bottom, outline, px, glow)
    cached = _title_cache.get(key)

    if cached is not None:
        return cached

    mask = font.render(text, True, (255, 255, 255))
    w, h = mask.get_size()
    pad = px + (26 if glow else 3)

    surf = pygame.Surface((w + pad * 2, h + pad * 2), pygame.SRCALPHA)

    if glow:
        halo = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        halo.fill((*glow, 0))
        halo.blit(font.render(text, True, glow), (pad, pad))

        small = pygame.transform.smoothscale(
            halo, (max(1, halo.get_width() // 5), max(1, halo.get_height() // 5))
        )
        halo = pygame.transform.smoothscale(small, surf.get_size())

        surf.blit(halo, (0, 0))
        surf.blit(halo, (0, 0))

    if outline:
        edge = font.render(text, True, outline)
        for dx, dy in _offsets(px):
            surf.blit(edge, (pad + dx, pad + dy + px // 2))

    gradient = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        color = lerp_color(top, bottom, y / max(h - 1, 1))
        pygame.draw.line(gradient, color, (0, y), (w, y))

    mask.blit(gradient, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    surf.blit(mask, (pad, pad))

    _title_cache[key] = surf
    return surf


def make_logo(fonts, max_width=800):
    logo = title_surface(
        fonts.title, "MARS RUNNER",
        (255, 232, 170), (238, 96, 46),
        outline=(52, 16, 36), px=4, glow=(255, 130, 60),
    )

    if logo.get_width() > max_width:
        ratio = max_width / logo.get_width()
        logo = pygame.transform.smoothscale(
            logo, (max_width, int(logo.get_height() * ratio))
        )

    return logo


def blit_scaled(surface, src, center, scale, alpha=255):
    w = max(1, int(src.get_width() * scale))
    h = max(1, int(src.get_height() * scale))
    img = pygame.transform.smoothscale(src, (w, h))
    img.set_alpha(alpha)
    surface.blit(img, img.get_rect(center=center))


def draw_star(surface, center, radius, color):
    points = []
    for i in range(10):
        r = radius if i % 2 == 0 else radius * 0.45
        angle = -math.pi / 2 + i * math.pi / 5
        points.append((center[0] + math.cos(angle) * r,
                       center[1] + math.sin(angle) * r))
    pygame.draw.polygon(surface, color, points)


# --- Effets d'écran --------------------------------------------------------

def blur(surface):
    w, h = surface.get_size()
    small = pygame.transform.smoothscale(
        surface, (max(1, w // 9), max(1, h // 9))
    )
    return pygame.transform.smoothscale(small, (w, h))


def make_vignette(width, height):
    sw, sh = 90, 50
    v = pygame.Surface((sw, sh), pygame.SRCALPHA)

    for y in range(sh):
        for x in range(sw):
            dx = (x + 0.5) / sw * 2 - 1
            dy = (y + 0.5) / sh * 2 - 1
            d = math.sqrt(dx * dx + dy * dy) / 1.414
            alpha = clamp((d - 0.45) / 0.55) ** 2 * 175
            v.set_at((x, y), (8, 2, 16, int(alpha)))

    return pygame.transform.smoothscale(v, (width, height))


# --- Panneaux --------------------------------------------------------------

_panel_cache = {}


def draw_panel(surface, rect, radius=18, alpha=225):

    key = (rect.size, radius, alpha)
    parts = _panel_cache.get(key)

    if parts is None:

        w, h = rect.size

        body = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(h):
            c = lerp_color((50, 28, 72), (24, 12, 40), y / max(h - 1, 1))
            pygame.draw.line(body, (c[0], c[1], c[2], alpha), (0, y), (w, y))

        mask = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(),
                         border_radius=radius)
        body.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)

        pygame.draw.rect(body, (255, 170, 100, 130), body.get_rect(), 2,
                         border_radius=radius)
        pygame.draw.rect(body, (255, 255, 255, 18),
                         body.get_rect().inflate(-10, -10), 1,
                         border_radius=max(radius - 5, 2))

        shadow = pygame.Surface((w + 60, h + 60), pygame.SRCALPHA)
        for i in range(11, -1, -1):
            pygame.draw.rect(
                shadow, (0, 0, 0, 5 + (11 - i) * 3),
                pygame.Rect(30, 38, w, h).inflate(i * 4, i * 4),
                border_radius=radius + i * 2,
            )

        parts = (body, shadow)
        _panel_cache[key] = parts

    body, shadow = parts
    surface.blit(shadow, (rect.x - 30, rect.y - 30))
    surface.blit(body, rect.topleft)


# --- Boutons et menus ------------------------------------------------------

class Button:

    PAD = 26

    def __init__(self, label, action, rect):
        self.label = label          # texte ou fonction renvoyant un texte
        self.action = action
        self.rect = pygame.Rect(rect)
        self.t = 0.0                # 0 = repos, 1 = sélectionné
        self.flash = 0.0            # éclair blanc au clic

    def text(self):
        return self.label() if callable(self.label) else self.label

    def update(self, dt, selected):
        self.t += ((1.0 if selected else 0.0) - self.t) * min(1.0, dt * 16)
        self.flash = max(0.0, self.flash - dt * 4)

    def render(self, fonts, time):

        t = self.t
        w, h = self.rect.size
        pad = self.PAD
        radius = 14

        surf = pygame.Surface((w + pad * 2, h + pad * 2), pygame.SRCALPHA)
        r = pygame.Rect(pad, pad, w, h).inflate(int(6 * t) * 2, int(6 * t))

        # Halo
        if t > 0.02:
            for i in range(7, 0, -1):
                pygame.draw.rect(
                    surf, (255, 140, 60, int(34 * t * (8 - i) / 8)),
                    r.inflate(i * 4, i * 4), border_radius=radius + i * 2,
                )

        # Corps en dégradé
        top = lerp_color((72, 44, 98), (255, 170, 84), t)
        bottom = lerp_color((40, 22, 60), (208, 78, 38), t)

        body = pygame.Surface(r.size, pygame.SRCALPHA)
        for y in range(r.h):
            pygame.draw.line(
                body, lerp_color(top, bottom, y / max(r.h - 1, 1)),
                (0, y), (r.w, y),
            )

        mask = pygame.Surface(r.size, pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(),
                         border_radius=radius)
        body.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)

        if self.flash > 0:
            white = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.rect(white, (255, 255, 255, int(160 * self.flash)),
                             white.get_rect(), border_radius=radius)
            body.blit(white, (0, 0))

        surf.blit(body, r.topleft)

        pygame.draw.rect(surf, lerp_color((135, 92, 156), (255, 236, 190), t),
                         r, 2, border_radius=radius)

        # Texte
        label = text_surface(
            fonts.h3, self.text(),
            lerp_color((226, 205, 196), (255, 255, 255), t), OUTLINE, 2,
        )
        surf.blit(label, label.get_rect(center=r.center))

        # Chevrons animés
        if t > 0.3:
            bounce = math.sin(time * 8) * 2
            cy = r.centery
            lx = r.left + 16 + bounce
            rx = r.right - 16 - bounce
            pygame.draw.polygon(surf, (255, 244, 210),
                                [(lx, cy - 7), (lx + 9, cy), (lx, cy + 7)])
            pygame.draw.polygon(surf, (255, 244, 210),
                                [(rx, cy - 7), (rx - 9, cy), (rx, cy + 7)])

        return surf


class Menu:
    """Liste verticale de boutons : clavier (flèches, Entrée) et souris."""

    def __init__(self, items, center_x, top, width, height=46, gap=10):
        self.buttons = [
            Button(
                label, action,
                (center_x - width // 2, top + i * (height + gap), width, height),
            )
            for i, (label, action) in enumerate(items)
        ]
        self.index = 0
        self.appear = 0.0

    def reset(self, delay=0.0):
        self.index = 0
        self.appear = -delay

        for b in self.buttons:
            b.t = 0.0
            b.flash = 0.0

    def update(self, dt):
        self.appear += dt

        for i, b in enumerate(self.buttons):
            b.update(dt, i == self.index)

    def activate(self):
        button = self.buttons[self.index]
        button.flash = 1.0
        button.action()

    def handle_event(self, event):

        if event.type == pygame.KEYDOWN:

            if event.key in (pygame.K_UP, pygame.K_w):
                self.index = (self.index - 1) % len(self.buttons)

            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.index = (self.index + 1) % len(self.buttons)

            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.activate()

        elif event.type == pygame.MOUSEMOTION:

            for i, b in enumerate(self.buttons):
                if b.rect.collidepoint(event.pos):
                    self.index = i

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

            for i, b in enumerate(self.buttons):
                if b.rect.collidepoint(event.pos):
                    self.index = i
                    self.activate()
                    break

    def draw(self, surface, fonts, time):

        for i, b in enumerate(self.buttons):

            p = ease_out_cubic((self.appear - i * 0.07) / 0.3)

            if p <= 0:
                continue

            img = b.render(fonts, time)
            img.set_alpha(int(255 * p))

            surface.blit(
                img,
                (b.rect.x - b.PAD + int((1 - p) * -70), b.rect.y - b.PAD),
            )
