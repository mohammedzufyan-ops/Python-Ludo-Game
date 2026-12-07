import math
import random
import sys
from dataclasses import dataclass
from typing import Optional

import pygame

# Royal Ludo: an original Python/Pygame implementation inspired by the classic Ludo layout.
# Board orientation and control panel follow the user's supplied project-report screenshots.

pygame.init()
pygame.display.set_caption("Royal Ludo | Python Edition")
WIDTH, HEIGHT = 800, 1000
# Full-screen display: Pygame scales the 800x1000 game canvas to fit the laptop screen.
# Press ESC to exit the game.
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN | pygame.SCALED)
clock = pygame.time.Clock()

# ---------- Theme ----------
BG = (244, 247, 251)
NAVY = (25, 37, 57)
INK = (39, 49, 67)
MUTED = (105, 119, 140)
LINE = (211, 219, 230)
WHITE = (255, 255, 255)
PALE = (247, 249, 252)
COLORS = {
    "Red": (224, 38, 43),
    "Green": (18, 163, 79),
    "Blue": (35, 99, 224),
    "Yellow": (245, 190, 0),
}
DARK_COLORS = {
    "Red": (157, 24, 31), "Green": (7, 116, 53),
    "Blue": (20, 66, 165), "Yellow": (167, 119, 0)
}
ORDER = ["Red", "Green", "Blue", "Yellow"]

FONT = pygame.font.SysFont("segoeui", 16)
SMALL = pygame.font.SysFont("segoeui", 13)
TINY = pygame.font.SysFont("segoeui", 11)
MED = pygame.font.SysFont("segoeui", 20, bold=True)
BOLD = pygame.font.SysFont("segoeui", 25, bold=True)
TITLE = pygame.font.SysFont("segoeui", 28, bold=True)

# ---------- Board geometry ----------
CELL = 45
BOARD_X, BOARD_Y = 25, 28
BOARD_SIZE = CELL * 15
BOARD_RECT = pygame.Rect(BOARD_X, BOARD_Y, BOARD_SIZE, BOARD_SIZE)
PANEL = pygame.Rect(25, 720, 750, 255)

# Track coordinates are (row, column), ordered clockwise around the outer circuit.
TRACK = [
    (1,6),(0,6),(0,7),(0,8),(1,8),(2,8),
    (3,8),(4,8),(5,8),(6,9),(6,10),(6,11),
    (6,12),(6,13),(6,14),(7,14),(8,14),(8,13),
    (8,12),(8,11),(8,10),(8,9),(9,8),(10,8),
    (11,8),(12,8),(13,8),(14,8),(14,7),(14,6),
    (13,6),(12,6),(11,6),(10,6),(9,6),(8,5),
    (8,4),(8,3),(8,2),(8,1),(8,0),(7,0),
    (6,0),(6,1),(6,2),(6,3),(6,4),(6,5),
    (5,6),(4,6),(3,6),(2,6)
]
START = {"Red": 0, "Blue": 39, "Yellow": 26, "Green": 13}
HOME_LANES = {
    "Red": [(7,c) for c in range(1,6)],
    "Green": [(r,7) for r in range(1,6)],
    "Blue": [(r,7) for r in range(13,8,-1)],
    "Yellow": [(7,c) for c in range(13,8,-1)],
}
YARDS = {
    "Red": [(1,1),(1,4),(4,1),(4,4)],
    "Green": [(1,10),(1,13),(4,10),(4,13)],
    "Blue": [(10,1),(10,4),(13,1),(13,4)],
    "Yellow": [(10,10),(10,13),(13,10),(13,13)],
}
SAFE = {(6,2),(8,1),(12,6),(13,8),(8,12),(6,13),(2,8),(1,6)}
SAFE_TRACK_INDICES = {TRACK.index(p) for p in SAFE}
DIE_PIPS = {
    1: [(1,1)],
    2: [(0,0),(2,2)],
    3: [(0,0),(1,1),(2,2)],
    4: [(0,0),(0,2),(2,0),(2,2)],
    5: [(0,0),(0,2),(1,1),(2,0),(2,2)],
    6: [(0,0),(0,2),(1,0),(1,2),(2,0),(2,2)],
}

@dataclass
class Token:
    color: str
    number: int
    progress: int = -1  # -1 yard, 0..51 outer track, 52..56 home lane, 57 finished

    @property
    def finished(self):
        return self.progress == 57

