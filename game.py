import math
import random
import sys
from array import array

import pygame

# Neon Pong — local two-player arcade game
WIDTH, HEIGHT = 1100, 700
FPS = 120
BG = (5, 9, 24)
CYAN = (53, 242, 255)
PINK = (255, 66, 167)
WHITE = (235, 248, 255)


def make_tone(frequency, duration=0.11, volume=0.24, wave="sine"):
    """Create a tiny synthesized sound effect; no external audio files needed."""
    rate = 22050
    samples = array("h")
    count = int(rate * duration)
    for i in range(count):
        t = i / rate
        envelope = min(1.0, i / (rate * 0.008)) * max(0.0, 1 - i / count)
        if wave == "square":
            value = 1 if math.sin(2 * math.pi * frequency * t) >= 0 else -1
        else:
            value = math.sin(2 * math.pi * frequency * t)
        samples.append(int(32767 * volume * envelope * value))
    return pygame.mixer.Sound(buffer=samples.tobytes())


def glow(surface, color, center, radius, alpha=65):
    layer = pygame.Surface((radius * 4, radius * 4), pygame.SRCALPHA)
    cx = cy = radius * 2
    for r, a in ((radius * 1.7, alpha // 5), (radius * 1.25, alpha // 3), (radius, alpha)):
        pygame.draw.circle(layer, (*color, a), (cx, cy), int(r))
    surface.blit(layer, (center[0] - cx, center[1] - cy))


class NeonPong:
    def __init__(self):
        pygame.init()
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.sound_on = True
            self.sounds = {
                "hit": make_tone(660, 0.07, 0.19),
                "wall": make_tone(420, 0.06, 0.16, "square"),
                "score": make_tone(220, 0.28, 0.24),
                "win": make_tone(880, 0.45, 0.2),
            }
        except pygame.error:
            self.sound_on = False
            self.sounds = {}

        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("NEON PONG // CYBER ARENA")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 18)
        self.small = pygame.font.SysFont("consolas", 14)
        self.medium = pygame.font.SysFont("consolas", 26, bold=True)
        self.large = pygame.font.SysFont("consolas", 64, bold=True)
        self.background = self.make_background()
        self.reset_match()

    def make_background(self):
        bg = pygame.Surface((WIDTH, HEIGHT))
        for y in range(HEIGHT):
            t = y / HEIGHT
            pygame.draw.line(bg, (5 + int(4*t), 9 + int(5*t), 24 + int(13*t)), (0, y), (WIDTH, y))
        # Procedural starfield artwork, generated locally at launch.
        random.seed(14)
        for _ in range(125):
            x, y = random.randrange(WIDTH), random.randrange(HEIGHT)
            r = random.choice((1, 1, 1, 2))
            pygame.draw.circle(bg, (25, random.randrange(45, 100), random.randrange(80, 150)), (x, y), r)
        for y in range(0, HEIGHT, 5):
            pygame.draw.line(bg, (8, 15, 31), (0, y), (WIDTH, y), 1)
        return bg

    def reset_match(self):
        self.score = [0, 0]
        self.winner = None
        self.paused = False
        self.serve_timer = 0.8
        self.reset_round(direction=random.choice((-1, 1)))

    def reset_round(self, direction=None):
        self.paddles = [pygame.Rect(72, HEIGHT//2 - 58, 13, 116),
                        pygame.Rect(WIDTH - 85, HEIGHT//2 - 58, 13, 116)]
        direction = direction or random.choice((-1, 1))
        self.ball = pygame.Vector2(WIDTH/2, HEIGHT/2)
        self.velocity = pygame.Vector2(direction * 390, random.choice((-1, 1)) * 150)
        self.trail = []
        self.serve_timer = 0.8

    def play(self, name):
        if self.sound_on and name in self.sounds:
            self.sounds[name].play()

    def update(self, dt, keys):
        if self.paused or self.winner is not None:
            return
        speed = 440
        if keys[pygame.K_w]: self.paddles[0].y -= int(speed * dt)
        if keys[pygame.K_s]: self.paddles[0].y += int(speed * dt)
        if keys[pygame.K_UP]: self.paddles[1].y -= int(speed * dt)
        if keys[pygame.K_DOWN]: self.paddles[1].y += int(speed * dt)
        for paddle in self.paddles:
            paddle.y = max(95, min(HEIGHT - 95 - paddle.height, paddle.y))
        if self.serve_timer > 0:
            self.serve_timer -= dt
            return

        self.trail.append((int(self.ball.x), int(self.ball.y)))
        self.trail = self.trail[-9:]
        self.ball += self.velocity * dt
        if self.ball.y < 90 or self.ball.y > HEIGHT - 90:
            self.ball.y = max(90, min(HEIGHT - 90, self.ball.y))
            self.velocity.y *= -1
            self.play("wall")

        ball_rect = pygame.Rect(int(self.ball.x - 10), int(self.ball.y - 10), 20, 20)
        for index, paddle in enumerate(self.paddles):
            if ball_rect.colliderect(paddle) and ((index == 0 and self.velocity.x < 0) or (index == 1 and self.velocity.x > 0)):
                offset = (self.ball.y - paddle.centery) / (paddle.height / 2)
                self.velocity.x *= -1.045
                self.velocity.y = max(-560, min(560, self.velocity.y + offset * 210))
                self.ball.x = paddle.right + 11 if index == 0 else paddle.left - 11
                self.play("hit")

        if self.ball.x < -15 or self.ball.x > WIDTH + 15:
            scorer = 1 if self.ball.x < 0 else 0
            self.score[scorer] += 1
            if self.score[scorer] >= 7:
                self.winner = scorer
                self.play("win")
            else:
                self.play("score")
                self.reset_round(direction=1 if scorer == 0 else -1)

    def text(self, value, font, color, center, shadow=True):
        if shadow:
            glow(self.screen, color, center, 26, 34)
        image = font.render(value, True, color)
        self.screen.blit(image, image.get_rect(center=center))

    def draw(self):
        self.screen.blit(self.background, (0, 0))
        # Arena frame and luminous court lines.
        pygame.draw.line(self.screen, (16, 67, 87), (45, 92), (WIDTH-45, 92), 1)
        pygame.draw.line(self.screen, (16, 67, 87), (45, HEIGHT-92), (WIDTH-45, HEIGHT-92), 1)
        for y in (92, HEIGHT-92):
            pygame.draw.line(self.screen, (18, 54, 75), (45, y), (WIDTH-45, y), 1)
        for y in range(112, HEIGHT-105, 18):
            pygame.draw.line(self.screen, (21, 50, 72), (WIDTH//2, y), (WIDTH//2, y+9), 2)
        pygame.draw.circle(self.screen, (18, 49, 67), (WIDTH//2, HEIGHT//2), 95, 1)
        pygame.draw.circle(self.screen, (14, 35, 54), (WIDTH//2, HEIGHT//2), 65, 1)

        self.text("NEON PONG", self.medium, CYAN, (WIDTH//2, 42))
        self.screen.blit(self.small.render("CYBER ARENA  /  LOCAL VERSUS", True, (102, 144, 172)), (45, 42))
        self.screen.blit(self.small.render("FIRST TO 7  //  BEST OF", True, (102, 144, 172)), (WIDTH-240, 46))
        self.text(str(self.score[0]), self.large, CYAN, (WIDTH//2-82, 145))
        self.text(str(self.score[1]), self.large, PINK, (WIDTH//2+82, 145))

        for i, paddle in enumerate(self.paddles):
            col = CYAN if i == 0 else PINK
            glow(self.screen, col, paddle.center, 30, 60)
            pygame.draw.rect(self.screen, col, paddle, border_radius=7)
            pygame.draw.rect(self.screen, WHITE, paddle.inflate(-7, -5), border_radius=4)
        for i, point in enumerate(self.trail):
            glow(self.screen, CYAN, point, 9, 12 + i*3)
        glow(self.screen, WHITE, (int(self.ball.x), int(self.ball.y)), 24, 70)
        pygame.draw.circle(self.screen, WHITE, (int(self.ball.x), int(self.ball.y)), 9)

        self.screen.blit(self.small.render("P1  /  W  S", True, CYAN), (58, HEIGHT-64))
        self.screen.blit(self.small.render("MOVE", True, (90, 124, 151)), (58, HEIGHT-43))
        self.screen.blit(self.small.render("P2  /  UP  DOWN", True, PINK), (WIDTH-190, HEIGHT-64))
        self.screen.blit(self.small.render("MOVE", True, (90, 124, 151)), (WIDTH-190, HEIGHT-43))
        status = "SOUND ON" if self.sound_on else "SOUND OFF"
        self.screen.blit(self.small.render(f"[M] {status}     [SPACE] PAUSE     [R] RESET", True, (111, 143, 166)), (WIDTH//2-193, HEIGHT-52))

        if self.serve_timer > 0 and self.winner is None and not self.paused:
            self.text("READY", self.medium, WHITE, (WIDTH//2, HEIGHT//2-8))
        if self.paused or self.winner is not None:
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((2, 5, 18, 190))
            self.screen.blit(shade, (0, 0))
            if self.winner is not None:
                color = CYAN if self.winner == 0 else PINK
                title = f"PLAYER {self.winner + 1} WINS"
                prompt = "PRESS R TO PLAY AGAIN"
            else:
                color, title, prompt = CYAN, "PAUSED", "PRESS SPACE TO RESUME"
            self.text(title, self.large, color, (WIDTH//2, HEIGHT//2-20))
            self.text(prompt, self.font, WHITE, (WIDTH//2, HEIGHT//2+45), False)
        pygame.display.flip()

    def run(self):
        running = True
        while running:
            dt = min(self.clock.tick(FPS) / 1000, 0.03)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE and self.winner is None:
                        self.paused = not self.paused
                    elif event.key == pygame.K_r:
                        self.reset_match()
                    elif event.key == pygame.K_m:
                        self.sound_on = not self.sound_on
            self.update(dt, pygame.key.get_pressed())
            self.draw()
        pygame.quit()
        sys.exit(0)


if __name__ == "__main__":
    NeonPong().run()
