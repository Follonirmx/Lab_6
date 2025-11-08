import pygame
import threading
import time
import random
import queue
import math
from datetime import datetime

# Inicializar Pygame
pygame.init()

# Constantes del juego
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

# Colores
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
BROWN = (139, 69, 19)
YELLOW = (255, 255, 0)
GOLD = (255, 215, 0)
ORANGE = (255, 165, 0)
PURPLE = (128, 0, 128)
CYAN = (0, 255, 255)

# Configuración de pantalla
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Mario Bros con Hilos - Sistemas Operativos")
clock = pygame.time.Clock()

# ===== SISTEMA DE HILOS Y SINCRONIZACIÓN =====
# Mutex para proteger recursos compartidos
player_mutex = threading.Lock()
enemy_mutex = threading.Lock()
coin_mutex = threading.Lock()
particle_mutex = threading.Lock()
animation_mutex = threading.Lock()
level_mutex = threading.Lock()

# Semáforo para controlar enemigos (se ajustará según dificultad)
enemy_semaphore = threading.Semaphore(3)

# Cola para comunicación entre hilos
event_queue = queue.Queue()

# Variables compartidas (sección crítica)
shared_player_position = [50, 500]
shared_player_velocity = [0, 0]
shared_player_score = 0
shared_player_lives = 3
shared_enemies = []
shared_coins = []
shared_platforms = []
shared_particles = []
shared_death_animations = []

# NUEVAS VARIABLES DE SISTEMA DE NIVELES
current_level = 1
current_difficulty = "FACIL"  # FACIL, MEDIO, DIFICIL
coins_for_next_level = 50
enemies_defeated = 0
level_start_time = 0

game_running = True
sentiment_analysis_active = True
in_menu = True
menu_selection = 0

# Configuración de dificultad
DIFFICULTY_SETTINGS = {
    "FACIL": {
        "enemy_speed_multiplier": 0.7,
        "enemy_spawn_rate": 3.0,
        "max_enemies": 2,
        "coin_spawn_rate": 1.5,
        "max_coins": 5,
        "player_speed": 5,
        "coins_per_level": 30,
        "starting_lives": 5
    },
    "MEDIO": {
        "enemy_speed_multiplier": 1.0,
        "enemy_spawn_rate": 2.0,
        "max_enemies": 3,
        "coin_spawn_rate": 2.0,
        "max_coins": 4,
        "player_speed": 5,
        "coins_per_level": 50,
        "starting_lives": 3
    },
    "DIFICIL": {
        "enemy_speed_multiplier": 1.5,
        "enemy_spawn_rate": 1.5,
        "max_enemies": 5,
        "coin_spawn_rate": 2.5,
        "max_coins": 3,
        "player_speed": 5,
        "coins_per_level": 70,
        "starting_lives": 3
    }
}

# ===== NUEVAS CLASES PARA EFECTOS =====
class Particle:
    """Partícula para efectos visuales"""
    def __init__(self, x, y, color, velocity_x=None, velocity_y=None):
        self.x = x
        self.y = y
        self.color = color
        self.size = random.randint(3, 8)
        self.lifetime = random.randint(30, 60)
        self.age = 0
        
        if velocity_x is None:
            self.velocity_x = random.uniform(-3, 3)
        else:
            self.velocity_x = velocity_x
            
        if velocity_y is None:
            self.velocity_y = random.uniform(-5, -2)
        else:
            self.velocity_y = velocity_y
            
        self.gravity = 0.2
        self.alpha = 255
    
    def update(self):
        self.x += self.velocity_x
        self.y += self.velocity_y
        self.velocity_y += self.gravity
        self.age += 1
        self.alpha = int(255 * (1 - self.age / self.lifetime))
        return self.age < self.lifetime
    
    def draw(self, surface):
        if self.alpha > 0:
            s = pygame.Surface((self.size * 2, self.size * 2))
            s.set_alpha(self.alpha)
            s.fill(BLACK)
            s.set_colorkey(BLACK)
            pygame.draw.circle(s, self.color, (self.size, self.size), self.size)
            surface.blit(s, (int(self.x - self.size), int(self.y - self.size)))

