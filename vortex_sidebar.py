"""
================================================================================
  VORTEX-SCREEN // CYBERPUNK HUD DOCK v3.0
  Hecho con dedicacion por Faundezz21
  - Renderizado vectorial personalizado en Canvas (tarjetas redondeadas,
    iconos geometricos vectoriales, efectos neon hover/click, contador REC en vivo)
  - Inicia Vortex-Screen a 120 FPS (Direct3D11) con CERO ventanas CMD
  - Aplica icono transparente oficial (WM_SETICON) y titulo limpio
================================================================================
"""

import os
import sys
import time
import math
import re
import subprocess
import threading
import datetime
import ctypes
from ctypes import wintypes
import tkinter as tk
from tkinter import filedialog, messagebox

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BIN_DIR = os.path.join(BASE_DIR, "bin")
ADB_EXE = os.path.join(BIN_DIR, "adb.exe")
ENGINE_EXE = os.path.join(BIN_DIR, "vortex-engine.exe")
ICON_PNG = os.path.join(BIN_DIR, "icon.png")
ICON_ICO = os.path.join(BIN_DIR, "vortex.ico")
LOGO_DOCK_PNG = os.path.join(BIN_DIR, "logo_dock.png")
REC_DIR = os.path.join(BASE_DIR, "recordings")
SNAP_DIR = os.path.join(BASE_DIR, "screenshots")
DOWNLOAD_DIR = os.path.join(BASE_DIR, "Descargas_del_Telefono")
ENGINE_LOG = os.path.join(BASE_DIR, "vortex-engine.log")
INPUT_MODE_FILE = os.path.join(BASE_DIR, "vortex_input_mode.txt")
REFRESH_BACKUP_FILE = os.path.join(BASE_DIR, "vortex_refresh_backup.txt")

for d in [REC_DIR, SNAP_DIR, DOWNLOAD_DIR]:
    os.makedirs(d, exist_ok=True)

WINDOW_TITLE = "Vortex-Screen v3.0 - Hecho por Faundezz21"
CREATE_NO_WINDOW = 0x08000000

# Win32 API definitions
user32 = ctypes.windll.user32
WM_SETICON = 0x0080
ICON_SMALL = 0
ICON_BIG = 1
IMAGE_ICON = 1
LR_LOADFROMFILE = 0x0010

class RECT(ctypes.Structure):
    _fields_ = [
        ('left', wintypes.LONG),
        ('top', wintypes.LONG),
        ('right', wintypes.LONG),
        ('bottom', wintypes.LONG)
    ]


