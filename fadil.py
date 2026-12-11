"""Fadıl - masaüstünde gezen pixel art kedi.

Kendi kendine yürür, zıplar, oturur, esner, gerinir.
Uykusu gelince sağ alttaki minderine gidip kıvrılır.
Arada fareyi kovalayıp oyun oynar, arada yanına gelip sevgi ister.

Sol tık: sev (uyuyorsa uyanır)
Fareyi üstünde gezdir: okşa (kalpler çıkar)
Sürükle: taşı, bırakınca düşer
Sağ tık: menü
"""
import math
import os
import random
import sys
import tkinter as tk

APP_NAME = "Fadil"
TICK_MS = 50
KEY = "#ff00fe"           # şeffaf yapılacak renk (sprite'larda yok)
SPRITE_W, SPRITE_H = 32, 24
PAD = 12                  # kafanın üstünde kalp/balon için boşluk (sprite pikseli)
CUSHION_W, CUSHION_H = 42, 15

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


# ---------------- Animasyonlar ----------------
# durum: (kareler [(sprite, no)], her kare kaç tick, döngü mü)
# tick sayısı 0 olanlar elle yönetilir (göz kırpma, kuyruk sallama)
WALK = [("walk", i) for i in range(4)]
ANIMS = {
    "walk": (WALK, 3, True),
    "goto_bed": (WALK, 3, True),
    "go_beg": (WALK, 3, True),
    "run": (WALK, 2, True),
    "ready": ([("crouch", 0), ("idle", 0)], 5, True),
    "idle": ([("idle", 0), ("idle", 1)], 0, True),
    "sit": ([("sit", 0), ("sit", 1), ("sit", 2)], 0, True),
    "beg": ([("meow", 0), ("meow", 1)], 9, True),
    "purr": ([("purr", 0), ("purr", 1)], 8, True),
    "yawn": ([("sit", 2)] + [("yawn", i) for i in (1, 2, 2, 1)], 5, False),
    "sleep": ([("sleep", 0), ("sleep", 1)], 22, True),
    "stretch": ([("stretch", 0)], 40, False),
    "drag": ([("drag", 0), ("drag", 1)], 3, True),
    "air": ([("air", 0)], 1, True),
    "land": ([("crouch", 0)], 4, False),
}
SPRITES = {"walk": 4, "idle": 2, "sit": 3, "yawn": 5, "sleep": 2, "stretch": 1,
           "drag": 2, "crouch": 1, "air": 1, "meow": 2, "purr": 2}
