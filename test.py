import tkinter as tk
import random

# --- USTAWIENIA GRY ---
CELL_SIZE = 20       # rozmiar jednego kwadratu (px)
GRID_WIDTH = 30      # liczba kolumn
GRID_HEIGHT = 20     # liczba wierszy
SPEED = 120          # prędkość w ms (mniej = szybciej)


class SnakeGame(tk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.master = master
        self.master.title("Snake w Tkinter 🐍")
        self.pack()

        # Canvas do rysowania
        self.canvas = tk.Canvas(
            self,
            width=GRID_WIDTH * CELL_SIZE,
            height=GRID_HEIGHT * CELL_SIZE,
            bg="black"
        )
        self.canvas.pack()

        # Label ze statusem / wynikiem
        self.status_label = tk.Label(self, text="Strzałki: ruch | Spacja: restart", font=("Arial", 12))
        self.status_label.pack(pady=5)

        # Podpięcie klawiszy
        self.master.bind("<KeyPress>", self.on_key_press)

        # Start gry
        self.reset_game()

    # --- LOGIKA GRY ---

    def reset_game(self):
        # Wąż startuje w środku planszy
        start_x = GRID_WIDTH // 2
        start_y = GRID_HEIGHT // 2
        self.snake = [
            (start_x, start_y),
            (start_x - 1, start_y),
            (start_x - 2, start_y),
        ]

        # Kierunek: w prawo
        self.direction = (1, 0)  # (dx, dy)

        # Stan gry
        self.game_over = False
        self.score = 0
        self.status_label.config(text=f"Wynik: {self.score} | Strzałki: ruch | Spacja: restart")

        # Jedzenie
        self.food = None
        self.spawn_food()

        # Rysowanie i uruchomienie pętli
        self.draw()
        self.schedule_next_move()

    def schedule_next_move(self):
        """Umawia kolejny krok węża."""
        if not self.game_over:
            self.master.after(SPEED, self.game_step)

    def game_step(self):
        """Jeden krok logiki gry."""
        if self.game_over:
            return

        # Oblicz nową głowę
        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_head = (head_x + dx, head_y + dy)

        # Sprawdź kolizje ze ścianą
        if (
            new_head[0] < 0 or
            new_head[0] >= GRID_WIDTH or
            new_head[1] < 0 or
            new_head[1] >= GRID_HEIGHT
        ):
            self.end_game("Uderzyłeś w ścianę 💥")
            return

        # Sprawdź kolizje z samym sobą
        if new_head in self.snake:
            self.end_game("Ugryzłeś się w ogon 💀")
            return

        # Dodaj nową głowę
        self.snake.insert(0, new_head)

        # Sprawdź, czy zjadłeś jedzenie
        if new_head == self.food:
            self.score += 1
            self.status_label.config(
                text=f"Wynik: {self.score} | Strzałki: ruch | Spacja: restart"
            )
            self.spawn_food()
        else:
            # Usuń ostatni segment (ogon)
            self.snake.pop()

        # Narysuj nowy stan i zaplanuj kolejny ruch
        self.draw()
        self.schedule_next_move()

    def end_game(self, reason):
        self.game_over = True
        self.status_label.config(
            text=f"{reason} | Końcowy wynik: {self.score}. Naciśnij Spację, aby zagrać ponownie."
        )
        # Napis "GAME OVER" na środku
        self.canvas.create_text(
            GRID_WIDTH * CELL_SIZE // 2,
            GRID_HEIGHT * CELL_SIZE // 2,
            text="GAME OVER",
            fill="red",
            font=("Arial", 32, "bold")
        )

    def spawn_food(self):
        """Losuje nowe położenie jedzenia, nie na wężu."""
        free_cells = [
            (x, y)
            for x in range(GRID_WIDTH)
            for y in range(GRID_HEIGHT)
            if (x, y) not in self.snake
        ]
        if not free_cells:
            # Wygrałeś – brak wolnych pól
            self.end_game("Zapełniłeś całą planszę, wygrana! 🏆")
            return
        self.food = random.choice(free_cells)

    # --- RYSOWANIE ---

    def draw(self):
        self.canvas.delete("all")

        # Jedzenie
        if self.food is not None:
            self.draw_cell(self.food, fill="red")

        # Wąż
        for i, segment in enumerate(self.snake):
            if i == 0:
                # głowa
                self.draw_cell(segment, fill="lime")
            else:
                self.draw_cell(segment, fill="green")

    def draw_cell(self, pos, fill="white"):
        x, y = pos
        x1 = x * CELL_SIZE
        y1 = y * CELL_SIZE
        x2 = x1 + CELL_SIZE
        y2 = y1 + CELL_SIZE
        self.canvas.create_rectangle(x1, y1, x2, y2, fill=fill, outline="gray20")

    # --- OBSŁUGA KLAWIATURY ---

    def on_key_press(self, event):
        key = event.keysym

        # Restart
        if key == "space":
            self.reset_game()
            return

        # Zmiana kierunku – blokujemy zawracanie o 180°
        dx, dy = self.direction

        if key in ("Up", "w", "W") and dy != 1:
            self.direction = (0, -1)
        elif key in ("Down", "s", "S") and dy != -1:
            self.direction = (0, 1)
        elif key in ("Left", "a", "A") and dx != 1:
            self.direction = (-1, 0)
        elif key in ("Right", "d", "D") and dx != -1:
            self.direction = (1, 0)


if __name__ == "__main__":
    root = tk.Tk()
    game = SnakeGame(root)
    root.mainloop()
