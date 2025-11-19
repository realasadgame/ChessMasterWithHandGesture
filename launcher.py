import tkinter as tk
from tkinter import font
import subprocess
import sys
import os
from PIL import Image, ImageTk  # Logo ke liye PIL library import karein

# --- Configuration ---
# Apne Python files ke naam yahan likhein
AI_CHESS_SCRIPT = "aichess.py"
TWO_PLAYER_CHESS_SCRIPT = "twoplayerchess.py"
# Yahan file ka naam update kar diya gaya hai
GESTURE_CONTROL_SCRIPT = "gesture_control_chess.py"
LOGO_PATH = "assets/images/R.jpeg"


# --- Functions to Launch Scripts ---

def run_script(script_name):
    """Ek naye process mein Python script ko chalata hai."""
    try:
        # Pata lagayein ki Python interpreter kahan hai
        # sys.executable yeh sunishchit karta hai ki usi Python version ka istemal ho
        # jisse launcher chal raha hai.
        interpreter = sys.executable

        # Script ka poora path banayein
        script_path = os.path.join(os.path.dirname(__file__), script_name)

        if not os.path.exists(script_path):
            # Agar file nahi milti hai to error message dikhayein
            show_error(f"Error: '{script_name}' not found!")
            return
\


        print(f"Launching {script_name}...")









        # subprocess.Popen istemal karein taaki launcher band na ho
        subprocess.Popen([interpreter, script_path])

    except Exception as e:
        show_error(f"Failed to launch {script_name}:\n{e}")


def show_error(message):
    """Error message ke liye ek nayi window banata hai."""
    error_win = tk.Toplevel(root)
    error_win.title("Error")
    error_win.geometry("400x100")
    error_win.configure(bg="#333333")
    tk.Label(error_win, text=message, fg="red", bg="#333333", font=("Helvetica", 12)).pack(pady=20, padx=10)


# --- GUI Setup ---
root = tk.Tk()
root.title("Chess Master - Game Launcher")
root.geometry("550x680")  # Window ki height badha di gayi hai
root.configure(bg="#2c3e50")  # Dark blue background

# --- Fonts and Styles ---
title_font = font.Font(family="Helvetica", size=24, weight="bold")
button_font = font.Font(family="Helvetica", size=14)
info_font = font.Font(family="Helvetica", size=11)
section_font = font.Font(family="Helvetica", size=16, weight="bold")

# --- Title ---
title_label = tk.Label(root, text="CHESS MASTER", font=title_font, fg="#ecf0f1", bg="#2c3e50")
title_label.pack(pady=(20, 10))

# --- Logo Image ---
try:
    # PIL ka istemal karke logo load karein
    logo_image = Image.open(LOGO_PATH)
    # Logo ko resize karein taaki woh window mein fit ho jaye
    logo_image = logo_image.resize((150, 130), Image.LANCZOS)
    # Tkinter ke liye image format mein convert karein
    logo_photo = ImageTk.PhotoImage(logo_image)

    # Label mein logo ko display karein


    logo_label = tk.Label(root, image=logo_photo, bg="#2c3e50")
    logo_label.pack(pady=10)
except FileNotFoundError:
    print(f"Warning: Logo file not found at '{LOGO_PATH}'")
except ImportError:
    print("Warning: Pillow library not installed. Cannot display logo. Run 'pip install Pillow'")

# --- Section 1: Gesture Control ---
gesture_frame = tk.LabelFrame(root, text="Play with Hand Gestures", font=section_font, bg="#34495e", fg="#ecf0f1",
                              padx=20, pady=15, relief="ridge", bd=2)
gesture_frame.pack(pady=10, padx=20, fill="x")


info_label_gesture = tk.Label(
    gesture_frame,
    text="Step 1: Start the gesture controller.\nStep 2: Launch any chess game below.\nHint: For Closing Hand Gesture Control Press 'Q' ",
    font=info_font,
    fg="#bdc3c7",  # Grey
    bg="#34495e",
    justify="left"
)
info_label_gesture.pack(pady=(0, 10))

btn_gesture = tk.Button(
    gesture_frame,
    text="Start Hand Gesture Control",
    font=button_font,
    bg="#e67e22",  # Orange
    fg="white",
    width=30,
    pady=10,
    relief="flat",
    command=lambda: run_script(GESTURE_CONTROL_SCRIPT)
)
btn_gesture.pack(pady=5)

# --- Section 2: Game Modes ---
game_frame = tk.LabelFrame(root, text="Choose Game Mode", font=section_font, bg="#34495e", fg="#ecf0f1", padx=20,
                           pady=15, relief="ridge", bd=2)
game_frame.pack(pady=15, padx=20, fill="x")

# Button 1: Play vs AI
btn_ai = tk.Button(
    game_frame,
    text="Play with AI Bot",
    font=button_font,
    bg="#27ae60",  # Green
    fg="white",
    width=30,
    pady=10,
    relief="flat",
    command=lambda: run_script(AI_CHESS_SCRIPT)
)
btn_ai.pack(pady=5)


# Button 2: Two Player
btn_2p = tk.Button(
    game_frame,
    text="Play with a Friend",
    font=button_font,
    bg="#3498db",  # Blue
    fg="white",
    width=30,
    pady=10,
    relief="flat",
    command=lambda: run_script(TWO_PLAYER_CHESS_SCRIPT)
)
btn_2p.pack(pady=5)

hints_text = """'T' - Change Theme | 'F' - Flip Board | 'Z' - Undo Move"""
hints_label = tk.Label(
    game_frame,
    text=hints_text,
    font=info_font,
    fg="#bdc3c7",
    bg="#34495e",
    justify="right"
)
hints_label.pack(pady=(10, 0))


# --- Section 3: Credits ---
credits_frame = tk.LabelFrame(root, text="Developed By", font=section_font, bg="#34495e", fg="#ecf0f1", padx=20,
                              pady=10, relief="ridge", bd=2)
credits_frame.pack(pady=(10, 20), padx=20, fill="x")

credits_text = """Student of BSc.IT 3rd Year Batch 2 : Mohd Asad Alam (445-11942) & Prince Kumar (445-12445)"""

credits_label = tk.Label(
    credits_frame,
    text=credits_text,
    font=info_font,
    fg="#bdc3c7",  # Grey
    bg="#34495e",
    justify="left"
)
credits_label.pack(pady=5)

# --- Run the main loop ---
root.mainloop()
