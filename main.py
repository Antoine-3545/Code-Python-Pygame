import pygame
import math
import sys
import random

# Initialisation
pygame.init()

# Constantes
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 700
GRID_SIZE = 20
FPS = 60
PIXELS_PER_METER = 100  # 100 pixels = 1 mètre

# Couleurs
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (200, 200, 200)
DIRTY = (180, 180, 180)
CLEAN = (220, 240, 255)
ROBOT_COLOR = (50, 150, 255)
BORDER_COLOR = (100, 100, 100)
TEXT_COLOR = (50, 50, 50)
GREEN = (0, 200, 0)
RED = (200, 0, 0)
ORANGE = (255, 165, 0)
BLUE = (70, 130, 255)
DARK_GRAY = (100, 100, 100)
YELLOW = (255, 255, 0)
PURPLE = (200, 0, 200)
CYAN = (0, 255, 255)
MAGENTA = (255, 0, 255)
LIME = (50, 255, 50)

# Couleurs des capteurs
SENSOR_TOP_COLOR = CYAN
SENSOR_BOTTOM_COLOR = MAGENTA
SENSOR_LEFT_COLOR = LIME
SENSOR_RIGHT_COLOR = ORANGE

class Button:
    def __init__(self, x, y, width, height, text, color):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.is_pressed = False
        self.enabled = True
        
    def draw(self, screen, font):
        color = self.color if self.enabled else DARK_GRAY
        pygame.draw.rect(screen, color, self.rect)
        pygame.draw.rect(screen, BLACK, self.rect, 2)
        
        text_surface = font.render(self.text, True, WHITE)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)
        
    def is_clicked(self, pos):
        return self.enabled and self.rect.collidepoint(pos)

