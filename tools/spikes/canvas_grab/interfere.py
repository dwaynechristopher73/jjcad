"""Interference for the real-cursor proof (session 4c): ``pointer`` keeps
moving the OS pointer to the screen's top-left corner area; ``window``
shows a topmost window titled "Interfering window" over the screen centre
and brings it to the front. Both run for the given seconds after a delay."""
import ctypes
import sys
import time

mode, delay, seconds = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
time.sleep(delay)
if mode == "pointer":
    user32 = ctypes.windll.user32
    end = time.time() + seconds
    while time.time() < end:
        user32.SetCursorPos(40, 300)
        time.sleep(0.02)
else:
    import tkinter as tk

    root = tk.Tk()
    root.title("Interfering window")
    w, h = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"700x400+{w // 2 - 350}+{h // 2 - 200}")
    root.attributes("-topmost", True)
    root.after(int(seconds * 1000), root.destroy)
    root.after(100, root.focus_force)
    root.mainloop()