class DeathAnimation:
    """Animación de muerte de enemigo"""
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.frame = 0
        self.max_frames = 30
        self.pieces = []
        
        for _ in range(8):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2, 5)
            self.pieces.append({
                'x': x,
                'y': y,
                'vx': math.cos(angle) * speed,
                'vy': math.sin(angle) * speed - 3,
                'size': random.randint(5, 12),
                'rotation': random.uniform(0, 360)
            })
    
    def update(self):
        self.frame += 1
        for piece in self.pieces:
            piece['x'] += piece['vx']
            piece['y'] += piece['vy']
            piece['vy'] += 0.3
            piece['rotation'] += random.uniform(-10, 10)
            piece['size'] *= 0.95
        return self.frame < self.max_frames
    
    def draw(self, surface):
        alpha = int(255 * (1 - self.frame / self.max_frames))
        for piece in self.pieces:
            if piece['size'] > 1:
                s = pygame.Surface((int(piece['size']) * 2, int(piece['size']) * 2))
                s.set_alpha(alpha)
                s.fill(BLACK)
                s.set_colorkey(BLACK)
                rect_surface = pygame.Surface((int(piece['size']), int(piece['size'])))
                rect_surface.fill(self.color)
                rotated = pygame.transform.rotate(rect_surface, piece['rotation'])
                rect_rect = rotated.get_rect(center=(int(piece['size']), int(piece['size'])))
                s.blit(rotated, rect_rect)
                surface.blit(s, (int(piece['x'] - piece['size']), int(piece['y'] - piece['size'])))

def create_coin_particles(x, y):
    """Crear explosión de partículas doradas al recoger moneda"""
    particles = []
    num_particles = random.randint(15, 25)
    
    for i in range(num_particles):
        color = random.choice([GOLD, YELLOW, ORANGE, (255, 223, 0), (255, 200, 50)])
        angle = (2 * math.pi * i) / num_particles + random.uniform(-0.3, 0.3)
        speed = random.uniform(2, 5)
        vx = math.cos(angle) * speed
        vy = math.sin(angle) * speed - 2
        particles.append(Particle(x, y, color, vx, vy))
    
    for _ in range(5):
        particles.append(Particle(x, y, WHITE, 
                                 random.uniform(-2, 2), 
                                 random.uniform(-6, -3)))
    return particles

def create_level_up_particles(x, y):
    """Crear partículas especiales para subida de nivel"""
    particles = []
    for i in range(50):
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(3, 8)
        color = random.choice([CYAN, PURPLE, WHITE, GOLD, (255, 0, 255)])
        particles.append(Particle(x, y, color, 
                                 math.cos(angle) * speed,
                                 math.sin(angle) * speed - 5))
    return particles

# ===== CLASES DEL JUEGO =====
class Player:
    def __init__(self):
        self.width = 40
        self.height = 60
        self.color = RED
        self.jumping = False
        self.jump_count = 10
        self.velocity_y = 0
        self.gravity = 0.5
        self.on_ground = False
        
    def draw(self):
        with player_mutex:
            pygame.draw.rect(screen, self.color, 
                           (shared_player_position[0], shared_player_position[1], 
                            self.width, self.height))
            pygame.draw.circle(screen, WHITE, 
                             (int(shared_player_position[0] + 12), 
                              int(shared_player_position[1] + 20)), 5)
            pygame.draw.circle(screen, WHITE, 
                             (int(shared_player_position[0] + 28), 
                              int(shared_player_position[1] + 20)), 5)
            pygame.draw.circle(screen, BLACK, 
                             (int(shared_player_position[0] + 14), 
                              int(shared_player_position[1] + 20)), 3)
            pygame.draw.circle(screen, BLACK, 
                             (int(shared_player_position[0] + 30), 
                              int(shared_player_position[1] + 20)), 3)
    
    def update(self):
        with player_mutex:
            self.velocity_y += self.gravity
            shared_player_position[1] += self.velocity_y
            
            self.on_ground = False
            for platform in shared_platforms:
                if (shared_player_position[1] + self.height >= platform.y and 
                    shared_player_position[1] + self.height <= platform.y + 10 and
                    shared_player_position[0] + self.width > platform.x and 
                    shared_player_position[0] < platform.x + platform.width):
                    shared_player_position[1] = platform.y - self.height
                    self.velocity_y = 0
                    self.on_ground = True
            
            if shared_player_position[0] < 0:
                shared_player_position[0] = 0
            if shared_player_position[0] > SCREEN_WIDTH - self.width:
                shared_player_position[0] = SCREEN_WIDTH - self.width
            if shared_player_position[1] > SCREEN_HEIGHT - self.height:
                shared_player_position[1] = SCREEN_HEIGHT - self.height
                self.velocity_y = 0
                self.on_ground = True
    
    def jump(self):
        if self.on_ground:
            self.velocity_y = -12