class Robot:
    def __init__(self, x, y, glass_x, glass_y, glass_width, glass_height):
        self.glass_x = glass_x
        self.glass_y = glass_y
        self.glass_width = glass_width
        self.glass_height = glass_height
        
        # Position aléatoire initiale sur la vitre
        self.x = random.randint(glass_x + 20, glass_x + glass_width - 20)
        self.y = random.randint(glass_y + 20, glass_y + glass_height - 20)
        
        self.size = 12  # Taille du carré
        self.speed = 2
        self.going_right = True
        
        # Physique du mouvement
        self.velocity_x = 0
        self.velocity_y = 0
        self.acceleration = 0.3
        self.deceleration = 0.2
        self.max_speed = 2.5
        self.changing_line = False
        self.target_y = 0
        
        # États du robot
        self.is_running = False
        self.is_paused = False
        
        # Phases d'opération
        self.phase = "idle"  # idle, moving_up, moving_left, measuring_width, measuring_height, 
                             # returning_to_ref_up, returning_to_ref_left, cleaning, 
                             # returning_home_up, returning_home_left
        self.reference_point = None
        self.measured_width = 0
        self.measured_height = 0
        self.surface_area = 0
        
        self.start_x = self.x
        self.start_y = self.y
        
        # Capteurs (distances en pixels)
        self.sensor_front = 0
        self.sensor_left = 0
        self.sensor_right = 0
        self.sensor_bottom = 0
        self.sensor_top = 0
        self.edge_detected = False
        
        # Clignotement des capteurs
        self.blink_sensor_top = 0
        self.blink_sensor_bottom = 0
        self.blink_sensor_left = 0
        self.blink_sensor_right = 0
        self.blink_counter = 0  # Pour gérer le timing du clignotement
        
        # Statistiques
        self.total_distance = 0
        self.cleaning_time = 0
        
    def update_sensors(self):
        # Capteur gauche
        self.sensor_left = self.x - self.glass_x
        
        # Capteur droit
        self.sensor_right = (self.glass_x + self.glass_width) - self.x
        
        # Capteur bas
        self.sensor_bottom = (self.glass_y + self.glass_height) - self.y
        
        # Capteur haut
        self.sensor_top = self.y - self.glass_y
        
        # Détection de bord avec activation du clignotement (12px au lieu de 5px)
        if self.sensor_top <= 12 and self.blink_sensor_top == 0:
            self.blink_sensor_top = 3  # 3 clignotements
        if self.sensor_bottom <= 12 and self.blink_sensor_bottom == 0:
            self.blink_sensor_bottom = 3
        if self.sensor_left <= 12 and self.blink_sensor_left == 0:
            self.blink_sensor_left = 3
        if self.sensor_right <= 12 and self.blink_sensor_right == 0:
            self.blink_sensor_right = 3
        
        # Mise à jour du compteur de clignotement
        self.blink_counter += 1
        if self.blink_counter >= 10:  # Change d'état tous les 10 frames
            self.blink_counter = 0
            if self.blink_sensor_top > 0:
                self.blink_sensor_top -= 0.5
            if self.blink_sensor_bottom > 0:
                self.blink_sensor_bottom -= 0.5
            if self.blink_sensor_left > 0:
                self.blink_sensor_left -= 0.5
            if self.blink_sensor_right > 0:
                self.blink_sensor_right -= 0.5
        
        # Détection de bord générale
        self.edge_detected = (self.sensor_bottom < 20 or 
                             self.sensor_left < 20 or 
                             self.sensor_right < 20 or
                             self.sensor_top < 20)
        
    def update(self, grid):
        if not self.is_running or self.is_paused:
            return
            
        # Mise à jour des capteurs
        self.update_sensors()
        
        # Machine à états pour les différentes phases
        if self.phase == "moving_up":
            self.move_up_phase()
        elif self.phase == "moving_left":
            self.move_left_phase()
        elif self.phase == "measuring_width":
            self.measure_width_phase()
        elif self.phase == "measuring_height":
            self.measure_height_phase()
        elif self.phase == "returning_to_ref_up":
            self.return_to_ref_up_phase()
        elif self.phase == "returning_to_ref_left":
            self.return_to_ref_left_phase()
        elif self.phase == "cleaning":
            self.cleaning_phase(grid)
        elif self.phase == "returning_home_up":
            self.return_home_up_phase()
        elif self.phase == "returning_home_left":
            self.return_home_left_phase()
        
        # Distance parcourue basée sur la vitesse réelle
        distance_frame = math.sqrt(self.velocity_x**2 + self.velocity_y**2)
        self.total_distance += distance_frame / 10
        self.cleaning_time += 1/FPS
    
    def move_up_phase(self):
        # Monte jusqu'au montant du haut avec physique
        target_vy = -self.max_speed
        
        if self.sensor_top > self.size + 1:
            # Accélération vers le haut
            if self.velocity_y > target_vy:
                self.velocity_y -= self.acceleration
            self.velocity_x *= (1 - self.deceleration)  # Friction sur x
        else:
            # Décélération pour s'arrêter
            self.velocity_y *= (1 - self.deceleration)
            if abs(self.velocity_y) < 0.1:
                self.y = self.glass_y + self.size
                self.velocity_y = 0
                self.velocity_x = 0
                self.phase = "moving_left"
                return
        
        self.x += self.velocity_x
        self.y += self.velocity_y
    
    def move_left_phase(self):
        # Va à gauche jusqu'au montant avec physique
        target_vx = -self.max_speed
        
        if self.sensor_left > self.size + 1:
            # Accélération vers la gauche
            if self.velocity_x > target_vx:
                self.velocity_x -= self.acceleration
            self.velocity_y *= (1 - self.deceleration)  # Friction sur y
        else:
            # Décélération pour s'arrêter
            self.velocity_x *= (1 - self.deceleration)
            if abs(self.velocity_x) < 0.1:
                self.x = self.glass_x + self.size
                self.velocity_x = 0
                self.velocity_y = 0
                self.reference_point = (self.x, self.y)
                self.phase = "measuring_width"
                return
        
        self.x += self.velocity_x
        self.y += self.velocity_y
    
    def measure_width_phase(self):
        # Va à droite pour mesurer la largeur avec physique
        target_vx = self.max_speed
        
        if self.sensor_right > self.size + 1:
            # Accélération vers la droite
            if self.velocity_x < target_vx:
                self.velocity_x += self.acceleration
            self.velocity_y *= (1 - self.deceleration)
        else:
            # Décélération pour s'arrêter
            self.velocity_x *= (1 - self.deceleration)
            if abs(self.velocity_x) < 0.1:
                self.x = self.glass_x + self.glass_width - self.size
                self.velocity_x = 0
                self.velocity_y = 0
                self.measured_width = self.glass_width / PIXELS_PER_METER
                self.phase = "measuring_height"
                return
        
        self.x += self.velocity_x
        self.y += self.velocity_y
    
    def measure_height_phase(self):
        # Descend pour mesurer la hauteur avec physique
        target_vy = self.max_speed
        
        if self.sensor_bottom > self.size + 1:
            # Accélération vers le bas
            if self.velocity_y < target_vy:
                self.velocity_y += self.acceleration
            self.velocity_x *= (1 - self.deceleration)
        else:
            # Décélération pour s'arrêter
            self.velocity_y *= (1 - self.deceleration)
            if abs(self.velocity_y) < 0.1:
                self.y = self.glass_y + self.glass_height - self.size
                self.velocity_x = 0
                self.velocity_y = 0
                self.measured_height = self.glass_height / PIXELS_PER_METER
                self.surface_area = self.measured_width * self.measured_height
                self.phase = "returning_to_ref_up"
                return
        
        self.x += self.velocity_x
        self.y += self.velocity_y
    
    def return_to_ref_up_phase(self):
        # Monte vers le haut pour retourner au point de référence avec physique
        target_vy = -self.max_speed
        
        if self.sensor_top > self.size + 1:
            if self.velocity_y > target_vy:
                self.velocity_y -= self.acceleration
            self.velocity_x *= (1 - self.deceleration)
        else:
            self.velocity_y *= (1 - self.deceleration)
            if abs(self.velocity_y) < 0.1:
                self.y = self.glass_y + self.size
                self.velocity_y = 0
                self.velocity_x = 0
                self.phase = "returning_to_ref_left"
                return
        
        self.x += self.velocity_x
        self.y += self.velocity_y
    
    def return_to_ref_left_phase(self):
        # Va à gauche pour atteindre le point de référence avec physique
        target_vx = -self.max_speed
        
        if self.sensor_left > self.size + 1:
            if self.velocity_x > target_vx:
                self.velocity_x -= self.acceleration
            self.velocity_y *= (1 - self.deceleration)
        else:
            self.velocity_x *= (1 - self.deceleration)
            if abs(self.velocity_x) < 0.1:
                self.x = self.glass_x + self.size
                self.velocity_x = 0
                self.velocity_y = 0
                self.going_right = True
                self.changing_line = False
                self.target_y = 0
                self.phase = "cleaning"
                return
        
        self.x += self.velocity_x
        self.y += self.velocity_y
    
    def cleaning_phase(self, grid):
        # Nettoyage terminé, retour au point de référence
        if grid.get_progress() >= 100:
            self.phase = "returning_home_up"
            return
        
        # Si on est en train de changer de ligne, on ne fait que descendre
        if self.changing_line:
            # Arrêter tout mouvement horizontal
            self.velocity_x = 0
            
            # Continue de descendre vers la ligne suivante
            if self.y < self.target_y - 0.5:
                if self.velocity_y < self.max_speed:
                    self.velocity_y += self.acceleration * 0.5
            else:
                # Arrivé à la ligne suivante - aligner parfaitement sur la grille
                self.y = self.target_y
                self.velocity_y = 0
                self.velocity_x = 0
                self.changing_line = False
            
            # Application des vitesses
            self.y += self.velocity_y
            return
        
        # Mouvement horizontal normal
        if self.going_right:
            target_vx = self.max_speed
            # Accélération vers la droite
            if self.velocity_x < target_vx:
                self.velocity_x += self.acceleration
            self.velocity_y = 0  # Pas de mouvement vertical pendant le nettoyage horizontal
            
            # Changement de ligne - vérification avec marge
            if self.x >= self.glass_x + self.glass_width - self.size - 1:
                self.x = self.glass_x + self.glass_width - self.size
                self.going_right = False
                self.changing_line = True
                self.velocity_x = 0  # Arrêt complet horizontal
                # Descendre exactement de GRID_SIZE pour s'aligner sur la grille
                self.target_y = self.y + GRID_SIZE
                if self.target_y > self.glass_y + self.glass_height - self.size:
                    self.target_y = self.glass_y + self.glass_height - self.size
                
        else:
            target_vx = -self.max_speed
            # Accélération vers la gauche
            if self.velocity_x > target_vx:
                self.velocity_x -= self.acceleration
            self.velocity_y = 0  # Pas de mouvement vertical pendant le nettoyage horizontal
            
            # Changement de ligne - vérification avec marge
            if self.x <= self.glass_x + self.size + 1:
                self.x = self.glass_x + self.size
                self.going_right = True
                self.changing_line = True
                self.velocity_x = 0  # Arrêt complet horizontal
                # Descendre exactement de GRID_SIZE pour s'aligner sur la grille
                self.target_y = self.y + GRID_SIZE
                if self.target_y > self.glass_y + self.glass_height - self.size:
                    self.target_y = self.glass_y + self.glass_height - self.size
        
        # Application des vitesses
        self.x += self.velocity_x
        
        # Limites strictes pour éviter les dépassements
        if self.x < self.glass_x + self.size:
            self.x = self.glass_x + self.size
        if self.x > self.glass_x + self.glass_width - self.size:
            self.x = self.glass_x + self.glass_width - self.size
        
        # Limites
        if self.y >= self.glass_y + self.glass_height - self.size:
            self.y = self.glass_y + self.glass_height - self.size
            self.velocity_y = 0
    
    def return_home_up_phase(self):
        # Monte vers le haut pour retourner au point de référence avec physique
        target_vy = -self.max_speed
        
        if self.sensor_top > self.size + 1:
            if self.velocity_y > target_vy:
                self.velocity_y -= self.acceleration
            self.velocity_x *= (1 - self.deceleration)
        else:
            self.velocity_y *= (1 - self.deceleration)
            if abs(self.velocity_y) < 0.1:
                self.y = self.glass_y + self.size
                self.velocity_y = 0
                self.velocity_x = 0
                self.phase = "returning_home_left"
                return
        
        self.x += self.velocity_x
        self.y += self.velocity_y
    
    def return_home_left_phase(self):
        # Va à gauche pour atteindre le point de référence (fin de mission) avec physique
        target_vx = -self.max_speed
        
        if self.sensor_left > self.size + 1:
            if self.velocity_x > target_vx:
                self.velocity_x -= self.acceleration
            self.velocity_y *= (1 - self.deceleration)
        else:
            self.velocity_x *= (1 - self.deceleration)
            if abs(self.velocity_x) < 0.1:
                self.x = self.glass_x + self.size
                self.velocity_x = 0
                self.velocity_y = 0
                self.is_running = False
                self.phase = "idle"
                return
        
        self.x += self.velocity_x
        self.y += self.velocity_y
    
    def draw(self, screen):
        # Couleur selon la phase
        if self.phase in ["moving_up", "moving_left"]:
            color = YELLOW
        elif self.phase in ["measuring_width", "measuring_height"]:
            color = PURPLE
        elif self.phase in ["returning_to_ref_up", "returning_to_ref_left"]:
            color = BLUE
        elif self.phase == "cleaning":
            color = ROBOT_COLOR
        elif self.phase in ["returning_home_up", "returning_home_left"]:
            color = ORANGE
        else:
            color = ROBOT_COLOR
            
        # Corps du robot (CARRÉ au lieu de cercle)
        robot_rect = pygame.Rect(int(self.x - self.size), int(self.y - self.size), 
                                 self.size * 2, self.size * 2)
        pygame.draw.rect(screen, color, robot_rect)
        pygame.draw.rect(screen, BLACK, robot_rect, 2)  # Bordure noire
        
        # Petit cercle central pour montrer le centre
        pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), 3)
        
        # CAPTEURS - Points colorés sur le robot
        sensor_radius = 5
        sensor_offset = self.size + 3
        
        # Capteur HAUT (CYAN) - clignote si bord détecté
        should_show_top = self.blink_sensor_top == 0 or (self.blink_sensor_top > 0 and int(self.blink_sensor_top * 2) % 2 == 0)
        if should_show_top:
            pygame.draw.circle(screen, SENSOR_TOP_COLOR, (int(self.x), int(self.y - sensor_offset)), sensor_radius)
        
        # Capteur BAS (MAGENTA) - clignote si bord détecté
        should_show_bottom = self.blink_sensor_bottom == 0 or (self.blink_sensor_bottom > 0 and int(self.blink_sensor_bottom * 2) % 2 == 0)
        if should_show_bottom:
            pygame.draw.circle(screen, SENSOR_BOTTOM_COLOR, (int(self.x), int(self.y + sensor_offset)), sensor_radius)
        
        # Capteur GAUCHE (VERT LIME) - clignote si bord détecté
        should_show_left = self.blink_sensor_left == 0 or (self.blink_sensor_left > 0 and int(self.blink_sensor_left * 2) % 2 == 0)
        if should_show_left:
            pygame.draw.circle(screen, SENSOR_LEFT_COLOR, (int(self.x - sensor_offset), int(self.y)), sensor_radius)
        
        # Capteur DROIT (ORANGE) - clignote si bord détecté
        should_show_right = self.blink_sensor_right == 0 or (self.blink_sensor_right > 0 and int(self.blink_sensor_right * 2) % 2 == 0)
        if should_show_right:
            pygame.draw.circle(screen, SENSOR_RIGHT_COLOR, (int(self.x + sensor_offset), int(self.y)), sensor_radius)
        
        # Marqueur du point de départ (vert - position aléatoire initiale)
        pygame.draw.circle(screen, GREEN, (int(self.start_x), int(self.start_y)), 8, 2)
        pygame.draw.line(screen, GREEN, (self.start_x - 5, self.start_y), (self.start_x + 5, self.start_y), 2)
        pygame.draw.line(screen, GREEN, (self.start_x, self.start_y - 5), (self.start_x, self.start_y + 5), 2)
        
        # Marqueur du point de référence (bleu - haut-gauche)
        if self.reference_point:
            pygame.draw.circle(screen, BLUE, (int(self.reference_point[0]), int(self.reference_point[1])), 10, 3)
            pygame.draw.rect(screen, BLUE, (self.reference_point[0] - 7, self.reference_point[1] - 7, 14, 14), 3)
    
    def start(self):
        if self.phase == "idle":
            self.is_running = True
            self.is_paused = False
            self.phase = "moving_up"
    
    def stop(self):
        self.is_running = False
        self.is_paused = False
    
    def pause(self):
        if self.is_running:
            self.is_paused = not self.is_paused
    
    def reset(self):
        self.x = random.randint(self.glass_x + 20, self.glass_x + self.glass_width - 20)
        self.y = random.randint(self.glass_y + 20, self.glass_y + self.glass_height - 20)
        self.going_right = True
        self.is_running = False
        self.is_paused = False
        self.total_distance = 0
        self.cleaning_time = 0
        self.start_x = self.x
        self.start_y = self.y
        self.phase = "idle"
        self.reference_point = None
        self.measured_width = 0
        self.measured_height = 0
        self.surface_area = 0
        self.blink_sensor_top = 0
        self.blink_sensor_bottom = 0
        self.blink_sensor_left = 0
        self.blink_sensor_right = 0
        self.blink_counter = 0
        self.velocity_x = 0
        self.velocity_y = 0
        self.changing_line = False
        self.target_y = 0

