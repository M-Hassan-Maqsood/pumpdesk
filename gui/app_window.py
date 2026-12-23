# gui/app_window.py
import os
import sys
import re
import calendar
import threading
import subprocess
from datetime import datetime, timedelta
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageDraw, ImageTk
from config import SCREENSHOTS_DIR, EXPORTS_DIR
from core.image_processor import process_screenshots
from db.database import fetch_all_records, update_record, delete_records
import pandas as pd

# ---------------------------------------------------------------------------
# Design tokens — modern, simple, petrol-green (not purple / not dark-first)
# ---------------------------------------------------------------------------
FONT = "Carlito"
FONT_FALLBACK = "Noto Sans"

COLORS = {
    "bg": "#E7EFE9",
    "bg_deep": "#DCE8E0",
    "surface": "#FFFFFF",
    "ink": "#12201A",
    "muted": "#61756A",
    "line": "#D0DDD4",
    "accent": "#0F8A55",
    "accent_hover": "#0C6F44",
    "accent_soft": "#E3F5EB",
    "secondary": "#1F6F8B",
    "secondary_hover": "#185A70",
    "secondary_soft": "#E6F3F7",
    "danger": "#D64545",
    "danger_hover": "#B53636",
    "danger_soft": "#FBECEC",
    "warn": "#C27803",
    "warn_soft": "#FFF4D6",
    "header": "#0B3A2B",
    "header_mid": "#114D39",
}

PAGE_SIZE_OPTIONS = ["15", "25", "50", "100"]

ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("green")


def make_checkbox_icons(size=18):
    """Small drawn checkbox icons for the table (no text brackets)."""
    def _base(fill, outline):
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle(
            [1, 1, size - 2, size - 2],
            radius=4,
            outline=outline,
            width=2,
            fill=fill,
        )
        return img, draw

    off, _ = _base((255, 255, 255, 255), (160, 176, 168, 255))
    on, draw_on = _base((23, 130, 79, 255), (23, 130, 79, 255))
    draw_on.line([(4, 9), (8, 13), (14, 5)], fill=(255, 255, 255, 255), width=2)
    return ImageTk.PhotoImage(off), ImageTk.PhotoImage(on)