MOVING = ("walk", "goto_bed", "go_beg", "run", "ready")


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

        self.raw = {}
        for name, n in SPRITES.items():
            for i in range(n):
                for d in "rl":
                    self.raw[(name, i, d)] = tk.PhotoImage(file=resource("assets", f"{name}_{i}_{d}.png"))
        self.raw_bubble = {d: tk.PhotoImage(file=resource("assets", f"bubble_{d}.png")) for d in "rl"}
        self.raw_cushion = tk.PhotoImage(file=resource("assets", "cushion.png"))

        # minder penceresi (kedinin arkasında kalır)
        self.bed_win = tk.Toplevel(self.root)
        self.bed_win.overrideredirect(True)
        self.bed_win.attributes("-topmost", True)
        self.bed_win.configure(bg=KEY)
        if IS_WIN:
            self.bed_win.attributes("-transparentcolor", KEY)
        self.bed_canvas = tk.Canvas(self.bed_win, bg=KEY, highlightthickness=0, bd=0)
        self.bed_canvas.pack()
        self.bed_img = self.bed_canvas.create_image(0, 0, anchor="nw")
        self.bed_canvas.bind("<Button-3>", self.on_menu)
        self.show_bed = True

        self.canvas = tk.Canvas(self.root, bg=KEY, highlightthickness=0, bd=0)
        self.canvas.pack()
        self.sprite = self.canvas.create_image(0, 0, anchor="nw")
        self.bubble = self.canvas.create_image(0, 0, anchor="nw", state="hidden")

        # durum
        self.dir = random.choice("rl")
        self.state = None
        self.frame = 0
        self.tick_in_frame = 0
        self.state_ticks = 0
        self.vx = self.vy = 0.0
        self.after_land = "idle"
        self.on_bed = False
        self.play_ticks = 0
        self.beg_cooldown = random.randint(600, 1400)
        self.came_from_sleep = False
        self.hearts = []
        self.drag_off = None
        self.drag_moved = False
        self.rub = 0.0
        self.last_motion = None

        self.scale = 4
        self.x = self.y = 0.0
        self.apply_scale(self.scale, first=True)
        left, top, right, bottom = work_area(self.root)
        self.x = float(random.randint(left, max(left, right - self.w - self.bed_w)))
        self.y = float(self.ground())
        self.set_state("walk")

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Motion>", self.on_hover)
        self.canvas.bind("<Button-3>", self.on_menu)

        self.build_menu()
        self.place()
        self.root.lift()
        self.root.after(TICK_MS, self.tick)

    # ---------- boyut / konum ----------
    def apply_scale(self, s, first=False):
        self.scale = s
        self.imgs = {k: v.zoom(s) for k, v in self.raw.items()}
        self.bubble_imgs = {k: v.zoom(s) for k, v in self.raw_bubble.items()}
        self.cushion_img = self.raw_cushion.zoom(s)
        self.w, self.h = SPRITE_W * s, (SPRITE_H + PAD) * s
        self.bed_w, self.bed_h = CUSHION_W * s, CUSHION_H * s
        self.canvas.config(width=self.w, height=self.h)
        self.canvas.coords(self.sprite, 0, PAD * s)
        self.bed_canvas.config(width=self.bed_w, height=self.bed_h)
        self.bed_canvas.itemconfig(self.bed_img, image=self.cushion_img)
        self.place_bed()
        if not first:
            left, _, right, _ = work_area(self.root)
            self.x = max(left, min(self.x, right - self.w))
            self.y = self.floor() if self.state not in ("air", "drag") else self.y
            self.draw()
            self.place()

    def ground(self):
        return work_area(self.root)[3] - self.h

    def bed_pos(self):
        left, top, right, bottom = work_area(self.root)
        return right - self.bed_w - 24 * self.scale // 4, bottom - self.bed_h

    def bed_cat_x(self):
        return self.bed_pos()[0] + 5 * self.scale

    def bed_cat_y(self):
        return self.bed_pos()[1] + 4 * self.scale - self.h

    def floor(self):
        return self.bed_cat_y() if self.on_bed else self.ground()

    def place_bed(self):
        if self.show_bed:
            bx, by = self.bed_pos()
            self.bed_win.geometry(f"{self.bed_w}x{self.bed_h}+{int(bx)}+{int(by)}")
            self.bed_win.deiconify()
        else:
            self.bed_win.withdraw()

    def toggle_bed(self):
        self.show_bed = self.bed_var.get()
        if not self.show_bed and self.on_bed:
            self.on_bed = False
            self.jump(0, -1.5, "sit")
        elif not self.show_bed and self.state == "goto_bed":
            self.set_state("sleep")
        self.place_bed()
        self.root.lift()

    # ---------- menü ----------
    def build_menu(self):
        m = tk.Menu(self.root, tearoff=0)
        m.add_command(label="Fadıl'ı sev ♥", command=self.pet)
        m.add_command(label="Oyun oynayalım!", command=self.start_play)
        m.add_command(label="Minderine git, uyu", command=lambda: self.change("goto_bed"))
        m.add_command(label="Uyandır", command=self.wake)
        m.add_command(label="Zıpla", command=lambda: self.hop(big=True))
        m.add_separator()
        sm = tk.Menu(m, tearoff=0)
        self.scale_var = tk.IntVar(value=self.scale)
        for s in (2, 3, 4, 5, 6):
            sm.add_radiobutton(label=f"{s}x", variable=self.scale_var, value=s,
                               command=lambda s=s: self.apply_scale(s))
        m.add_cascade(label="Boyut", menu=sm)
        self.bed_var = tk.BooleanVar(value=True)
        m.add_checkbutton(label="Minderi göster", variable=self.bed_var, command=self.toggle_bed)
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
        r = random.randint
        self.state_ticks = {
            "walk": r(60, 200), "idle": r(40, 120), "sit": r(100, 260),
            "sleep": r(300, 700), "beg": r(160, 240), "purr": r(70, 110),
            "go_beg": 200, "goto_bed": 10 ** 9, "run": 10 ** 9, "ready": 10 ** 9,
            "drag": 10 ** 9, "air": 10 ** 9,
        }.get(st)
        if self.state_ticks is None:  # tek seferlik animasyonlar
            frames, per, _ = ANIMS[st]
            self.state_ticks = len(frames) * per
        if st == "walk" and random.random() < 0.35:
            self.dir = "l" if self.dir == "r" else "r"
        self.draw()

    def change(self, st):
        """Durum değiştir; minderdeyse ve hareket gerekiyorsa önce aşağı atla."""
        if st == "goto_bed" and not self.show_bed:
            st = "sleep"
        if st == "goto_bed" and self.on_bed:
            st = "sleep"
        if self.on_bed and st in MOVING:
            self.on_bed = False
            self.dir = "l"
            self.jump(-1.6, -2.4, st)
            return
        if st == "sleep" and self.show_bed and not self.on_bed and random.random() < 0.85:
            st = "goto_bed"
        self.set_state(st)

    def pick(self, options):
        r, acc = random.random(), 0.0
        for st, p in options:
            acc += p
            if r < acc:
                return st
        return options[-1][0]

    def next_state(self):
        st = self.state
        if self.play_ticks > 0 and st in ("land", "idle", "sit"):
            return self.set_state("run")
        if st == "walk":
            nxt = self.pick([("idle", .2), ("sit", .25), ("stretch", .07), ("play", .08),
                             ("go_beg", .1), ("sleep", .08), ("walk", 1)])
        elif st == "idle":
            nxt = self.pick([("walk", .45), ("sit", .2), ("play", .15), ("go_beg", .1), ("idle", 1)])
        elif st == "sit":
            nxt = self.pick([("yawn", .25), ("sleep", .25), ("play", .1), ("go_beg", .1), ("walk", 1)])
        elif st == "yawn":
            if self.came_from_sleep:
                nxt = self.pick([("stretch", .6), ("walk", 1)])
            else:
                nxt = self.pick([("sleep", .4), ("sit", .2), ("walk", 1)])
        elif st == "sleep":
            nxt = "yawn"
        elif st == "beg":   # kimse sevmedi, küstü gitti
            self.dir = "l" if self.dir == "r" else "r"
            nxt = "walk"
        elif st == "purr":
            nxt = self.pick([("sit", .4), ("sleep", .3), ("walk", 1)])
        elif st == "go_beg":
            nxt = "beg"
        elif st == "land":
            nxt = self.after_land
        else:
            nxt = "walk"
        self.came_from_sleep = st == "sleep"
        if nxt == "play":
            return self.start_play()
        if nxt == "go_beg":
            if self.beg_cooldown > 0:
                nxt = "walk"
            else:
                self.beg_cooldown = random.randint(900, 2400)
        self.change(nxt)

    # ---------- eylemler ----------
    def jump(self, vx, vy, then):
        """vx, vy sprite pikseli/tick cinsinden; ölçekle çarpılır."""
        self.vx = vx * self.scale
        self.vy = vy * self.scale
        if self.vx:
            self.dir = "r" if self.vx > 0 else "l"
        self.after_land = then
        self.set_state("air")

    def hop(self, big=False):
        if self.state in ("air", "drag"):
            return
        if self.on_bed:
            return self.change("walk")
        sgn = 1 if self.dir == "r" else -1
        vy = -random.uniform(3.4, 4.2) if big else -random.uniform(2.2, 3.0)
        then = self.state if self.state in ("walk", "run", "idle", "sit") else "idle"
        self.jump(sgn * random.uniform(0.8, 1.4), vy, then)

    def start_play(self):
        self.play_ticks = random.randint(260, 520)
        self.change("run")

    def wake(self):
        if self.state == "sleep":
            self.came_from_sleep = True
            self.set_state("yawn")

    def gravity(self):
        return 0.4 * self.scale

    # ---------- çizim ----------
    def draw(self):
        frames = ANIMS[self.state][0]
        name, i = frames[min(self.frame, len(frames) - 1)]
        self.canvas.itemconfig(self.sprite, image=self.imgs[(name, i, self.dir)])
        if self.state == "beg":
            s = self.scale
            bx = 19 * s if self.dir == "r" else 1 * s
            self.canvas.coords(self.bubble, bx, 0)
            self.canvas.itemconfig(self.bubble, image=self.bubble_imgs[self.dir], state="normal")
        else:
            self.canvas.itemconfig(self.bubble, state="hidden")
        self.canvas.tag_raise("heart")

    def place(self):
        self.root.geometry(f"{self.w}x{self.h}+{int(self.x)}+{int(self.y)}")

    def advance_frame(self):
        st = self.state
        frames, per, loop = ANIMS[st]
        self.tick_in_frame += 1
        if st == "idle":
            if self.frame == 1 and self.tick_in_frame > 3:
                self.frame, self.tick_in_frame = 0, 0
            elif self.frame == 0 and random.random() < 0.02:
                self.frame, self.tick_in_frame = 1, 0
        elif st == "sit":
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
            n = len(frames)
            self.frame = (self.frame + 1) % n if loop else min(self.frame + 1, n - 1)

    # ---------- kalpler ----------
    def spawn_heart(self):
        s = max(2, self.scale // 2)
        hx = self.w * (0.72 if self.dir == "r" else 0.28) + random.randint(-8, 8) * s // 2
        hy = PAD * self.scale + random.randint(-2, 4) * s
        pattern = [".X.X.", "XXXXX", "XXXXX", ".XXX.", "..X.."]
        items = []
        for py, row in enumerate(pattern):
            for px, c in enumerate(row):
                if c == "X":
                    items.append(self.canvas.create_rectangle(
                        hx + (px - 2.5) * s, hy + py * s, hx + (px - 1.5) * s, hy + (py + 1) * s,
                        fill="#e8506a", outline="", tags="heart"))
        self.hearts.append([items, 26])

    def update_hearts(self):
        for h in self.hearts:
            for it in h[0]:
                self.canvas.move(it, 0, -max(1, self.scale // 2))
            h[1] -= 1
            if h[1] <= 0:
                for it in h[0]:
                    self.canvas.delete(it)
        self.hearts = [h for h in self.hearts if h[1] > 0]

    def loved(self):
        """Sevildiğinde: sevgi istiyorsa mırlar."""
        if self.state in ("beg", "go_beg", "sit", "idle", "walk"):
            self.play_ticks = 0
            self.set_state("purr")

    def pet(self):
        for _ in range(random.randint(2, 3)):
            self.spawn_heart()
        if self.state == "sleep":
            self.wake()
        else:
            self.loved()

    # ---------- fare ----------
    def on_hover(self, e):
        if self.drag_off is not None:
            return
        if self.last_motion is not None:
            lx, ly = self.last_motion
            self.rub += math.hypot(e.x_root - lx, e.y_root - ly)
        self.last_motion = (e.x_root, e.y_root)
        if self.rub > 140:   # yeterince okşandı
            self.rub = 0
            self.spawn_heart()
            if self.state == "purr":
                self.state_ticks += 20
            elif self.state != "sleep":
                self.loved()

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
            self.on_bed = False
            self.set_state("drag")
        self.x = e.x_root - self.drag_off[0]
        self.y = e.y_root - self.drag_off[1]
        self.place()

    def on_release(self, e):
        if self.drag_moved:
            self.jump(0, 0, "sit" if random.random() < 0.5 else "idle")
        else:
            self.pet()
        self.drag_off = None
        self.drag_moved = False

    # ---------- ana döngü ----------
    def tick(self):
        try:
            self.step()
        finally:
            self.root.after(TICK_MS, self.tick)

    def step(self):
        left, top, right, bottom = work_area(self.root)
        s = self.scale
        st = self.state
        mx, my = self.root.winfo_pointerxy()
        center = self.x + self.w / 2
        if self.play_ticks > 0:
            self.play_ticks -= 1
        if self.beg_cooldown > 0:
            self.beg_cooldown -= 1

        if st == "air":
            self.vy += self.gravity()
            self.x += self.vx
            self.y += self.vy
            if self.x < left or self.x + self.w > right:
                self.x = max(left, min(self.x, right - self.w))
                self.vx = -self.vx * 0.3
            floor = self.floor()
            if self.vy > 0 and self.y >= floor:
                self.y = floor
                self.vx = self.vy = 0
                self.set_state("land")

        elif st == "drag":
            pass

        elif st == "walk":
            self.x += (0.75 * s) if self.dir == "r" else -(0.75 * s)
            if random.random() < 0.006:
                self.hop()

        elif st == "goto_bed":
            tx = self.bed_cat_x()
            if abs(tx - self.x) <= 3 * s:
                self.x = tx
                self.on_bed = True
                self.jump(0, -2.6, "sleep")   # mindere hop!
            else:
                self.dir = "r" if tx > self.x else "l"
                self.x += (0.9 * s) * (1 if self.dir == "r" else -1)

        elif st == "go_beg":
            dx = mx - center
            if abs(dx) < self.w * 0.9:
                self.dir = "r" if dx > 0 else "l"
                self.set_state("beg")
            else:
                self.dir = "r" if dx > 0 else "l"
                self.x += (1.1 * s) * (1 if dx > 0 else -1)

        elif st in ("run", "ready"):
            dx = mx - center
            if self.play_ticks <= 0:
                self.set_state("sit")
            elif abs(dx) > self.w * (0.6 if st == "ready" else 0.3):
                if st != "run":
                    self.set_state("run")
                self.dir = "r" if dx > 0 else "l"
                self.x += min(abs(dx), 1.9 * s) * (1 if dx > 0 else -1)
            else:
                if st != "ready":
                    self.set_state("ready")
                head_y = self.y + PAD * s
                if my < head_y and random.random() < 0.06:
                    # fareye atla!
                    height = min(head_y - my + 8 * s, 60 * s)
                    vy = -math.sqrt(2 * self.gravity() * height) / s
                    self.jump(dx / s * 0.08, vy, "run")
                elif random.random() < 0.01:
                    self.hop()

        elif st in ("beg", "purr"):
            self.dir = "r" if mx > center else "l"

        # zemine sabitle / ekran kenarı
        if self.state not in ("air", "drag"):
            self.y = self.floor()
            if self.x <= left:
                self.x, self.dir = left, "r"
            elif self.x + self.w >= right:
                self.x, self.dir = right - self.w, "l"

        if self.state == "purr" and random.random() < 0.06:
            self.spawn_heart()

        if self.state not in ("air", "drag", "goto_bed", "run", "ready"):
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

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    Fadil().run()
