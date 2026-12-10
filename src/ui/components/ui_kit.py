from typing import Callable, Iterable, List, Optional, Tuple
import customtkinter as ctk
from tkinter import ttk
from config.settings import THEME

PALETTE = {
    "bg": ("#F1F5F9", "#0F172A"),
    "surface": ("#FFFFFF", "#1E293B"),
    "surface_alt": ("#F8FAFC", "#0F172A"),
    "border": ("#E2E8F0", "#334155"),
    "text": ("#0F172A", "#F8FAFC"),
    "muted": ("#64748B", "#94A3B8"),
    "input_bg": ("#FFFFFF", "#0F172A"),
}


def is_dark_mode() -> bool:
    return ctk.get_appearance_mode().lower() == "dark"


def center_modal(modal: ctk.CTkToplevel, parent, width: int, height: int) -> None:
    """Centra un modal respecto a la ventana principal."""
    modal.update_idletasks()
    root = parent.winfo_toplevel()
    rx, ry = root.winfo_rootx(), root.winfo_rooty()
    rw, rh = root.winfo_width(), root.winfo_height()
    x = max(0, rx + (rw - width) // 2)
    y = max(0, ry + (rh - height) // 2)
    modal.geometry(f"{width}x{height}+{x}+{y}")
    modal.resizable(False, False)


def create_header(
    parent,
    title: str,
    subtitle: str = "",
    actions: Optional[List[Tuple[str, str, Callable[[], None]]]] = None,
) -> ctk.CTkFrame:
    """Construye encabezado limpio y consistente para vistas."""
    header = ctk.CTkFrame(parent, fg_color="transparent")
    header.pack(fill="x", pady=(0, 14))

    left = ctk.CTkFrame(header, fg_color="transparent")
    left.pack(side="left", fill="x", expand=True)

    ctk.CTkLabel(
        left,
        text=title,
        font=ctk.CTkFont(size=22, weight="bold"),
        text_color=PALETTE["text"],
        anchor="w",
    ).pack(anchor="w")

    if subtitle:
        ctk.CTkLabel(
            left,
            text=subtitle,
            font=ctk.CTkFont(size=12),
            text_color=PALETTE["muted"],
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))

    if actions:
        right = ctk.CTkFrame(header, fg_color="transparent")
        right.pack(side="right")
        for label, color, cmd in actions:
            is_ghost = color == "ghost"
            ctk.CTkButton(
                right,
                text=label,
                height=34,
                corner_radius=8,
                font=ctk.CTkFont(size=12, weight="bold"),
                fg_color=("#E2E8F0", "#334155") if is_ghost else color,
                hover_color=("#CBD5E1", "#475569") if is_ghost else None,
                text_color=PALETTE["text"] if is_ghost else "#FFFFFF",
                command=cmd,
            ).pack(side="left", padx=(8, 0))

    return header


def create_kpi_card(
    parent,
    title: str,
    value: str,
    accent: str,
    col: int,
    subtitle: str = "",
    on_click: Optional[Callable[[], None]] = None,
) -> ctk.CTkFrame:
    """Tarjeta KPI ligera con acento de color."""
    card = ctk.CTkFrame(
        parent,
        fg_color=PALETTE["surface"],
        corner_radius=12,
        border_width=1,
        border_color=PALETTE["border"],
        cursor="hand2" if on_click else "",
    )
    card.grid(row=0, column=col, padx=6, sticky="ew")

    bar = ctk.CTkFrame(card, height=4, fg_color=accent, corner_radius=2)
    bar.pack(fill="x", padx=14, pady=(12, 6))

    lbl_t = ctk.CTkLabel(
        card, text=title, font=ctk.CTkFont(size=11, weight="bold"), text_color=PALETTE["muted"]
    )
    lbl_t.pack(anchor="w", padx=14, pady=(2, 0))

    lbl_v = ctk.CTkLabel(
        card, text=value, font=ctk.CTkFont(size=24, weight="bold"), text_color=accent
    )
    lbl_v.pack(anchor="w", padx=14, pady=(2, 4 if subtitle else 12))

    if subtitle:
        lbl_s = ctk.CTkLabel(
            card, text=subtitle, font=ctk.CTkFont(size=10), text_color=PALETTE["muted"]
        )
        lbl_s.pack(anchor="w", padx=14, pady=(0, 12))

    if on_click:
        for w in card.winfo_children() + [card]:
            w.bind("<Button-1>", lambda _e, cb=on_click: cb())

    return card


class FastTable(ctk.CTkFrame):
    """Tabla nativa ttk.Treeview estilizada para alto rendimiento (render <5ms, 60fps)."""

    _instances: List["FastTable"] = []

    def __init__(
        self,
        parent,
        columns: List[Tuple[str, str, int, str]],
        on_select: Optional[Callable[[Optional[Tuple]], None]] = None,
        on_double_click: Optional[Callable[[Tuple], None]] = None,
        height: int = 12,
    ):
        super().__init__(
            parent,
            fg_color=PALETTE["surface"],
            corner_radius=12,
            border_width=1,
            border_color=PALETTE["border"],
        )
        self.columns_meta = columns
        self.on_select = on_select
        self.on_double_click = on_double_click
        self._style_name = f"Odonto_{id(self)}.Treeview"

        col_ids = [c[0] for c in columns]
        self.tree = ttk.Treeview(
            self,
            columns=col_ids,
            show="headings",
            selectmode="browse",
            height=height,
            style=self._style_name,
        )

        scale = ctk.ScalingTracker.get_widget_scaling(self) or 1.0
        for cid, heading, width, anchor in columns:
            self.tree.heading(cid, text=heading, anchor="w" if anchor == "w" else "center")
            stretch = cid in ("motivo", "nombre", "concepto", "tratamiento")
            scaled_w = int(round((abs(width) if width else 180) * scale))
            self.tree.column(
                cid,
                width=scaled_w,
                minwidth=int(round(50 * scale)),
                anchor=anchor,
                stretch=stretch,
            )

        self.scrollbar = ctk.CTkScrollbar(self, orientation="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        self.scrollbar.pack(side="right", fill="y", padx=(4, 8), pady=10)

        self.tree.bind("<<TreeviewSelect>>", self._handle_select)
        self.tree.bind("<Double-1>", self._handle_dbl)

        FastTable._instances.append(self)
        self.apply_theme()

    def _handle_dbl(self, _event) -> None:
        if self.on_double_click:
            iid = self.get_selected_iid()
            if iid:
                self.on_double_click((iid, self.tree.item(iid, "values")))

    def apply_theme(self) -> None:
        if not self.winfo_exists():
            return
        dark = is_dark_mode()
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        bg = "#1E293B" if dark else "#FFFFFF"
        alt_bg = "#162032" if dark else "#F8FAFC"
        fg = "#F8FAFC" if dark else "#0F172A"
        hdr_bg = "#0F172A" if dark else "#E2E8F0"
        hdr_fg = "#94A3B8" if dark else "#334155"
        sel_bg = THEME["primary"]

        scale = ctk.ScalingTracker.get_widget_scaling(self) or 1.0
        body_px = max(12, int(round(12.5 * scale)))
        hdr_px = max(12, int(round(12.5 * scale)))
        row_h = max(32, int(round(32 * scale)))
        pad_x = int(round(10 * scale))
        pad_y = int(round(7 * scale))

        style.configure(
            self._style_name,
            background=bg,
            foreground=fg,
            fieldbackground=bg,
            borderwidth=0,
            rowheight=row_h,
            font=("Segoe UI", -body_px),
        )
        style.map(
            self._style_name,
            background=[("selected", sel_bg)],
            foreground=[("selected", "#FFFFFF")],
        )
        style.configure(
            f"{self._style_name}.Heading",
            background=hdr_bg,
            foreground=hdr_fg,
            borderwidth=0,
            relief="flat",
            padding=(pad_x, pad_y),
            font=("Segoe UI", -hdr_px, "bold"),
        )
        style.map(
            f"{self._style_name}.Heading",
            background=[("active", hdr_bg)],
        )

        self.tree.tag_configure("odd", background=alt_bg)
        self.tree.tag_configure("even", background=bg)
        self.tree.tag_configure("critico", foreground="#F87171" if dark else "#DC2626")
        self.tree.tag_configure("moderado", foreground="#FBBF24" if dark else "#D97706")
        self.tree.tag_configure("ok", foreground="#34D399" if dark else "#059669")
        self.tree.tag_configure("pendiente", foreground="#38BDF8" if dark else "#0284C7")
        self.tree.tag_configure("completada", foreground="#34D399" if dark else "#059669")

    @classmethod
    def refresh_all_themes(cls) -> None:
        alive = []
        for tbl in cls._instances:
            if tbl.winfo_exists():
                tbl.apply_theme()
                alive.append(tbl)
        cls._instances = alive

    def set_rows(self, rows: Iterable[Tuple[str, Tuple, Tuple[str, ...]]]) -> None:
        """Reemplaza filas rápidamente: cada elemento es (iid, values_tuple, tags_tuple)."""
        self.tree.delete(*self.tree.get_children())
        for idx, (iid, values, tags) in enumerate(rows):
            stripe = "even" if idx % 2 == 0 else "odd"
            self.tree.insert("", "end", iid=str(iid), values=values, tags=(stripe, *tags))

    def get_selected_iid(self) -> Optional[str]:
        sel = self.tree.selection()
        return str(sel[0]) if sel else None

    def _handle_select(self, _event) -> None:
        if self.on_select:
            iid = self.get_selected_iid()
            vals = self.tree.item(iid, "values") if iid else None
            self.on_select((iid, vals) if iid else None)

    # Mantener ancho equilibrado sin estirar desproporcionadamente una sola columna
    def _configure_cols(self):
        pass
        if self.on_double_click:
            iid = self.get_selected_iid()
            if iid:
                self.on_double_click((iid, self.tree.item(iid, "values")))
