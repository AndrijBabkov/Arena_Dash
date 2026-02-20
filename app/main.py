import pygame
import sys
import math
import random
import asyncio
import json

# ── Init ──────────────────────────────────────────────────────────────────────
pygame.init()
audio_ready = False

def ensure_audio():
    global audio_ready
    if audio_ready:
        return
    try:
        pygame.mixer.init()
        audio_ready = True
        print("Audio initialised")
    except Exception as e:
        print("Audio failed:", e)
WIDTH, HEIGHT = 700, 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("ARENA DASH")
clock = pygame.time.Clock()

# ── Colors (Neon Cyberpunk) ───────────────────────────────────────────────────
BG_DARK = (8, 8, 20)
BG_GRID = (25, 25, 50)
NEON_CYAN = (0, 255, 255)
NEON_PINK = (255, 0, 200)
NEON_PURPLE = (180, 0, 255)
NEON_GREEN = (0, 255, 100)
NEON_ORANGE = (255, 120, 0)
NEON_RED = (255, 40, 80)
NEON_YELLOW = (255, 255, 0)
WHITE = (255, 255, 255)
GREY = (120, 120, 140)


# ── Sound loading ────────────────────────────────────────────────────────────
def load_sound(filename):
    """Load sound file with fallback for missing files"""
    try:
        return pygame.mixer.Sound(f"sounds/{filename}")
    except Exception:
        # Return dummy sound if file not found
        class DummySound:
            def play(self): pass

        return DummySound()


SND_DASH = load_sound('dash.ogg')
SND_SHOOT = load_sound('shoot.ogg')
SND_HIT = load_sound('hit.ogg')
SND_KILL = load_sound('kill.ogg')
SND_WAVE = load_sound('wave.ogg')
SND_UPGRADE = load_sound('upgrade.ogg')
SND_DEATH = load_sound('death.ogg')
SND_PLAYER_SHOOT = load_sound('player_shoot.ogg')

# ── High score ────────────────────────────────────────────────────────────────
HS_FILE = "arena_highscore.json"


def load_highscore(difficulty):
    try:
        with open(HS_FILE) as f:
            data = json.load(f)
            return data.get(difficulty, 0)
    except Exception:
        return 0


def save_highscore(difficulty, val):
    try:
        data = {}
        try:
            with open(HS_FILE) as f:
                data = json.load(f)
        except Exception:
            pass
        data[difficulty] = val
        with open(HS_FILE, "w") as f:
            json.dump(data, f)
    except Exception:
        pass


# ── Difficulty settings ───────────────────────────────────────────────────────
DIFFICULTIES = {
    "Easy": {"spawn_mult": 0.7, "health_mult": 0.8, "speed_mult": 0.85, "color": NEON_GREEN},
    "Medium": {"spawn_mult": 1.0, "health_mult": 1.0, "speed_mult": 1.0, "color": NEON_CYAN},
    "Hard": {"spawn_mult": 1.35, "health_mult": 1.25, "speed_mult": 1.2, "color": NEON_RED},
}
DIFF_KEYS = ["Easy", "Medium", "Hard"]

# ── Constants ─────────────────────────────────────────────────────────────────
ARENA_SIZE = 550
ARENA_X = (WIDTH - ARENA_SIZE) // 2
ARENA_Y = (HEIGHT - ARENA_SIZE) // 2
PLAYER_R = 14
PLAYER_SPEED = 4.5
DASH_DIST = 140
DASH_COOLDOWN = 60  # frames (1 sec at 60fps)
DASH_INVULN = 8  # frames of invulnerability during dash
SHOOT_CD = 15  # frames between shots
BULLET_SPEED = 10