class LudoGame:
    def __init__(self):
        self.mode = "4 Players"
        self.players = ORDER[:]
        self.turn = 0
        self.tokens = {c: [Token(c, i) for i in range(4)] for c in ORDER}
        self.die = None
        self.rolled = False
        self.legal = []
        self.message = "Choose a mode, then roll the dice."
        self.winner = None
        self.last_capture = False
        self.ai_wait = 0
        self.rolls_in_turn = 0
        self.consecutive_sixes = 0

    @property
    def current(self):
        return self.players[self.turn]

    @property
    def is_ai_turn(self):
        return self.mode == "vs Computer" and self.current == "Green"

    def setup(self, mode):
        self.mode = mode
        if mode == "2 Players":
            self.players = ["Red", "Yellow"]
        elif mode == "3 Players":
            self.players = ["Red", "Green", "Yellow"]
        elif mode == "vs Computer":
            self.players = ["Red", "Green"]
        else:
            self.players = ORDER[:]
        self.turn = 0
        self.tokens = {c: [Token(c, i) for i in range(4)] for c in ORDER}
        self.die = None
        self.rolled = False
        self.legal = []
        self.winner = None
        self.last_capture = False
        self.ai_wait = 0
        self.rolls_in_turn = 0
        self.consecutive_sixes = 0
        self.message = f"{mode} selected. Red plays first."

    def movable(self, token, value):
        if token.finished:
            return False
        if token.progress == -1:
            return value == 6
        return token.progress + value <= 57

    def roll(self):
        if self.winner or self.rolled or self.is_ai_turn:
            return
        self._roll_for_current()

    def _roll_for_current(self):
        self.die = random.randint(1, 6)
        self.consecutive_sixes = self.consecutive_sixes + 1 if self.die == 6 else 0
        if self.consecutive_sixes == 3:
            lost_player = self.current
            self.pass_turn()
            self.message = f"{lost_player} rolled three consecutive sixes. Turn lost."
            return
        self.rolled = True
        self.rolls_in_turn += 1
        self.legal = [t for t in self.tokens[self.current] if self.movable(t, self.die)]
        if not self.legal:
            self.message = f"{self.current}: no legal move. Turn passed."
            self.ai_wait = 0.65
        else:
            self.message = f"{self.current} rolled {self.die}. Select a glowing token."
            if self.is_ai_turn:
                self.ai_wait = 0.7

    def select_token_at(self, point):
        if not self.rolled or self.winner or self.is_ai_turn:
            return
        for token in self.legal:
            if token_rect(token).inflate(16,16).collidepoint(point):
                self.move(token)
                return

    def move(self, token):
        if token not in self.legal or self.die is None:
            return
        color = token.color
        value = self.die
        captured = False
        if token.progress == -1:
            token.progress = 0
        else:
            token.progress += value

        # Capture opponents on the shared clockwise outer track, never on safe squares.
        if 0 <= token.progress <= 51:
            landing_idx = (START[color] + token.progress) % 52
            if landing_idx not in SAFE_TRACK_INDICES:
                for other_color in self.players:
                    if other_color == color:
                        continue
                    for enemy in self.tokens[other_color]:
                        if 0 <= enemy.progress <= 51:
                            enemy_idx = (START[other_color] + enemy.progress) % 52
                            if enemy_idx == landing_idx:
                                enemy.progress = -1
                                captured = True

        if all(t.finished for t in self.tokens[color]):
            self.winner = color
            self.message = f"{color} wins! All four tokens reached home."
            self.rolled = False
            self.legal = []
            return

        extra = value == 6 or captured
        self.last_capture = captured
        self.die = None
        self.rolled = False
        self.legal = []
        if extra:
            if captured:
                self.message = f"{color} captured a token! Roll again."
            else:
                self.message = f"{color} rolled a six! Roll again."
        else:
            self.turn = (self.turn + 1) % len(self.players)
            self.rolls_in_turn = 0
            self.consecutive_sixes = 0
            self.message = f"{self.current}'s turn. Roll the dice."
            if self.is_ai_turn:
                self.ai_wait = 0.7

    def pass_turn(self):
        self.die = None
        self.rolled = False
        self.legal = []
        self.turn = (self.turn + 1) % len(self.players)
        self.rolls_in_turn = 0
        self.consecutive_sixes = 0
        self.message = f"{self.current}'s turn. Roll the dice."
        if self.is_ai_turn:
            self.ai_wait = 0.7

    def update(self, dt):
        if self.winner:
            return
        if self.rolled and not self.legal and self.ai_wait > 0:
            self.ai_wait -= dt
            if self.ai_wait <= 0:
                self.pass_turn()
            return
        if self.is_ai_turn:
            self.ai_wait -= dt
            if self.ai_wait <= 0:
                if not self.rolled:
                    self._roll_for_ai()
                elif self.legal:
                    chosen = self.choose_ai_move()
                    self.move(chosen)
                    if self.is_ai_turn:
                        self.ai_wait = 0.8

    def _roll_for_ai(self):
        self.die = random.randint(1,6)
        self.consecutive_sixes = self.consecutive_sixes + 1 if self.die == 6 else 0
        if self.consecutive_sixes == 3:
            self.pass_turn()
            self.message = "Computer rolled three consecutive sixes. Turn lost."
            return
        self.rolled = True
        self.rolls_in_turn += 1
        self.legal = [t for t in self.tokens[self.current] if self.movable(t,self.die)]
        if not self.legal:
            self.message = "Computer has no legal move."
            self.ai_wait = 0.6
        else:
            self.message = f"Computer rolled {self.die}."
            self.ai_wait = 0.65

    def choose_ai_move(self):
        # Simple strategy: finish > capture > leave yard > advance, with safe-square preference.
        def score(t):
            old = t.progress
            new = 0 if old == -1 else old + self.die
            s = 0
            if new == 57: s += 10000
            if old == -1: s += 250
            if 0 <= new <= 51:
                idx = (START[t.color] + new) % 52
                if idx not in SAFE_TRACK_INDICES:
                    for c in self.players:
                        if c != t.color:
                            for e in self.tokens[c]:
                                if 0 <= e.progress <= 51 and (START[c]+e.progress)%52 == idx:
                                    s += 3000
                if idx in SAFE_TRACK_INDICES: s += 120
            s += new * 3
            return s + random.random()
        return max(self.legal, key=score)

