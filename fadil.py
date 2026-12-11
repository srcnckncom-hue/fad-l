"""Fadıl - masaüstünde gezen pixel art kedi.

Sol tık: sev (kalp çıkar, uyuyorsa uyanır)
Sol tıkla sürükle: Fadıl'ı taşı, bırakınca aşağı düşer
Sağ tık: menü (uyut, boyut, Windows ile başlat, çıkış)
"""
import os
import random
import sys
import tkinter as tk

APP_NAME = "Fadil"
TICK_MS = 50
KEY = "#ff00fe"  # şeffaf yapılacak renk (sprite'larda yok)
SPRITE_W, SPRITE_H = 32, 24
GRAVITY = 1.6

IS_WIN = sys.platform == "win32"

if IS_WIN:
    import ctypes
    from ctypes import wintypes
    try:  # piksellerin bulanıklaşmaması için DPI farkındalığı
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def resource(*parts):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)


def work_area(root):
    """Görev çubuğu hariç ekran alanı: (sol, üst, sağ, alt)."""
    if IS_WIN:
        rect = wintypes.RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
            return rect.left, rect.top, rect.right, rect.bottom
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()


# ---------------- Windows ile başlat ----------------
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def autostart_enabled():
    if not IS_WIN:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, APP_NAME)
            return True
    except OSError:
        return False


def set_autostart(on):
    if not IS_WIN:
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            if getattr(sys, "frozen", False):
                cmd = f'"{sys.executable}"'
            else:
                pyw = sys.executable.replace("python.exe", "pythonw.exe")
                cmd = f'"{pyw}" "{os.path.abspath(__file__)}"'
            winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(k, APP_NAME)
            except OSError:
                pass


# ---------------- Animasyon bilgisi ----------------
ANIMS = {
    # ad: (kare sayısı, her kare kaç tick, döngü mü)
    "walk": (4, 3, True),
    "idle": (2, 0, True),      # 0 = özel (göz kırpma)
    "sit": (3, 0, True),       # özel (kuyruk sallama / göz kırpma)
    "yawn": (5, 5, False),
    "sleep": (2, 22, True),
    "stretch": (1, 40, False),
    "drag": (2, 3, True),
}


