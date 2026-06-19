import os
import sys
import time
import random
from ctypes import windll, Structure, Union, c_short, c_int, c_uint, byref

# Windows API structures and constants
class COORD(Structure):
    _fields_ = [("X", c_short), ("Y", c_short)]

class SMALL_RECT(Structure):
    _fields_ = [
        ("Left", c_short),
        ("Top", c_short),
        ("Right", c_short),
        ("Bottom", c_short)
    ]

class CONSOLE_SCREEN_BUFFER_INFO(Structure):
    _fields_ = [
        ("dwSize", COORD),
        ("dwCursorPosition", COORD),
        ("wAttributes", c_short),
        ("srWindow", SMALL_RECT),
        ("dwMaximumWindowSize", COORD)
    ]

# Input Record Structures
class KEY_EVENT_RECORD(Structure):
    _fields_ = [
        ("bKeyDown", c_int),
        ("wRepeatCount", c_short),
        ("wVirtualKeyCode", c_short),
        ("wVirtualScanCode", c_short),
        ("uChar", c_short),
        ("dwControlKeyState", c_uint)
    ]

class _EVENT_UNION(Union):
    _fields_ = [("KeyEvent", KEY_EVENT_RECORD)]

class INPUT_RECORD(Structure):
    _fields_ = [
        ("EventType", c_short),
        ("Event", _EVENT_UNION)
    ]

INVALID_HANDLE_VALUE = -1
STD_OUTPUT_HANDLE = -11
INPUT_RECORD_SIZE = 256

# Console handles and setup
kernel32 = windll.kernel32
hConsoleOutput = kernel32.GetStdHandle(STD_OUTPUT_HANDLE)
hConsoleInput = kernel32.GetStdHandle(-10)  # STD_INPUT_HANDLE

def get_console_size():
    """Get console window size"""
    csbi = CONSOLE_SCREEN_BUFFER_INFO()
    kernel32.GetConsoleScreenBufferInfo(hConsoleOutput, byref(csbi))
    return csbi.srWindow.Right - csbi.srWindow.Left + 1, csbi.srWindow.Bottom - csbi.srWindow.Top + 1

def set_cursor_position(x, y):
    """Set cursor position"""
    pos = COORD(x, y)
    kernel32.SetConsoleCursorPosition(hConsoleOutput, pos)

def clear_screen():
    """Clear screen using SetConsoleCursorPosition to avoid flicker"""
    set_cursor_position(0, 0)

def full_clear():
    """Completely wipe the console"""
    os.system('cls' if os.name == 'nt' else 'clear')

# Game constants
SCREEN_WIDTH = 30
SCREEN_HEIGHT = 20
MAX_SNAKE_LENGTH = 100

class Snake:
    def __init__(self):
        self.x = [0] * MAX_SNAKE_LENGTH
        self.y = [0] * MAX_SNAKE_LENGTH
        self.length = 3
        self.direction = 'RIGHT'
        self.head_x = SCREEN_WIDTH // 2
        self.head_y = SCREEN_HEIGHT // 2
        
        # Initialize snake body
        for i in range(self.length):
            self.x[i] = self.head_x - i
            self.y[i] = self.head_y

