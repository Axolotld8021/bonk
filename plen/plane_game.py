import pygame
import random
import math
from dataclasses import dataclass
from typing import List, Tuple

pygame.init()

# Screen dimensions
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Plane Game")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 36)

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
GRAY = (100, 100, 100)
DARK_GRAY = (50, 50, 50)
BLUE = (0, 100, 255)

@dataclass
class Vector2:
    x: float
    y: float

    def __add__(self, other):
        return Vector2(self.x + other.x, self.y + other.y)

    def __sub__(self, other):
        return Vector2(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar):
        return Vector2(self.x * scalar, self.y * scalar)

    def distance_to(self, other):
        dx = self.x - other.x
        dy = self.y - other.y
        return math.sqrt(dx*dx + dy*dy)

class Plane:
    def __init__(self, x, y):
        self.pos = Vector2(x, y)
        self.vel = Vector2(0, 0)
        self.angle = 0
        self.size = 15
        self.max_speed = 5
        self.acceleration = 0.3

    def update(self, keys):
        # Handle acceleration
        if keys[pygame.K_w]:
            self.vel.x += math.cos(math.radians(self.angle)) * self.acceleration
            self.vel.y += math.sin(math.radians(self.angle)) * self.acceleration
        if keys[pygame.K_s]:
            self.vel.x -= math.cos(math.radians(self.angle)) * self.acceleration
            self.vel.y -= math.sin(math.radians(self.angle)) * self.acceleration
        if keys[pygame.K_a]:
            self.angle -= 5
        if keys[pygame.K_d]:
            self.angle += 5

        # Cap speed
        speed = math.sqrt(self.vel.x**2 + self.vel.y**2)
        if speed > self.max_speed:
            scale = self.max_speed / speed
            self.vel.x *= scale
            self.vel.y *= scale

        # Apply friction
        self.vel.x *= 0.98
        self.vel.y *= 0.98

        # Update position
        self.pos = self.pos + self.vel

    def draw(self, surface, camera_offset):
        screen_x = self.pos.x - camera_offset.x
        screen_y = self.pos.y - camera_offset.y

        # Draw plane triangle
        angle_rad = math.radians(self.angle)

        # Front point
        front_x = screen_x + math.cos(angle_rad) * self.size
        front_y = screen_y + math.sin(angle_rad) * self.size

        # Back left point
        back_angle_left = angle_rad + 150 * math.pi / 180
        back_left_x = screen_x + math.cos(back_angle_left) * self.size
        back_left_y = screen_y + math.sin(back_angle_left) * self.size

        # Back right point
        back_angle_right = angle_rad - 150 * math.pi / 180
        back_right_x = screen_x + math.cos(back_angle_right) * self.size
        back_right_y = screen_y + math.sin(back_angle_right) * self.size

        points = [(front_x, front_y), (back_left_x, back_left_y), (back_right_x, back_right_y)]
        pygame.draw.polygon(surface, BLUE, points)

class Bullet:
    def __init__(self, x, y, angle):
        self.pos = Vector2(x, y)
        self.speed = 8
        self.angle = angle
        self.vel = Vector2(
            math.cos(math.radians(angle)) * self.speed,
            math.sin(math.radians(angle)) * self.speed
        )
        self.radius = 3
        self.lifetime = 300  # frames
        self.age = 0

    def update(self):
        self.pos = self.pos + self.vel
        self.age += 1

    def draw(self, surface, camera_offset):
        screen_x = self.pos.x - camera_offset.x
        screen_y = self.pos.y - camera_offset.y
        pygame.draw.circle(surface, YELLOW, (int(screen_x), int(screen_y)), self.radius)

    def is_alive(self):
        return self.age < self.lifetime

class Turret:
    def __init__(self, x, y):
        self.pos = Vector2(x, y)
        self.size = 20
        self.radius = 30  # Detection radius
        self.shoot_cooldown = 0
        self.max_cooldown = 60
        self.health = 1

    def update(self, plane):
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1

    def should_shoot(self, plane):
        dist = self.pos.distance_to(plane.pos)
        return dist < self.radius and self.shoot_cooldown <= 0

    def get_shoot_angle(self, plane):
        dx = plane.pos.x - self.pos.x
        dy = plane.pos.y - self.pos.y
        return math.degrees(math.atan2(dy, dx))

    def shoot(self):
        self.shoot_cooldown = self.max_cooldown

    def draw(self, surface, camera_offset):
        screen_x = self.pos.x - camera_offset.x
        screen_y = self.pos.y - camera_offset.y

        # Draw turret base
        pygame.draw.circle(surface, RED, (int(screen_x), int(screen_y)), self.size)
        pygame.draw.circle(surface, DARK_GRAY, (int(screen_x), int(screen_y)), self.size - 3)