# Upgrades list
UPGRADES = [
    {"id": "dash_cd", "name": "RAPID DASH", "desc": "Dash cooldown -20%", "color": NEON_CYAN},
    {"id": "dash_invul", "name": "GHOST DASH", "desc": "Invuln frames +50%", "color": NEON_PURPLE},
    {"id": "poison", "name": "POISON TRAIL", "desc": "Leave damaging trail", "color": NEON_GREEN},
    {"id": "speed", "name": "TURBO BOOTS", "desc": "Move speed +15%", "color": NEON_ORANGE},
    {"id": "arena", "name": "ARENA SHRINK", "desc": "Smaller = easier aim", "color": NEON_PINK},
    {"id": "crit", "name": "CRITICAL STRIKE", "desc": "10% chance 3x damage", "color": NEON_YELLOW},
    {"id": "rapid_fire", "name": "RAPID FIRE", "desc": "Shoot cooldown -30%", "color": NEON_CYAN},
]

# ── Particle system ───────────────────────────────────────────────────────────
particles = []


def spawn_particle(x, y, color, vx=None, vy=None, life=20):
    if vx is None:
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(1, 4)
        vx = math.cos(angle) * speed
        vy = math.sin(angle) * speed
    particles.append({
        "x": x, "y": y, "vx": vx, "vy": vy,
        "color": color, "life": life, "max_life": life
    })


def update_particles():
    for p in particles[:]:
        p["x"] += p["vx"]
        p["y"] += p["vy"]
        p["vx"] *= 0.95
        p["vy"] *= 0.95
        p["life"] -= 1
        if p["life"] <= 0:
            particles.remove(p)


def draw_particles(surface):
    for p in particles:
        alpha = p["life"] / p["max_life"]
        r = max(1, int(4 * alpha))
        c = tuple(int(ch * alpha) for ch in p["color"])
        pygame.draw.circle(surface, c, (int(p["x"]), int(p["y"])), r)


# ── Grid background ───────────────────────────────────────────────────────────
def draw_grid(surface):
    surface.fill(BG_DARK)
    for x in range(0, WIDTH, 40):
        pygame.draw.line(surface, BG_GRID, (x, 0), (x, HEIGHT))
    for y in range(0, HEIGHT, 40):
        pygame.draw.line(surface, BG_GRID, (0, y), (WIDTH, y))


