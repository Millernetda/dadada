import math
import random
import asyncio
import pygame

# --- Настройки ---
WIDTH, HEIGHT = 900, 600
BG_COLOR = (15, 15, 20)
E_COLOR = (240, 240, 255)
FPS = 120

HEART_COLORS = [
    (255, 70, 95),
    (255, 50, 80),
    (255, 105, 130),
    (255, 20, 60),
    (255, 120, 150),
]
PARTICLES_PER_EXPLOSION = 90
SPEED_MIN, SPEED_MAX = 150, 420
LIFETIME_RANGE = (0.9, 1.8)
GRAVITY = 500
AIR_DRAG = 0.92
SPIN_MIN, SPIN_MAX = -6, 6
SCALE_MIN, SCALE_MAX = 0.35, 0.9


def make_heart_surface(size, color):
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    s = size
    tip = (s * 0.50, s * 0.92)
    left = (s * 0.08, s * 0.40)
    right = (s * 0.92, s * 0.40)
    pygame.draw.polygon(surf, color, [left, right, tip])
    radius = int(s * 0.28)
    center_left = (int(s * 0.30), int(s * 0.32))
    center_right = (int(s * 0.70), int(s * 0.32))
    pygame.draw.circle(surf, color, center_left, radius)
    pygame.draw.circle(surf, color, center_right, radius)
    return surf


def blit_rotate_center(surface, image, top_left, angle):
    rotated = pygame.transform.rotozoom(image, -math.degrees(angle), 1.0)
    new_rect = rotated.get_rect(center=image.get_rect(topleft=top_left).center)
    surface.blit(rotated, new_rect.topleft)


class HeartParticle:
    def __init__(self, pos):
        self.x, self.y = pos
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(SPEED_MIN, SPEED_MAX)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.life = random.uniform(*LIFETIME_RANGE)
        self.max_life = self.life
        self.spin = random.uniform(SPIN_MIN, SPIN_MAX)
        self.angle = random.uniform(0, 2 * math.pi)
        base_size = random.randint(14, 26)
        self.base_img = make_heart_surface(base_size, random.choice(HEART_COLORS))
        self.scale = random.uniform(SCALE_MIN, SCALE_MAX)

    def update(self, dt):
        self.vy += GRAVITY * dt
        drag = AIR_DRAG ** dt
        self.vx *= drag
        self.vy *= drag
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.spin * dt
        self.life -= dt

    def draw(self, screen):
        t = max(self.life / self.max_life, 0.0)
        alpha = int(255 * (t ** 0.8))
        scale = self.scale * (0.8 + 0.2 * t)
        img = pygame.transform.rotozoom(self.base_img, 0, scale)
        img.set_alpha(alpha)
        blit_rotate_center(screen, img, (self.x - img.get_width() / 2, self.y - img.get_height() / 2), self.angle)

    def is_dead(self):
        return self.life <= 0


class HeartExplosion:
    def __init__(self, pos):
        self.particles = [HeartParticle(pos) for _ in range(PARTICLES_PER_EXPLOSION)]

    def update(self, dt):
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if not p.is_dead()]

    def draw(self, screen):
        for p in self.particles:
            p.draw(screen)

    def is_empty(self):
        return len(self.particles) == 0


def draw_gradient(surface, color_top, color_bottom):
    """Рисует вертикальный градиент"""
    for y in range(HEIGHT):
        ratio = y / HEIGHT
        r = int(color_top[0] * (1 - ratio) + color_bottom[0] * ratio)
        g = int(color_top[1] * (1 - ratio) + color_bottom[1] * ratio)
        b = int(color_top[2] * (1 - ratio) + color_bottom[2] * ratio)
        pygame.draw.line(surface, (r, g, b), (0, y), (WIDTH, y))


async def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    font_big = pygame.font.SysFont("Arial", 250, bold=True)
    font_start = pygame.font.SysFont("Arial", 60, bold=True)

    text_surface = font_big.render("Elya", True, E_COLOR)
    text_rect = text_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2))

    explosions = []
    running = True
    started = False
    fade = 0  # 0 = старт, 1 = игра

    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if not started:
                    started = True
                else:
                    explosions.append(HeartExplosion(pygame.mouse.get_pos()))

        if not started:
            # Стартовый экран
            draw_gradient(screen, (128, 0, 255), (255, 105, 180))
            # Пульсация текста
            scale = 1 + 0.05 * math.sin(pygame.time.get_ticks() / 300)
            start_text = font_start.render("Tap to start", True, (255, 105, 180))
            start_rect = start_text.get_rect(center=(WIDTH // 2, HEIGHT // 2))
            start_surf = pygame.transform.rotozoom(start_text, 0, scale)
            screen.blit(start_surf, start_surf.get_rect(center=start_rect.center))
        else:
            # Плавное затухание градиента
            if fade < 1:
                fade += dt * 0.8
                fade = min(fade, 1)
                temp_surface = pygame.Surface((WIDTH, HEIGHT))
                draw_gradient(temp_surface, (128, 0, 255), (255, 105, 180))
                overlay = pygame.Surface((WIDTH, HEIGHT))
                overlay.fill(BG_COLOR)
                overlay.set_alpha(int(fade * 255))
                temp_surface.blit(overlay, (0, 0))
                screen.blit(temp_surface, (0, 0))
            else:
                screen.fill(BG_COLOR)

            for ex in explosions:
                ex.update(dt)
            explosions = [ex for ex in explosions if not ex.is_empty()]
            screen.blit(text_surface, text_rect)
            for ex in explosions:
                ex.draw(screen)

        pygame.display.flip()
        await asyncio.sleep(0)

    return


if __name__ == "__main__":
    asyncio.run(main())