class Game:
    def __init__(self):
        self.snake = Snake()
        self.fruit_x = 0
        self.fruit_y = 0
        self.score = 0
        self.previous_score = 0
        self.game_over = False
        self.difficulty = 'MEDIUM'
        self.mode = 'FORGIVING'
        self.frame_time = 0.008333  # ~120 FPS
        self.last_frame_time = time.perf_counter()
        
    def generate_fruit(self):
        """Generate fruit at random position"""
        while True:
            x = random.randint(0, SCREEN_WIDTH - 1)
            y = random.randint(0, SCREEN_HEIGHT - 1)
            
            # Make sure fruit isn't on snake
            is_on_snake = False
            for i in range(self.snake.length):
                if self.snake.x[i] == x and self.snake.y[i] == y:
                    is_on_snake = True
                    break
                    
            if not is_on_snake:
                self.fruit_x = x
                self.fruit_y = y
                return
                
    def draw_game(self):
        """Draw the game state"""
        clear_screen()
        
        # Create buffer for drawing
        buffer = [[' ' for _ in range(SCREEN_WIDTH * 2)] for _ in range(SCREEN_HEIGHT)]
        
        # Draw snake body (head is different color)
        for i in range(self.snake.length):
            x, y = self.snake.x[i], self.snake.y[i]
            
            if i == 0:  # Head
                buffer[y][x * 2] = '#'
                buffer[y][x * 2 + 1] = '#'
            else:
                buffer[y][x * 2] = 'o'
                buffer[y][x * 2 + 1] = 'o'
                
        # Draw fruit
        buffer[self.fruit_y][self.fruit_x * 2] = '@'
        buffer[self.fruit_y][self.fruit_x * 2 + 1] = '@'
        
        # Print top boundary
        print('+' + '-' * (SCREEN_WIDTH * 2) + '+')
        
        # Print the buffer with side boundaries
        for y in range(SCREEN_HEIGHT):
            line = ''
            for x in range(SCREEN_WIDTH * 2):
                line += buffer[y][x]
            print('|' + line + '|')
            
        # Print bottom boundary
        print('+' + '-' * (SCREEN_WIDTH * 2) + '+')
        
        # Print real-time score (padded with spaces to clear old text, and end='' to stop scrolling)
        print(f"Score: {self.score} | Mode: {self.mode.capitalize()}          ", end='', flush=True)
            
    def update_snake(self):
        """Update snake position based on direction"""
        # Update body positions
        for i in range(self.snake.length - 1, 0, -1):
            self.snake.x[i] = self.snake.x[i-1]
            self.snake.y[i] = self.snake.y[i-1]
            
        # Move head based on direction
        if self.snake.direction == 'UP':
            self.snake.head_y -= 1
        elif self.snake.direction == 'DOWN':
            self.snake.head_y += 1
        elif self.snake.direction == 'LEFT':
            self.snake.head_x -= 1
        elif self.snake.direction == 'RIGHT':
            self.snake.head_x += 1
            
        # Apply mode rules
        if self.mode == 'unforgiving':
            # Check for wall collisions
            if (self.snake.head_x < 0 or 
                self.snake.head_y < 0 or 
                self.snake.head_x >= SCREEN_WIDTH or 
                self.snake.head_y >= SCREEN_HEIGHT):
                self.game_over = True
        else:  # FORGIVING mode
            # Wrap around walls
            if self.snake.head_x < 0:
                self.snake.head_x = SCREEN_WIDTH - 1
            elif self.snake.head_x >= SCREEN_WIDTH:
                self.snake.head_x = 0
                
            if self.snake.head_y < 0:
                self.snake.head_y = SCREEN_HEIGHT - 1
            elif self.snake.head_y >= SCREEN_HEIGHT:
                self.snake.head_y = 0
                
        # Update head position in snake array
        self.snake.x[0] = self.snake.head_x
        self.snake.y[0] = self.snake.head_y
        
        # Check for collision with own body
        for i in range(1, self.snake.length):
            if self.snake.x[i] == self.snake.head_x and self.snake.y[i] == self.snake.head_y:
                self.game_over = True
                
        # Check for fruit collision
        if (self.snake.head_x == self.fruit_x and 
            self.snake.head_y == self.fruit_y):
            self.score += 10
            
            # Grow snake
            if self.snake.length < MAX_SNAKE_LENGTH:
                self.snake.length += 1
                
            # Generate new fruit
            self.generate_fruit()
            
    def handle_input(self):
        """Handle keyboard input"""
        events = (INPUT_RECORD * INPUT_RECORD_SIZE)()
        num_events = c_int(0)
        
        # Change 100 to 0 here for instant polling!
        if kernel32.WaitForSingleObject(hConsoleInput, 0) == 0:
            kernel32.ReadConsoleInputW(
                hConsoleInput,
                byref(events),
                INPUT_RECORD_SIZE,
                byref(num_events)
            )
            
            for i in range(num_events.value):
                if events[i].EventType == 1:  # KEY_EVENT
                    key_event = events[i].Event.KeyEvent
                    if key_event.bKeyDown:
                        vk_code = key_event.wVirtualKeyCode
                        if vk_code == 38:  # UP arrow
                            if self.snake.direction != 'DOWN':
                                self.snake.direction = 'UP'
                        elif vk_code == 40:  # DOWN arrow
                            if self.snake.direction != 'UP':
                                self.snake.direction = 'DOWN'
                        elif vk_code == 37:  # LEFT arrow
                            if self.snake.direction != 'RIGHT':
                                self.snake.direction = 'LEFT'
                        elif vk_code == 39:  # RIGHT arrow
                            if self.snake.direction != 'LEFT':
                                self.snake.direction = 'RIGHT'
                                
    def draw_menu(self, title, options, selected_index):
        """Draw a simple menu with selection"""
        clear_screen()
        print(title)
        print()
        
        for i, option in enumerate(options):
            marker = " >" if i == selected_index else "  "
            print(f"{marker} {option}")
            
    def get_difficulty(self):
        """Get difficulty level from user"""
        options = ["Slow", "Medium", "Fast", "Speedster"]
        selected_index = 0
        
        while True:
            self.draw_menu("SELECT DIFFICULTY:", options, selected_index)
            
            events = (INPUT_RECORD * INPUT_RECORD_SIZE)()
            num_events = c_int(0)
            
            if kernel32.WaitForSingleObject(hConsoleInput, 100) == 0:
                kernel32.ReadConsoleInputW(
                    hConsoleInput,
                    byref(events),
                    INPUT_RECORD_SIZE,
                    byref(num_events)
                )
                
                for i in range(num_events.value):
                    if events[i].EventType == 1:  # KEY_EVENT
                        key_event = events[i].Event.KeyEvent
                        if key_event.bKeyDown:
                            vk_code = key_event.wVirtualKeyCode
                            if vk_code == 38:  # UP arrow
                                selected_index = (selected_index - 1) % len(options)
                            elif vk_code == 40:  # DOWN arrow
                                selected_index = (selected_index + 1) % len(options)
                            elif vk_code == 13:  # ENTER
                                return options[selected_index]
                                
    def get_mode(self):
        """Get game mode from user"""
        options = ["Forgiving", "Unforgiving"]
        selected_index = 0
        
        while True:
            self.draw_menu("SELECT MODE:", options, selected_index)
            
            events = (INPUT_RECORD * INPUT_RECORD_SIZE)()
            num_events = c_int(0)
            
            if kernel32.WaitForSingleObject(hConsoleInput, 100) == 0:
                kernel32.ReadConsoleInputW(
                    hConsoleInput,
                    byref(events),
                    INPUT_RECORD_SIZE,
                    byref(num_events)
                )
                
                for i in range(num_events.value):
                    if events[i].EventType == 1:  # KEY_EVENT
                        key_event = events[i].Event.KeyEvent
                        if key_event.bKeyDown:
                            vk_code = key_event.wVirtualKeyCode
                            if vk_code == 38:  # UP arrow
                                selected_index = (selected_index - 1) % len(options)
                            elif vk_code == 40:  # DOWN arrow
                                selected_index = (selected_index + 1) % len(options)
                            elif vk_code == 13:  # ENTER
                                return options[selected_index]
                                
    def show_welcome(self):
        """Show welcome screen"""
        clear_screen()
        print("WELCOME TO SNAKE IN PYTHON")
        print("\nPress any key to continue...")
        
        events = (INPUT_RECORD * INPUT_RECORD_SIZE)()
        num_events = c_int(0)
        
        while True:
            if kernel32.WaitForSingleObject(hConsoleInput, 100) == 0:
                kernel32.ReadConsoleInputW(
                    hConsoleInput,
                    byref(events),
                    INPUT_RECORD_SIZE,
                    byref(num_events)
                )
                
                for i in range(num_events.value):
                    if events[i].EventType == 1 and events[i].Event.KeyEvent.bKeyDown:
                        return
                        
    def show_game_over(self):
        """Show game over screen"""
        selected_index = 0
        full_clear()  # Wipes the leftover game board
        
        while True:
            clear_screen()
            print("GAME OVER!")
            print(f"Score: {self.score}")
            print(f"Previous Score: {self.previous_score}")
            print("\nOptions:")
            print(f" {'>' if selected_index == 0 else ' '} Restart")
            print(f" {'>' if selected_index == 1 else ' '} Quit")
            
            events = (INPUT_RECORD * INPUT_RECORD_SIZE)()
            num_events = c_int(0)
            
            if kernel32.WaitForSingleObject(hConsoleInput, 100) == 0:
                kernel32.ReadConsoleInputW(
                    hConsoleInput,
                    byref(events),
                    INPUT_RECORD_SIZE,
                    byref(num_events)
                )
                
                for i in range(num_events.value):
                    if events[i].EventType == 1:  # KEY_EVENT
                        key_event = events[i].Event.KeyEvent
                        if key_event.bKeyDown:
                            vk_code = key_event.wVirtualKeyCode
                            if vk_code == 38:  # UP arrow
                                selected_index = (selected_index - 1) % 2
                            elif vk_code == 40:  # DOWN arrow
                                selected_index = (selected_index + 1) % 2
                            elif vk_code == 13:  # ENTER
                                return selected_index == 0