def draw_arena(surface, size):
    cx, cy = WIDTH // 2, HEIGHT // 2
    rect = pygame.Rect(cx - size // 2, cy - size // 2, size, size)
    # Neon border with glow
    for i in range(3):
        offset = i * 2
        r = rect.inflate(offset, offset)
        alpha = 100 - i * 30
        c = tuple(min(255, ch + alpha) for ch in NEON_CYAN)
        pygame.draw.rect(surface, c, r, 2)
    pygame.draw.rect(surface, NEON_CYAN, rect, 3)


# ── Player ────────────────────────────────────────────────────────────────────
class Player:
    def __init__(self, upgrades_data):
        self.x = float(WIDTH // 2)
        self.y = float(HEIGHT // 2)
        self.vx = 0.0
        self.vy = 0.0
        self.dash_timer = 0
        self.invuln_timer = 0
        self.shoot_timer = 0
        self.alive = True
        self.trail = []  # for poison trail upgrade
        self.upgrades = upgrades_data

        # Apply upgrades
        self.speed = PLAYER_SPEED * (1 + 0.15 * upgrades_data.get("speed", 0))
        base_cd = DASH_COOLDOWN
        for _ in range(upgrades_data.get("dash_cd", 0)):
            base_cd = int(base_cd * 0.8)
        self.dash_cd = base_cd

        base_invuln = DASH_INVULN
        for _ in range(upgrades_data.get("dash_invul", 0)):
            base_invuln = int(base_invuln * 1.5)
        self.dash_invuln = base_invuln

        base_shoot_cd = SHOOT_CD
        for _ in range(upgrades_data.get("rapid_fire", 0)):
            base_shoot_cd = int(base_shoot_cd * 0.7)
        self.shoot_cd = base_shoot_cd

    def update(self, keys, arena_size):
        if not self.alive:
            return

        dx, dy = 0, 0
        if keys[pygame.K_w] or keys[pygame.K_UP]:    dy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:  dy += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:  dx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: dx += 1

        if dx != 0 or dy != 0:
            norm = math.sqrt(dx * dx + dy * dy)
            dx /= norm
            dy /= norm

        self.x += dx * self.speed
        self.y += dy * self.speed

        # Clamp to arena
        half = arena_size / 2
        cx, cy = WIDTH // 2, HEIGHT // 2
        self.x = max(cx - half + PLAYER_R, min(cx + half - PLAYER_R, self.x))
        self.y = max(cy - half + PLAYER_R, min(cy + half - PLAYER_R, self.y))

        if self.dash_timer > 0:
            self.dash_timer -= 1
        if self.invuln_timer > 0:
            self.invuln_timer -= 1
        if self.shoot_timer > 0:
            self.shoot_timer -= 1

        # Poison trail
        if self.upgrades.get("poison", 0) > 0:
            self.trail.append((self.x, self.y, 30))  # x, y, lifetime
            self.trail = [(x, y, t - 1) for x, y, t in self.trail if t > 0]

    def shoot(self, bullets, mouse_x, mouse_y):
        if self.shoot_timer > 0 or not self.alive:
            return False
        # Shoot towards mouse
        dx = mouse_x - self.x
        dy = mouse_y - self.y
        dist = math.sqrt(dx * dx + dy * dy)
        if dist > 0:
            bullets.append({
                "x": self.x, "y": self.y,
                "vx": (dx / dist) * BULLET_SPEED,
                "vy": (dy / dist) * BULLET_SPEED,
                "damage": 1,
                "crit": random.random() < (0.1 * self.upgrades.get("crit", 0))
            })
            self.shoot_timer = self.shoot_cd
            SND_PLAYER_SHOOT.play()
            return True
        return False

    def dash(self):
        if self.dash_timer > 0 or not self.alive:
            return False
        keys = pygame.key.get_pressed()
        dx, dy = 0, 0
        if keys[pygame.K_w] or keys[pygame.K_UP]:    dy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:  dy += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:  dx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: dx += 1

        if dx == 0 and dy == 0:
            dy = -1  # default up

        norm = math.sqrt(dx * dx + dy * dy)
        dx /= norm
        dy /= norm

        self.x += dx * DASH_DIST
        self.y += dy * DASH_DIST
        self.dash_timer = self.dash_cd
        self.invuln_timer = self.dash_invuln

        SND_DASH.play()
        # Dash trail particles
        for _ in range(15):
            spawn_particle(self.x, self.y, NEON_CYAN, vx=random.uniform(-3, 3), vy=random.uniform(-3, 3), life=15)
        return True

    def take_damage(self):
        if self.invuln_timer > 0:
            return False
        self.alive = False
        SND_DEATH.play()
        for _ in range(30):
            spawn_particle(self.x, self.y, NEON_RED)
        return True

    def draw(self, surface):
        if not self.alive:
            return

        # Poison trail
        for tx, ty, tlife in self.trail:
            alpha = tlife / 30
            r = int(10 * alpha)
            c = tuple(int(ch * alpha) for ch in NEON_GREEN)
            pygame.draw.circle(surface, c, (int(tx), int(ty)), r)

        # Invuln glow
        if self.invuln_timer > 0:
            for i in range(3):
                r = PLAYER_R + 6 + i * 3
                alpha = 80 - i * 25
                c = tuple(max(0, min(255, ch + alpha)) for ch in NEON_CYAN)
                pygame.draw.circle(surface, c, (int(self.x), int(self.y)), r, 2)

        # Body
        pygame.draw.circle(surface, NEON_CYAN, (int(self.x), int(self.y)), PLAYER_R)
        pygame.draw.circle(surface, WHITE, (int(self.x), int(self.y)), PLAYER_R, 2)
        # Core
        pygame.draw.circle(surface, WHITE, (int(self.x), int(self.y)), 5)

        # Shoot cooldown indicator
        if self.shoot_timer > 0:
            ratio = self.shoot_timer / self.shoot_cd
            angle = int(360 * ratio)
            pygame.draw.arc(surface, NEON_YELLOW,
                            pygame.Rect(int(self.x) - PLAYER_R - 8, int(self.y) - PLAYER_R - 8,
                                        (PLAYER_R + 8) * 2, (PLAYER_R + 8) * 2),
                            0, math.radians(angle), 2)

        # Dash cooldown arc
        if self.dash_timer > 0:
            ratio = self.dash_timer / self.dash_cd
            angle = int(360 * ratio)
            pygame.draw.arc(surface, NEON_PINK,
                            pygame.Rect(int(self.x) - PLAYER_R - 4, int(self.y) - PLAYER_R - 4,
                                        (PLAYER_R + 4) * 2, (PLAYER_R + 4) * 2),
                            0, math.radians(angle), 3)


# ── Enemies ───────────────────────────────────────────────────────────────────
class Enemy:
    def __init__(self, x, y, etype, health_mult, speed_mult):
        self.x = float(x)
        self.y = float(y)
        self.type = etype
        self.alive = True

        if etype == "chaser":
            self.speed = 2.2 * speed_mult
            self.health = int(1 * health_mult)
            self.color = NEON_ORANGE
            self.radius = 10
        elif etype == "shooter":
            self.speed = 1.0 * speed_mult
            self.health = int(2 * health_mult)
            self.color = NEON_PURPLE
            self.radius = 12
            self.shoot_timer = 0
            self.shoot_cd = 90
        elif etype == "splitter":
            self.speed = 1.5 * speed_mult
            self.health = int(3 * health_mult)
            self.color = NEON_PINK
            self.radius = 14

    def update(self, player, arena_size, bullets):
        if not self.alive:
            return

        if self.type == "chaser":
            dx = player.x - self.x
            dy = player.y - self.y
            dist = math.sqrt(dx * dx + dy * dy)
            if dist > 0:
                self.x += (dx / dist) * self.speed
                self.y += (dy / dist) * self.speed

        elif self.type == "shooter":
            # Move slower, shoot projectiles
            dx = player.x - self.x
            dy = player.y - self.y
            dist = math.sqrt(dx * dx + dy * dy)
            if dist > 150:  # maintain distance
                self.x += (dx / dist) * self.speed
                self.y += (dy / dist) * self.speed
            self.shoot_timer -= 1
            if self.shoot_timer <= 0:
                self.shoot(player, bullets)
                self.shoot_timer = self.shoot_cd

        elif self.type == "splitter":
            dx = player.x - self.x
            dy = player.y - self.y
            dist = math.sqrt(dx * dx + dy * dy)
            if dist > 0:
                self.x += (dx / dist) * self.speed
                self.y += (dy / dist) * self.speed

    def shoot(self, player, bullets):
        dx = player.x - self.x
        dy = player.y - self.y
        dist = math.sqrt(dx * dx + dy * dy)
        if dist > 0:
            bullets.append({
                "x": self.x, "y": self.y,
                "vx": (dx / dist) * 3.5, "vy": (dy / dist) * 3.5,
                "color": self.color, "radius": 5
            })
            SND_SHOOT.play()

    def take_damage(self, dmg):
        self.health -= dmg
        if self.health <= 0:
            self.alive = False
            SND_KILL.play()
            for _ in range(8):
                spawn_particle(self.x, self.y, self.color)
            return True
        else:
            SND_HIT.play()
            for _ in range(3):
                spawn_particle(self.x, self.y, self.color, life=10)
            return False

    def draw(self, surface):
        if not self.alive:
            return
        # Glow
        for i in range(2):
            r = self.radius + 4 + i * 2
            c = tuple(max(0, ch - 60) for ch in self.color)
            pygame.draw.circle(surface, c, (int(self.x), int(self.y)), r)
        # Body
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surface, WHITE, (int(self.x), int(self.y)), self.radius, 1)


# ── Wave spawner ──────────────────────────────────────────────────────────────
def spawn_wave(wave_num, arena_size, spawn_mult, health_mult, speed_mult):
    enemies = []
    base = 3 + wave_num
    count = int(base * spawn_mult)

    for _ in range(count):
        # Random spawn at arena edge
        side = random.choice(["top", "bot", "left", "right"])
        half = arena_size / 2
        cx, cy = WIDTH // 2, HEIGHT // 2
        if side == "top":
            x = random.uniform(cx - half, cx + half)
            y = cy - half
        elif side == "bot":
            x = random.uniform(cx - half, cx + half)
            y = cy + half
        elif side == "left":
            x = cx - half
            y = random.uniform(cy - half, cy + half)
        else:
            x = cx + half
            y = random.uniform(cy - half, cy + half)

        # Enemy type distribution
        if wave_num < 2:
            etype = "chaser"
        elif wave_num < 4:
            etype = random.choice(["chaser", "chaser", "shooter"])
        else:
            etype = random.choice(["chaser", "shooter", "splitter"])

        enemies.append(Enemy(x, y, etype, health_mult, speed_mult))
    return enemies


# ── Main Game ─────────────────────────────────────────────────────────────────
class ArenaDash:
    def __init__(self):
        self.font_huge = pygame.font.SysFont("monospace", 56, bold=True)
        self.font_big = pygame.font.SysFont("monospace", 36, bold=True)
        self.font_med = pygame.font.SysFont("monospace", 24, bold=True)
        self.font_small = pygame.font.SysFont("monospace", 16)
        self.diff_idx = 1
        self.reset()

    def reset(self):
        self.wave = 0
        self.score = 0
        self.kills = 0
        self.state = "title"  # title | wave | upgrade | dead
        self.upgrades_picked = {}
        self.arena_size = ARENA_SIZE
        diff = DIFFICULTIES[DIFF_KEYS[self.diff_idx]]
        self.spawn_mult = diff["spawn_mult"]
        self.health_mult = diff["health_mult"]
        self.speed_mult = diff["speed_mult"]
        self.highscore = load_highscore(DIFF_KEYS[self.diff_idx])

    def start_wave(self):
        self.wave += 1
        self.enemies = spawn_wave(self.wave, self.arena_size,
                                  self.spawn_mult, self.health_mult, self.speed_mult)
        self.player_bullets = []
        self.bullets = []
        self.player = Player(self.upgrades_picked)
        self.state = "wave"
        SND_WAVE.play()

    def apply_upgrade(self, up_id):
        self.upgrades_picked[up_id] = self.upgrades_picked.get(up_id, 0) + 1
        if up_id == "arena":
            self.arena_size = max(300, self.arena_size - 50)
        SND_UPGRADE.play()
        self.start_wave()

    def update(self):
        update_particles()

        if self.state == "wave":
            keys = pygame.key.get_pressed()
            self.player.update(keys, self.arena_size)

            # Auto-shoot towards mouse
            mx, my = pygame.mouse.get_pos()
            if keys[pygame.K_SPACE] or pygame.mouse.get_pressed()[0]:
                self.player.shoot(self.player_bullets, mx, my)

            # Update player bullets
            for b in self.player_bullets[:]:
                b["x"] += b["vx"]
                b["y"] += b["vy"]
                # Remove off-screen
                if (b["x"] < 0 or b["x"] > WIDTH or
                        b["y"] < 0 or b["y"] > HEIGHT):
                    self.player_bullets.remove(b)
                    continue

                # Check hits on enemies
                for e in self.enemies:
                    if not e.alive:
                        continue
                    dx = b["x"] - e.x
                    dy = b["y"] - e.y
                    if math.sqrt(dx * dx + dy * dy) < e.radius + 4:
                        dmg = b["damage"] * (3 if b.get("crit") else 1)
                        if e.take_damage(dmg):
                            self.kills += 1
                            self.score += 10
                            if e.type == "splitter" and self.wave >= 5:
                                for _ in range(2):
                                    self.enemies.append(Enemy(e.x, e.y, "chaser",
                                                              self.health_mult, self.speed_mult))
                        self.player_bullets.remove(b)
                        break

            # Update enemies
            for e in self.enemies:
                e.update(self.player, self.arena_size, self.bullets)

            # Update bullets
            for b in self.bullets[:]:
                b["x"] += b["vx"]
                b["y"] += b["vy"]
                # Remove off-screen
                if (b["x"] < 0 or b["x"] > WIDTH or
                        b["y"] < 0 or b["y"] > HEIGHT):
                    self.bullets.remove(b)
                    continue
                # Hit player
                dx = b["x"] - self.player.x
                dy = b["y"] - self.player.y
                if math.sqrt(dx * dx + dy * dy) < PLAYER_R + b["radius"]:
                    if self.player.take_damage():
                        self.state = "dead"
                        if self.score > self.highscore:
                            self.highscore = self.score
                            save_highscore(DIFF_KEYS[self.diff_idx], self.score)
                    self.bullets.remove(b)

            # Check collisions: player vs enemies
            for e in self.enemies:
                if not e.alive:
                    continue
                dx = e.x - self.player.x
                dy = e.y - self.player.y
                dist = math.sqrt(dx * dx + dy * dy)
                if dist < PLAYER_R + e.radius:
                    if self.player.take_damage():
                        self.state = "dead"
                        if self.score > self.highscore:
                            self.highscore = self.score
                            save_highscore(DIFF_KEYS[self.diff_idx], self.score)

            # Poison trail damages enemies
            if self.upgrades_picked.get("poison", 0) > 0:
                for tx, ty, tlife in self.player.trail:
                    for e in self.enemies:
                        if not e.alive:
                            continue
                        dx = e.x - tx
                        dy = e.y - ty
                        if math.sqrt(dx * dx + dy * dy) < 10 + e.radius:
                            if e.take_damage(0.05):  # weak DoT
                                self.kills += 1
                                self.score += 10
                                if e.type == "splitter" and self.wave >= 5:
                                    # Split into 2 chasers
                                    for _ in range(2):
                                        self.enemies.append(Enemy(e.x, e.y, "chaser",
                                                                  self.health_mult, self.speed_mult))

            # Check wave clear
            if all(not e.alive for e in self.enemies):
                self.state = "upgrade"

    def draw(self):
        draw_grid(screen)
        draw_arena(screen, self.arena_size)
        draw_particles(screen)

        if self.state == "title":
            self._draw_title()
        elif self.state == "wave":
            self._draw_wave()
        elif self.state == "upgrade":
            self._draw_upgrade()
        elif self.state == "dead":
            self._draw_wave()
            self._draw_death()

        pygame.display.flip()

    def _draw_title(self):
        # Glowing title
        for dx, dy in [(-3, 3)]:
            t = self.font_huge.render("ARENA DASH", True, (0, 30, 40))
            screen.blit(t, t.get_rect(center=(WIDTH // 2 + dx, 140 + dy)))
        t = self.font_huge.render("ARENA DASH", True, NEON_CYAN)
        screen.blit(t, t.get_rect(center=(WIDTH // 2, 140)))

        # Difficulty
        diff = DIFFICULTIES[DIFF_KEYS[self.diff_idx]]
        panel = pygame.Rect(WIDTH // 2 - 160, 220, 320, 100)
        pygame.draw.rect(screen, (15, 15, 35), panel, border_radius=10)
        pygame.draw.rect(screen, NEON_CYAN, panel, 2, border_radius=10)

        d_label = self.font_med.render("DIFFICULTY", True, GREY)
        screen.blit(d_label, d_label.get_rect(center=(WIDTH // 2, 245)))

        arrow_l = self.font_big.render("<", True, NEON_CYAN)
        arrow_r = self.font_big.render(">", True, NEON_CYAN)
        d_name = self.font_big.render(DIFF_KEYS[self.diff_idx], True, diff["color"])
        screen.blit(arrow_l, arrow_l.get_rect(center=(WIDTH // 2 - 90, 280)))
        screen.blit(d_name, d_name.get_rect(center=(WIDTH // 2, 280)))
        screen.blit(arrow_r, arrow_r.get_rect(center=(WIDTH // 2 + 90, 280)))

        # High score
        hs = self.font_med.render(f"Best: {self.highscore}", True, NEON_YELLOW)
        screen.blit(hs, hs.get_rect(center=(WIDTH // 2, 340)))

        # Controls
        controls = [
            "WASD / Arrows = Move",
            "SPACE / Click = Shoot (aim with mouse)",
            "SHIFT = Dash",
            "",
            "Survive waves and pick upgrades!",
        ]
        y = 400
        for line in controls:
            txt = self.font_small.render(line, True, WHITE)
            screen.blit(txt, txt.get_rect(center=(WIDTH // 2, y)))
            y += 25

        pulse = int(200 + 55 * math.sin(pygame.time.get_ticks() * 0.004))
        start = self.font_big.render("SPACE to start", True, (pulse, pulse, pulse))
        screen.blit(start, start.get_rect(center=(WIDTH // 2, 550)))

        hint = self.font_small.render("← → to change difficulty  |  ESC = menu", True, GREY)
        screen.blit(hint, hint.get_rect(center=(WIDTH // 2, 600)))

    def _draw_wave(self):
        # Enemies
        for e in self.enemies:
            e.draw(screen)

        # Player bullets
        for b in self.player_bullets:
            glow_color = NEON_YELLOW if b.get("crit") else NEON_CYAN
            # Glow
            pygame.draw.circle(screen, tuple(ch // 3 for ch in glow_color),
                               (int(b["x"]), int(b["y"])), 6)
            # Bullet
            pygame.draw.circle(screen, glow_color, (int(b["x"]), int(b["y"])), 4)
            pygame.draw.circle(screen, WHITE, (int(b["x"]), int(b["y"])), 4, 1)

        # Enemy bullets
        for b in self.bullets:
            pygame.draw.circle(screen, b["color"], (int(b["x"]), int(b["y"])), b["radius"])
            pygame.draw.circle(screen, WHITE, (int(b["x"]), int(b["y"])), b["radius"], 1)
        # Player
        self.player.draw(screen)

        # HUD
        wave_txt = self.font_med.render(f"WAVE {self.wave}", True, NEON_CYAN)
        score_txt = self.font_med.render(f"SCORE {self.score}", True, NEON_YELLOW)
        kills_txt = self.font_small.render(f"Kills: {self.kills}", True, WHITE)
        screen.blit(wave_txt, (15, 15))
        screen.blit(score_txt, (15, 45))
        screen.blit(kills_txt, (15, 75))

        # Dash indicator
        if self.player.dash_timer > 0:
            cd_txt = self.font_small.render(f"DASH: {self.player.dash_timer // 60 + 1}s", True, NEON_PINK)
        else:
            cd_txt = self.font_small.render("DASH: READY", True, NEON_GREEN)
        screen.blit(cd_txt, cd_txt.get_rect(topright=(WIDTH - 15, 15)))

        # Enemy count
        alive = sum(1 for e in self.enemies if e.alive)
        ec = self.font_small.render(f"Enemies: {alive}", True, GREY)
        screen.blit(ec, ec.get_rect(topright=(WIDTH - 15, 40)))

    def _draw_upgrade(self):
        # Dim overlay
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 160))
        screen.blit(ov, (0, 0))

        # Title
        wc = self.font_big.render(f"WAVE {self.wave} CLEAR!", True, NEON_GREEN)
        screen.blit(wc, wc.get_rect(center=(WIDTH // 2, 80)))

        sc = self.font_med.render(f"Score: {self.score}", True, NEON_YELLOW)
        screen.blit(sc, sc.get_rect(center=(WIDTH // 2, 130)))

        # Pick upgrade
        pick = self.font_med.render("PICK AN UPGRADE", True, GREY)
        screen.blit(pick, pick.get_rect(center=(WIDTH // 2, 180)))

        # Show 3 random upgrades
        choices = random.sample(UPGRADES, 3)
        y = 230
        for i, up in enumerate(choices):
            panel = pygame.Rect(WIDTH // 2 - 280, y + i * 110, 560, 100)
            hover = panel.collidepoint(pygame.mouse.get_pos())
            if hover:
                pygame.draw.rect(screen, (30, 30, 60), panel, border_radius=8)
                pygame.draw.rect(screen, up["color"], panel, 3, border_radius=8)
            else:
                pygame.draw.rect(screen, (15, 15, 35), panel, border_radius=8)
                pygame.draw.rect(screen, up["color"], panel, 2, border_radius=8)

            name = self.font_med.render(up["name"], True, up["color"])
            desc = self.font_small.render(up["desc"], True, WHITE)
            screen.blit(name, (panel.x + 20, panel.y + 25))
            screen.blit(desc, (panel.x + 20, panel.y + 55))

            # Show count if already picked
            count = self.upgrades_picked.get(up["id"], 0)
            if count > 0:
                cnt = self.font_small.render(f"x{count}", True, GREY)
                screen.blit(cnt, cnt.get_rect(topright=(panel.right - 20, panel.y + 25)))

            # Store for click detection
            if not hasattr(self, 'upgrade_choices'):
                self.upgrade_choices = []
            if i >= len(self.upgrade_choices):
                self.upgrade_choices.append((panel, up["id"]))
            else:
                self.upgrade_choices[i] = (panel, up["id"])

    def _draw_death(self):
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 180))
        screen.blit(ov, (0, 0))

        panel = pygame.Rect(WIDTH // 2 - 200, HEIGHT // 2 - 150, 400, 280)
        pygame.draw.rect(screen, (15, 15, 35), panel, border_radius=12)
        pygame.draw.rect(screen, NEON_RED, panel, 3, border_radius=12)

        go = self.font_huge.render("K.I.A.", True, NEON_RED)
        screen.blit(go, go.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 95)))

        wave_txt = self.font_med.render(f"Reached Wave {self.wave}", True, WHITE)
        score_txt = self.font_big.render(f"Score: {self.score}", True, NEON_YELLOW)
        screen.blit(wave_txt, wave_txt.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 35)))
        screen.blit(score_txt, score_txt.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 5)))

        if self.score >= self.highscore and self.score > 0:
            nb = self.font_small.render("NEW BEST!", True, NEON_GREEN)
            screen.blit(nb, nb.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 40)))

        pulse = int(180 + 75 * math.sin(pygame.time.get_ticks() * 0.005))
        restart = self.font_med.render("SPACE = restart  |  ESC = menu", True, (pulse, pulse, pulse))
        screen.blit(restart, restart.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 95)))

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            pygame.quit()
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.state != "title":
                    self.reset()
                    self.state = "title"
                return

            if event.key == pygame.K_SPACE:
                if self.state == "title":
                    ensure_audio()
                    self.start_wave()
                elif self.state == "wave":
                    self.player.dash()
                elif self.state == "dead":
                    self.reset()
                    self.start_wave()

            if event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT) and self.state == "wave":
                self.player.dash()

            if event.key == pygame.K_LEFT and self.state == "title":
                self.diff_idx = (self.diff_idx - 1) % len(DIFF_KEYS)
                self.reset()
                self.state = "title"
            if event.key == pygame.K_RIGHT and self.state == "title":
                self.diff_idx = (self.diff_idx + 1) % len(DIFF_KEYS)
                self.reset()
                self.state = "title"

        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = event.pos
            if self.state == "title":
                # Arrow clicks
                if 220 <= my <= 320:
                    if mx < WIDTH // 2 - 40:
                        self.diff_idx = (self.diff_idx - 1) % len(DIFF_KEYS)
                        self.reset();
                        self.state = "title"
                    elif mx > WIDTH // 2 + 40:
                        self.diff_idx = (self.diff_idx + 1) % len(DIFF_KEYS)
                        self.reset();
                        self.state = "title"
            elif self.state == "upgrade":
                # Click upgrade
                for panel, up_id in getattr(self, 'upgrade_choices', []):
                    if panel.collidepoint(mx, my):
                        self.apply_upgrade(up_id)
                        self.upgrade_choices = []
                        return


# ── Entry point ───────────────────────────────────────────────────────────────
async def main():
    game = ArenaDash()
    while True:
        for event in pygame.event.get():
            game.handle_event(event)
        game.update()
        game.draw()
        clock.tick(60)
        await asyncio.sleep(0)


# Start the game
asyncio.run(main())