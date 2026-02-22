import pygame
import random
import sys
import os
import wave
import struct
import math

# Initialize pygame
pygame.init()
try:
    pygame.mixer.init()
except Exception:
    pass


# --- Sound Generation ---
SOUNDS = []
MELODY_SOUNDS = []
melody_pos = 0

def generate_tone(path, freq, duration=0.12, volume=0.5, sr=44100):
    n_samples = int(sr * duration)
    amplitude = int(32767 * volume)
    wav_file = wave.open(path, 'w')
    nchannels = 2
    sampwidth = 2
    framerate = sr
    nframes = n_samples
    comptype = 'NONE'
    compname = 'not compressed'
    wav_file.setparams((nchannels, sampwidth, framerate, nframes, comptype, compname))

    for i in range(n_samples):
        t = float(i) / sr
        sample = amplitude * math.sin(2 * math.pi * freq * t)
        packed = struct.pack('<h', int(sample))
        # stereo: write same sample twice
        wav_file.writeframes(packed + packed)

    wav_file.close()


# Create simple tones if sounds folder missing
sounds_dir = os.path.join(os.path.dirname(__file__), 'sounds')
if not os.path.exists(sounds_dir):
    os.makedirs(sounds_dir, exist_ok=True)

# Build a simple Indian-scale (Sa Re Ga Ma Pa Dha Ni Sa) across one octave
indian_freqs = [261.63, 293.66, 329.63, 349.23, 392.00, 440.00, 493.88, 523.25]
for i, f in enumerate(indian_freqs):
    fname = os.path.join(sounds_dir, f'tone{i}.wav')
    if not os.path.exists(fname):
        generate_tone(fname, f, duration=0.12, volume=0.5)
    try:
        sound = pygame.mixer.Sound(fname)
        SOUNDS.append(sound)
        MELODY_SOUNDS.append(sound)
    except Exception:
        # mixer may not be available in some environments
        pass

# A short original melody inspired by Indian scales (indices into MELODY_SOUNDS)
# This is an original sequence, not a copy of any copyrighted song.
MELODY = [0, 2, 4, 5, 4, 2, 0, 3, 5, 7, 5, 4]

# --- Constants & Settings ---
WIDTH, HEIGHT = 400, 600
FPS = 60

# Aesthetic Pastel Color Palette
BG_COLOR = (194, 232, 255)      # Soft Sky Blue
BIRD_COLOR = (255, 183, 178)    # Pastel Pink
PIPE_COLOR = (181, 234, 215)    # Mint Green
GROUND_COLOR = (226, 240, 203)  # Soft Beige/Green
TEXT_COLOR = (100, 100, 100)    # Soft Gray for text
OUTLINE_COLOR = (255, 255, 255) # White outlines for that modern vector feel
MADE_BY_COLOR = (150, 120, 200) # Pastel lavender for the signature

# Game Mechanics (Tuned for smoothness)
GRAVITY = 0.45
FLAP_STRENGTH = -7.5
PIPE_SPEED = 4.5
PIPE_WIDTH = 65
PIPE_GAP = 160

# Setup Display
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Aesthetic Flappy Bird")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Trebuchet MS", 36, bold=True)
small_font = pygame.font.SysFont("Trebuchet MS", 24)

# --- Classes ---
class Bird:
    def __init__(self):
        self.x = 70
        self.y = HEIGHT // 2
        self.velocity = 0
        self.radius = 16

    def flap(self):
        self.velocity = FLAP_STRENGTH
        # Play the next note in the melody if available
        global melody_pos
        try:
            if MELODY_SOUNDS and MELODY:
                idx = MELODY[melody_pos % len(MELODY)]
                MELODY_SOUNDS[idx].play()
                melody_pos += 1
        except Exception:
            # Fall back to a random sound if something goes wrong
            try:
                if SOUNDS:
                    random.choice(SOUNDS).play()
            except Exception:
                pass

    def update(self):
        self.velocity += GRAVITY
        self.y += self.velocity

    def draw(self, surface):
        # Draw the bird as a circle with a clean white outline
        pygame.draw.circle(surface, OUTLINE_COLOR, (int(self.x), int(self.y)), self.radius + 3)
        pygame.draw.circle(surface, BIRD_COLOR, (int(self.x), int(self.y)), self.radius)
        
        # Draw a cute minimalist eye
        pygame.draw.circle(surface, (100, 100, 100), (int(self.x) + 6, int(self.y) - 4), 3)

    def get_rect(self):
        # Create a bounding box slightly smaller than the visual radius to make collisions feel fairer
        hitbox = self.radius - 2
        return pygame.Rect(self.x - hitbox, self.y - hitbox, hitbox * 2, hitbox * 2)