class Fadil:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(APP_NAME)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=KEY)
        if IS_WIN:
            self.root.attributes("-transparentcolor", KEY)
        try:
            self.root.iconphoto(True, tk.PhotoImage(file=resource("assets", "sit_0_r.png")))
        except tk.TclError:
            pass

        self.scale = 4
        self.raw = {}
        for name, (n, _, _) in ANIMS.items():
            for i in range(n):
                for d in "rl":
                    self.raw[(name, i, d)] = tk.PhotoImage(file=resource("assets", f"{name}_{i}_{d}.png"))
        self.canvas = tk.Canvas(self.root, bg=KEY, highlightthickness=0, bd=0)
        self.canvas.pack()
        self.sprite = self.canvas.create_image(0, 0, anchor="nw")
        self.apply_scale(self.scale, first=True)

        # durum
        self.dir = random.choice("rl")
        self.state = None
        self.frame = 0
        self.tick_in_frame = 0
        self.state_ticks = 0
        self.vy = 0.0
        self.hearts = []
        self.drag_off = None
        self.drag_moved = False

        left, top, right, bottom = work_area(self.root)
        self.x = float(random.randint(left, max(left, right - self.w)))
        self.y = float(self.ground())
        self.set_state("walk")

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Button-3>", self.on_menu)

        self.build_menu()
        self.place()
        self.root.after(TICK_MS, self.tick)

    # ---------- boyut ----------
    def apply_scale(self, s, first=False):
        self.scale = s
        self.imgs = {k: v.zoom(s) for k, v in self.raw.items()}
        self.w, self.h = SPRITE_W * s, SPRITE_H * s
        self.canvas.config(width=self.w, height=self.h)
        if not first:
            left, _, right, _ = work_area(self.root)
            self.x = max(left, min(self.x, right - self.w))
            self.y = min(self.y, self.ground())
            self.draw()
            self.place()

    def ground(self):
        return work_area(self.root)[3] - self.h

    # ---------- menü ----------
    def build_menu(self):
        m = tk.Menu(self.root, tearoff=0)
        m.add_command(label="Fadıl'ı sev ♥", command=self.pet)
        m.add_command(label="Uyut", command=lambda: self.set_state("sleep"))
        m.add_command(label="Uyandır", command=lambda: self.set_state("yawn"))
        m.add_command(label="Gerin", command=lambda: self.set_state("stretch"))
        sm = tk.Menu(m, tearoff=0)
        self.scale_var = tk.IntVar(value=self.scale)
        for s in (2, 3, 4, 5, 6):
            sm.add_radiobutton(label=f"{s}x", variable=self.scale_var, value=s,
                               command=lambda s=s: self.apply_scale(s))
        m.add_cascade(label="Boyut", menu=sm)
        if IS_WIN:
            self.auto_var = tk.BooleanVar(value=autostart_enabled())
            m.add_checkbutton(label="Windows ile başlat", variable=self.auto_var,
                              command=lambda: set_autostart(self.auto_var.get()))
        m.add_separator()
        m.add_command(label="Çıkış", command=self.root.destroy)
        self.menu = m

    def on_menu(self, e):
        try:
            self.menu.tk_popup(e.x_root, e.y_root)
        finally:
            self.menu.grab_release()

    # ---------- durumlar ----------
    def set_state(self, st):
        self.state = st
        self.frame = 0
        self.tick_in_frame = 0
        if st == "walk":
            self.state_ticks = random.randint(60, 200)
            if random.random() < 0.35:
                self.dir = "l" if self.dir == "r" else "r"
        elif st == "idle":
            self.state_ticks = random.randint(40, 120)
        elif st == "sit":
            self.state_ticks = random.randint(100, 260)
        elif st == "sleep":
            self.state_ticks = random.randint(300, 700)
        elif st in ("yawn", "stretch"):
            n, per, _ = ANIMS[st]
            self.state_ticks = n * per
        elif st in ("drag", "fall"):
            self.state_ticks = 10 ** 9
        self.draw()

    def next_state(self):
        st = self.state
        r = random.random()
        if st == "walk":
            nxt = "idle" if r < 0.3 else "sit" if r < 0.65 else "stretch" if r < 0.75 else "walk"
        elif st == "idle":
            nxt = "walk" if r < 0.6 else "sit"
        elif st == "sit":
            nxt = "yawn" if r < 0.3 else "sleep" if r < 0.55 else "walk"
        elif st == "yawn":
            nxt = "sleep" if r < 0.4 else "sit" if r < 0.6 else "walk"
        elif st == "sleep":
            nxt = "yawn"
        elif st == "stretch":
            nxt = "walk"
        else:
            nxt = "walk"
        if st == "yawn" and self.came_from_sleep:
            nxt = "stretch" if r < 0.6 else "walk"
        self.came_from_sleep = st == "sleep"
        self.set_state(nxt)

    came_from_sleep = False

    # ---------- çizim ----------
    def current_image(self):
        st = "drag" if self.state == "fall" else self.state
        return self.imgs[(st, self.frame, self.dir)]

    def draw(self):
        self.canvas.itemconfig(self.sprite, image=self.current_image())
        self.canvas.tag_raise("heart")

    def place(self):
        self.root.geometry(f"{self.w}x{self.h}+{int(self.x)}+{int(self.y)}")

    def advance_frame(self):
        st = self.state
        name = "drag" if st == "fall" else st
        n, per, loop = ANIMS[name]
        self.tick_in_frame += 1
        if name == "idle":
            # çoğunlukla açık göz, arada bir göz kırpma
            if self.frame == 1 and self.tick_in_frame > 3:
                self.frame, self.tick_in_frame = 0, 0
            elif self.frame == 0 and random.random() < 0.02:
                self.frame, self.tick_in_frame = 1, 0
        elif name == "sit":
            if self.frame != 0 and self.tick_in_frame > (6 if self.frame == 1 else 3):
                self.frame, self.tick_in_frame = 0, 0
            elif self.frame == 0:
                r = random.random()
                if r < 0.03:
                    self.frame, self.tick_in_frame = 1, 0
                elif r < 0.045:
                    self.frame, self.tick_in_frame = 2, 0
        elif self.tick_in_frame >= per:
            self.tick_in_frame = 0
            self.frame = (self.frame + 1) % n if loop else min(self.frame + 1, n - 1)

    # ---------- kalpler ----------
    def spawn_heart(self):
        s = max(2, self.scale // 2)
        hx = self.w * (0.72 if self.dir == "r" else 0.28) + random.randint(-6, 6) * s // 2
        hy = self.h * 0.2
        pattern = [".X.X.", "XXXXX", "XXXXX", ".XXX.", "..X.."]
        items = []
        for py, row in enumerate(pattern):
            for px, c in enumerate(row):
                if c == "X":
                    items.append(self.canvas.create_rectangle(
                        hx + (px - 2.5) * s, hy + py * s, hx + (px - 1.5) * s, hy + (py + 1) * s,
                        fill="#e8506a", outline="", tags="heart"))
        self.hearts.append([items, 24])

    def update_hearts(self):
        for h in self.hearts:
            for it in h[0]:
                self.canvas.move(it, 0, -max(1, self.scale // 2))
            h[1] -= 1
            if h[1] <= 0:
                for it in h[0]:
                    self.canvas.delete(it)
        self.hearts = [h for h in self.hearts if h[1] > 0]

    def pet(self):
        for _ in range(random.randint(1, 3)):
            self.spawn_heart()
        if self.state == "sleep":
            self.came_from_sleep = True
            self.set_state("yawn")
        elif self.state == "walk":
            self.set_state("sit")

    # ---------- fare ----------
    def on_press(self, e):
        self.drag_off = (e.x_root - self.x, e.y_root - self.y)
        self.press_pos = (e.x_root, e.y_root)
        self.drag_moved = False

    def on_drag(self, e):
        if self.drag_off is None:
            return
        if not self.drag_moved and abs(e.x_root - self.press_pos[0]) + abs(e.y_root - self.press_pos[1]) < 6:
            return
        if not self.drag_moved:
            self.drag_moved = True
            self.set_state("drag")
        self.x = e.x_root - self.drag_off[0]
        self.y = e.y_root - self.drag_off[1]
        self.place()

    def on_release(self, e):
        if self.drag_moved:
            self.vy = 0.0
            self.set_state("fall")
        else:
            self.pet()
        self.drag_off = None
        self.drag_moved = False

    # ---------- ana döngü ----------
    def tick(self):
        left, top, right, bottom = work_area(self.root)
        ground = bottom - self.h

        if self.state == "fall":
            self.vy += GRAVITY * self.scale / 4
            self.y += self.vy
            self.x = max(left, min(self.x, right - self.w))
            if self.y >= ground:
                self.y = ground
                self.set_state("sit" if random.random() < 0.5 else "idle")
        elif self.state == "walk":
            speed = 0.75 * self.scale
            self.x += speed if self.dir == "r" else -speed
            if self.x <= left:
                self.x, self.dir = left, "r"
            elif self.x + self.w >= right:
                self.x, self.dir = right - self.w, "l"
            self.y = ground
        elif self.state != "drag":
            self.y = ground

        if self.state not in ("drag", "fall"):
            self.state_ticks -= 1
            if self.state_ticks <= 0:
                self.next_state()

        self.advance_frame()
        self.update_hearts()
        self.draw()
        self.place()
        if random.random() < 0.01:
            self.root.attributes("-topmost", True)
            self.root.lift()
        self.root.after(TICK_MS, self.tick)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    Fadil().run()
