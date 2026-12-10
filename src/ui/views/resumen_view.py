from typing import Callable, Dict
import customtkinter as ctk
from tkinter import messagebox
from config.settings import DATABASE_URL
from src.services.cita_service import CitaService
from src.services.inventario_service import InventarioService
from src.services.paciente_service import PacienteService
from src.services.pago_service import PagoService
from src.ui.components.ui_kit import FastTable, PALETTE, create_header, create_kpi_card
from src.ui.utils.async_ui import run_parallel


class ResumenView(ctk.CTkFrame):
    """Panel principal del Odontólogo con KPIs paralelos, accesos rápidos y agenda reciente."""

    def __init__(self, parent, usuario: Dict, on_navigate: Callable[[str], None]):
        super().__init__(parent, fg_color="transparent")
        self.usuario = usuario
        self.on_navigate = on_navigate
        self.pack(fill="both", expand=True)

        db_tag = "SQLite Local" if DATABASE_URL.startswith("sqlite") else "Neon PostgreSQL Activa"
        create_header(
            self,
            title=f"¡Bienvenido, {usuario.get('nombre', 'Doctor')}!",
            subtitle=f"Panel de Control Odontológico  •  {db_tag}",
            actions=[("↻ Actualizar", "ghost", self.refresh)],
        )

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self) -> None:
        for w in self.body.winfo_children():
            w.destroy()
        ctk.CTkLabel(
            self.body, text="Sincronizando métricas de la clínica...", text_color=PALETTE["muted"]
        ).pack(pady=40)

        run_parallel(
            self,
            {
                "pacientes": PacienteService.obtener_pacientes,
                "citas": CitaService.obtener_todas_las_citas,
                "alertas": lambda: InventarioService.obtener_alertas_stock_bajo(15),
                "finanzas": PagoService.obtener_resumen_financiero,
            },
            self._paint,
            lambda e: messagebox.showerror("Error al cargar resumen", str(e)),
        )

    def _paint(self, data: Dict) -> None:
        for w in self.body.winfo_children():
            w.destroy()

        pacientes = data["pacientes"]
        citas = data["citas"]
        alertas = data["alertas"]
        finanzas = data["finanzas"]
        pendientes = sum(1 for c in citas if c["estado"] == "Pendiente")

        # 1. Tarjetas KPI en vivo (clicables)
        kpi_grid = ctk.CTkFrame(self.body, fg_color="transparent")
        kpi_grid.pack(fill="x", pady=(0, 14))
        kpi_grid.grid_columnconfigure((0, 1, 2, 3), weight=1)

        create_kpi_card(
            kpi_grid, "PACIENTES", str(len(pacientes)), "#0284C7", 0,
            subtitle="Expedientes activos", on_click=lambda: self.on_navigate("pacientes"),
        )
        create_kpi_card(
            kpi_grid, "CITAS PENDIENTES", str(pendientes), "#0D9488", 1,
            subtitle=f"{len(citas)} registradas en total", on_click=lambda: self.on_navigate("citas"),
        )
        create_kpi_card(
            kpi_grid, "RECAUDADO", f"${finanzas['total_recaudado']:,.0f}", "#10B981", 2,
            subtitle=f"Pendiente: ${finanzas['total_pendiente']:,.0f}", on_click=lambda: self.on_navigate("pagos"),
        )
        create_kpi_card(
            kpi_grid, "STOCK CRÍTICO (<=15)", str(len(alertas)),
            "#EF4444" if alertas else "#10B981", 3,
            subtitle="Clic para revisar insumos", on_click=lambda: self.on_navigate("inventario"),
        )

        # 2. Accesos Rápidos (misma paleta que Móvil y Web)
        quick = ctk.CTkFrame(self.body, fg_color="transparent")
        quick.pack(fill="x", pady=(0, 16))
        quick.grid_columnconfigure((0, 1, 2), weight=1)

        acciones = [
            ("Expedientes de Pacientes", "Consultar diagnósticos y recetas", "#00A878", "#059669", "pacientes", 0),
            ("Control de Inventario", "Altas, ajustes y stock bajo", "#F59E0B", "#D97706", "inventario", 1),
            ("Equipo Médico", "Gestionar odontólogos activos", "#475569", "#334155", "nuevo_doctor", 2),
        ]
        for titulo, sub, bg, hv, target, col in acciones:
            btn = ctk.CTkButton(
                quick,
                text=f"{titulo}\n{sub}",
                fg_color=bg,
                hover_color=hv,
                text_color="#FFFFFF",
                corner_radius=12,
                height=64,
                anchor="w",
                font=ctk.CTkFont(size=13, weight="bold"),
                command=lambda t=target: self.on_navigate(t),
            )
            btn.grid(row=0, column=col, padx=6, sticky="ew")

        # 3. Citas Recientes (FastTable)
        lbl_row = ctk.CTkFrame(self.body, fg_color="transparent")
        lbl_row.pack(fill="x", pady=(4, 6))
        ctk.CTkLabel(
            lbl_row, text="Últimas Citas en Agenda", font=ctk.CTkFont(size=15, weight="bold")
        ).pack(side="left")
        ctk.CTkButton(
            lbl_row, text="Ver Agenda Completa →", width=155, height=28,
            fg_color="transparent", text_color="#38BDF8", hover_color=("#E2E8F0", "#1E293B"),
            command=lambda: self.on_navigate("citas"),
        ).pack(side="right")

        table = FastTable(
            self.body,
            columns=[
                ("fecha", "Fecha", 110, "center"),
                ("hora", "Hora", 80, "center"),
                ("paciente", "Paciente", 220, "w"),
                ("doctor", "Odontólogo", 150, "w"),
                ("motivo", "Motivo / Procedimiento", 260, "w"),
                ("estado", "Estado", 110, "center"),
            ],
            on_double_click=lambda _row: self.on_navigate("citas"),
            height=8,
        )
        table.pack(fill="both", expand=True)

        rows = []
        for c in citas[:15]:
            tag = "completada" if c["estado"] == "Completada" else "pendiente"
            rows.append((
                str(c["id"]),
                (c["fecha"], c["hora"], c["paciente"], c["doctor"], c["motivo"], c["estado"]),
                (tag,),
            ))
        table.set_rows(rows)