class Mountain:
    def __init__(self, x, y, width, height):
        self.pos = Vector2(x, y)
        self.width = width
        self.height = height

    def get_rect(self):
        return pygame.Rect(self.pos.x - self.width//2, self.pos.y - self.height//2, self.width, self.height)

    def draw(self, surface, camera_offset):
        rect = self.get_rect()
        screen_rect = pygame.Rect(
            rect.x - camera_offset.x,
            rect.y - camera_offset.y,
            rect.width,
            rect.height
        )
        pygame.draw.rect(surface, GRAY, screen_rect)

class TurretBullet:
    def __init__(self, x, y, angle):
        self.pos = Vector2(x, y)
        self.speed = 5
        self.angle = angle
        self.vel = Vector2(
            math.cos(math.radians(angle)) * self.speed,
            math.sin(math.radians(angle)) * self.speed
        )
        self.radius = 4
        self.lifetime = 200
        self.age = 0

    def update(self):
        self.pos = self.pos + self.vel
        self.age += 1

    def draw(self, surface, camera_offset):
        screen_x = self.pos.x - camera_offset.x
        screen_y = self.pos.y - camera_offset.y
        pygame.draw.circle(surface, RED, (int(screen_x), int(screen_y)), self.radius)

    def is_alive(self):
        return self.age < self.lifetime

YELLOW = (255, 255, 0)

class Game:
    def __init__(self):
        self.plane = Plane(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.bullets: List[Bullet] = []
        self.turrets: List[Turret] = []
        self.mountains: List[Mountain] = []
        self.turret_bullets: List[TurretBullet] = []
        self.score = 0
        self.camera_offset = Vector2(0, 0)
        self.spawn_counter = 0
        self.world_size = 5000

        # Generate initial world
        self.generate_mountains()
        self.generate_turrets()

    def generate_mountains(self):
        """Generate mountains with guaranteed paths"""
        self.mountains = []
        # Create a grid-based mountain generation that ensures paths
        grid_size = 200
        for x in range(0, self.world_size, grid_size):
            for y in range(0, self.world_size, grid_size):
                if random.random() < 0.3:  # 30% chance to spawn mountain
                    width = random.randint(80, 150)
                    height = random.randint(80, 150)
                    self.mountains.append(Mountain(x + random.randint(0, grid_size//2),
                                                   y + random.randint(0, grid_size//2),
                                                   width, height))

    def generate_turrets(self):
        """Generate turrets across the world"""
        self.turrets = []
        for _ in range(15):
            x = random.randint(100, self.world_size - 100)
            y = random.randint(100, self.world_size - 100)
            self.turrets.append(Turret(x, y))

    def update(self):
        keys = pygame.key.get_pressed()
        self.plane.update(keys)

        # Update camera to follow plane
        self.camera_offset.x = self.plane.pos.x - SCREEN_WIDTH // 3
        self.camera_offset.y = self.plane.pos.y - SCREEN_HEIGHT // 2

        # Clamp camera
        self.camera_offset.x = max(0, min(self.camera_offset.x, self.world_size - SCREEN_WIDTH))
        self.camera_offset.y = max(0, min(self.camera_offset.y, self.world_size - SCREEN_HEIGHT))

        # Update bullets
        for bullet in self.bullets[:]:
            bullet.update()
            if not bullet.is_alive():
                self.bullets.remove(bullet)

        # Update turret bullets
        for tbullet in self.turret_bullets[:]:
            tbullet.update()
            if not tbullet.is_alive():
                self.turret_bullets.remove(tbullet)

        # Update turrets
        for turret in self.turrets:
            turret.update(self.plane)
            if turret.should_shoot(self.plane):
                angle = turret.get_shoot_angle(self.plane)
                self.turret_bullets.append(TurretBullet(turret.pos.x, turret.pos.y, angle))
                turret.shoot()

        # Check bullet-turret collisions
        for bullet in self.bullets[:]:
            for turret in self.turrets[:]:
                if bullet.pos.distance_to(turret.pos) < bullet.radius + turret.size:
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)
                    if turret in self.turrets:
                        self.turrets.remove(turret)
                    self.score += 1
                    break

        # Check plane-turret collisions
        for turret in self.turrets[:]:
            if self.plane.pos.distance_to(turret.pos) < self.plane.size + turret.size:
                self.score -= 1
                self.turrets.remove(turret)

        # Check plane-mountain collisions
        plane_rect = pygame.Rect(self.plane.pos.x - self.plane.size,
                                 self.plane.pos.y - self.plane.size,
                                 self.plane.size * 2, self.plane.size * 2)
        for mountain in self.mountains:
            if plane_rect.colliderect(mountain.get_rect()):
                self.score -= 1
                # Move plane back
                self.plane.pos.x -= self.plane.vel.x * 5
                self.plane.pos.y -= self.plane.vel.y * 5

        # Check plane-turret bullet collisions
        for tbullet in self.turret_bullets[:]:
            if self.plane.pos.distance_to(tbullet.pos) < self.plane.size + tbullet.radius:
                self.score -= 1
                if tbullet in self.turret_bullets:
                    self.turret_bullets.remove(tbullet)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    # Shoot bullet
                    bullet = Bullet(self.plane.pos.x, self.plane.pos.y, self.plane.angle)
                    self.bullets.append(bullet)
        return True

    def draw(self):
        screen.fill(BLACK)

        # Draw mountains
        for mountain in self.mountains:
            mountain.draw(screen, self.camera_offset)

        # Draw turrets
        for turret in self.turrets:
            turret.draw(screen, self.camera_offset)

        # Draw bullets
        for bullet in self.bullets:
            bullet.draw(screen, self.camera_offset)

        # Draw turret bullets
        for tbullet in self.turret_bullets:
            tbullet.draw(screen, self.camera_offset)

        # Draw plane
        self.plane.draw(screen, self.camera_offset)

        # Draw score
        score_text = font.render(f"Score: {self.score}", True, WHITE)
        screen.blit(score_text, (10, 10))

        pygame.display.flip()

    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            clock.tick(60)

        pygame.quit()

if __name__ == "__main__":
    game = Game()
    game.run()