class Grid:
    def __init__(self, glass_x, glass_y, glass_width, glass_height):
        self.glass_x = glass_x
        self.glass_y = glass_y
        self.glass_width = glass_width
        self.glass_height = glass_height
        self.cols = glass_width // GRID_SIZE
        self.rows = glass_height // GRID_SIZE
        self.cells = [[False for _ in range(self.cols)] for _ in range(self.rows)]
    
    def mark_clean(self, robot_x, robot_y):
        col = int((robot_x - self.glass_x) / GRID_SIZE)
        row = int((robot_y - self.glass_y) / GRID_SIZE)
        if 0 <= col < self.cols and 0 <= row < self.rows:
            self.cells[row][col] = True
    
    def get_progress(self):
        total = self.cols * self.rows
        cleaned = sum(sum(row) for row in self.cells)
        return (cleaned / total) * 100
    
    def draw(self, screen):
        for row in range(self.rows):
            for col in range(self.cols):
                x = self.glass_x + col * GRID_SIZE
                y = self.glass_y + row * GRID_SIZE
                color = CLEAN if self.cells[row][col] else DIRTY
                pygame.draw.rect(screen, color, (x, y, GRID_SIZE, GRID_SIZE))
                pygame.draw.rect(screen, GRAY, (x, y, GRID_SIZE, GRID_SIZE), 1)
    
    def reset(self):
        self.cells = [[False for _ in range(self.cols)] for _ in range(self.rows)]