class Enemy:
    def __init__(self, x, y, level=1):
        self.x = x
        self.y = y
        self.width = 40
        self.height = 40
        self.level = level
        
        # Color basado en nivel (más oscuro = más difícil)
        intensity = max(50, 255 - (level * 20))
        self.color = (0, intensity, 0)
        
        # Velocidad aumenta con nivel y dificultad
        settings = DIFFICULTY_SETTINGS[current_difficulty]
        base_speed = random.randint(1, 3)
        self.speed = int(base_speed * settings["enemy_speed_multiplier"] * (1 + level * 0.1))
        self.direction = random.choice([-1, 1])
        self.active = True
        self.bob_offset = random.uniform(0, math.pi * 2)
    
    def draw(self):
        if self.active:
            bob = math.sin(pygame.time.get_ticks() * 0.005 + self.bob_offset) * 3
            pygame.draw.rect(screen, self.color, 
                           (self.x, self.y + bob, self.width, self.height))
            pygame.draw.circle(screen, WHITE, 
                             (int(self.x + 12), int(self.y + 15 + bob)), 5)
            pygame.draw.circle(screen, WHITE, 
                             (int(self.x + 28), int(self.y + 15 + bob)), 5)
            pygame.draw.circle(screen, BLACK, 
                             (int(self.x + 12), int(self.y + 15 + bob)), 3)
            pygame.draw.circle(screen, BLACK, 
                             (int(self.x + 28), int(self.y + 15 + bob)), 3)
    
    def update(self):
        if not self.active:
            return
            
        self.x += self.speed * self.direction
        
        if self.x <= 0 or self.x >= SCREEN_WIDTH - self.width:
            self.direction *= -1
        
        with player_mutex:
            player_rect = pygame.Rect(shared_player_position[0], shared_player_position[1], 40, 60)
        enemy_rect = pygame.Rect(self.x, self.y, self.width, self.height)
        
        if player_rect.colliderect(enemy_rect):
            event_queue.put(("ENEMY_COLLISION", self))
            
    def deactivate(self):
        if self.active:
            self.active = False
            with animation_mutex:
                shared_death_animations.append(
                    DeathAnimation(self.x + self.width/2, self.y + self.height/2, self.color)
                )