def make_logo_mark(size=34):
    """Simple fuel-drop mark for the brand header."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=9, fill=(23, 130, 79, 255))
    # droplet
    cx, cy = size // 2, size // 2 + 1
    draw.polygon([(cx, 7), (cx + 7, cy), (cx, size - 8), (cx - 7, cy)], fill=(255, 255, 255, 235))
    draw.ellipse([cx - 3, cy - 1, cx + 3, cy + 5], fill=(23, 130, 79, 255))
    return ImageTk.PhotoImage(img)


def ui_font(size=14, weight="normal"):
    family = FONT
    try:
        # Probe via CTkLabel later; prefer Carlito when present
        import tkinter.font as tkfont
        available = set(tkfont.families())
        if FONT not in available:
            family = FONT_FALLBACK if FONT_FALLBACK in available else "DejaVu Sans"
    except Exception:
        family = FONT_FALLBACK
    return (family, size, weight) if weight != "normal" else (family, size)


class CalendarPickerWindow(tk.Toplevel):
    """Plain tk dialog — avoids CTkToplevel Linux corner bracket artifacts."""

    def __init__(self, parent, target_entry, on_date_selected):
        super().__init__(parent)
        self.withdraw()
        self.title("Select Date")
        self.resizable(False, False)
        self.configure(bg=COLORS["surface"])
        self.transient(parent)

        self.target_entry = target_entry
        self.on_date_selected = on_date_selected

        today = datetime.now()
        self.current_year = today.year
        self.current_month = today.month

        shell = ctk.CTkFrame(self, fg_color=COLORS["surface"], corner_radius=0)
        shell.pack(fill="both", expand=True)

        header = ctk.CTkFrame(shell, fg_color="transparent")
        header.pack(fill="x", padx=16, pady=(16, 8))

        nav_btn = dict(
            width=34, height=32, corner_radius=8, border_width=0,
            fg_color=COLORS["accent_soft"], hover_color=COLORS["line"],
            text_color=COLORS["ink"], font=ui_font(13, "bold"),
        )
        ctk.CTkButton(header, text="<", command=self.prev_month, **nav_btn).pack(side="left", padx=2)

        self.months_list = [calendar.month_name[i] for i in range(1, 13)]
        self.combo_month = ttk.Combobox(
            header, values=self.months_list, state="readonly", width=12, font=(FONT, 11)
        )
        self.combo_month.set(calendar.month_name[self.current_month])
        self.combo_month.pack(side="left", padx=6)
        self.combo_month.bind("<<ComboboxSelected>>", self.on_dropdown_change)

        self.years_list = [str(y) for y in range(2020, 2036)]
        self.combo_year = ttk.Combobox(
            header, values=self.years_list, state="readonly", width=6, font=(FONT, 11)
        )
        self.combo_year.set(str(self.current_year))
        self.combo_year.pack(side="left", padx=4)
        self.combo_year.bind("<<ComboboxSelected>>", self.on_dropdown_change)

        ctk.CTkButton(header, text=">", command=self.next_month, **nav_btn).pack(side="left", padx=2)

        days_frame = ctk.CTkFrame(shell, fg_color="transparent")
        days_frame.pack(fill="x", padx=16, pady=(4, 2))
        for col, day in enumerate(["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"]):
            ctk.CTkLabel(
                days_frame, text=day, width=44,
                font=ui_font(11, "bold"), text_color=COLORS["muted"],
            ).grid(row=0, column=col, padx=1)

        self.canvas = ctk.CTkCanvas(
            shell, width=322, height=204, bg=COLORS["surface"], highlightthickness=0
        )
        self.canvas.pack(padx=16, pady=(4, 16))
        self.canvas.bind("<Motion>", self.on_canvas_hover)
        self.canvas.bind("<Button-1>", self.on_canvas_click)

        self.cell_map = {}
        self.render_calendar()

        self.update_idletasks()
        width, height = 360, 360
        try:
            parent.update_idletasks()
            px = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
            py = parent.winfo_rooty() + (parent.winfo_height() - height) // 2
            self.geometry(f"{width}x{height}+{max(40, px)}+{max(40, py)}")
        except Exception:
            self.geometry(f"{width}x{height}")
        # Paint while still hidden, then show once — avoids empty/black flash
        try:
            self.attributes("-alpha", 0.0)
        except Exception:
            pass
        self.deiconify()
        self.update_idletasks()
        self.lift()
        try:
            self.attributes("-alpha", 1.0)
        except Exception:
            pass
        self.focus_force()
        self.grab_set()

    def on_dropdown_change(self, event=None):
        m_str = self.combo_month.get()
        y_str = self.combo_year.get()
        if m_str in self.months_list and y_str in self.years_list:
            self.current_month = self.months_list.index(m_str) + 1
            self.current_year = int(y_str)
            self.render_calendar()

    def prev_month(self):
        if self.current_month == 1:
            self.current_month = 12
            self.current_year -= 1
        else:
            self.current_month -= 1
        self.combo_month.set(calendar.month_name[self.current_month])
        self.combo_year.set(str(self.current_year))
        self.render_calendar()

    def next_month(self):
        if self.current_month == 12:
            self.current_month = 1
            self.current_year += 1
        else:
            self.current_month += 1
        self.combo_month.set(calendar.month_name[self.current_month])
        self.combo_year.set(str(self.current_year))
        self.render_calendar()

    def render_calendar(self):
        self.canvas.delete("all")
        self.cell_map.clear()
        cal = calendar.Calendar(firstweekday=6)
        month_days = cal.monthdayscalendar(self.current_year, self.current_month)
        today_str = datetime.now().strftime("%Y-%m-%d")
        col_width, row_height = 46, 34

        for r in range(6):
            week = month_days[r] if r < len(month_days) else [0] * 7
            for c in range(7):
                day = week[c]
                if day == 0:
                    continue
                x1 = c * col_width + 2
                y1 = r * row_height + 2
                x2 = (c + 1) * col_width - 2
                y2 = (r + 1) * row_height - 2
                date_str = f"{self.current_year:04d}-{self.current_month:02d}-{day:02d}"
                is_today = date_str == today_str
                fill_col = COLORS["accent"] if is_today else COLORS["bg"]
                txt_col = "#FFFFFF" if is_today else COLORS["ink"]
                rect_id = self.create_round_rect(x1, y1, x2, y2, radius=8, fill=fill_col, outline="")
                text_id = self.canvas.create_text(
                    (x1 + x2) / 2, (y1 + y2) / 2,
                    text=str(day), fill=txt_col, font=(FONT, 11, "bold"),
                )
                self.cell_map[rect_id] = date_str
                self.cell_map[text_id] = date_str

    def create_round_rect(self, x1, y1, x2, y2, radius=8, **kwargs):
        points = [
            x1 + radius, y1, x1 + radius, y1, x2 - radius, y1, x2 - radius, y1,
            x2, y1, x2, y1 + radius, x2, y1 + radius, x2, y2 - radius, x2, y2 - radius,
            x2, y2, x2 - radius, y2, x2 - radius, y2, x1 + radius, y2, x1 + radius, y2,
            x1, y2, x1, y2 - radius, x1, y2 - radius, x1, y1 + radius, x1, y1 + radius, x1, y1,
        ]
        return self.canvas.create_polygon(points, smooth=True, **kwargs)

    def on_canvas_hover(self, event):
        item = self.canvas.find_withtag("current")
        self.canvas.config(cursor="hand2" if item and item[0] in self.cell_map else "")

    def on_canvas_click(self, event):
        item = self.canvas.find_withtag("current")
        if item and item[0] in self.cell_map:
            self.target_entry.delete(0, "end")
            self.target_entry.insert(0, self.cell_map[item[0]])
            self.on_date_selected()
            self.destroy()


class ModalLayer:
    """
    Floating modal card centered over the live main window.

    No full-window backdrop — on Wayland that always looked like a solid
    green/black screen. The receipts table stays visible around the dialog.
    """

    def __init__(self, parent, card_width=420, card_bg=None):
        self.parent = parent
        self.win = None
        self.card = None
        self._card_width = card_width
        self._card_bg = card_bg or COLORS["surface"]

    def _parent_box(self):
        self.parent.update_idletasks()
        return (
            int(self.parent.winfo_rootx()),
            int(self.parent.winfo_rooty()),
            max(int(self.parent.winfo_width()), 1),
            max(int(self.parent.winfo_height()), 1),
        )

    def open(self, build_card):
        """build_card(card_frame) populates content. Returns the card widget."""
        px, py, pw, ph = self._parent_box()

        # Built while hidden, then shown once — avoids empty-window flash
        self.win = tk.Toplevel(self.parent)
        self.win.withdraw()
        self.win.overrideredirect(True)
        self.win.configure(bg=self._card_bg)
        self.win.transient(self.parent)

        shell = ctk.CTkFrame(self.win, fg_color=self._card_bg, corner_radius=14, border_width=0)
        shell.pack(fill="both", expand=True)
        self.card = shell
        build_card(shell)
        self.win.update_idletasks()

        cw = max(self.win.winfo_reqwidth(), self._card_width)
        ch = max(self.win.winfo_reqheight(), 120)
        cx = px + max(0, (pw - cw) // 2)
        cy = py + max(0, (ph - ch) // 2)
        self.win.geometry(f"{cw}x{ch}+{cx}+{cy}")

        self.win.deiconify()
        self.win.lift()
        try:
            self.win.grab_set()
        except tk.TclError:
            pass
        self.win.focus_force()
        return self.card

    def bind_keys(self, on_return=None, on_escape=None):
        if self.win is None:
            return
        if on_return:
            self.win.bind("<Return>", lambda e: on_return())
        if on_escape:
            self.win.bind("<Escape>", lambda e: on_escape())

    def destroy(self):
        try:
            if self.win is not None:
                self.win.grab_release()
        except Exception:
            pass
        try:
            if self.win is not None:
                self.win.destroy()
        except Exception:
            pass
        self.win = None
        self.card = None


class AppDialog:
    """Floating modal dialog — main UI stays visible behind it."""

    KIND_STYLES = {
        "info": {"bar": COLORS["accent"], "ok_bg": COLORS["accent"], "ok_hover": COLORS["accent_hover"]},
        "success": {"bar": COLORS["accent"], "ok_bg": COLORS["accent"], "ok_hover": COLORS["accent_hover"]},
        "warning": {"bar": COLORS["warn"], "ok_bg": COLORS["warn"], "ok_hover": "#A16207"},
        "error": {"bar": COLORS["danger"], "ok_bg": COLORS["danger"], "ok_hover": COLORS["danger_hover"]},
        "confirm": {"bar": COLORS["danger"], "ok_bg": COLORS["danger"], "ok_hover": COLORS["danger_hover"]},
    }

    def __init__(
        self,
        parent,
        title,
        message,
        kind="info",
        confirm=False,
        ok_text="OK",
        cancel_text="Cancel",
    ):
        self.result = False
        self.parent = parent
        self._done = tk.BooleanVar(master=parent, value=False)
        style = self.KIND_STYLES.get(kind, self.KIND_STYLES["info"])
        self._layer = ModalLayer(parent, card_width=420)

        def build(card):
            ctk.CTkFrame(card, fg_color=style["bar"], height=4, corner_radius=0).pack(fill="x")
            body = ctk.CTkFrame(card, fg_color=COLORS["surface"], corner_radius=0)
            body.pack(fill="both", expand=True, padx=24, pady=(18, 8))
            ctk.CTkLabel(
                body, text=title,
                font=ui_font(18, "bold"), text_color=COLORS["ink"],
                anchor="w",
            ).pack(fill="x", pady=(0, 8))
            ctk.CTkLabel(
                body, text=message,
                font=ui_font(13), text_color=COLORS["muted"],
                anchor="w", justify="left", wraplength=360,
            ).pack(fill="x")
            btns = ctk.CTkFrame(card, fg_color=COLORS["surface"], corner_radius=0)
            btns.pack(fill="x", padx=24, pady=(12, 20))
            if confirm:
                ctk.CTkButton(
                    btns, text=cancel_text, command=self._cancel, width=120, height=38,
                    corner_radius=10, border_width=0, fg_color="#E4EBE6",
                    hover_color=COLORS["line"], text_color=COLORS["ink"], font=ui_font(13),
                ).pack(side="left")
                ctk.CTkButton(
                    btns, text=ok_text, command=self._ok, width=130, height=38,
                    corner_radius=10, border_width=0, fg_color=style["ok_bg"],
                    hover_color=style["ok_hover"], text_color="#FFFFFF", font=ui_font(13, "bold"),
                ).pack(side="right")
            else:
                ctk.CTkButton(
                    btns, text=ok_text, command=self._ok, width=120, height=38,
                    corner_radius=10, border_width=0, fg_color=style["ok_bg"],
                    hover_color=style["ok_hover"], text_color="#FFFFFF", font=ui_font(13, "bold"),
                ).pack(side="right")

        self._layer.open(build)
        self._layer.bind_keys(on_return=self._ok, on_escape=self._cancel)

        self.parent.wait_variable(self._done)
        self._layer.destroy()

    def _ok(self):
        if self._done.get():
            return
        self.result = True
        self._done.set(True)

    def _cancel(self):
        if self._done.get():
            return
        self.result = False
        self._done.set(True)

    @staticmethod
    def info(parent, title, message):
        AppDialog(parent, title, message, kind="success", ok_text="OK")

    @staticmethod
    def warn(parent, title, message):
        AppDialog(parent, title, message, kind="warning", ok_text="OK")

    @staticmethod
    def error(parent, title, message):
        AppDialog(parent, title, message, kind="error", ok_text="OK")

    @staticmethod
    def confirm(parent, title, message, ok_text="Confirm", cancel_text="Cancel"):
        dlg = AppDialog(
            parent, title, message, kind="confirm",
            confirm=True, ok_text=ok_text, cancel_text=cancel_text,
        )
        return dlg.result


class EditRecordWindow:
    """Floating edit dialog — main UI stays visible behind it."""

    def __init__(self, parent, record, on_save_callback):
        self.parent = parent
        self.saved = False
        self._done = tk.BooleanVar(master=parent, value=False)
        self.rec_id, self.file_name, cnic, bike_no, amount, token, status, processed_at = record
        self.on_save_callback = on_save_callback
        self._layer = ModalLayer(parent, card_width=440, card_bg=COLORS["bg"])

        def build(card):
            ctk.CTkLabel(
                card, text=f"Edit record #{self.rec_id}",
                font=ui_font(20, "bold"), text_color=COLORS["ink"],
            ).pack(anchor="w", padx=24, pady=(22, 2))
            ctk.CTkLabel(
                card, text=self.file_name,
                font=ui_font(12), text_color=COLORS["muted"],
            ).pack(anchor="w", padx=24, pady=(0, 14))

            form = ctk.CTkFrame(card, fg_color=COLORS["surface"], corner_radius=10, border_width=0)
            form.pack(fill="both", expand=True, padx=24, pady=(0, 14))

            self.entry_cnic = self._field(form, "CNIC — 13 digits", cnic, 0)
            self.entry_bike = self._field(form, "Vehicle number", bike_no, 1)
            self.entry_amount = self._field(form, "Amount in Rs", amount, 2)
            self.entry_token = self._field(form, "Token number", token, 3)

            ctk.CTkFrame(form, fg_color="transparent", height=12).pack()

            btn_frame = ctk.CTkFrame(card, fg_color="transparent")
            btn_frame.pack(fill="x", padx=24, pady=(0, 22))

            ctk.CTkButton(
                btn_frame, text="Cancel", command=self._close, width=140, height=38,
                corner_radius=8, fg_color="#E4EBE6", hover_color=COLORS["line"],
                text_color=COLORS["ink"], border_width=0, font=ui_font(13),
            ).pack(side="left")
            ctk.CTkButton(
                btn_frame, text="Save changes", command=self.save, width=160, height=38,
                corner_radius=8, fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
                border_width=0, font=ui_font(13, "bold"),
            ).pack(side="right")

        self._layer.open(build)
        self._layer.bind_keys(on_escape=self._close)
        try:
            self.entry_cnic.focus_set()
        except Exception:
            pass

        self.parent.wait_variable(self._done)
        self._layer.destroy()

    def _field(self, parent, label, value, order):
        wrap = ctk.CTkFrame(parent, fg_color="transparent")
        wrap.pack(fill="x", padx=18, pady=(16 if order == 0 else 10, 0))
        ctk.CTkLabel(wrap, text=label, font=ui_font(12, "bold"), text_color=COLORS["muted"]).pack(anchor="w")
        entry = ctk.CTkEntry(
            wrap, height=38, corner_radius=6, border_width=0,
            fg_color="#F1F5F2", text_color=COLORS["ink"], font=ui_font(13),
        )
        entry.insert(0, value)
        entry.pack(fill="x", pady=(6, 0))
        return entry

    def _close(self):
        if not self._done.get():
            self._done.set(True)

    def save(self):
        new_cnic = self.entry_cnic.get().strip()
        new_bike = self.entry_bike.get().strip()
        new_amount = self.entry_amount.get().strip()
        new_token = self.entry_token.get().strip()

        clean_cnic = re.sub(r"[\s-]", "", new_cnic)
        if new_cnic != "N/A" and (not clean_cnic.isdigit() or len(clean_cnic) != 13):
            AppDialog.error(
                self.parent,
                "Invalid CNIC",
                "CNIC must contain exactly 13 digits.\nExample: 35202-1234567-1",
            )
            return

        self.on_save_callback(self.rec_id, new_cnic, new_bike, new_amount, new_token)
        self.saved = True
        self._close()


class PetrolSubsidyApp(ctk.CTk):
    def __init__(self):
        # className becomes WM_CLASS — needed so Linux docks use our .desktop Icon
        super().__init__(className="PumpDesk")
        self.title("PumpDesk — Petrol Subsidy")
        self.geometry("1320x800")
        self.minsize(1140, 700)
        self.configure(fg_color=COLORS["bg"])
        try:
            self.tk.call("tk", "appname", "PumpDesk")
        except Exception:
            pass
        self._set_app_icon()
        # Wayland/X11 often apply the icon only after the window is mapped
        self.after(50, self._set_app_icon)
        self.after(300, self._set_app_icon)
        self._ensure_linux_desktop_entry()

        self._all_records = []
        self._total_records = 0
        self._page = 1
        self._page_size = 15
        self.img_check_off, self.img_check_on = make_checkbox_icons(18)
        self.img_logo = make_logo_mark(34)
        self.create_widgets()
        self.load_table_data()

    def _app_base_dir(self):
        if getattr(sys, "frozen", False):
            return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def _set_app_icon(self):
        """Window icon — multiple sizes so the compositor can pick one."""
        try:
            icon_path = os.path.join(self._app_base_dir(), "assets", "app_icon.png")
            if not os.path.exists(icon_path):
                return
            src = Image.open(icon_path).convert("RGBA")
            self._app_icons = []
            try:
                resample = Image.Resampling.LANCZOS
            except AttributeError:
                resample = Image.LANCZOS
            for size in (16, 32, 48, 64, 128, 256):
                im = src.resize((size, size), resample)
                self._app_icons.append(ImageTk.PhotoImage(im))
            # -default makes child dialogs inherit the same icon
            self.iconphoto(True, *self._app_icons)
            ico_path = os.path.join(self._app_base_dir(), "assets", "app_icon.ico")
            if os.path.exists(ico_path) and sys.platform.startswith("win"):
                self.iconbitmap(default=ico_path)
        except Exception:
            pass

    def _ensure_linux_desktop_entry(self):
        """Install a .desktop entry so the dock/taskbar shows PumpDesk, not Python."""
        if not sys.platform.startswith("linux"):
            return
        if getattr(sys, "frozen", False):
            return
        try:
            home = os.path.expanduser("~")
            icon_src = os.path.join(self._app_base_dir(), "assets", "app_icon.png")
            if not os.path.exists(icon_src):
                return
            icon_dir = os.path.join(home, ".local", "share", "icons", "hicolor", "256x256", "apps")
            app_dir = os.path.join(home, ".local", "share", "applications")
            os.makedirs(icon_dir, exist_ok=True)
            os.makedirs(app_dir, exist_ok=True)
            icon_dst = os.path.join(icon_dir, "pumpdesk.png")
            if (not os.path.exists(icon_dst)
                    or os.path.getmtime(icon_src) > os.path.getmtime(icon_dst)):
                import shutil
                shutil.copy2(icon_src, icon_dst)

            py = sys.executable
            main_py = os.path.join(self._app_base_dir(), "main.py")
            desktop_path = os.path.join(app_dir, "pumpdesk.desktop")
            content = (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=PumpDesk\n"
                "Comment=Petrol Subsidy OCR\n"
                f"Exec={py} {main_py}\n"
                "Icon=pumpdesk\n"
                "Terminal=false\n"
                "Categories=Office;\n"
                "StartupWMClass=PumpDesk\n"
            )
            prev = open(desktop_path, encoding="utf-8").read() if os.path.exists(desktop_path) else ""
            if prev != content:
                with open(desktop_path, "w", encoding="utf-8") as f:
                    f.write(content)
                subprocess.run(
                    ["update-desktop-database", app_dir],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )
        except Exception:
            pass

    def open_folder(self, folder_path):
        if not os.path.exists(folder_path):
            os.makedirs(folder_path, exist_ok=True)
        if sys.platform.startswith("win"):
            os.startfile(folder_path)
        elif sys.platform.startswith("darwin"):
            subprocess.run(["open", folder_path])
        else:
            subprocess.run(["xdg-open", folder_path])

    def _soft_btn(self, parent, text, command, width=120, height=38):
        return ctk.CTkButton(
            parent, text=text, command=command, width=width, height=height,
            corner_radius=10, fg_color="#EAF1EC", hover_color=COLORS["line"],
            text_color=COLORS["ink"], border_width=0, font=ui_font(13),
        )

    def _primary_btn(self, parent, text, command, width=170, height=40):
        return ctk.CTkButton(
            parent, text=text, command=command, width=width, height=height,
            corner_radius=12, fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
            border_width=0, font=ui_font(14, "bold"),
        )

    def _secondary_btn(self, parent, text, command, width=124, height=40):
        return ctk.CTkButton(
            parent, text=text, command=command, width=width, height=height,
            corner_radius=12, fg_color=COLORS["secondary"], hover_color=COLORS["secondary_hover"],
            border_width=0, text_color="#FFFFFF", font=ui_font(13, "bold"),
        )

    def _stat_pill(self, parent, title, value_attr):
        pill = ctk.CTkFrame(parent, fg_color="#164A37", corner_radius=12, border_width=0)
        ctk.CTkLabel(pill, text=title, font=ui_font(10), text_color="#8FB5A1").pack(anchor="w", padx=12, pady=(8, 0))
        label = ctk.CTkLabel(pill, text="0", font=ui_font(18, "bold"), text_color="#FFFFFF")
        label.pack(anchor="w", padx=12, pady=(0, 8))
        setattr(self, value_attr, label)
        return pill

    def create_widgets(self):
        # Layered brand header
        brand = ctk.CTkFrame(self, fg_color=COLORS["header"], corner_radius=0, height=88)
        brand.pack(fill="x")
        brand.pack_propagate(False)

        # subtle mid-tone strip for depth
        ctk.CTkFrame(brand, fg_color=COLORS["header_mid"], corner_radius=0, height=3).pack(side="bottom", fill="x")

        brand_inner = ctk.CTkFrame(brand, fg_color="transparent")
        brand_inner.pack(fill="both", expand=True, padx=28, pady=14)

        left = ctk.CTkFrame(brand_inner, fg_color="transparent")
        left.pack(side="left", fill="y")

        ctk.CTkLabel(left, image=self.img_logo, text="").pack(side="left", padx=(0, 12))
        titles = ctk.CTkFrame(left, fg_color="transparent")
        titles.pack(side="left")
        ctk.CTkLabel(
            titles, text="PumpDesk",
            font=ui_font(28, "bold"), text_color="#FFFFFF",
        ).pack(anchor="w")
        ctk.CTkLabel(
            titles, text="Petrol subsidy desk for pump stations",
            font=ui_font(12), text_color="#9BC2AE",
        ).pack(anchor="w")

        right = ctk.CTkFrame(brand_inner, fg_color="transparent")
        right.pack(side="right")
        self._stat_pill(right, "RECORDS", "stat_records").pack(side="left", padx=(0, 8))
        self._stat_pill(right, "SELECTED", "stat_selected").pack(side="left", padx=(0, 12))

        ctk.CTkButton(
            right, text="Exports", command=lambda: self.open_folder(EXPORTS_DIR),
            width=92, height=36, corner_radius=10, border_width=0,
            fg_color="#164A37", hover_color="#1C5A44", text_color="#E8F5EE", font=ui_font(12),
        ).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            right, text="Screenshots", command=lambda: self.open_folder(SCREENSHOTS_DIR),
            width=110, height=36, corner_radius=10, border_width=0,
            fg_color="#164A37", hover_color="#1C5A44", text_color="#E8F5EE", font=ui_font(12),
        ).pack(side="left")

        # Main content
        shell = ctk.CTkFrame(self, fg_color="transparent")
        shell.pack(fill="both", expand=True, padx=28, pady=20)

        # Page title + primary actions
        page_head = ctk.CTkFrame(shell, fg_color="transparent")
        page_head.pack(fill="x", pady=(0, 14))

        page_titles = ctk.CTkFrame(page_head, fg_color="transparent")
        page_titles.pack(side="left")
        ctk.CTkLabel(
            page_titles, text="Receipts",
            font=ui_font(22, "bold"), text_color=COLORS["ink"],
        ).pack(anchor="w")
        ctk.CTkLabel(
            page_titles, text="Scan receipts, review data, and export subsidy reports",
            font=ui_font(12), text_color=COLORS["muted"],
        ).pack(anchor="w")

        actions = ctk.CTkFrame(page_head, fg_color="transparent")
        actions.pack(side="right")
        self.btn_process = self._primary_btn(actions, "Process screenshots", self.run_processing, width=190)
        self.btn_process.pack(side="left")
        self._secondary_btn(actions, "Export Excel", self.export_excel, width=130).pack(side="left", padx=(10, 0))

        # Filter bar
        filters = ctk.CTkFrame(
            shell, fg_color=COLORS["surface"], corner_radius=16, border_width=0,
        )
        filters.pack(fill="x", pady=(0, 14))

        row1 = ctk.CTkFrame(filters, fg_color="transparent")
        row1.pack(fill="x", padx=16, pady=(14, 8))

        self.search_entry = ctk.CTkEntry(
            row1, placeholder_text="Search CNIC, vehicle, or token",
            height=40, corner_radius=12, border_width=0,
            fg_color="#F1F5F2", text_color=COLORS["ink"], font=ui_font(13),
        )
        self.search_entry.pack(side="left", fill="x", expand=True)
        self.search_entry.bind("<KeyRelease>", lambda event: self.reload_from_filters())

        self.date_preset = ctk.CTkOptionMenu(
            row1,
            values=["All Dates", "Today", "Yesterday", "Last 7 Days", "Custom Range"],
            command=self.on_date_preset_change,
            width=140, height=40, corner_radius=12,
            fg_color="#F1F5F2", button_color="#D5E0D8", button_hover_color=COLORS["muted"],
            text_color=COLORS["ink"], font=ui_font(12), dropdown_font=ui_font(12),
        )
        self.date_preset.pack(side="left", padx=(10, 0))

        self.entry_start_date = ctk.CTkEntry(
            row1, placeholder_text="Start date", width=118, height=40, corner_radius=12,
            border_width=0, fg_color="#F1F5F2", font=ui_font(12),
        )
        self.entry_start_date.pack(side="left", padx=(8, 0))
        self.entry_start_date.bind("<Button-1>", lambda event: self.open_calendar(self.entry_start_date))
        self.entry_start_date.bind("<KeyRelease>", lambda event: self.reload_from_filters())

        ctk.CTkLabel(row1, text="to", text_color=COLORS["muted"], font=ui_font(12)).pack(side="left", padx=6)

        self.entry_end_date = ctk.CTkEntry(
            row1, placeholder_text="End date", width=118, height=40, corner_radius=12,
            border_width=0, fg_color="#F1F5F2", font=ui_font(12),
        )
        self.entry_end_date.pack(side="left")
        self.entry_end_date.bind("<Button-1>", lambda event: self.open_calendar(self.entry_end_date))
        self.entry_end_date.bind("<KeyRelease>", lambda event: self.reload_from_filters())

        row2 = ctk.CTkFrame(filters, fg_color="transparent")
        row2.pack(fill="x", padx=16, pady=(0, 14))

        ctk.CTkLabel(
            row2, text="Selection",
            font=ui_font(11, "bold"), text_color=COLORS["muted"],
        ).pack(side="left", padx=(2, 10))

        self._soft_btn(row2, "Select all", self.select_all_rows, width=100, height=34).pack(side="left")
        self._soft_btn(row2, "Clear", self.deselect_all_rows, width=78, height=34).pack(side="left", padx=(8, 0))

        self.btn_delete = ctk.CTkButton(
            row2, text="Delete", command=self.delete_selected_records, width=110, height=34,
            corner_radius=10, fg_color=COLORS["danger_soft"], hover_color="#F5D0D0",
            text_color=COLORS["danger"], border_width=0, font=ui_font(13, "bold"),
        )
        self.btn_delete.pack(side="right")

        self.btn_edit = ctk.CTkButton(
            row2, text="Edit", command=self.edit_selected_record, width=90, height=34,
            corner_radius=10, fg_color=COLORS["warn_soft"], hover_color="#FFE6A3",
            text_color=COLORS["warn"], border_width=0, font=ui_font(13, "bold"),
        )
        self.btn_edit.pack(side="right", padx=(0, 8))

        # Table card
        table_wrap = ctk.CTkFrame(shell, fg_color=COLORS["surface"], corner_radius=16, border_width=0)
        table_wrap.pack(fill="both", expand=True)

        table_head = ctk.CTkFrame(table_wrap, fg_color="transparent")
        table_head.pack(fill="x", padx=16, pady=(14, 6))
        ctk.CTkLabel(
            table_head, text="All records",
            font=ui_font(15, "bold"), text_color=COLORS["ink"],
        ).pack(side="left")
        self.table_count_label = ctk.CTkLabel(
            table_head, text="0 shown",
            font=ui_font(12), text_color=COLORS["muted"],
        )
        self.table_count_label.pack(side="left", padx=(10, 0), pady=(2, 0))

        page_size_wrap = ctk.CTkFrame(table_head, fg_color="transparent")
        page_size_wrap.pack(side="right")
        ctk.CTkLabel(
            page_size_wrap, text="Rows",
            font=ui_font(11), text_color=COLORS["muted"],
        ).pack(side="left", padx=(0, 6))
        self.page_size_menu = ctk.CTkOptionMenu(
            page_size_wrap, values=PAGE_SIZE_OPTIONS, command=self.on_page_size_change,
            width=72, height=30, corner_radius=8,
            fg_color="#F1F5F2", button_color="#D5E0D8", button_hover_color=COLORS["muted"],
            text_color=COLORS["ink"], font=ui_font(12), dropdown_font=ui_font(12),
        )
        self.page_size_menu.set(str(self._page_size))
        self.page_size_menu.pack(side="left")

        table_frame = ctk.CTkFrame(table_wrap, fg_color=COLORS["surface"], corner_radius=0)
        table_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Modern.Treeview",
            background=COLORS["surface"],
            fieldbackground=COLORS["surface"],
            foreground=COLORS["ink"],
            rowheight=40,
            font=(FONT, 12),
            borderwidth=0,
            relief="flat",
        )
        style.configure(
            "Modern.Treeview.Heading",
            background="#F3F7F4",
            foreground=COLORS["muted"],
            font=(FONT, 11, "bold"),
            relief="flat",
            borderwidth=0,
            padding=(10, 10),
        )
        style.map(
            "Modern.Treeview",
            background=[("selected", COLORS["accent_soft"])],
            foreground=[("selected", COLORS["ink"])],
        )
        style.map("Modern.Treeview.Heading", relief=[("active", "flat")], background=[("active", "#E7EFE9")])

        columns = ("id", "file_name", "cnic", "bike_no", "amount", "token", "status", "processed_at")
        self.tree = ttk.Treeview(
            table_frame, columns=columns, show="tree headings",
            selectmode="extended", style="Modern.Treeview",
        )

        self.tree.heading("#0", text="")
        self.tree.column("#0", width=44, minwidth=44, stretch=False, anchor="center")

        headings = {
            "id": "ID",
            "file_name": "File",
            "cnic": "CNIC",
            "bike_no": "Vehicle",
            "amount": "Amount",
            "token": "Token",
            "status": "Status",
            "processed_at": "Date & time",
        }
        widths = {
            "id": 52, "file_name": 220, "cnic": 150,
            "bike_no": 125, "amount": 90, "token": 120, "status": 100, "processed_at": 150,
        }
        for col in columns:
            self.tree.heading(col, text=headings[col], anchor="center")
            self.tree.column(
                col, width=widths[col], minwidth=40,
                anchor="center",
                stretch=(col == "file_name"),
            )

        # Row striping only — never recolor whole-row text (looks like hyperlinks)
        self.tree.tag_configure("odd", background="#F7FAF8")
        self.tree.tag_configure("even", background=COLORS["surface"])

        self.tree.bind("<Button-1>", self.on_tree_click, add="+")
        self.tree.bind("<Double-1>", self.edit_selected_record)
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_selection_changed)
        self.tree.bind("<space>", self.toggle_focused_row)
        self.tree.bind("<Control-a>", self.select_all_rows)
        self.tree.bind("<Control-A>", self.select_all_rows)
        self.tree.bind("<Command-a>", self.select_all_rows)

        scrollbar = ctk.CTkScrollbar(
            table_frame,
            orientation="vertical",
            command=self.tree.yview,
            width=14,
            corner_radius=8,
            fg_color="#F3F7F4",
            button_color="#A8C2B4",
            button_hover_color=COLORS["accent"],
        )
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(0, 4))
        scrollbar.pack(side="right", fill="y", pady=2)

        # Pagination bar
        pager = ctk.CTkFrame(table_wrap, fg_color="#F3F7F4", corner_radius=12, border_width=0)
        pager.pack(fill="x", padx=12, pady=(0, 12))
        pager_inner = ctk.CTkFrame(pager, fg_color="transparent")
        pager_inner.pack(fill="x", padx=10, pady=8)

        self.btn_prev = ctk.CTkButton(
            pager_inner, text="Previous", command=self.prev_page, width=100, height=32,
            corner_radius=8, border_width=0, fg_color=COLORS["secondary_soft"],
            hover_color="#D5EAF1", text_color=COLORS["secondary"], font=ui_font(12, "bold"),
        )
        self.btn_prev.pack(side="left")

        self.page_label = ctk.CTkLabel(
            pager_inner, text="Page 1 of 1",
            font=ui_font(12, "bold"), text_color=COLORS["ink"],
        )
        self.page_label.pack(side="left", padx=14)

        self.btn_next = ctk.CTkButton(
            pager_inner, text="Next", command=self.next_page, width=90, height=32,
            corner_radius=8, border_width=0, fg_color=COLORS["secondary_soft"],
            hover_color="#D5EAF1", text_color=COLORS["secondary"], font=ui_font(12, "bold"),
        )
        self.btn_next.pack(side="left")

        self.range_label = ctk.CTkLabel(
            pager_inner, text="Showing 0–0 of 0",
            font=ui_font(11), text_color=COLORS["muted"],
        )
        self.range_label.pack(side="right")

    def open_calendar(self, target_entry):
        self.date_preset.set("Custom Range")
        CalendarPickerWindow(self, target_entry, self.reload_from_filters)

    def on_date_preset_change(self, choice):
        today_str = datetime.now().strftime("%Y-%m-%d")
        if choice == "All Dates":
            self.entry_start_date.delete(0, "end")
            self.entry_end_date.delete(0, "end")
        elif choice == "Today":
            self.entry_start_date.delete(0, "end")
            self.entry_start_date.insert(0, today_str)
            self.entry_end_date.delete(0, "end")
            self.entry_end_date.insert(0, today_str)
        elif choice == "Yesterday":
            yest_str = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
            self.entry_start_date.delete(0, "end")
            self.entry_start_date.insert(0, yest_str)
            self.entry_end_date.delete(0, "end")
            self.entry_end_date.insert(0, yest_str)
        elif choice == "Last 7 Days":
            week_ago_str = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
            self.entry_start_date.delete(0, "end")
            self.entry_start_date.insert(0, week_ago_str)
            self.entry_end_date.delete(0, "end")
            self.entry_end_date.insert(0, today_str)
        self.reload_from_filters()

    def on_page_size_change(self, value):
        try:
            self._page_size = int(value)
        except ValueError:
            self._page_size = 10
        self._page = 1
        self.render_page()

    def total_pages(self):
        if self._total_records <= 0:
            return 1
        return max(1, (self._total_records + self._page_size - 1) // self._page_size)

    def prev_page(self):
        if self._page > 1:
            self._page -= 1
            self.render_page()

    def next_page(self):
        if self._page < self.total_pages():
            self._page += 1
            self.render_page()

    def reload_from_filters(self):
        self._page = 1
        self.load_table_data()

    def _record_tuple(self, item):
        return self.tree.item(item, "values")

    def _set_row_checked(self, item, checked):
        self.tree.item(item, image=self.img_check_on if checked else self.img_check_off)

    def _sync_checkboxes(self):
        selected = set(self.tree.selection())
        for item in self.tree.get_children():
            self._set_row_checked(item, item in selected)

    def on_tree_click(self, event):
        region = self.tree.identify_region(event.x, event.y)
        if region not in ("cell", "tree"):
            return
        column = self.tree.identify_column(event.x)
        item = self.tree.identify_row(event.y)
        # #0 = checkbox icon column
        if not item or column != "#0":
            return
        if item in self.tree.selection():
            self.tree.selection_remove(item)
        else:
            self.tree.selection_add(item)
        self._sync_checkboxes()
        self.update_selection_status()
        return "break"

    def toggle_focused_row(self, event=None):
        item = self.tree.focus()
        if not item:
            return "break"
        if item in self.tree.selection():
            self.tree.selection_remove(item)
        else:
            self.tree.selection_add(item)
        self._sync_checkboxes()
        self.update_selection_status()
        return "break"

    def on_tree_selection_changed(self, event=None):
        self._sync_checkboxes()
        self.update_selection_status()

    def select_all_rows(self, event=None):
        for item in self.tree.get_children():
            self.tree.selection_add(item)
        self._sync_checkboxes()
        self.update_selection_status()
        return "break"

    def deselect_all_rows(self, event=None):
        self.tree.selection_remove(self.tree.selection())
        self._sync_checkboxes()
        self.update_selection_status()

    def update_selection_status(self, event=None):
        count = len(self.tree.selection())
        if count > 0:
            self.btn_delete.configure(
                text=f"Delete ({count})",
                state="normal",
                fg_color=COLORS["danger"],
                hover_color=COLORS["danger_hover"],
                text_color="#FFFFFF",
            )
        else:
            self.btn_delete.configure(
                text="Delete",
                state="disabled",
                fg_color="#F0E4E4",
                hover_color="#E8D5D5",
                text_color="#B07A7A",
            )
        if count == 1:
            self.btn_edit.configure(
                state="normal",
                fg_color=COLORS["warn"],
                hover_color="#A16207",
                text_color="#FFFFFF",
            )
        else:
            self.btn_edit.configure(
                state="disabled",
                fg_color="#EDE8DC",
                text_color="#9A8F7A",
            )

        self.stat_records.configure(text=str(self._total_records))
        self.stat_selected.configure(text=str(count))

        pages = self.total_pages()
        start = 0 if self._total_records == 0 else (self._page - 1) * self._page_size + 1
        end = min(self._page * self._page_size, self._total_records)
        self.table_count_label.configure(text=f"{self._total_records} total")
        self.page_label.configure(text=f"Page {self._page} of {pages}")
        self.range_label.configure(text=f"Showing {start}–{end} of {self._total_records}")

        self.btn_prev.configure(state="normal" if self._page > 1 else "disabled")
        self.btn_next.configure(state="normal" if self._page < pages else "disabled")

    def load_table_data(self):
        query = self.search_entry.get()
        start_date = self.entry_start_date.get()
        end_date = self.entry_end_date.get()
        self._all_records = fetch_all_records(
            search_query=query, start_date=start_date, end_date=end_date
        )
        self._total_records = len(self._all_records)
        pages = self.total_pages()
        if self._page > pages:
            self._page = pages
        self.render_page()

    def render_page(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        start = (self._page - 1) * self._page_size
        end = start + self._page_size
        page_rows = self._all_records[start:end]

        for i, row in enumerate(page_rows):
            tag = "odd" if i % 2 else "even"
            self.tree.insert("", "end", image=self.img_check_off, values=row, tags=(tag,))

        self.update_selection_status()

    def run_processing(self):
        def thread_target():
            self.btn_process.configure(state="disabled", text="Processing...")
            processed_count = process_screenshots()
            self.after(0, lambda: self.finish_processing(processed_count))

        threading.Thread(target=thread_target, daemon=True).start()

    def finish_processing(self, processed_count):
        self.btn_process.configure(state="normal", text="Process screenshots")
        self.load_table_data()
        if processed_count and processed_count > 0:
            AppDialog.info(
                self,
                "Processing complete",
                f"{processed_count} new screenshot(s) processed successfully.",
            )
        else:
            AppDialog.warn(
                self,
                "No new files",
                f"No new images found in:\n{SCREENSHOTS_DIR}",
            )

    def export_excel(self):
        query = self.search_entry.get()
        start_date = self.entry_start_date.get()
        end_date = self.entry_end_date.get()
        records = fetch_all_records(search_query=query, start_date=start_date, end_date=end_date)
        if not records:
            AppDialog.warn(self, "Nothing to export", "No data matches the current filters.")
            return

        df = pd.DataFrame(
            records,
            columns=["ID", "File Name", "CNIC", "Vehicle No", "Amount", "Token", "Status", "Date & Time"],
        )
        export_file = os.path.join(EXPORTS_DIR, "Subsidy_Report.xlsx")
        try:
            df.to_excel(export_file, index=False)
            AppDialog.info(self, "Export complete", f"Report saved to:\n{export_file}")
        except PermissionError:
            AppDialog.error(
                self,
                "File is open",
                "Excel file is already open.\nClose it, then export again.",
            )

    def edit_selected_record(self, event=None):
        if event:
            item_id = self.tree.identify_row(event.y)
            if item_id:
                self.tree.selection_set(item_id)

        selected_items = self.tree.selection()
        if not selected_items:
            AppDialog.warn(self, "Select a record", "Select one record to edit.")
            return
        if len(selected_items) > 1:
            AppDialog.warn(self, "Multiple selected", "Edit works on one record at a time.")
            return

        editor = EditRecordWindow(self, self._record_tuple(selected_items[0]), self.handle_save_edit)
        if editor.saved:
            AppDialog.info(self, "Record updated", "Changes were saved successfully.")

    def handle_save_edit(self, rec_id, cnic, bike_no, amount, token):
        update_record(rec_id, cnic, bike_no, amount, token)
        self.load_table_data()

    def delete_selected_records(self):
        selected_items = self.tree.selection()
        if not selected_items:
            AppDialog.warn(self, "Select a record", "Select at least one record to delete.")
            return

        count = len(selected_items)
        confirm = AppDialog.confirm(
            self,
            "Delete records?",
            f"Delete {count} selected record(s)?\nThis cannot be undone.",
            ok_text="Delete",
            cancel_text="Cancel",
        )
        if confirm:
            record_ids = [self._record_tuple(item)[0] for item in selected_items]
            delete_records(record_ids)
            self.load_table_data()
            AppDialog.info(self, "Deleted", f"{count} record(s) removed successfully.")


SubsidyApp = PetrolSubsidyApp

if __name__ == "__main__":
    app = PetrolSubsidyApp()
    app.mainloop()