def draw_sensor_panel(screen, robot, font, small_font):
    panel_x = 920
    panel_y = 100
    
    # Titre
    title = font.render("CAPTEURS", True, TEXT_COLOR)
    screen.blit(title, (panel_x, panel_y))
    
    y_offset = panel_y + 40
    
    # Légende des capteurs avec couleurs
    legend_title = small_font.render("Légende:", True, TEXT_COLOR)
    screen.blit(legend_title, (panel_x, y_offset))
    y_offset += 25
    
    sensors_legend = [
        ("Haut", SENSOR_TOP_COLOR),
        ("Bas", SENSOR_BOTTOM_COLOR),
        ("Gauche", SENSOR_LEFT_COLOR),
        ("Droit", SENSOR_RIGHT_COLOR)
    ]
    
    for label, color in sensors_legend:
        # Point coloré
        pygame.draw.circle(screen, color, (panel_x + 5, y_offset + 7), 5)
        # Texte
        legend_text = small_font.render(f"  {label}", True, TEXT_COLOR)
        screen.blit(legend_text, (panel_x + 15, y_offset))
        y_offset += 22
    
    y_offset += 10
    
    # Capteurs de distance
    sensors = [
        ("Distance Haut:", f"{int(robot.sensor_top)}px", SENSOR_TOP_COLOR),
        ("Distance Bas:", f"{int(robot.sensor_bottom)}px", SENSOR_BOTTOM_COLOR),
        ("Distance Gauche:", f"{int(robot.sensor_left)}px", SENSOR_LEFT_COLOR),
        ("Distance Droite:", f"{int(robot.sensor_right)}px", SENSOR_RIGHT_COLOR)
    ]
    
    for label, value, color in sensors:
        label_text = small_font.render(label, True, TEXT_COLOR)
        screen.blit(label_text, (panel_x, y_offset))
        value_text = small_font.render(value, True, color)
        screen.blit(value_text, (panel_x + 150, y_offset))
        y_offset += 25
    
    y_offset += 15
    
    # Mesures de la vitre
    if robot.surface_area > 0:
        width_text = small_font.render(f"Largeur: {robot.measured_width:.2f}m", True, PURPLE)
        screen.blit(width_text, (panel_x, y_offset))
        y_offset += 25
        
        height_text = small_font.render(f"Hauteur: {robot.measured_height:.2f}m", True, PURPLE)
        screen.blit(height_text, (panel_x, y_offset))
        y_offset += 25
        
        surface_text = small_font.render(f"Surface: {robot.surface_area:.2f}m²", True, PURPLE)
        screen.blit(surface_text, (panel_x, y_offset))
        y_offset += 30
    
    # Distance totale
    dist_text = small_font.render(f"Distance: {robot.total_distance:.1f}m", True, TEXT_COLOR)
    screen.blit(dist_text, (panel_x, y_offset))
    y_offset += 25
    
    # Temps
    time_text = small_font.render(f"Temps: {int(robot.cleaning_time)}s", True, TEXT_COLOR)
    screen.blit(time_text, (panel_x, y_offset))