class Coin:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = 20
        self.height = 20
        self.color = GOLD
        self.collected = False
        self.rotation = 0
        self.scale = 1.0
        self.pulse = random.uniform(0, math.pi * 2)
    
    def draw(self):
        if not self.collected:
            self.rotation += 3
            pulse = math.sin(pygame.time.get_ticks() * 0.005 + self.pulse) * 0.2 + 1
            radius = int((self.width // 2) * pulse)
            
            pygame.draw.circle(screen, YELLOW, 
                             (self.x + self.width//2, self.y + self.height//2), 
                             radius + 2, 2)
            pygame.draw.circle(screen, self.color, 
                             (self.x + self.width//2, self.y + self.height//2), 
                             radius)
            pygame.draw.circle(screen, WHITE, 
                             (self.x + self.width//2 - 3, self.y + self.height//2 - 3), 
                             radius // 3)
    
    def check_collision(self):
        if self.collected:
            return False
            
        with player_mutex:
            player_rect = pygame.Rect(shared_player_position[0], shared_player_position[1], 40, 60)
        coin_rect = pygame.Rect(self.x, self.y, self.width, self.height)
        
        if player_rect.colliderect(coin_rect):
            self.collected = True
            particles = create_coin_particles(self.x + self.width//2, self.y + self.height//2)
            with particle_mutex:
                shared_particles.extend(particles)
            return True
        return False

class Platform:
    def __init__(self, x, y, width):
        self.x = x
        self.y = y
        self.width = width
        self.height = 20
        self.color = BROWN
    
    def draw(self):
        pygame.draw.rect(screen, self.color, (self.x, self.y, self.width, self.height))
        pygame.draw.rect(screen, (180, 100, 40), (self.x, self.y, self.width, 5))

# ===== SISTEMA DE NIVELES =====
def check_level_up():
    """Verificar si se debe subir de nivel"""
    global current_level, coins_for_next_level, level_start_time
    
    with player_mutex:
        score = shared_player_score
    
    settings = DIFFICULTY_SETTINGS[current_difficulty]
    required_coins = settings["coins_per_level"] * current_level
    
    if score >= required_coins:
        with level_mutex:
            current_level += 1
            level_start_time = time.time()
        
        # Crear efecto visual de subida de nivel
        with particle_mutex:
            particles = create_level_up_particles(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
            shared_particles.extend(particles)
        
        # Bonificación de vida cada 3 niveles
        if current_level % 3 == 0:
            with player_mutex:
                shared_player_lives += 1
        
        event_queue.put(("LEVEL_UP", current_level))
        print(f"¡NIVEL {current_level} ALCANZADO!")
        return True
    return False

def level_monitor():
    """Hilo que monitorea el progreso de niveles"""
    while game_running:
        try:
            if not in_menu:
                check_level_up()
            time.sleep(0.5)
        except Exception as e:
            print(f"Error en hilo level_monitor: {e}")

# ===== HILOS DEL SISTEMA =====
def particle_manager():
    """Hilo que gestiona las partículas"""
    while game_running:
        try:
            with particle_mutex:
                shared_particles[:] = [p for p in shared_particles if p.update()]
            
            with animation_mutex:
                shared_death_animations[:] = [a for a in shared_death_animations if a.update()]
            
            time.sleep(0.016)
        except Exception as e:
            print(f"Error en hilo particle_manager: {e}")

def enemy_manager():
    """Hilo que gestiona la creación y eliminación de enemigos"""
    global shared_enemies
    
    while game_running:
        try:
            if in_menu:
                time.sleep(0.5)
                continue
            
            settings = DIFFICULTY_SETTINGS[current_difficulty]
            
            if enemy_semaphore.acquire(blocking=False):
                with enemy_mutex:
                    active_enemies = len([e for e in shared_enemies if e.active])
                    if active_enemies < settings["max_enemies"]:
                        new_enemy = Enemy(random.randint(50, SCREEN_WIDTH-50), 
                                         random.randint(100, SCREEN_HEIGHT-100),
                                         current_level)
                        shared_enemies.append(new_enemy)
                    else:
                        enemy_semaphore.release()
            
            with enemy_mutex:
                for enemy in shared_enemies[:]:
                    enemy.update()
                    if not enemy.active:
                        shared_enemies.remove(enemy)
                        enemy_semaphore.release()
            
            time.sleep(settings["enemy_spawn_rate"])
        except Exception as e:
            print(f"Error en hilo enemy_manager: {e}")

def coin_manager():
    """Hilo que gestiona la creación y colección de monedas"""
    global shared_coins, shared_player_score
    
    while game_running:
        try:
            if in_menu:
                time.sleep(0.5)
                continue
            
            settings = DIFFICULTY_SETTINGS[current_difficulty]
            
            with coin_mutex:
                active_coins = len([c for c in shared_coins if not c.collected])
                if active_coins < settings["max_coins"]:
                    new_coin = Coin(random.randint(50, SCREEN_WIDTH-50), 
                                   random.randint(50, SCREEN_HEIGHT-100))
                    shared_coins.append(new_coin)
                
                for coin in shared_coins:
                    if coin.check_collision():
                        with player_mutex:
                            # Bonus por nivel
                            shared_player_score += 10 * current_level
                        event_queue.put(("COIN_COLLECTED", coin))
            
            time.sleep(settings["coin_spawn_rate"])
        except Exception as e:
            print(f"Error en hilo coin_manager: {e}")

def sentiment_analyzer():
    """Hilo que simula análisis de sentimientos en tiempo real"""
    sentiment_words = {
        "positive": ["¡Genial!", "¡Excelente!", "¡Fantástico!", "¡Nivel Up!"],
        "negative": ["¡Cuidado!", "¡Peligro!", "¡Alerta!", "¡Atención!"],
        "neutral": ["Jugando...", "Continuando...", "Progresando..."]
    }
    
    while sentiment_analysis_active and game_running:
        try:
            if in_menu:
                time.sleep(1)
                continue
            
            with player_mutex:
                score = shared_player_score
                lives = shared_player_lives
            
            if score > 0 and score % 50 == 0:
                sentiment = random.choice(sentiment_words["positive"])
            elif lives < 2:
                sentiment = random.choice(sentiment_words["negative"])
            else:
                sentiment = random.choice(sentiment_words["neutral"])
            
            event_queue.put(("SENTIMENT_UPDATE", sentiment))
            time.sleep(3)
        except Exception as e:
            print(f"Error en hilo sentiment_analyzer: {e}")

def event_processor():
    """Hilo que procesa eventos de la cola"""
    global shared_player_lives, shared_player_score, enemies_defeated
    
    while game_running:
        try:
            if not event_queue.empty():
                event_type, data = event_queue.get()
                
                if event_type == "ENEMY_COLLISION":
                    with player_mutex:
                        shared_player_lives -= 1
                    data.deactivate()
                    enemies_defeated += 1
                    print(f"¡Colisión con enemigo! Vidas: {shared_player_lives}")
                
                elif event_type == "COIN_COLLECTED":
                    print(f"¡Moneda! Puntuación: {shared_player_score}")
                
                elif event_type == "LEVEL_UP":
                    print(f"¡SUBISTE AL NIVEL {data}!")
                
                elif event_type == "SENTIMENT_UPDATE":
                    print(f"Sentimiento: {data}")
            
            time.sleep(0.01)
        except Exception as e:
            print(f"Error en hilo event_processor: {e}")

# ===== MENÚ PRINCIPAL =====
def draw_menu():
    """Dibujar menú principal"""
    screen.fill(BLACK)
    
    title_font = pygame.font.SysFont('Arial', 56, bold=True)
    menu_font = pygame.font.SysFont('Arial', 32)
    info_font = pygame.font.SysFont('Arial', 20)
    
    # Título
    title = title_font.render("MARIO BROS - HILOS", True, RED)
    screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 80))
    
    # Opciones
    difficulties = ["FACIL", "MEDIO", "DIFICIL"]
    colors = [GREEN, YELLOW, RED]
    
    for i, (diff, color) in enumerate(zip(difficulties, colors)):
        if i == menu_selection:
            text = menu_font.render(f"> {diff} <", True, color)
        else:
            text = menu_font.render(diff, True, WHITE)
        screen.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, 250 + i * 60))
    
    # Información de dificultad seleccionada
    selected_diff = difficulties[menu_selection]
    settings = DIFFICULTY_SETTINGS[selected_diff]
    
    y_offset = 420
    info_texts = [
        f"Vidas Iniciales: {settings['starting_lives']}",
        f"Enemigos Máximos: {settings['max_enemies']}",
        f"Velocidad Enemigos: {settings['enemy_speed_multiplier']}x",
        f"Monedas por Nivel: {settings['coins_per_level']}"
    ]
    
    for i, text in enumerate(info_texts):
        info = info_font.render(text, True, CYAN)
        screen.blit(info, (SCREEN_WIDTH // 2 - info.get_width() // 2, y_offset + i * 25))
    
    # Instrucciones
    instructions = info_font.render("↑↓ Seleccionar | ENTER Jugar | ESC Salir", True, WHITE)
    screen.blit(instructions, (SCREEN_WIDTH // 2 - instructions.get_width() // 2, 550))
    
    pygame.display.flip()

def reset_game():
    """Resetear el juego para nueva partida"""
    global shared_player_score, shared_player_lives, current_level
    global shared_enemies, shared_coins, shared_particles, shared_death_animations
    global enemies_defeated, level_start_time, shared_player_position
    
    with player_mutex:
        shared_player_score = 0
        shared_player_lives = DIFFICULTY_SETTINGS[current_difficulty]["starting_lives"]
        shared_player_position = [50, 500]
    
    with enemy_mutex:
        shared_enemies.clear()
    
    with coin_mutex:
        shared_coins.clear()
    
    with particle_mutex:
        shared_particles.clear()
    
    with animation_mutex:
        shared_death_animations.clear()
    
    with level_mutex:
        current_level = 1
        enemies_defeated = 0
        level_start_time = time.time()

# ===== INICIALIZACIÓN DEL JUEGO =====
def initialize_game():
    global shared_platforms
    
    shared_platforms = [
        Platform(0, 550, 800),
        Platform(100, 450, 200),
        Platform(400, 350, 150),
        Platform(200, 250, 100),
        Platform(500, 200, 200)
    ]
    
    threading.Thread(target=enemy_manager, daemon=True).start()
    threading.Thread(target=coin_manager, daemon=True).start()
    threading.Thread(target=sentiment_analyzer, daemon=True).start()
    threading.Thread(target=event_processor, daemon=True).start()
    threading.Thread(target=particle_manager, daemon=True).start()
    threading.Thread(target=level_monitor, daemon=True).start()

# ===== BUCLE PRINCIPAL =====
def main():
    global game_running, sentiment_analysis_active, in_menu, menu_selection, current_difficulty
    
    initialize_game()
    player = None
    font = pygame.font.SysFont('Arial', 24)
    
    while game_running:
        if in_menu:
            # Menú principal
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    game_running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_UP:
                        menu_selection = (menu_selection - 1) % 3
                    elif event.key == pygame.K_DOWN:
                        menu_selection = (menu_selection + 1) % 3
                    elif event.key == pygame.K_RETURN:
                        difficulties = ["FACIL", "MEDIO", "DIFICIL"]
                        current_difficulty = difficulties[menu_selection]
                        reset_game()
                        player = Player()
                        in_menu = False
                    elif event.key == pygame.K_ESCAPE:
                        game_running = False
            
            draw_menu()
            clock.tick(FPS)
            continue
        
        # Juego activo
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                game_running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    player.jump()
                elif event.key == pygame.K_ESCAPE:
                    in_menu = True
        
        # Movimiento del jugador
        keys = pygame.key.get_pressed()
        settings = DIFFICULTY_SETTINGS[current_difficulty]
        with player_mutex:
            if keys[pygame.K_LEFT]:
                shared_player_position[0] -= settings["player_speed"]
            if keys[pygame.K_RIGHT]:
                shared_player_position[0] += settings["player_speed"]
        
        player.update()
        
        # Verificar fin del juego
        with player_mutex:
            if shared_player_lives <= 0:
                in_menu = True
        
        # Dibujar
        screen.fill(BLACK)
        
        for platform in shared_platforms:
            platform.draw()
        
        with animation_mutex:
            for animation in shared_death_animations:
                animation.draw(screen)
        
        with enemy_mutex:
            for enemy in shared_enemies:
                if enemy.active:
                    enemy.draw()
        
        with coin_mutex:
            for coin in shared_coins:
                coin.draw()
        
        with particle_mutex:
            for particle in shared_particles:
                particle.draw(screen)
        
        player.draw()
        
        # HUD
        with player_mutex:
            score_text = font.render(f"Puntos: {shared_player_score}", True, WHITE)
            lives_text = font.render(f"Vidas: {shared_player_lives}", True, RED)
        
        with level_mutex:
            level_text = font.render(f"NIVEL: {current_level}", True, GOLD)
            diff_text = font.render(f"Dificultad: {current_difficulty}", True, CYAN)
        
        # Calcular progreso al siguiente nivel
        settings = DIFFICULTY_SETTINGS[current_difficulty]
        required_coins = settings["coins_per_level"] * current_level
        progress = (shared_player_score / required_coins) * 100
        progress_text = font.render(f"Progreso: {int(progress)}%", True, GREEN)
        
        screen.blit(score_text, (10, 10))
        screen.blit(lives_text, (10, 40))
        screen.blit(level_text, (10, 70))
        screen.blit(diff_text, (10, 100))
        screen.blit(progress_text, (10, 130))
        
        # Barra de progreso visual
        bar_width = 200
        bar_height = 20
        bar_x = 10
        bar_y = 160
        
        # Fondo de la barra
        pygame.draw.rect(screen, WHITE, (bar_x, bar_y, bar_width, bar_height), 2)
        # Relleno de progreso
        fill_width = int((bar_width - 4) * (progress / 100))
        if fill_width > 0:
            pygame.draw.rect(screen, GREEN, (bar_x + 2, bar_y + 2, fill_width, bar_height - 4))
        
        # Información de enemigos y partículas
        with particle_mutex:
            particle_count = len(shared_particles)
        with animation_mutex:
            animation_count = len(shared_death_animations)
        with enemy_mutex:
            enemy_count = len([e for e in shared_enemies if e.active])
        
        thread_info = font.render(f"Hilos: {threading.active_count()}", True, WHITE)
        effects_info = font.render(f"Partículas: {particle_count} | Anims: {animation_count}", True, (150, 150, 255))
        enemy_info = font.render(f"Enemigos: {enemy_count}/{settings['max_enemies']}", True, (255, 150, 150))
        
        screen.blit(thread_info, (SCREEN_WIDTH - 150, 10))
        screen.blit(effects_info, (SCREEN_WIDTH - 400, 40))
        screen.blit(enemy_info, (SCREEN_WIDTH - 220, 70))
        
        # Tiempo de nivel
        level_time = int(time.time() - level_start_time)
        time_text = font.render(f"Tiempo: {level_time}s", True, YELLOW)
        screen.blit(time_text, (SCREEN_WIDTH - 150, 100))
        
        pygame.display.flip()
        clock.tick(FPS)
    
    sentiment_analysis_active = False
    
    # Pantalla de Game Over
    screen.fill(BLACK)
    game_over_font = pygame.font.SysFont('Arial', 56, bold=True)
    stats_font = pygame.font.SysFont('Arial', 28)
    
    game_over_text = game_over_font.render("GAME OVER", True, RED)
    
    with player_mutex:
        final_score = shared_player_score
    
    stats_texts = [
        f"Puntuación Final: {final_score}",
        f"Nivel Alcanzado: {current_level}",
        f"Dificultad: {current_difficulty}",
        f"Enemigos Derrotados: {enemies_defeated}",
        f"Tiempo Total: {int(time.time() - level_start_time)}s"
    ]
    
    screen.blit(game_over_text, (SCREEN_WIDTH//2 - game_over_text.get_width()//2, 150))
    
    for i, text in enumerate(stats_texts):
        stat_text = stats_font.render(text, True, WHITE)
        screen.blit(stat_text, (SCREEN_WIDTH//2 - stat_text.get_width()//2, 250 + i * 40))
    
    restart_text = stats_font.render("Presiona ESC para volver al menú", True, CYAN)
    screen.blit(restart_text, (SCREEN_WIDTH//2 - restart_text.get_width()//2, 480))
    
    pygame.display.flip()
    
    waiting = True
    while waiting and game_running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                game_running = False
                waiting = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    in_menu = True
                    waiting = False
        clock.tick(30)
    
    if in_menu and game_running:
        main()
    else:
        pygame.quit()

if __name__ == "__main__":
    main()