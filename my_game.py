import pygame
import random

# 1. Initialize Pygame and set up the clock
pygame.init()
clock = pygame.time.Clock()

# 2. Screen Setup
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Dodge the Rocks!")

# 3. Colors
SKY_BLUE = (135, 206, 235)
GRAY = (128, 128, 128)
DARK_GRAY = (100, 100, 100)
PLAYER_BLUE = (0, 0, 255)

# 4. Player Setup (No images needed)
player_width = 60
player_height = 30
player_speed = 7
# Create a rectangle for the player's position and collision
player_rect = pygame.Rect(SCREEN_WIDTH / 2, SCREEN_HEIGHT - 60, player_width, player_height)

# 5. Obstacle Setup
obstacle_speed = 6
obstacle_radius = 20 # Rocks will be circles
obstacle_spawn_rate = 40
obstacles = [] # A list to hold all the rock rectangles

# A function to draw our car using shapes
def draw_player(surface, rect):
    # Body of the car
    pygame.draw.rect(surface, PLAYER_BLUE, rect)
    # Cabin of the car
    cabin_rect = pygame.Rect(rect.x + 15, rect.y - 10, 30, 15)
    pygame.draw.rect(surface, PLAYER_BLUE, cabin_rect)

# 6. The Game Loop
running = True
frame_count = 0
while running:
    # Event Handling
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Player Movement
    keys = pygame.key.get_pressed()
    if keys[pygame.K_LEFT]:
        player_rect.x -= player_speed
    if keys[pygame.K_RIGHT]:
        player_rect.x += player_speed

    # Keep player on the screen
    if player_rect.left < 0:
        player_rect.left = 0
    if player_rect.right > SCREEN_WIDTH:
        player_rect.right = SCREEN_WIDTH

    # Spawn new obstacles
    frame_count += 1
    if frame_count % obstacle_spawn_rate == 0:
        random_x = random.randint(obstacle_radius, SCREEN_WIDTH - obstacle_radius)
        new_rock = pygame.Rect(random_x, -30, obstacle_radius * 2, obstacle_radius * 2)
        obstacles.append(new_rock)

    # Move existing obstacles
    for rock_rect in obstacles[:]:
        rock_rect.y += obstacle_speed
        if rock_rect.top > SCREEN_HEIGHT:
            obstacles.remove(rock_rect)

    # Collision Detection
    for rock_rect in obstacles:
        if player_rect.colliderect(rock_rect):
            print("CRASH! Game Over.")
            running = False

    # --- Drawing ---
    screen.fill(DARK_GRAY) # The road
    draw_player(screen, player_rect) # Draw our new car
    for rock_rect in obstacles:
        # Draw a circle inside the rock's rectangle
        pygame.draw.circle(screen, GRAY, rock_rect.center, obstacle_radius)

    # Update the display
    pygame.display.flip()

    # Limit the frame rate
    clock.tick(60)

# 7. Quit Pygame
pygame.quit()