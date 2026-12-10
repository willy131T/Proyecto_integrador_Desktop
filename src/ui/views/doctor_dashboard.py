import os
from typing import Callable, Dict, Optional
import customtkinter as ctk
from tkinter import messagebox
from src.services.export_service import ExportService
from src.ui.utils.async_ui import run_async
from src.ui.views.bi_view import BIView
from src.ui.views.citas_view import CitasView
from src.ui.views.equipo_view import EquipoView
from src.ui.views.inventario_view import InventarioView
from src.ui.views.pacientes_view import PacientesView
from src.ui.views.pagos_view import PagosView
from src.ui.views.precios_view import PreciosView
from src.ui.views.resumen_view import ResumenView


class DoctorDashboard(ctk.CTkFrame):
    """Orquestador ligero del módulo médico con vistas modulares y exportación asíncrona."""

    def __init__(self, parent, usuario: Dict, on_sync_sidebar: Optional[Callable[[str], None]] = None):
        super().__init__(parent, fg_color=("white", "#0F172A"))
        self.usuario = usuario
        self.on_sync_sidebar = on_sync_sidebar

        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True, padx=24, pady=18)

        self.show_view("dashboard")

    def _navigate_from_child(self, view_id: str) -> None:
        if self.on_sync_sidebar:
            self.on_sync_sidebar(view_id)
        else:
            self.show_view(view_id)

    def show_view(self, view_id: str) -> None:
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        if view_id == "dashboard":
            ResumenView(self.content_frame, self.usuario, self._navigate_from_child)
        elif view_id == "citas":
            CitasView(self.content_frame, self._exportar_csv_archivo)
        elif view_id == "pacientes":
            PacientesView(self.content_frame, self.usuario)
        elif view_id == "inventario":
            InventarioView(self.content_frame, self._exportar_csv_archivo)
        elif view_id == "pagos":
            PagosView(self.content_frame, self._exportar_csv_archivo)
        elif view_id == "precios":
            PreciosView(self.content_frame)
        elif view_id == "bi_reportes":
            BIView(self.content_frame, self._exportar_csv_archivo)
        elif view_id == "nuevo_doctor":
            EquipoView(self.content_frame, self.usuario)

    def _exportar_csv_archivo(self, tipo: str) -> None:
        def _export():
            if tipo == "citas":
                return ExportService.exportar_citas_csv()
            if tipo == "inventario":
                return ExportService.exportar_inventario_csv()
            return ExportService.exportar_pagos_csv()

        run_async(
            self,
            _export,
            lambda path: (
                messagebox.showinfo("CSV Exportado", f"Archivo generado con éxito:\n\n{path}"),
                os.name == "nt" and os.startfile(os.path.dirname(path)),
            ),
            lambda e: messagebox.showerror("Error al exportar CSV", str(e)),
        )