def main():
    """Main game function"""
    print("Loading Snake Game...")
    
    csbi = CONSOLE_SCREEN_BUFFER_INFO()
    kernel32.GetConsoleScreenBufferInfo(hConsoleOutput, byref(csbi))
    
    if (csbi.srWindow.Right - csbi.srWindow.Left + 1) < SCREEN_WIDTH * 2 or \
       (csbi.srWindow.Bottom - csbi.srWindow.Top + 1) < SCREEN_HEIGHT:
        print("Please adjust your console window to fit the game!")
        time.sleep(3)
        
    game = Game()
    game.show_welcome()
    
    difficulty = game.get_difficulty().lower()
    mode = game.get_mode().lower()
    game.difficulty = difficulty
    game.mode = mode
    
    if difficulty == 'slow':
        game.frame_time = 0.1
    elif difficulty == 'medium':
        game.frame_time = 0.05  
    elif difficulty == 'fast':
        game.frame_time = 0.025
    else:  # speedster
        game.frame_time = 0.01
    
    print(f"Starting {difficulty} mode ({mode})...")
    time.sleep(1)
    
    full_clear()  # Wipes the menu before the game draws
    
    while True:
        game.snake = Snake()
        game.score = 0
        game.game_over = False
        game.generate_fruit()
        
        while not game.game_over:
            current_time = time.perf_counter()
            elapsed = current_time - game.last_frame_time
            if elapsed < game.frame_time:
                continue 
                
            game.last_frame_time = current_time
            
            game.handle_input()
            game.update_snake()
            game.draw_game()
            
        game.previous_score = game.score 
        restart = game.show_game_over()
        
        if not restart:
            break
            
    print("Thanks for playing Snake!")
    
if __name__ == "__main__":
    main()