game = LudoGame()

def cell_center(row, col):
    return (BOARD_X + col*CELL + CELL//2, BOARD_Y + row*CELL + CELL//2)

def token_center(token):
    if token.progress == -1:
        return cell_center(*YARDS[token.color][token.number])
    if token.progress == 57:
        # Finished tokens are arranged in a compact center cluster.
        offsets = {"Red":(-10,-10),"Green":(10,-10),"Blue":(-10,10),"Yellow":(10,10)}
        x,y = cell_center(7,7)
        ox,oy = offsets[token.color]
        return (x+ox+(token.number%2)*4, y+oy+(token.number//2)*4)
    if token.progress >= 52:
        return cell_center(*HOME_LANES[token.color][token.progress-52])
    idx = (START[token.color] + token.progress) % 52
    return cell_center(*TRACK[idx])

def token_rect(token):
    x,y = token_center(token)
    return pygame.Rect(x-17,y-17,34,34)

def draw_text(text, pos, font=FONT, color=INK, center=False):
    surf = font.render(str(text), True, color)
    rect = surf.get_rect()
    if center:
        rect.center = pos
    else:
        rect.topleft = pos
    screen.blit(surf, rect)
    return rect

def rounded(surface, rect, color, radius=10, border=None, width=1):
    pygame.draw.rect(surface, color, rect, border_radius=radius)
    if border:
        pygame.draw.rect(surface, border, rect, width, border_radius=radius)

def draw_yard(color, r, c):
    x,y = BOARD_X+c*CELL, BOARD_Y+r*CELL
    zone = pygame.Rect(x,y,CELL*6,CELL*6)
    pygame.draw.rect(screen, COLORS[color], zone)
    inner = zone.inflate(-CELL*1.15, -CELL*1.15)
    rounded(screen, inner, WHITE, 3, (25,31,42), 2)
    # subtle yard title
    draw_text(color.upper(), (inner.centerx, inner.top+17), TINY, DARK_COLORS[color], True)
    # token sockets
    for rr,cc in YARDS[color]:
        cx,cy = cell_center(rr,cc)
        pygame.draw.circle(screen,(238,241,246),(cx,cy),17)
        pygame.draw.circle(screen,(207,214,224),(cx,cy),17,1)

def draw_board():
    # board shadow and frame
    shadow = BOARD_RECT.move(0,5)
    rounded(screen, shadow, (220,226,235), 8)
    rounded(screen, BOARD_RECT, WHITE, 5, (37,45,58), 2)
    draw_yard("Red",0,0)
    draw_yard("Green",0,9)
    draw_yard("Blue",9,0)
    draw_yard("Yellow",9,9)

    # track cells
    for idx,(r,c) in enumerate(TRACK):
        rect = pygame.Rect(BOARD_X+c*CELL, BOARD_Y+r*CELL, CELL, CELL)
        fill = (255,255,255)
        if (r,c) in SAFE: fill = (244,247,251)
        pygame.draw.rect(screen,fill,rect)
        pygame.draw.rect(screen,(48,55,66),rect,1)
        if idx in START.values():
            col = next(k for k,v in START.items() if v == idx)
            pygame.draw.rect(screen,COLORS[col],rect.inflate(-2,-2))
            pygame.draw.circle(screen,WHITE,rect.center,5)
        elif (r,c) in SAFE:
            # star-like safe marker
            pygame.draw.circle(screen,(119,132,151),rect.center,8,2)
            pygame.draw.circle(screen,(119,132,151),rect.center,2)

    # home lanes
    for color, lane in HOME_LANES.items():
        for r,c in lane:
            rect = pygame.Rect(BOARD_X+c*CELL,BOARD_Y+r*CELL,CELL,CELL)
            pygame.draw.rect(screen,COLORS[color],rect)
            pygame.draw.rect(screen,(255,255,255),rect,1)

    # center finish diamond
    x0,y0 = BOARD_X+6*CELL, BOARD_Y+6*CELL
    cx,cy = cell_center(7,7)
    center = pygame.Rect(x0,y0,CELL*3,CELL*3)
    pygame.draw.rect(screen,WHITE,center)
    # triangles meet at the center; corners are in each player's direction
    top=(cx, y0); right=(x0+CELL*3,cy); bottom=(cx,y0+CELL*3); left=(x0,cy)
    pygame.draw.polygon(screen,COLORS["Green"],[top,right,(cx,cy)])
    pygame.draw.polygon(screen,COLORS["Yellow"],[right,bottom,(cx,cy)])
    pygame.draw.polygon(screen,COLORS["Blue"],[bottom,left,(cx,cy)])
    pygame.draw.polygon(screen,COLORS["Red"],[left,top,(cx,cy)])
    pygame.draw.polygon(screen,(255,255,255),[top,right,bottom,left],2)

def draw_token(token, highlight=False):
    x,y = token_center(token)
    color = COLORS[token.color]
    if highlight:
        pygame.draw.circle(screen,(255,221,93),(x,y),22,4)
        pygame.draw.circle(screen,(255,255,255),(x,y),19,2)
    # drop shadow and glossy token
    pygame.draw.circle(screen,(25,31,42),(x+2,y+3),16)
    pygame.draw.circle(screen,(255,255,255),(x,y),16)
    pygame.draw.circle(screen,color,(x,y),13)
    pygame.draw.circle(screen,tuple(min(255,v+42) for v in color),(x-4,y-5),5)
    pygame.draw.circle(screen,DARK_COLORS[token.color],(x,y),13,1)
    label = SMALL.render(str(token.number+1),True,WHITE)
    screen.blit(label,label.get_rect(center=(x,y+1)))

def draw_dice(rect, value):
    rounded(screen,rect,WHITE,13,(31,43,62),3)
    if value is None:
        draw_text("?",rect.center, BOLD, (145,155,170), True)
        return
    for rr,cc in DIE_PIPS[value]:
        x=rect.left+rect.width*(cc+0.5)/3
        y=rect.top+rect.height*(rr+0.5)/3
        pygame.draw.circle(screen,NAVY,(int(x),int(y)),6)

def draw_mode_button(label, rect, selected):
    bg = (43,99,218) if selected else (232,237,245)
    fg = WHITE if selected else (53,66,86)
    rounded(screen,rect,bg,7,(180,191,207),1)
    draw_text(label,rect.center,SMALL,fg,True)

def draw_panel():
    rounded(screen,PANEL,WHITE,10,(190,201,216),1)
    # mode selector
    draw_text("GAME MODE", (45,737), TINY, MUTED)
    labels = ["2 Players","3 Players","4 Players","vs Computer"]
    rects = []
    x = 42
    for label in labels:
        w = 124 if label != "vs Computer" else 135
        rect = pygame.Rect(x,758,w,39)
        draw_mode_button(label,rect,game.mode==label)
        rects.append((label,rect))
        x += w+8

    # player/turn information
    draw_text("CURRENT TURN", (45,819), TINY, MUTED)
    color = game.current
    pygame.draw.circle(screen,COLORS[color],(58,856),12)
    draw_text(color.upper(),(80,842),MED,DARK_COLORS[color])
    if game.is_ai_turn:
        draw_text("COMPUTER", (173,847), SMALL, MUTED)
    else:
        draw_text("HUMAN PLAYER", (173,847), SMALL, MUTED)

    # status message
    status = game.message
    if len(status)>63: status=status[:60]+"..."
    draw_text(status,(45,885),SMALL,(75,89,109))

    # player score strip
    x=45
    for p in game.players:
        done=sum(t.finished for t in game.tokens[p])
        rounded(screen,pygame.Rect(x,915,145,30),(247,249,252),6,(222,228,236),1)
        pygame.draw.circle(screen,COLORS[p],(x+13,930),6)
        draw_text(p,(x+25,920),TINY,INK)
        draw_text(f"{done}/4",(x+108,920),TINY,DARK_COLORS[p])
        x+=153

    # dice and actions on right
    dice_rect=pygame.Rect(650,815,88,88)
    draw_dice(dice_rect,game.die)
    draw_text("DICE", (694,802), TINY, MUTED, True)
    if game.winner:
        draw_text("WINNER!",(694,916),SMALL,DARK_COLORS[game.winner],True)
    elif game.is_ai_turn:
        draw_text("AUTO", (694,918), TINY, MUTED, True)
    else:
        draw_text("CLICK DICE",(694,918),TINY,MUTED,True)
    roll_rect = pygame.Rect(625,930,140,32)
    rounded(screen,roll_rect,(43,99,218) if not game.rolled and not game.winner else (222,228,236),7)
    draw_text("ROLL DICE",roll_rect.center,SMALL,WHITE if not game.rolled and not game.winner else MUTED,True)
    new_rect=pygame.Rect(625,765,140,30)
    rounded(screen,new_rect,(239,243,249),7,(207,216,228),1)
    draw_text("NEW GAME",new_rect.center,SMALL,INK,True)
    return rects, dice_rect, roll_rect, new_rect

def draw_header():
    # compact dark title strip, matching the reference application's desktop window feel
    pygame.draw.rect(screen,NAVY,(25,8,750,20),border_radius=4)
    draw_text("ROYAL LUDO  •  PYTHON & PYGAME",(38,10),TINY,(242,246,252))
    for i,c in enumerate([(245,190,0),(28,190,105),(238,79,82)]):
        pygame.draw.circle(screen,c,(738+i*12,18),4)

def draw():
    screen.fill(BG)
    draw_header()
    draw_board()
    for color in ORDER:
        for token in game.tokens[color]:
            draw_token(token, token in game.legal)
    mode_rects,dice_rect,roll_rect,new_rect=draw_panel()

    if game.winner:
        veil=pygame.Surface((BOARD_SIZE,BOARD_SIZE),pygame.SRCALPHA)
        veil.fill((255,255,255,130))
        screen.blit(veil,(BOARD_X,BOARD_Y))
        draw_text(f"{game.winner.upper()} WINS!",(BOARD_RECT.centerx,BOARD_RECT.centery-10),TITLE,DARK_COLORS[game.winner],True)
        draw_text("Press NEW GAME to play again",(BOARD_RECT.centerx,BOARD_RECT.centery+25),SMALL,INK,True)

    pygame.display.flip()
    return mode_rects,dice_rect,roll_rect,new_rect

def main():
    running=True
    while running:
        dt=min(clock.tick(60)/1000.0,0.05)
        game.update(dt)
        mode_rects,dice_rect,roll_rect,new_rect=draw()
        for event in pygame.event.get():
            if event.type==pygame.QUIT:
                running=False
            elif event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
                pos=event.pos
                if new_rect.collidepoint(pos):
                    game.setup(game.mode)
                elif not game.winner:
                    handled=False
                    for label,rect in mode_rects:
                        if rect.collidepoint(pos):
                            game.setup(label)
                            handled=True
                            break
                    if not handled:
                        if dice_rect.collidepoint(pos) or roll_rect.collidepoint(pos):
                            game.roll()
                        else:
                            game.select_token_at(pos)
            elif event.type==pygame.KEYDOWN:
                if event.key==pygame.K_ESCAPE:
                    running=False
                elif event.key==pygame.K_SPACE:
                    game.roll()
        pygame.display.flip()
    pygame.quit()
    sys.exit()

if __name__=="__main__":
    main()
