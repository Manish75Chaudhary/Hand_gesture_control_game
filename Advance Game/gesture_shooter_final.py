import cv2
import mediapipe as mp
import pygame
import sys
import time
import random

# ================== INIT ==================
pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 900, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Gesture Shooter Arena")
clock = pygame.time.Clock()

WHITE = (245, 245, 245)
RED = (255, 255, 0)

# -------- BACKGROUND IMAGE --------
background = pygame.image.load("assets/background.png").convert()
background = pygame.transform.scale(background, (WIDTH, HEIGHT))

# ================== SOUNDS ==================
shoot_sfx = pygame.mixer.Sound("sounds/shoot.wav")
hit_sfx = pygame.mixer.Sound("sounds/hit.wav")
explode_sfx = pygame.mixer.Sound("sounds/explode.wav")

shoot_sfx.set_volume(0.5)
hit_sfx.set_volume(0.6)
explode_sfx.set_volume(0.7)

# ================== SCREEN SHAKE ==================
shake_duration = 0
shake_intensity = 5

# ================== GESTURE ENGINE ==================
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
mp_draw = mp.solutions.drawing_utils
cap = cv2.VideoCapture(0)

GESTURE_HOLD = 0.35
last_gesture = "NONE"
gesture_start = None
confirmed = "NONE"

def count_fingers(h):
    tips = [4, 8, 12, 16, 20]
    pips = [3, 6, 10, 14, 18]
    fingers = []
    fingers.append(1 if h.landmark[tips[0]].x > h.landmark[pips[0]].x else 0)
    for i in range(1, 5):
        fingers.append(1 if h.landmark[tips[i]].y < h.landmark[pips[i]].y else 0)
    return fingers.count(1)

def detect(fc):
    if fc == 1: return "MOVE"
    if fc == 2: return "STRAFE"
    if fc == 0: return "SHOOT"
    if fc == 5:return "MOVE_BACKWARD"
    return "NONE"

# ================== SPRITE CLASS ==================
class Sprite:
    def __init__(self, path, w, h):
        self.image = pygame.image.load(path).convert_alpha()
        self.image = pygame.transform.scale(self.image, (w, h))
    def draw(self, x, y, ox, oy):
        screen.blit(self.image, (x + ox, y + oy))

# ================== LOAD SPRITES ==================
PLAYER_W, PLAYER_H = 80, 94
ENEMY_W, ENEMY_H = 45, 43

player = Sprite("assets/player_move.png", PLAYER_W, PLAYER_H)
enemy_sprite = Sprite("assets/enemy_move.png", ENEMY_W, ENEMY_H)

player_x, player_y = WIDTH // 2, HEIGHT - 100
player_health = 5
PLAYER_SPEED = 8

# ================== BULLETS ==================
bullets = []
BULLET_SPEED = 23
SHOOT_COOLDOWN = 0.1
last_shot = 0

# ================== ENEMIES ==================
enemies = []
ENEMY_SPEED = 2
SPAWN_DELAY = 1.2
last_spawn = time.time()

score = 0
font = pygame.font.Font(None, 32)
strafe_dir = 1

# ================== MAIN LOOP ==================
while True:
    # -------- CAMERA --------
    ret, frame = cap.read()
    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    res = hands.process(rgb)

    raw = "NONE"
    if res.multi_hand_landmarks:
        for h in res.multi_hand_landmarks:
            raw = detect(count_fingers(h))
            mp_draw.draw_landmarks(frame, h, mp_hands.HAND_CONNECTIONS)

    now = time.time()
    if raw == last_gesture:
        if gesture_start and now - gesture_start >= GESTURE_HOLD:
            confirmed = raw
    else:
        last_gesture = raw
        gesture_start = now
        confirmed = "NONE"

    # -------- EVENTS --------
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            pygame.quit()
            cap.release()
            sys.exit()

    # -------- MOVEMENT --------
    if confirmed == "MOVE":
        player_y -= PLAYER_SPEED
    elif confirmed == "MOVE_BACKWARD":
        player_y += PLAYER_SPEED
    elif confirmed == "STRAFE":
        player_x += PLAYER_SPEED * strafe_dir
        if player_x <= 0 or player_x >= WIDTH - PLAYER_W:
            strafe_dir *= -1

    # -------- SHOOT --------
    if confirmed == "SHOOT" and time.time() - last_shot >= SHOOT_COOLDOWN:
        bullets.append(pygame.Rect(player_x + PLAYER_W // 2 - 4, player_y, 8, 16))
        shoot_sfx.play()
        last_shot = time.time()

    # -------- BULLETS --------
    for b in bullets[:]:
        b.y -= BULLET_SPEED
        if b.y < 0:
            bullets.remove(b)

    # -------- ENEMY SPAWN --------
    if time.time() - last_spawn >= SPAWN_DELAY:
        enemies.append(pygame.Rect(random.randint(0, WIDTH - ENEMY_W), -ENEMY_H, ENEMY_W, ENEMY_H))
        last_spawn = time.time()

    # -------- ENEMY MOVE --------
    for en in enemies[:]:
        en.y += ENEMY_SPEED
        if en.y > HEIGHT:
            enemies.remove(en)

    # -------- COLLISIONS --------
    for en in enemies[:]:
        for b in bullets[:]:
            if en.colliderect(b):
                enemies.remove(en)
                bullets.remove(b)
                score += 1
                hit_sfx.play()
                explode_sfx.play()
                shake_duration = 10
                break

        if pygame.Rect(player_x, player_y, PLAYER_W, PLAYER_H).colliderect(en):
            enemies.remove(en)
            player_health -= 1
            shake_duration = 15

    if player_health <= 0:
        break

    # -------- SCREEN SHAKE --------
    ox = oy = 0
    if shake_duration > 0:
        ox = random.randint(-shake_intensity, shake_intensity)
        oy = random.randint(-shake_intensity, shake_intensity)
        shake_duration -= 1

        
    # -------- DRAW --------
    screen.blit(background, (0, 0))
    player.draw(player_x, player_y, ox, oy)

    if player_health >= 4:
        health_color = (0, 255, 0)
    elif player_health == 3:
        health_color = (255, 255, 0)
    else:
        health_color = (255, 60, 60)
        
    for b in bullets:
        pygame.draw.rect(screen, RED, b.move(ox, oy))
    for en in enemies:
        enemy_sprite.draw(en.x, en.y, ox, oy)

    screen.blit(font.render(f"Score: {score}", True, (255, 255, 255)), (10, 10))
    screen.blit(font.render(f"Health: {player_health}", True, health_color), (10, 40))


    pygame.display.update()
    clock.tick(60)
    cv2.imshow("Gesture Input", frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

pygame.quit()
cap.release()
cv2.destroyAllWindows()
