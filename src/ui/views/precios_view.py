from typing import Callable, Dict, List, Optional
import customtkinter as ctk
from config.settings import THEME
from src.services.pago_service import PagoService
from src.ui.components.ui_kit import FastTable, PALETTE, create_header


class PreciosView(ctk.CTkFrame):
    """Catálogo / Menú de precios estimados por procedimiento odontológico."""

    def __init__(self, parent, on_select_procedimiento: Optional[Callable[[str], None]] = None):
        super().__init__(parent, fg_color="transparent")
        self.on_select_procedimiento = on_select_procedimiento
        self._items: List[Dict] = PagoService.obtener_tarifario()
        self.pack(fill="both", expand=True)

        actions = []
        if self.on_select_procedimiento:
            actions.append(("+ Agendar Procedimiento", THEME["primary"], self._agendar_seleccionado))

        create_header(
            self,
            title="Menú de Precios Estimados",
            subtitle="Tarifario orientativo por procedimiento odontológico (MXN) • Sujeto a valoración clínica",
            actions=actions or None,
        )

        # Banner informativo
        banner = ctk.CTkFrame(
            self, fg_color=("#FEF3C7", "#29200A"), corner_radius=10,
            border_width=1, border_color=("#F59E0B", "#92400E"),
        )
        banner.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            banner,
            text="▲ Los precios mostrados son estimados en MXN y pueden variar tras el diagnóstico presencial del odontólogo.",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=("#92400E", "#FBBF24"),
            anchor="w",
        ).pack(padx=14, pady=9, fill="x")

        # Filtros
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", pady=(0, 10))

        self.entry_search = ctk.CTkEntry(
            toolbar, width=280, height=34, placeholder_text="Buscar tratamiento o detalle..."
        )
        self.entry_search.pack(side="left", padx=(0, 8))
        self.entry_search.bind("<KeyRelease>", lambda _e: self._apply_filters())

        categorias = ["Todas"] + sorted({i["categoria"] for i in self._items})
        self.combo_cat = ctk.CTkComboBox(
            toolbar, values=categorias, width=170, height=34, command=lambda _: self._apply_filters()
        )
        self.combo_cat.set("Todas")
        self.combo_cat.pack(side="left", padx=(0, 8))

        self.lbl_count = ctk.CTkLabel(
            toolbar, text="", font=ctk.CTkFont(size=11, weight="bold"), text_color=PALETTE["muted"]
        )
        self.lbl_count.pack(side="left", padx=6)

        if self.on_select_procedimiento:
            self.btn_agendar = ctk.CTkButton(
                toolbar, text="+ Agendar Seleccionado", width=180, height=34,
                fg_color=("#CBD5E1", "#334155"), text_color=("#64748B", "#94A3B8"),
                state="disabled", command=self._agendar_seleccionado,
            )
            self.btn_agendar.pack(side="right")
        else:
            self.btn_agendar = None

        self.table = FastTable(
            self,
            columns=[
                ("procedimiento", "Procedimiento", 240, "w"),
                ("categoria", "Categoría", 120, "center"),
                ("duracion", "Duración", 95, "center"),
                ("precio", "Precio Estimado", 190, "center"),
                ("motivo", "Descripción", 270, "w"),
            ],
            on_select=self._on_select,
            on_double_click=lambda _r: self._agendar_seleccionado() if self.on_select_procedimiento else None,
        )
        self.table.pack(fill="both", expand=True)
        self._apply_filters()

    def _apply_filters(self) -> None:
        q = self.entry_search.get().strip().lower()
        cat = self.combo_cat.get()

        filtrados = []
        for item in self._items:
            if cat != "Todas" and item["categoria"] != cat:
                continue
            if q and q not in item["procedimiento"].lower() and q not in item["detalle"].lower():
                continue
            filtrados.append(item)

        rows = [
            (
                str(i["id"]),
                (i["procedimiento"], i["categoria"], i["duracion"], i["precio_estimado"], i["detalle"]),
                ("ok",),
            )
            for i in filtrados
        ]
        self.table.set_rows(rows)
        self.lbl_count.configure(text=f"{len(filtrados)} procedimientos")
        self._on_select(None)

    def _on_select(self, selected) -> None:
        if not self.btn_agendar:
            return
        if selected:
            self.btn_agendar.configure(state="normal", fg_color=THEME["primary"], text_color="#FFFFFF")
        else:
            self.btn_agendar.configure(state="disabled", fg_color=("#CBD5E1", "#334155"), text_color=("#64748B", "#94A3B8"))

    def _agendar_seleccionado(self) -> None:
        if not self.on_select_procedimiento:
            return
        iid = self.table.get_selected_iid()
        item = next((i for i in self._items if str(i["id"]) == iid), None)
        proc = item["procedimiento"] if item else self._items[0]["procedimiento"]
        self.on_select_procedimiento(proc)