class Pipe:
    def __init__(self):
        self.x = WIDTH
        self.bottom_pipe_y = random.randint(PIPE_GAP + 60, HEIGHT - 60)
        self.top_pipe_y = self.bottom_pipe_y - PIPE_GAP
        self.passed = False

    def update(self):
        self.x -= PIPE_SPEED

    def draw(self, surface):
        # Top Pipe
        top_rect = pygame.Rect(self.x, 0, PIPE_WIDTH, self.top_pipe_y)
        pygame.draw.rect(surface, OUTLINE_COLOR, top_rect, border_radius=8)
        pygame.draw.rect(surface, PIPE_COLOR, top_rect.inflate(-6, -6), border_radius=6)
        
        # Bottom Pipe
        bottom_rect = pygame.Rect(self.x, self.bottom_pipe_y, PIPE_WIDTH, HEIGHT - self.bottom_pipe_y)
        pygame.draw.rect(surface, OUTLINE_COLOR, bottom_rect, border_radius=8)
        pygame.draw.rect(surface, PIPE_COLOR, bottom_rect.inflate(-6, -6), border_radius=6)

    def get_rects(self):
        top_rect = pygame.Rect(self.x, 0, PIPE_WIDTH, self.top_pipe_y)
        bottom_rect = pygame.Rect(self.x, self.bottom_pipe_y, PIPE_WIDTH, HEIGHT - self.bottom_pipe_y)
        return top_rect, bottom_rect

# --- Main Game Loop ---
def main():
    bird = Bird()
    pipes = []
    score = 0
    game_active = False
    
    # Custom event to trigger new pipes
    SPAWN_PIPE = pygame.USEREVENT
    pygame.time.set_timer(SPAWN_PIPE, 1300)

    while True:
        # Event Handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
                
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    if game_active:
                        bird.flap()
                    else:
                        # Reset Game
                        game_active = True
                        bird = Bird()
                        bird.flap()
                        pipes.clear()
                        score = 0
            
            if event.type == pygame.MOUSEBUTTONDOWN:
                # Left mouse click also makes the bird flap / starts the game
                if event.button == 1:
                    if game_active:
                        bird.flap()
                    else:
                        game_active = True
                        bird = Bird()
                        bird.flap()
                        pipes.clear()
                        score = 0
            
            if event.type == SPAWN_PIPE and game_active:
                pipes.append(Pipe())

        # Game Logic
        if game_active:
            bird.update()
            
            # Update pipes and check score
            for pipe in pipes:
                pipe.update()
                
                # Check if bird passed the pipe
                if pipe.x + PIPE_WIDTH < bird.x and not pipe.passed:
                    score += 1
                    pipe.passed = True
            
            # Remove pipes that are completely off-screen to save memory
            pipes = [pipe for pipe in pipes if pipe.x + PIPE_WIDTH > 0]
            
            # Collision Detection
            bird_rect = bird.get_rect()
            
            # Hit Ground or Ceiling
            if bird.y + bird.radius >= HEIGHT or bird.y - bird.radius <= 0:
                game_active = False
                
            # Hit Pipes
            for pipe in pipes:
                top_rect, bottom_rect = pipe.get_rects()
                if bird_rect.colliderect(top_rect) or bird_rect.colliderect(bottom_rect):
                    game_active = False

        # --- Drawing (Aesthetics) ---
        screen.fill(BG_COLOR)
        
        # Draw Pipes
        for pipe in pipes:
            pipe.draw(screen)
            
        # Draw Decorative Ground
        pygame.draw.rect(screen, GROUND_COLOR, (0, HEIGHT - 20, WIDTH, 20))
        # Persistent signature at the bottom
        try:
            made_surf = small_font.render("made by kanha", True, MADE_BY_COLOR)
            made_rect = made_surf.get_rect(center=(WIDTH/2, HEIGHT - 10))
            screen.blit(made_surf, made_rect)
        except Exception:
            pass
            
        # Draw Bird
        bird.draw(screen)
        
        # Draw UI
        if game_active:
            score_surface = font.render(str(score), True, TEXT_COLOR)
            score_rect = score_surface.get_rect(center=(WIDTH/2, 60))
            screen.blit(score_surface, score_rect)
        else:
            # Game Over / Start Screen Menu
            title_surf = font.render("Aesthetic Bird", True, TEXT_COLOR)
            title_rect = title_surf.get_rect(center=(WIDTH/2, HEIGHT/2 - 60))
            screen.blit(title_surf, title_rect)
            
            sub_surf = small_font.render("Press SPACE or Click to Fly", True, TEXT_COLOR)
            sub_rect = sub_surf.get_rect(center=(WIDTH/2, HEIGHT/2 + 5))
            screen.blit(sub_surf, sub_rect)
            
            if score > 0:
                score_surf = small_font.render(f"Final Score: {score}", True, TEXT_COLOR)
                score_rect = score_surf.get_rect(center=(WIDTH/2, HEIGHT/2 + 50))
                screen.blit(score_surf, score_rect)

        # Update Display and maintain frame rate
        pygame.display.update()
        clock.tick(FPS)

if __name__ == "__main__":
    main()