class VortexSidebar:
    DOCK_W = 96
    DOCK_H = 388

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Vortex Dock")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.config(bg="#010203")
        self.root.withdraw()

        if os.path.exists(ICON_ICO):
            try:
                self.root.iconbitmap(ICON_ICO)
            except Exception:
                pass

        self.target_hwnd = None
        self.icon_applied = False
        self.engine_proc = None
        self.engine_log = None
        self.log_watcher_started = False
        self.restarting = False
        self.uhid_mode = self.load_uhid_mode()
        self.start_time = time.time()

        self.is_recording = False
        self.record_start_ts = 0
        self.record_proc = None
        self.current_record_file = None
        self.remote_mp4 = None
        self.pulse_phase = 0

        self.h_icon_small = None
        self.h_icon_big = None
        if os.path.exists(ICON_ICO):
            self.h_icon_small = user32.LoadImageW(0, ICON_ICO, IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
            self.h_icon_big = user32.LoadImageW(0, ICON_ICO, IMAGE_ICON, 64, 64, LR_LOADFROMFILE)

        self.logo_img = None
        try:
            if os.path.exists(LOGO_DOCK_PNG):
                self.logo_img = tk.PhotoImage(file=LOGO_DOCK_PNG)  # 36x36 nitido
            elif os.path.exists(ICON_PNG):
                self.logo_img = tk.PhotoImage(file=ICON_PNG).subsample(7, 7)
        except Exception:
            self.logo_img = None

        self.tip_win = None
        self.cards = []
        self.hovered_card = None

        self.setup_canvas_ui()
        if self.uhid_mode:
            self.set_status("UHID", "#b18cff")
        self.ensure_engine_running()
        self.snap_timer()
        self.anim_timer()

    # -------------------------------------------------------------------------
    # Paleta y helpers de dibujo  —  estilo "instrumento": cuerpo mate color hueso,
    # teclas fisicas que se hunden, mini LCD y LEDs. Un solo acento (naranja senal).
    # -------------------------------------------------------------------------
    BG = "#010203"          # color clave: se vuelve transparente (esquinas reales)
    BODY = "#e7e3da"
    BODY_EDGE = "#bdb6a8"
    KEY = "#f5f3ee"
    KEY_HOVER = "#ffffff"
    KEY_EDGE = "#c9c2b4"
    KEY_LIP = "#a9a192"     # canto inferior de la tecla (da el relieve)
    INK = "#1d1c1a"
    INK_DIM = "#77716a"
    ACCENT = "#ff4f1a"
    LED_OFF = "#cfc8bb"
    LCD_BG = "#b5c09f"
    LCD_INK = "#1f2a18"
    LCD_GHOST = "#a7b391"   # segmentos "apagados" del LCD
    MONO = "Consolas"
    RADIUS = 14
    KEY_DROP = 2            # cuanto se hunde una tecla al presionarla

    @staticmethod
    def mix(c1, c2, t):
        t = max(0.0, min(1.0, t))
        a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
        b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
        return "#%02x%02x%02x" % tuple(round(x * t + y * (1 - t)) for x, y in zip(a, b))

    def round_rect_pts(self, x1, y1, x2, y2, r=8):
        return [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1
        ]

    def draw_rounded_rect(self, x1, y1, x2, y2, r=8, **kwargs):
        return self.canvas.create_polygon(self.round_rect_pts(x1, y1, x2, y2, r), smooth=True, **kwargs)

    def screw(self, x, y):
        self.canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#d4cec2", outline=self.BODY_EDGE)
        self.canvas.create_line(x - 2, y + 1.5, x + 2, y - 1.5, fill="#9c9587")

    def engraved(self, y, text):
        # Rotulo "grabado" en el cuerpo: texto + regla fina
        tid = self.canvas.create_text(12, y, text=text, anchor="w", fill=self.INK_DIM, font=(self.MONO, -8))
        x2 = self.canvas.bbox(tid)[2] + 5
        self.canvas.create_line(x2, y, self.DOCK_W - 12, y, fill=self.BODY_EDGE)
        self.canvas.create_line(x2, y + 1, self.DOCK_W - 12, y + 1, fill="#f4f1ea")

    def setup_canvas_ui(self):
        W, H = self.DOCK_W, self.DOCK_H
        self.canvas = tk.Canvas(self.root, width=W, height=H, bg=self.BG, highlightthickness=0, bd=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        try:
            self.root.attributes("-transparentcolor", self.BG)
        except Exception:
            pass

        # Cuerpo
        self.draw_rounded_rect(0, 0, W - 1, H - 1, r=self.RADIUS, fill=self.BODY, outline=self.BODY_EDGE, width=1)
        self.canvas.create_line(self.RADIUS, 1, W - self.RADIUS, 1, fill="#f7f4ee")   # luz en el canto
        for x, y in ((9, 9), (W - 10, 9), (9, H - 10), (W - 10, H - 10)):
            self.screw(x, y)

        # Mini LCD
        lx1, ly1, lx2, ly2 = 12, 20, W - 12, 64
        self.draw_rounded_rect(lx1 - 3, ly1 - 3, lx2 + 3, ly2 + 3, r=6, fill="#2b2a27", outline="")
        self.draw_rounded_rect(lx1, ly1, lx2, ly2, r=3, fill=self.LCD_BG, outline="")
        self.canvas.create_line(lx1 + 3, ly1 + 1, lx2 - 3, ly1 + 1, fill=self.mix("#000000", self.LCD_BG, 0.18))
        self.canvas.create_text(lx1 + 5, ly1 + 10, text="VORTEX", anchor="w", fill=self.LCD_INK,
                                font=(self.MONO, -10, "bold"))
        self.lcd_dot = self.canvas.create_oval(lx2 - 11, ly1 + 6, lx2 - 5, ly1 + 12, fill=self.LCD_INK, outline="")
        self.canvas.create_text(lx1 + 5, ly2 - 11, text="8888888888", anchor="w", fill=self.LCD_GHOST,
                                font=(self.MONO, -11, "bold"))
        self.status_txt = self.canvas.create_text(lx1 + 5, ly2 - 11, text="120HZ", anchor="w",
                                                  fill=self.LCD_INK, font=(self.MONO, -11, "bold"))
        self.status_dot = self.status_bg = None

        # Teclas principales (rejilla 2 x 3)
        self.engraved(78, "ACCION")
        pad, gap = 12, 8
        kw = (W - 2 * pad - gap) // 2
        kh = 34
        y = 88
        grid = [
            [("rec", "GRABAR", "Grabar pantalla en MP4", self.toggle_recording, self.icon_rec),
             ("cam", "FOTO", "Captura de pantalla", self.take_screenshot, self.icon_camera)],
            [("up", "ENVIAR", "Enviar archivos o APK al telefono", self.upload_file, self.icon_upload),
             ("dw", "TRAER", "Descargar archivos del telefono", self.download_files, self.icon_download)],
            [("rot", "ROTAR", "Rotar pantalla", self.rotate_screen, self.icon_rotate),
             ("off", "PANEL", "Apagar / encender la pantalla del telefono", self.toggle_screen_power, self.icon_power)],
        ]
        for row in grid:
            for i, (cid, label, tip, cmd, icon_fn) in enumerate(row):
                x1 = pad + i * (kw + gap)
                self.create_card(cid, x1, y, x1 + kw, y + kh, label, tip, cmd, icon_fn)
            y += kh + 22

        # Control
        y += 2
        self.engraved(y, "CONTROL")
        y += 10
        self.create_card("vdown", pad, y, pad + kw, y + 26, "VOL-", "Bajar volumen",
                         lambda: self.adjust_volume("lower"), self.icon_vol_down, compact=True)
        self.create_card("vup", pad + kw + gap, y, W - pad, y + 26, "VOL+", "Subir volumen",
                         lambda: self.adjust_volume("raise"), self.icon_vol_up, compact=True)
        y += 26 + 8
        w3 = (W - 2 * pad - 2 * 6) // 3
        nav = [("nav_back", "Atras", self.nav_back, self.icon_nav_back),
               ("nav_home", "Inicio", self.nav_home, self.icon_nav_home),
               ("nav_recents", "Apps recientes", self.nav_recents, self.icon_nav_recents)]
        for i, (cid, tip, cmd, icon_fn) in enumerate(nav):
            x1 = pad + i * (w3 + 6)
            x2 = W - pad if i == 2 else x1 + w3
            self.create_card(cid, x1, y, x2, y + 26, "", tip, cmd, icon_fn, compact=True)
        y += 26 + 16

        # Salir: tecla ancha con acento
        self.create_card("close", pad, y, W - pad, y + 24, "SALIR", "Cerrar Vortex-Screen",
                         self.close_all, self.icon_close, compact=True, accent=self.ACCENT)

        self.canvas.bind("<Motion>", self.on_mouse_move)
        self.canvas.bind("<Leave>", self.on_mouse_leave)
        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)

    def set_status(self, text, color=None):
        # El estado se muestra en el LCD (el color se ignora: el LCD es monocromo)
        try:
            self.canvas.itemconfig(self.status_txt, text=str(text).upper().replace(" ", "")[:10])
        except Exception:
            pass

    def create_card(self, cid, x1, y1, x2, y2, label, tooltip, command, icon_fn, compact=False, accent=None):
        ink = accent or self.INK
        lip_id = self.draw_rounded_rect(x1, y1 + self.KEY_DROP, x2, y2 + self.KEY_DROP, r=5,
                                        fill=self.KEY_LIP, outline="")
        bg_id = self.draw_rounded_rect(x1, y1, x2, y2, r=5, fill=self.KEY, outline=self.KEY_EDGE, width=1)
        shine_id = self.canvas.create_line(x1 + 4, y1 + 1, x2 - 4, y1 + 1, fill="#ffffff")
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2

        icon_items, lbl_id, led_id = [], None, None
        if not compact:
            icon_items = icon_fn(cx, cy, ink) if icon_fn else []
            if cid == "rec" and len(icon_items) > 1:
                self.canvas.itemconfig(icon_items[1], fill=self.ACCENT)  # el punto de grabar en naranja
            # Rotulo debajo de la tecla, en el cuerpo
            lbl_id = self.canvas.create_text(cx, y2 + 11, text=label, fill=self.INK_DIM, font=(self.MONO, -9, "bold"))
            led_id = self.canvas.create_oval(x2 - 8, y1 + 4, x2 - 4, y1 + 8, fill=self.LED_OFF, outline="")
        else:
            if label and icon_fn and cid == "close":
                icon_items = icon_fn(cx - 16, cy, ink)
                lbl_id = self.canvas.create_text(cx + 5, cy, text=label, fill=ink, font=(self.MONO, -9, "bold"))
            elif label:
                lbl_id = self.canvas.create_text(cx, cy, text=label, fill=ink, font=(self.MONO, -9, "bold"))
            elif icon_fn:
                icon_items = icon_fn(cx, cy, ink)

        moving = [bg_id, shine_id] + list(icon_items) + ([led_id] if led_id else [])
        if compact and lbl_id:
            moving.append(lbl_id)
        card = {
            "id": cid, "x1": x1, "y1": y1, "x2": x2, "y2": y2 + self.KEY_DROP,
            "bg_id": bg_id, "lip_id": lip_id, "shine_id": shine_id, "led_id": led_id,
            "chip_id": None, "bar_id": None, "lbl_id": lbl_id, "icon_items": icon_items,
            "moving": moving, "pressed": False, "label": label, "accent": ink,
            "tooltip": tooltip, "command": command, "compact": compact, "active": False,
        }
        self.cards.append(card)
        return card

    def press_key(self, c, down):
        if c["pressed"] == down:
            return
        c["pressed"] = down
        d = self.KEY_DROP if down else -self.KEY_DROP
        for item in c["moving"]:
            self.canvas.move(item, 0, d)

    def paint_card(self, c, state):
        # state: "idle" | "hover" | "press"
        fill = self.KEY_HOVER if state in ("hover", "press") else self.KEY
        edge = self.INK_DIM if state == "hover" else (self.INK if state == "press" else self.KEY_EDGE)
        self.canvas.itemconfig(c["bg_id"], fill=fill, outline=edge)
        self.press_key(c, state == "press")
        if c["led_id"]:
            self.canvas.itemconfig(c["led_id"], fill=self.ACCENT if c.get("active") else self.LED_OFF)
        if c["lbl_id"] and not c["compact"]:
            self.canvas.itemconfig(c["lbl_id"], fill=self.INK if (state != "idle" or c.get("active")) else self.INK_DIM)

    def set_card_active(self, cid, active, label=None):
        c = next((x for x in self.cards if x["id"] == cid), None)
        if not c:
            return
        c["active"] = active
        self.paint_card(c, "hover" if c is self.hovered_card else "idle")

    # -------------------------------------------------------------------------
    # Iconos vectoriales
    # -------------------------------------------------------------------------
    def icon_rec(self, cx, cy, col):
        o1 = self.canvas.create_oval(cx - 7, cy - 7, cx + 7, cy + 7, outline=col, width=1.6)
        o2 = self.canvas.create_oval(cx - 3.5, cy - 3.5, cx + 3.5, cy + 3.5, fill=col, outline="")
        return [o1, o2]

    def icon_upload(self, cx, cy, col):
        i1 = self.canvas.create_line(cx - 7, cy + 2, cx - 7, cy + 6, cx + 7, cy + 6, cx + 7, cy + 2,
                                     fill=col, width=1.8, joinstyle=tk.ROUND, capstyle=tk.ROUND)
        i2 = self.canvas.create_line(cx, cy + 2, cx, cy - 7, fill=col, width=1.8, capstyle=tk.ROUND)
        i3 = self.canvas.create_line(cx - 4, cy - 3, cx, cy - 7, cx + 4, cy - 3, fill=col, width=1.8,
                                     joinstyle=tk.ROUND, capstyle=tk.ROUND)
        return [i1, i2, i3]

    def icon_download(self, cx, cy, col):
        i1 = self.canvas.create_line(cx - 7, cy + 2, cx - 7, cy + 6, cx + 7, cy + 6, cx + 7, cy + 2,
                                     fill=col, width=1.8, joinstyle=tk.ROUND, capstyle=tk.ROUND)
        i2 = self.canvas.create_line(cx, cy - 7, cx, cy + 2, fill=col, width=1.8, capstyle=tk.ROUND)
        i3 = self.canvas.create_line(cx - 4, cy - 2, cx, cy + 2, cx + 4, cy - 2, fill=col, width=1.8,
                                     joinstyle=tk.ROUND, capstyle=tk.ROUND)
        return [i1, i2, i3]

    def icon_camera(self, cx, cy, col):
        i1 = self.draw_rounded_rect(cx - 8, cy - 4, cx + 8, cy + 6, r=3, outline=col, fill="", width=1.6)
        i2 = self.canvas.create_line(cx - 3, cy - 4, cx - 2, cy - 7, cx + 2, cy - 7, cx + 3, cy - 4,
                                     fill=col, width=1.6, joinstyle=tk.ROUND)
        i3 = self.canvas.create_oval(cx - 3, cy - 2, cx + 3, cy + 4, outline=col, width=1.5)
        return [i1, i2, i3]

    def icon_power(self, cx, cy, col):
        i1 = self.canvas.create_arc(cx - 7, cy - 6, cx + 7, cy + 8, start=125, extent=290,
                                    style=tk.ARC, outline=col, width=1.8)
        i2 = self.canvas.create_line(cx, cy - 8, cx, cy, fill=col, width=1.8, capstyle=tk.ROUND)
        return [i1, i2]

    def icon_rotate(self, cx, cy, col):
        # Telefono girado + flecha curva
        # Flecha circular de 3/4 de vuelta con punta, alrededor de un punto central
        r = 7
        i1 = self.canvas.create_arc(cx - r, cy - r, cx + r, cy + r, start=70, extent=280,
                                    style=tk.ARC, outline=col, width=1.8)
        # Punta en el extremo de 70 grados, apuntando en sentido horario
        th = math.radians(70)
        px, py = cx + r * math.cos(th), cy - r * math.sin(th)
        dx, dy = math.sin(th), math.cos(th)      # tangente horaria
        nx, ny = -dy, dx                          # normal
        i2 = self.canvas.create_polygon(px + 4 * dx, py + 4 * dy,
                                        px - 1 * dx + 3.5 * nx, py - 1 * dy + 3.5 * ny,
                                        px - 1 * dx - 3.5 * nx, py - 1 * dy - 3.5 * ny,
                                        fill=col, outline="")
        return [i1, i2]

    def icon_speaker(self, cx, cy, col):
        return [self.canvas.create_polygon(cx - 5, cy - 2, cx - 2, cy - 2, cx + 2, cy - 6, cx + 2, cy + 6,
                                           cx - 2, cy + 2, cx - 5, cy + 2, fill=col, outline="")]

    def icon_vol_down(self, cx, cy, col):
        items = self.icon_speaker(cx - 4, cy, col)
        items.append(self.canvas.create_line(cx + 2, cy, cx + 8, cy, fill=col, width=1.8, capstyle=tk.ROUND))
        return items

    def icon_vol_up(self, cx, cy, col):
        items = self.icon_speaker(cx - 4, cy, col)
        items.append(self.canvas.create_line(cx + 2, cy, cx + 8, cy, fill=col, width=1.8, capstyle=tk.ROUND))
        items.append(self.canvas.create_line(cx + 5, cy - 3, cx + 5, cy + 3, fill=col, width=1.8, capstyle=tk.ROUND))
        return items

    def icon_nav_back(self, cx, cy, col):
        return [self.canvas.create_polygon(cx + 4, cy - 5, cx - 4, cy, cx + 4, cy + 5,
                                           outline=col, fill="", width=1.6, joinstyle=tk.ROUND)]

    def icon_nav_home(self, cx, cy, col):
        return [self.canvas.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, outline=col, width=1.8)]

    def icon_nav_recents(self, cx, cy, col):
        return [self.draw_rounded_rect(cx - 5, cy - 5, cx + 5, cy + 5, r=2, outline=col, fill="", width=1.6)]

    def icon_close(self, cx, cy, col):
        i1 = self.canvas.create_line(cx - 4, cy - 4, cx + 4, cy + 4, fill=col, width=1.8, capstyle=tk.ROUND)
        i2 = self.canvas.create_line(cx + 4, cy - 4, cx - 4, cy + 4, fill=col, width=1.8, capstyle=tk.ROUND)
        return [i1, i2]

    # -------------------------------------------------------------------------
    # Hover, tooltip y clic
    # -------------------------------------------------------------------------
    def card_at(self, x, y):
        for c in self.cards:
            if c["x1"] <= x <= c["x2"] and c["y1"] <= y <= c["y2"]:
                return c
        return None

    def on_mouse_move(self, event):
        c = self.card_at(event.x, event.y)
        if c != self.hovered_card:
            if self.hovered_card:
                self.set_card_hover(self.hovered_card, False)
            self.hovered_card = c
            if c:
                self.set_card_hover(c, True)
                self.root.config(cursor="hand2")
                self.show_tooltip(c)
            else:
                self.root.config(cursor="")
                self.hide_tooltip()

    def on_mouse_leave(self, event):
        if self.hovered_card:
            self.set_card_hover(self.hovered_card, False)
            self.hovered_card = None
        self.root.config(cursor="")
        self.hide_tooltip()

    def set_card_hover(self, c, hovered):
        self.paint_card(c, "hover" if hovered else "idle")

    def on_mouse_down(self, event):
        c = self.card_at(event.x, event.y)
        if c:
            self.paint_card(c, "press")

    def on_mouse_up(self, event):
        for k in self.cards:
            if k["pressed"]:
                self.paint_card(k, "idle")
        c = self.card_at(event.x, event.y)
        if c:
            self.set_card_hover(c, True)
            if c["command"]:
                c["command"]()

    def show_tooltip(self, c):
        self.hide_tooltip()
        if not c.get("tooltip"):
            return
        tw = tk.Toplevel(self.root)
        tw.wm_overrideredirect(True)
        tw.attributes("-topmost", True)
        tw.config(bg=self.INK)
        tk.Label(tw, text=c["tooltip"], font=(self.MONO, 9), fg=self.BODY, bg=self.INK,
                 padx=8, pady=4).pack()
        tw.update_idletasks()
        x = self.root.winfo_rootx() - tw.winfo_width() - 6
        y = self.root.winfo_rooty() + (c["y1"] + c["y2"]) // 2 - tw.winfo_height() // 2
        tw.wm_geometry(f"+{x}+{y}")
        self.tip_win = tw

    def hide_tooltip(self):
        if self.tip_win:
            try:
                self.tip_win.destroy()
            except Exception:
                pass
            self.tip_win = None

    def anim_timer(self):
        # Grabando: LED de la tecla y punto del LCD parpadean, el LCD muestra el tiempo
        self.pulse_phase = (self.pulse_phase + 1) % 10
        rec = next((c for c in self.cards if c["id"] == "rec"), None)
        if self.is_recording and rec:
            on = self.pulse_phase < 5
            elapsed = int(time.time() - self.record_start_ts)
            mins, secs = divmod(elapsed, 60)
            rec["active"] = True
            self.canvas.itemconfig(rec["led_id"], fill=self.ACCENT if on else self.LED_OFF)
            self.canvas.itemconfig(self.lcd_dot, fill=self.LCD_INK if on else self.LCD_BG)
            self.canvas.itemconfig(self.status_txt, text=f"REC {mins:02d}:{secs:02d}")
            self.was_recording = True
        elif getattr(self, "was_recording", False):
            self.was_recording = False
            if rec:
                rec["active"] = False
                self.paint_card(rec, "idle")
            self.canvas.itemconfig(self.lcd_dot, fill=self.LCD_INK)
            self.reset_status()
        self.root.after(100, self.anim_timer)

    # -------------------------------------------------------------------------
    # Engine & ADB Actions (Android 15 & 16+ Ready)
    # -------------------------------------------------------------------------
    def unlock_android15_permissions(self):
        def _unlock():
            dev = self.get_active_device()
            base = [ADB_EXE] + (["-s", dev] if dev else [])
            for op in ("WRITE_SETTINGS", "PROJECT_MEDIA"):
                try:
                    subprocess.run(
                        base + ["shell", "appops", "set", "com.android.shell", op, "allow"],
                        creationflags=CREATE_NO_WINDOW,
                        timeout=4
                    )
                except Exception:
                    pass
            self.lock_120hz(base)
        threading.Thread(target=_unlock, daemon=True).start()

    def lock_120hz(self, base):
        # HyperOS/MIUI baja la pantalla a 60 Hz cuando no hay movimiento y la captura
        # sigue esa frecuencia: fijamos el minimo en 120 Hz mientras Vortex este abierto.
        if getattr(self, "refresh_base", None):
            return
        try:
            res = subprocess.run(base + ["shell", "settings", "get", "system", "min_refresh_rate"],
                                 capture_output=True, text=True, timeout=4, creationflags=CREATE_NO_WINDOW)
            current = res.stdout.strip() or "null"
            # Si una sesion anterior se cerro mal, el valor original quedo guardado en disco:
            # usar ese y no el "120" que dejo puesto Vortex.
            try:
                with open(REFRESH_BACKUP_FILE, "r", encoding="utf-8") as f:
                    self.prev_min_refresh = f.read().strip() or "null"
            except Exception:
                self.prev_min_refresh = current
                with open(REFRESH_BACKUP_FILE, "w", encoding="utf-8") as f:
                    f.write(current)
            subprocess.run(base + ["shell", "settings", "put", "system", "min_refresh_rate", "120"],
                           capture_output=True, timeout=4, creationflags=CREATE_NO_WINDOW)
            self.refresh_base = base
        except Exception:
            pass

    def restore_refresh_rate(self):
        base = getattr(self, "refresh_base", None)
        if not base:
            return
        prev = getattr(self, "prev_min_refresh", "null")
        cmd = ["delete", "system", "min_refresh_rate"] if prev in ("null", "") else \
              ["put", "system", "min_refresh_rate", prev]
        try:
            res = subprocess.run(base + ["shell", "settings"] + cmd, capture_output=True,
                                 timeout=4, creationflags=CREATE_NO_WINDOW)
            if res.returncode == 0 and os.path.exists(REFRESH_BACKUP_FILE):
                os.remove(REFRESH_BACKUP_FILE)
        except Exception:
            pass
        self.refresh_base = None

    def load_uhid_mode(self):
        try:
            with open(INPUT_MODE_FILE, "r", encoding="utf-8") as f:
                return f.read().strip().lower() == "uhid"
        except Exception:
            return False

    def save_uhid_mode(self, enabled):
        try:
            if enabled:
                with open(INPUT_MODE_FILE, "w", encoding="utf-8") as f:
                    f.write("uhid")
            elif os.path.exists(INPUT_MODE_FILE):
                os.remove(INPUT_MODE_FILE)
        except Exception:
            pass

    def ensure_engine_running(self):
        self.unlock_android15_permissions()
        hwnd = self.find_vortex_hwnd()
        if hwnd:
            return
        self.start_engine()

    def start_engine(self):
        env = os.environ.copy()
        env["SCRCPY_SERVER_PATH"] = os.path.join(BIN_DIR, "scrcpy-server")
        env["SCRCPY_ICON_PATH"] = ICON_PNG
        env["SCRCPY_ICON_DIR"] = BIN_DIR
        env["ADB"] = ADB_EXE
        args = [
            ENGINE_EXE,
            f"--window-title={WINDOW_TITLE}",
            "--max-fps=120",
            "--video-bit-rate=16M",
            "--stay-awake"
        ]
        if self.uhid_mode:
            # Teclado y mouse como hardware USB virtual: funciona aunque Android
            # bloquee INJECT_EVENTS (Xiaomi/HyperOS, ColorOS, etc. en Android 15+)
            args += ["--keyboard=uhid", "--mouse=uhid"]
        try:
            if self.engine_log:
                try:
                    self.engine_log.close()
                except Exception:
                    pass
            self.engine_log = open(ENGINE_LOG, "w", encoding="utf-8", errors="replace")
            self.engine_log.write("[vortex] " + " ".join(args[1:]) + "\n")
            self.engine_log.flush()
            self.engine_proc = subprocess.Popen(
                args,
                cwd=BASE_DIR,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=self.engine_log,
                stderr=subprocess.STDOUT,
                creationflags=CREATE_NO_WINDOW
            )
        except Exception:
            pass
        if not self.log_watcher_started:
            self.log_watcher_started = True
            threading.Thread(target=self.watch_engine_log, daemon=True).start()

    def watch_engine_log(self):
        # Detecta cuando Android rechaza el control (INJECT_EVENTS) y cambia a modo UHID
        pos = 0
        while True:
            time.sleep(1.0)
            try:
                with open(ENGINE_LOG, "r", encoding="utf-8", errors="replace") as f:
                    f.seek(0, os.SEEK_END)
                    size = f.tell()
                    if size < pos:
                        pos = 0  # el log se reinicio
                    f.seek(pos)
                    chunk = f.read()
                    pos = f.tell()
            except Exception:
                continue
            if "INJECT_EVENTS" in chunk and not self.uhid_mode:
                self.uhid_mode = True
                self.save_uhid_mode(True)
                self.root.after(0, self.on_inject_denied)

    def on_inject_denied(self):
        self.set_status("UHID", "#b18cff")
        self.restart_engine()
        messagebox.showinfo(
            "Vortex-Screen",
            "Tu telefono bloqueo el control remoto (permiso INJECT_EVENTS).\n\n"
            "Vortex se reinicio en modo UHID (mouse y teclado virtuales), "
            "asi que ya deberias poder controlarlo desde el PC.\n\n"
            "Para el control tactil normal:\n"
            " - Xiaomi / Redmi / POCO: Opciones de desarrollador -> activa "
            "'Depuracion USB (ajustes de seguridad)' y reinicia el telefono.\n"
            " - OPPO / realme / OnePlus: activa 'Desactivar supervision de permisos'.\n\n"
            "Despues borra el archivo 'vortex_input_mode.txt' para volver al modo normal."
        )

    def restart_engine(self):
        self.restarting = True
        try:
            if self.engine_proc and self.engine_proc.poll() is None:
                self.engine_proc.terminate()
                try:
                    self.engine_proc.wait(timeout=3)
                except Exception:
                    pass
        except Exception:
            pass
        self.target_hwnd = None
        self.icon_applied = False
        self.start_time = time.time()
        self.start_engine()
        self.root.after(8000, self.end_restart)

    def end_restart(self):
        self.restarting = False

    def find_vortex_hwnd(self):
        hwnd = user32.FindWindowW(None, WINDOW_TITLE)
        if hwnd:
            return hwnd
        for cls_name in ("SDL_window", "SDL_app"):
            hwnd = user32.FindWindowW(cls_name, WINDOW_TITLE)
            if hwnd:
                return hwnd
            hwnd = user32.FindWindowW(cls_name, None)
            if hwnd and user32.IsWindowVisible(hwnd):
                return hwnd
        return None

    def send_engine_shortcut(self, vk_code, shift=False):
        hwnd = self.target_hwnd or self.find_vortex_hwnd()
        if not hwnd:
            return
        try:
            # Traer el motor al frente de forma fiable; si Windows no lo permite, no se
            # manda nada (si no, el atajo caeria en otra ventana del usuario).
            fg = user32.GetForegroundWindow()
            t_fg = user32.GetWindowThreadProcessId(fg, None)
            t_me = ctypes.windll.kernel32.GetCurrentThreadId()
            user32.AttachThreadInput(t_me, t_fg, True)
            user32.SetForegroundWindow(hwnd)
            user32.BringWindowToTop(hwnd)
            user32.AttachThreadInput(t_me, t_fg, False)
            time.sleep(0.05)
            if user32.GetForegroundWindow() != hwnd:
                return False
            VK_LMENU = 0xA4
            VK_LSHIFT = 0xA0
            KEYEVENTF_KEYUP = 0x0002
            user32.keybd_event(VK_LMENU, 0, 0, 0)
            if shift:
                user32.keybd_event(VK_LSHIFT, 0, 0, 0)
            user32.keybd_event(vk_code, 0, 0, 0)
            time.sleep(0.02)
            user32.keybd_event(vk_code, 0, KEYEVENTF_KEYUP, 0)
            if shift:
                user32.keybd_event(VK_LSHIFT, 0, KEYEVENTF_KEYUP, 0)
            user32.keybd_event(VK_LMENU, 0, KEYEVENTF_KEYUP, 0)
            return True
        except Exception:
            return False

    def apply_branding_to_hwnd(self, hwnd):
        try:
            user32.SetWindowTextW(hwnd, WINDOW_TITLE)
            if self.h_icon_small:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, self.h_icon_small)
            if self.h_icon_big:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, self.h_icon_big)
        except Exception:
            pass

    def get_active_device(self):
        try:
            res = subprocess.run([ADB_EXE, "devices"], capture_output=True, text=True, creationflags=CREATE_NO_WINDOW)
            lines = [l.split()[0] for l in res.stdout.splitlines() if "\tdevice" in l]
            return lines[0] if lines else None
        except Exception:
            return None

    def adb_key(self, keycode):
        dev = self.get_active_device()
        args = [ADB_EXE]
        if dev: args.extend(["-s", dev])
        args.extend(["shell", "input", "keyevent", str(keycode)])
        subprocess.Popen(args, creationflags=CREATE_NO_WINDOW)

    def adjust_volume(self, direction):
        def _vol():
            dev = self.get_active_device()
            args = [ADB_EXE] + (["-s", dev] if dev else [])
            subprocess.run(
                args + ["shell", "cmd", "media_session", "volume", "--show", "--adj", direction],
                creationflags=CREATE_NO_WINDOW
            )
        threading.Thread(target=_vol, daemon=True).start()

    # Una sola via por boton: antes se mandaba Alt+X al motor Y keyevent por ADB,
    # lo que hacia "Atras" dos veces y abria/cerraba Recientes al instante.
    def nav_back(self):
        self.adb_key(4)

    def nav_home(self):
        def _home():
            dev = self.get_active_device()
            args = [ADB_EXE] + (["-s", dev] if dev else [])
            res = subprocess.run(args + ["shell", "input", "keyevent", "3"],
                                 capture_output=True, text=True, creationflags=CREATE_NO_WINDOW)
            if res.returncode != 0 or "Exception" in (res.stdout + res.stderr):
                # Sin permiso INJECT_EVENTS: abrir el launcher por intent
                subprocess.run(
                    args + ["shell", "am", "start", "-a", "android.intent.action.MAIN", "-c", "android.intent.category.HOME"],
                    creationflags=CREATE_NO_WINDOW
                )
        threading.Thread(target=_home, daemon=True).start()

    def nav_recents(self):
        self.adb_key(187)

    def phone_awake(self, base):
        try:
            res = subprocess.run(base + ["shell", "dumpsys", "power"], capture_output=True, text=True,
                                 timeout=5, creationflags=CREATE_NO_WINDOW)
            m = re.search(r"mWakefulness=(\w+)", res.stdout)
            return (m.group(1) == "Awake") if m else True
        except Exception:
            return True

    def toggle_screen_power(self):
        if getattr(self, "power_busy", False):
            return
        self.power_busy = True

        def _power():
            try:
                dev = self.get_active_device()
                base = [ADB_EXE] + (["-s", dev] if dev else [])
                if not self.phone_awake(base):
                    # Telefono dormido: el motor no puede despertarlo, hay que pedirlo a Android
                    res = subprocess.run(base + ["shell", "input", "keyevent", "224"], capture_output=True,
                                         text=True, timeout=5, creationflags=CREATE_NO_WINDOW)
                    time.sleep(0.6)
                    if self.phone_awake(base):
                        self.screen_off = False
                        self.root.after(0, lambda: self.flash_status("ENCENDIDA", "#ffc145"))
                    else:
                        self.root.after(0, self.on_wake_denied)
                    return
                # Telefono despierto: apagar/encender solo el panel, la transmision sigue.
                # Alt+O apaga, Alt+Shift+O enciende.
                want_off = not getattr(self, "screen_off", False)
                ok = []
                self.root.after(0, lambda: ok.append(self.send_engine_shortcut(0x4F, shift=not want_off)))
                time.sleep(0.4)
                if ok and ok[0]:
                    self.screen_off = want_off
                    self.root.after(0, lambda: self.set_card_active("off", want_off))
                    self.root.after(0, lambda: self.flash_status("PANEL OFF" if want_off else "PANEL ON", "#ffc145"))
            finally:
                self.power_busy = False
        threading.Thread(target=_power, daemon=True).start()

    def flash_status(self, text, color, ms=1800):
        # Muestra un mensaje corto en la pastilla de estado y luego vuelve al estado normal
        self.set_status(text, color)
        self.root.after(ms, self.reset_status)

    def reset_status(self):
        if self.uhid_mode:
            self.set_status("UHID", "#b18cff")
        else:
            self.set_status("120HZ")

    def on_wake_denied(self):
        self.flash_status("BLOQUEADO", "#ff4f6d", 2500)
        messagebox.showinfo(
            "Vortex-Screen",
            "El telefono esta con la pantalla apagada y Android no deja encenderla desde el PC "
            "(falta el permiso INJECT_EVENTS).\n\n"
            "Enciendela con el boton fisico del telefono, o activa en Opciones de desarrollador "
            "'Depuracion USB (ajustes de seguridad)' (Xiaomi) y reinicia el telefono para poder "
            "encenderla desde Vortex."
        )

    def get_device_rotation(self, base):
        # Rotacion real de la pantalla (0-3) segun el InputReader / WindowManager
        # Android <=13 imprime "orientation=1"; Android 14/15/16 imprime "orientation=ROTATION_90"
        def parse(val):
            val = val.upper().replace("ROTATION_", "")
            return {"0": 0, "1": 1, "2": 2, "3": 3, "90": 1, "180": 2, "270": 3}.get(val)
        probes = [
            (["dumpsys", "input"], [r"Viewport INTERNAL:[^\n]*?orientation=(\w+)",
                                    r"SurfaceOrientation:\s*(\w+)"]),
            (["dumpsys", "window", "displays"], [r"mCurrentRotation=(\w+)", r"mRotation=(\w+)"]),
        ]
        for cmd, patterns in probes:
            try:
                res = subprocess.run(base + ["shell"] + cmd, capture_output=True, text=True,
                                     timeout=5, creationflags=CREATE_NO_WINDOW)
                for pat in patterns:
                    m = re.search(pat, res.stdout)
                    if m and parse(m.group(1)) is not None:
                        return parse(m.group(1))
            except Exception:
                pass
        try:
            res = subprocess.run(base + ["shell", "settings", "get", "system", "user_rotation"],
                                 capture_output=True, text=True, timeout=4, creationflags=CREATE_NO_WINDOW)
            return int(res.stdout.strip())
        except Exception:
            return 0

    def rotate_screen(self):
        # Alterna vertical <-> horizontal usando solo WindowManager por ADB.
        # Antes: Alt+R del motor + "wm user-rotation" + rotacion del video en el PC
        # peleaban entre si, y el ciclo 0-1-2-3 pasaba por 180 grados (bloqueado en
        # casi todos los telefonos), por eso "no hacia nada" la mitad de las veces.
        if getattr(self, "rotating", False):
            return
        self.rotating = True

        def _rot():
            try:
                dev = self.get_active_device()
                base = [ADB_EXE] + (["-s", dev] if dev else [])
                current = self.get_device_rotation(base)
                target = "0" if current in (1, 3) else "1"
                run = lambda a: subprocess.run(base + ["shell"] + a, capture_output=True,
                                               timeout=5, creationflags=CREATE_NO_WINDOW)
                run(["settings", "put", "system", "accelerometer_rotation", "0"])
                run(["settings", "put", "system", "user_rotation", target])
                # Android 15/16: 'wm user-rotation lock N' es la via oficial y no
                # depende de que la app acepte el cambio de Settings
                run(["wm", "user-rotation", "lock", target])
            except Exception:
                pass
            finally:
                self.rotating = False
        threading.Thread(target=_rot, daemon=True).start()

    def take_screenshot(self):
        dev = self.get_active_device()
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = os.path.join(SNAP_DIR, f"Vortex_Snap_{timestamp}.png")
        args = [ADB_EXE]
        if dev: args.extend(["-s", dev])
        args.extend(["exec-out", "screencap", "-p"])

        def run_snap():
            try:
                res = subprocess.run(args, capture_output=True, creationflags=CREATE_NO_WINDOW)
                if res.stdout:
                    with open(dest, "wb") as f:
                        f.write(res.stdout)
                    subprocess.Popen(["explorer.exe", SNAP_DIR])
            except Exception:
                pass
        threading.Thread(target=run_snap, daemon=True).start()

    def upload_file(self):
        files = filedialog.askopenfilenames(
            title="Seleccionar archivos o APKs para enviar al telefono",
            filetypes=[("Todos los archivos", "*.*"), ("Fotos y Videos", "*.png;*.jpg;*.jpeg;*.mp4;*.mkv"), ("Aplicaciones APK", "*.apk")]
        )
        if not files:
            return
        dev = self.get_active_device()

        def run_upload():
            for fpath in files:
                fname = os.path.basename(fpath)
                args = [ADB_EXE]
                if dev: args.extend(["-s", dev])
                if fname.lower().endswith(".apk"):
                    args.extend(["install", "-r", fpath])
                else:
                    args.extend(["push", fpath, "/sdcard/Download/"])
                subprocess.run(args, creationflags=CREATE_NO_WINDOW)
            messagebox.showinfo("Vortex-Screen", f"{len(files)} archivo(s) enviado(s) correctamente al telefono (/sdcard/Download/)!")
        threading.Thread(target=run_upload, daemon=True).start()

    def download_files(self):
        dev = self.get_active_device()
        def run_down():
            args = [ADB_EXE]
            if dev: args.extend(["-s", dev])
            args.extend(["pull", "/sdcard/Download/", DOWNLOAD_DIR])
            subprocess.run(args, creationflags=CREATE_NO_WINDOW)
            subprocess.Popen(["explorer.exe", DOWNLOAD_DIR])
        threading.Thread(target=run_down, daemon=True).start()

    def toggle_recording(self):
        rec_card = next((c for c in self.cards if c["id"] == "rec"), None)
        if not self.is_recording:
            dev = self.get_active_device()
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            self.current_record_file = os.path.join(REC_DIR, f"Vortex_Rec_{timestamp}.mp4")
            remote_mp4 = f"/sdcard/vortex_rec_{timestamp}.mp4"
            args = [ADB_EXE]
            if dev: args.extend(["-s", dev])
            args.extend(["shell", "screenrecord", "--bit-rate", "16000000", remote_mp4])

            self.record_proc = subprocess.Popen(args, creationflags=CREATE_NO_WINDOW)
            self.remote_mp4 = remote_mp4
            self.record_start_ts = time.time()
            self.is_recording = True
        else:
            self.is_recording = False
            if rec_card:
                rec_card["active"] = False
                self.paint_card(rec_card, "idle")

            if self.record_proc:
                try:
                    self.record_proc.terminate()
                except Exception:
                    pass
                self.record_proc = None

            def finish_rec():
                time.sleep(1.2)
                dev = self.get_active_device()
                if self.remote_mp4:
                    args_pull = [ADB_EXE]
                    if dev: args_pull.extend(["-s", dev])
                    args_pull.extend(["pull", self.remote_mp4, self.current_record_file])
                    subprocess.run(args_pull, creationflags=CREATE_NO_WINDOW)

                    args_rm = [ADB_EXE]
                    if dev: args_rm.extend(["-s", dev])
                    args_rm.extend(["shell", "rm", self.remote_mp4])
                    subprocess.run(args_rm, creationflags=CREATE_NO_WINDOW)

                    subprocess.Popen(["explorer.exe", REC_DIR])
            threading.Thread(target=finish_rec, daemon=True).start()

    def close_all(self):
        self.restore_refresh_rate()
        try:
            if self.engine_proc:
                self.engine_proc.terminate()
            subprocess.run(["taskkill", "/F", "/IM", "vortex-engine.exe"], creationflags=CREATE_NO_WINDOW)
        except Exception:
            pass
        self.root.destroy()
        sys.exit(0)

    def snap_timer(self):
        hwnd = self.find_vortex_hwnd()
        if hwnd and user32.IsWindow(hwnd):
            if not self.icon_applied or self.target_hwnd != hwnd:
                self.apply_branding_to_hwnd(hwnd)
                self.icon_applied = True
            self.target_hwnd = hwnd

            if user32.IsIconic(hwnd) or not user32.IsWindowVisible(hwnd):
                self.root.withdraw()
            else:
                rect = RECT()
                if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                    w_x = rect.right + 4
                    w_y = rect.top
                    self.root.geometry(f"{self.DOCK_W}x{self.DOCK_H}+{w_x}+{w_y}")
                    self.root.deiconify()
        elif not self.restarting:
            if self.target_hwnd:
                self.close_all()
                return
            elif self.engine_proc and self.engine_proc.poll() is not None and (time.time() - self.start_time > 5):
                self.restore_refresh_rate()
                self.root.destroy()
                sys.exit(0)

        self.root.after(35, self.snap_timer)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = VortexSidebar()
    app.run()