def draw_status_panel(screen, robot, grid, font, small_font):
    panel_x = 30
    panel_y = 450
    
    # Titre
    title = font.render("ÉTAT", True, TEXT_COLOR)
    screen.blit(title, (panel_x, panel_y))
    
    y_offset = panel_y + 40
    
    # Phase actuelle
    phase_names = {
        "idle": "INACTIF",
        "moving_up": "MONTÉE INITIALE",
        "moving_left": "VERS GAUCHE",
        "measuring_width": "MESURE LARGEUR",
        "measuring_height": "MESURE HAUTEUR",
        "returning_to_ref_up": "RETOUR HAUT",
        "returning_to_ref_left": "RETOUR GAUCHE",
        "cleaning": "NETTOYAGE",
        "returning_home_up": "RETOUR HAUT FINAL",
        "returning_home_left": "RETOUR GAUCHE FINAL"
    }
    phase_text = small_font.render(f"Phase: {phase_names.get(robot.phase, robot.phase)}", True, TEXT_COLOR)
    screen.blit(phase_text, (panel_x, y_offset))
    y_offset += 35
    
    # Progression nettoyage
    if robot.phase == "cleaning" or robot.phase in ["returning_home_up", "returning_home_left"]:
        progress = grid.get_progress()
        prog_text = small_font.render("Nettoyage:", True, TEXT_COLOR)
        screen.blit(prog_text, (panel_x, y_offset))
        bar_width = 150
        bar_height = 15
        pygame.draw.rect(screen, GRAY, (panel_x, y_offset + 20, bar_width, bar_height), 2)
        pygame.draw.rect(screen, BLUE, 
                        (panel_x, y_offset + 20, int(bar_width * progress / 100), bar_height))
        prog_val = small_font.render(f"{progress:.1f}%", True, TEXT_COLOR)
        screen.blit(prog_val, (panel_x + bar_width + 10, y_offset + 20))

