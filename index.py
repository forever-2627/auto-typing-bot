import random
import threading
import time
import tkinter as tk
from tkinter import scrolledtext

from pynput.keyboard import Controller, Key


class AutoTypingBot:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Custom Auto Typing Bot")
        self.root.geometry("700x560")
        self.root.resizable(False, False)

        self.keyboard = Controller()
        self.is_typing = False
        self.is_paused = False
        self.typing_thread = None
        self.current_position = 0
        self.current_text = ""

        self._build_ui()

    def _build_ui(self) -> None:
        tk.Label(self.root, text="Min WPM:").grid(row=0, column=0, padx=10, pady=8, sticky="e")
        self.min_wpm_input = tk.Entry(self.root, width=8)
        self.min_wpm_input.grid(row=0, column=1, padx=8, pady=8, sticky="w")
        self.min_wpm_input.insert(0, "45")

        tk.Label(self.root, text="Max WPM:").grid(row=0, column=2, padx=10, pady=8, sticky="e")
        self.max_wpm_input = tk.Entry(self.root, width=8)
        self.max_wpm_input.grid(row=0, column=3, padx=8, pady=8, sticky="w")
        self.max_wpm_input.insert(0, "70")

        tk.Label(self.root, text="Start Delay (s):").grid(row=0, column=4, padx=10, pady=8, sticky="e")
        self.delay_input = tk.Entry(self.root, width=8)
        self.delay_input.grid(row=0, column=5, padx=8, pady=8, sticky="w")
        self.delay_input.insert(0, "3")

        tk.Label(self.root, text="Variance %:").grid(row=1, column=0, padx=10, pady=8, sticky="e")
        self.variance_input = tk.Entry(self.root, width=8)
        self.variance_input.grid(row=1, column=1, padx=8, pady=8, sticky="w")
        self.variance_input.insert(0, "15")

        tk.Label(self.root, text="Mistake %:").grid(row=1, column=2, padx=10, pady=8, sticky="e")
        self.mistake_input = tk.Entry(self.root, width=8)
        self.mistake_input.grid(row=1, column=3, padx=8, pady=8, sticky="w")
        self.mistake_input.insert(0, "4")

        self.loop_var = tk.BooleanVar(value=False)
        self.loop_checkbox = tk.Checkbutton(self.root, text="Loop text when finished", variable=self.loop_var)
        self.loop_checkbox.grid(row=2, column=0, columnspan=3, padx=8, pady=8, sticky="w")

        self.human_pause_var = tk.BooleanVar(value=True)
        self.human_pause_checkbox = tk.Checkbutton(
            self.root,
            text="Human-like micro pauses",
            variable=self.human_pause_var,
        )
        self.human_pause_checkbox.grid(row=2, column=3, columnspan=3, padx=8, pady=8, sticky="w")

        tk.Label(self.root, text="Text to type:").grid(row=3, column=0, columnspan=6, padx=10, pady=(12, 6), sticky="w")
        self.text_widget = scrolledtext.ScrolledText(self.root, wrap=tk.WORD, width=80, height=18)
        self.text_widget.grid(row=4, column=0, columnspan=6, padx=10, pady=6)

        self.start_button = tk.Button(self.root, text="Start", width=12, command=self.start_typing)
        self.start_button.grid(row=5, column=0, padx=8, pady=12)

        self.pause_button = tk.Button(self.root, text="Pause", width=12, command=self.pause_typing)
        self.pause_button.grid(row=5, column=1, padx=8, pady=12)

        self.resume_button = tk.Button(self.root, text="Resume", width=12, command=self.resume_typing)
        self.resume_button.grid(row=5, column=2, padx=8, pady=12)

        self.stop_button = tk.Button(self.root, text="Stop", width=12, command=self.stop_typing)
        self.stop_button.grid(row=5, column=3, padx=8, pady=12)

        self.speed_up_button = tk.Button(self.root, text="Speed +20%", width=12, command=self.speed_up)
        self.speed_up_button.grid(row=5, column=4, padx=8, pady=12)

        self.slow_down_button = tk.Button(self.root, text="Speed -20%", width=12, command=self.slow_down)
        self.slow_down_button.grid(row=5, column=5, padx=8, pady=12)

        self.progress_label = tk.Label(self.root, text="Progress: 0/0")
        self.progress_label.grid(row=6, column=0, columnspan=3, padx=10, pady=(4, 8), sticky="w")

        self.status_label = tk.Label(self.root, text="Status: Ready", fg="blue")
        self.status_label.grid(row=6, column=3, columnspan=3, padx=10, pady=(4, 8), sticky="e")

    def _update_status(self, message: str, color: str = "blue") -> None:
        self.status_label.config(text=f"Status: {message}", fg=color)
        self.root.update_idletasks()

    def _update_progress(self) -> None:
        total = len(self.current_text)
        self.progress_label.config(text=f"Progress: {self.current_position}/{total}")
        self.root.update_idletasks()

    @staticmethod
    def _validate_range(min_wpm: int, max_wpm: int) -> None:
        if min_wpm <= 0 or max_wpm <= 0:
            raise ValueError("WPM must be positive.")
        if min_wpm > max_wpm:
            raise ValueError("Min WPM cannot be greater than Max WPM.")

    def _load_inputs(self) -> tuple[int, int, int, int, int]:
        min_wpm = int(self.min_wpm_input.get())
        max_wpm = int(self.max_wpm_input.get())
        delay_seconds = int(self.delay_input.get())
        variance_percent = int(self.variance_input.get())
        mistake_percent = int(self.mistake_input.get())
        self._validate_range(min_wpm, max_wpm)
        if delay_seconds < 0:
            raise ValueError("Delay cannot be negative.")
        if variance_percent < 0 or variance_percent > 100:
            raise ValueError("Variance must be between 0 and 100.")
        if mistake_percent < 0 or mistake_percent > 100:
            raise ValueError("Mistake rate must be between 0 and 100.")
        return min_wpm, max_wpm, delay_seconds, variance_percent, mistake_percent

    @staticmethod
    def _random_wrong_char(expected_char: str) -> str:
        pool = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
        choices = [ch for ch in pool if ch != expected_char]
        return random.choice(choices) if choices else "x"

    def _effective_char_delay(self, min_wpm: int, max_wpm: int, variance_percent: int) -> float:
        base_wpm = random.uniform(min_wpm, max_wpm)
        chars_per_sec = (base_wpm * 5) / 60
        base_delay = 1 / chars_per_sec

        variance = variance_percent / 100
        multiplier = random.uniform(1 - variance, 1 + variance)
        final_delay = max(0.01, base_delay * multiplier)
        return final_delay

    def _run_typing(self, min_wpm: int, max_wpm: int, variance_percent: int, mistake_percent: int) -> None:
        while self.is_typing:
            while self.current_position < len(self.current_text):
                if not self.is_typing:
                    return
                if self.is_paused:
                    time.sleep(0.05)
                    continue

                current_char = self.current_text[self.current_position]

                # Simulate occasional human mistakes, then correct with backspace.
                if not current_char.isspace() and random.random() < (mistake_percent / 100):
                    wrong_char = self._random_wrong_char(current_char)
                    self.keyboard.type(wrong_char)
                    time.sleep(self._effective_char_delay(min_wpm, max_wpm, variance_percent) * random.uniform(0.3, 0.8))
                    self.keyboard.press(Key.backspace)
                    self.keyboard.release(Key.backspace)
                    time.sleep(self._effective_char_delay(min_wpm, max_wpm, variance_percent) * random.uniform(0.3, 0.8))

                self.keyboard.type(current_char)
                self.current_position += 1
                self._update_progress()

                if self.human_pause_var.get() and random.random() < 0.025:
                    time.sleep(random.uniform(0.35, 1.1))

                time.sleep(self._effective_char_delay(min_wpm, max_wpm, variance_percent))

            if self.loop_var.get() and self.is_typing:
                self.current_position = 0
                self._update_progress()
                continue

            self.is_typing = False
            self._update_status("Completed", "green")
            return

    def start_typing(self) -> None:
        if self.is_typing:
            self._update_status("Already running", "orange")
            return

        text = self.text_widget.get("1.0", tk.END).rstrip("\n")
        if not text:
            self._update_status("Enter text to type", "red")
            return

        try:
            min_wpm, max_wpm, delay_seconds, variance_percent, mistake_percent = self._load_inputs()
        except ValueError as error:
            self._update_status(str(error), "red")
            return

        self.current_text = text
        self.current_position = 0
        self._update_progress()

        if delay_seconds > 0:
            self._update_status(f"Starting in {delay_seconds}s...", "purple")
            self.root.update()
            time.sleep(delay_seconds)

        self.is_typing = True
        self.is_paused = False
        self.typing_thread = threading.Thread(
            target=self._run_typing,
            args=(min_wpm, max_wpm, variance_percent, mistake_percent),
            daemon=True,
        )
        self.typing_thread.start()
        self._update_status("Typing started", "green")

    def pause_typing(self) -> None:
        if not self.is_typing:
            self._update_status("Not running", "orange")
            return
        self.is_paused = True
        self._update_status("Paused", "orange")

    def resume_typing(self) -> None:
        if not self.is_typing:
            self._update_status("Not running", "orange")
            return
        if not self.is_paused:
            self._update_status("Already active", "orange")
            return
        self.is_paused = False
        self._update_status("Resumed", "green")

    def stop_typing(self) -> None:
        self.is_typing = False
        self.is_paused = False
        self.current_position = 0
        self._update_progress()
        self._update_status("Stopped and reset", "red")

    def speed_up(self) -> None:
        try:
            min_wpm = int(self.min_wpm_input.get())
            max_wpm = int(self.max_wpm_input.get())
            min_wpm = int(min_wpm * 1.2)
            max_wpm = int(max_wpm * 1.2)
            self._validate_range(min_wpm, max_wpm)
        except ValueError:
            self._update_status("Invalid WPM values", "red")
            return

        self.min_wpm_input.delete(0, tk.END)
        self.min_wpm_input.insert(0, str(min_wpm))
        self.max_wpm_input.delete(0, tk.END)
        self.max_wpm_input.insert(0, str(max_wpm))
        self._update_status(f"Speed set to {min_wpm}-{max_wpm} WPM", "blue")

    def slow_down(self) -> None:
        try:
            min_wpm = int(self.min_wpm_input.get())
            max_wpm = int(self.max_wpm_input.get())
            min_wpm = max(1, int(min_wpm * 0.8))
            max_wpm = max(min_wpm, int(max_wpm * 0.8))
            self._validate_range(min_wpm, max_wpm)
        except ValueError:
            self._update_status("Invalid WPM values", "red")
            return

        self.min_wpm_input.delete(0, tk.END)
        self.min_wpm_input.insert(0, str(min_wpm))
        self.max_wpm_input.delete(0, tk.END)
        self.max_wpm_input.insert(0, str(max_wpm))
        self._update_status(f"Speed set to {min_wpm}-{max_wpm} WPM", "blue")


def main() -> None:
    root = tk.Tk()
    AutoTypingBot(root)
    root.mainloop()


if __name__ == "__main__":
    main()
