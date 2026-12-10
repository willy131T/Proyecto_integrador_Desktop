from typing import Callable, Dict, List
import customtkinter as ctk
from tkinter import messagebox
from config.settings import THEME
from src.services.inventario_service import InventarioService
from src.ui.components.ui_kit import FastTable, PALETTE, center_modal, create_header, create_kpi_card
from src.ui.utils.async_ui import run_async


class InventarioView(ctk.CTkFrame):
    """Control de inventario con tabla de alto rendimiento y alertas automáticas."""

    def __init__(self, parent, on_export_csv: Callable[[str], None]):
        super().__init__(parent, fg_color="transparent")
        self.on_export_csv = on_export_csv
        self._items_cache: List[Dict] = []
        self.pack(fill="both", expand=True)

        create_header(
            self,
            title="Control de Inventario",
            subtitle="Insumos y medicamentos  •  Doble clic en un producto para ajustar stock",
            actions=[
                ("↻ Actualizar", "ghost", self.refresh),
                ("↓ Exportar CSV", THEME["secondary"], lambda: self.on_export_csv("inventario")),
                ("+ Registrar Insumo", "#F59E0B", self._modal_nuevo_material),
            ],
        )

        # Mini KPIs de inventario (altura fija inicial para evitar salto visual al cargar)
        self.kpi_row = ctk.CTkFrame(self, fg_color="transparent", height=96)
        self.kpi_row.pack(fill="x", pady=(0, 12))
        self.kpi_row.grid_columnconfigure((0, 1, 2), weight=1)

        # Filtros y acciones
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", pady=(0, 10))

        self.entry_search = ctk.CTkEntry(
            toolbar, width=260, height=34, placeholder_text="Buscar insumo o categoría..."
        )
        self.entry_search.pack(side="left", padx=(0, 8))
        self.entry_search.bind("<KeyRelease>", lambda _e: self._apply_filters())

        self.combo_cat = ctk.CTkComboBox(
            toolbar,
            values=["Todas", "Medicamentos", "Materiales", "Desechables", "Instrumental"],
            width=160,
            height=34,
            command=lambda _: self._apply_filters(),
        )
        self.combo_cat.set("Todas")
        self.combo_cat.pack(side="left", padx=(0, 8))

        self.lbl_count = ctk.CTkLabel(
            toolbar, text="", font=ctk.CTkFont(size=11, weight="bold"), text_color=PALETTE["muted"]
        )
        self.lbl_count.pack(side="left", padx=6)

        self.btn_del = ctk.CTkButton(
            toolbar, text="✕ Eliminar", width=95, height=34, fg_color=("#CBD5E1", "#334155"),
            hover_color="#DC2626", text_color=("#64748B", "#94A3B8"), state="disabled", command=self._eliminar_seleccionado,
        )
        self.btn_del.pack(side="right", padx=(6, 0))

        self.btn_edit = ctk.CTkButton(
            toolbar, text="✎ Ajustar", width=95, height=34, fg_color=("#CBD5E1", "#334155"),
            text_color=("#64748B", "#94A3B8"), state="disabled", command=self._editar_seleccionado,
        )
        self.btn_edit.pack(side="right")

        self.table = FastTable(
            self,
            columns=[
                ("id", "ID", 55, "center"),
                ("nombre", "Insumo / Material", 300, "w"),
                ("categoria", "Categoría", 165, "w"),
                ("cantidad", "Cantidad", 115, "center"),
                ("nivel", "Estado de Stock", 160, "center"),
            ],
            on_select=self._on_row_select,
            on_double_click=lambda _r: self._editar_seleccionado(),
        )
        self.table.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self) -> None:
        self.lbl_count.configure(text="Sincronizando...")
        run_async(
            self,
            InventarioService.obtener_inventario,
            self._on_loaded,
            lambda e: messagebox.showerror("Error", str(e)),
        )

    def _on_loaded(self, items: List[Dict]) -> None:
        self._items_cache = sorted(items, key=lambda x: x["id"], reverse=True)
        self._paint_kpis()
        self._apply_filters()

    def _paint_kpis(self) -> None:
        for w in self.kpi_row.winfo_children():
            w.destroy()
        criticos = sum(1 for m in self._items_cache if m["cantidad"] <= 15)
        moderados = sum(1 for m in self._items_cache if 15 < m["cantidad"] <= 20)
        create_kpi_card(self.kpi_row, "TOTAL INSUMOS", str(len(self._items_cache)), "#0284C7", 0)
        create_kpi_card(self.kpi_row, "STOCK CRÍTICO (<=15)", str(criticos), "#EF4444" if criticos else "#10B981", 1)
        create_kpi_card(self.kpi_row, "STOCK MODERADO (16-20)", str(moderados), "#F59E0B", 2)

    def _apply_filters(self) -> None:
        q = self.entry_search.get().strip().lower()
        cat = self.combo_cat.get()

        filtrados = []
        for m in self._items_cache:
            if cat != "Todas" and m["categoria"] != cat:
                continue
            if q and q not in m["nombre"].lower() and q not in m["categoria"].lower():
                continue
            filtrados.append(m)

        rows = []
        for m in filtrados:
            cant = m["cantidad"]
            if cant <= 15:
                nivel, tag = "⚠ Stock Crítico", "critico"
            elif cant <= 20:
                nivel, tag = "⚡ Stock Moderado", "moderado"
            else:
                nivel, tag = "✓ Stock Óptimo", "ok"
            rows.append((str(m["id"]), (m["id"], m["nombre"], m["categoria"], f"{cant} uds", nivel), (tag,)))

        self.table.set_rows(rows)
        self.lbl_count.configure(text=f"{len(filtrados)} materiales")
        self._on_row_select(None)

    def _on_row_select(self, selected) -> None:
        if selected:
            self.btn_edit.configure(state="normal", fg_color=THEME["primary"], text_color="#FFFFFF")
            self.btn_del.configure(state="normal", fg_color="#EF4444", text_color="#FFFFFF")
        else:
            self.btn_edit.configure(state="disabled", fg_color=("#CBD5E1", "#334155"), text_color=("#64748B", "#94A3B8"))
            self.btn_del.configure(state="disabled", fg_color=("#CBD5E1", "#334155"), text_color=("#64748B", "#94A3B8"))

    def _get_selected_item(self) -> Dict:
        iid = self.table.get_selected_iid()
        if not iid:
            return {}
        return next((m for m in self._items_cache if str(m["id"]) == iid), {})

    def _editar_seleccionado(self) -> None:
        mat = self._get_selected_item()
        if mat:
            self._modal_material(mat)

    def _eliminar_seleccionado(self) -> None:
        mat = self._get_selected_item()
        if not mat:
            return
        if messagebox.askyesno("Eliminar Insumo", f"¿Eliminar '{mat['nombre']}' del inventario?"):
            run_async(self, lambda: InventarioService.eliminar_material(mat["id"]), lambda _: self.refresh())

    def _modal_nuevo_material(self) -> None:
        self._modal_material(None)

    def _modal_material(self, mat: Dict = None) -> None:
        es_edicion = mat is not None
        modal = ctk.CTkToplevel(self)
        modal.title("Ajustar Insumo" if es_edicion else "Registrar Insumo")
        center_modal(modal, self, 400, 350)
        modal.grab_set()

        ctk.CTkLabel(
            modal,
            text="Ajustar Stock de Material" if es_edicion else "Registrar Nuevo Material",
            font=ctk.CTkFont(size=17, weight="bold"),
        ).pack(pady=(22, 14))

        entry_nom = ctk.CTkEntry(modal, width=320, height=38, placeholder_text="Nombre del material o medicina")
        entry_nom.pack(pady=6)

        entry_cant = ctk.CTkEntry(modal, width=320, height=38, placeholder_text="Cantidad disponible")
        entry_cant.pack(pady=6)

        combo_cat = ctk.CTkComboBox(
            modal, values=["Materiales", "Medicamentos", "Desechables", "Instrumental"], width=320, height=38
        )
        combo_cat.pack(pady=6)

        if es_edicion:
            entry_nom.insert(0, mat["nombre"])
            entry_cant.insert(0, str(mat["cantidad"]))
            combo_cat.set(mat["categoria"])
        else:
            combo_cat.set("Materiales")

        btn_save = ctk.CTkButton(
            modal, text="Actualizar Material" if es_edicion else "Guardar Material",
            fg_color="#F59E0B" if not es_edicion else THEME["primary"], height=38, width=320,
        )
        btn_save.pack(pady=16)

        def _guardar():
            nom = entry_nom.get().strip()
            cant_str = entry_cant.get().strip()
            cat = combo_cat.get()
            if not nom or not cant_str:
                messagebox.showwarning("Atención", "Todos los campos son obligatorios.")
                return
            try:
                cant = max(0, int(cant_str))
            except ValueError:
                messagebox.showwarning("Atención", "La cantidad debe ser un número entero.")
                return

            btn_save.configure(state="disabled", text="Guardando...")
            task = (
                (lambda: InventarioService.actualizar_material(mat["id"], nom, cant, cat))
                if es_edicion
                else (lambda: InventarioService.insertar_material(nom, cant, cat))
            )
            run_async(modal, task, lambda _: (modal.destroy(), self.refresh()))

        btn_save.configure(command=_guardar)