def main():
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Simulateur Robot Laveur de Vitre - Adaptatif")
    clock = pygame.time.Clock()
    
    font = pygame.font.Font(None, 28)
    small_font = pygame.font.Font(None, 20)
    button_font = pygame.font.Font(None, 22)
    
    # Différents formats de vitres
    glass_formats = [
        {"name": "Standard", "x": 300, "y": 100, "width": 600, "height": 500},
        {"name": "Carrée", "x": 350, "y": 150, "width": 400, "height": 400},
        {"name": "Panoramique", "x": 250, "y": 200, "width": 700, "height": 300},
        {"name": "Haute", "x": 450, "y": 50, "width": 300, "height": 600}
    ]
    current_format = 0
    
    glass = glass_formats[current_format]
    grid = Grid(glass["x"], glass["y"], glass["width"], glass["height"])
    robot = Robot(glass["x"], glass["y"], glass["x"], glass["y"], glass["width"], glass["height"])
    
    # Boutons de contrôle
    buttons = {
        "start": Button(30, 150, 100, 40, "START", GREEN),
        "stop": Button(140, 150, 100, 40, "STOP", RED),
        "pause": Button(30, 200, 100, 40, "PAUSE", ORANGE),
        "reset": Button(140, 200, 100, 40, "RESET", BLUE),
        "format": Button(30, 250, 210, 40, "CHANGER FORMAT", DARK_GRAY)
    }
    
    running = True
    
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                pos = pygame.mouse.get_pos()
                
                if buttons["start"].is_clicked(pos):
                    robot.start()
                elif buttons["stop"].is_clicked(pos):
                    robot.stop()
                elif buttons["pause"].is_clicked(pos):
                    robot.pause()
                elif buttons["reset"].is_clicked(pos):
                    robot.reset()
                    grid.reset()
                elif buttons["format"].is_clicked(pos):
                    current_format = (current_format + 1) % len(glass_formats)
                    glass = glass_formats[current_format]
                    grid = Grid(glass["x"], glass["y"], glass["width"], glass["height"])
                    robot = Robot(glass["x"], glass["y"], glass["x"], glass["y"], 
                                glass["width"], glass["height"])
        
        # Mise à jour
        robot.update(grid)
        if robot.phase == "cleaning":
            grid.mark_clean(robot.x, robot.y)
        
        # Dessin
        screen.fill(WHITE)
        
        # Titre principal
        title = font.render("SIMULATEUR ROBOT LAVEUR DE VITRE ADAPTATIF", True, TEXT_COLOR)
        screen.blit(title, (WINDOW_WIDTH // 2 - title.get_width() // 2, 20))
        
        # Panel de contrôle
        control_title = font.render("CONTRÔLES", True, TEXT_COLOR)
        screen.blit(control_title, (30, 100))
        
        for button in buttons.values():
            button.draw(screen, button_font)
        
        # Format actuel
        format_text = small_font.render(f"Format: {glass['name']}", True, TEXT_COLOR)
        screen.blit(format_text, (30, 310))
        
        # Statut robot
        y_offset = 340
        if robot.is_running and not robot.is_paused:
            status = "EN MARCHE"
            status_color = GREEN
        elif robot.is_paused:
            status = "PAUSE"
            status_color = ORANGE
        else:
            status = "ARRÊTÉ"
            status_color = RED
            
        status_text = small_font.render(f"Statut: {status}", True, status_color)
        screen.blit(status_text, (30, y_offset))
        
        # Bordure de la vitre
        pygame.draw.rect(screen, BORDER_COLOR, 
                        (glass["x"] - 5, glass["y"] - 5, glass["width"] + 10, glass["height"] + 10), 5)
        
        # Grille
        grid.draw(screen)
        
        # Robot
        robot.draw(screen)
        
        # Panels de sortie
        draw_sensor_panel(screen, robot, font, small_font)
        draw_status_panel(screen, robot, grid, font, small_font)
        
        pygame.display.flip()
        clock.tick(FPS)
    
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()