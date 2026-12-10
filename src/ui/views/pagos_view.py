import os
from typing import Callable, Dict, List
import customtkinter as ctk
from tkinter import messagebox
from config.settings import THEME
from src.services.paciente_service import PacienteService
from src.services.pago_service import PagoService
from src.services.pdf_service import PDFService
from src.ui.components.ui_kit import FastTable, PALETTE, center_modal, create_header, create_kpi_card
from src.ui.utils.async_ui import run_async, run_parallel


class PagosView(ctk.CTkFrame):
    """Gestión de pagos, cobros, saldos y recibos PDF con tabla rápida."""

    def __init__(self, parent, on_export_csv: Callable[[str], None]):
        super().__init__(parent, fg_color="transparent")
        self.on_export_csv = on_export_csv
        self._pagos_cache: List[Dict] = []
        self.pack(fill="both", expand=True)

        create_header(
            self,
            title="Pagos, Cobros y Facturación",
            subtitle="Control de ingresos, saldos pendientes y generación rápida de recibos PDF",
            actions=[
                ("↻ Actualizar", "ghost", self.refresh),
                ("↓ Exportar CSV", THEME["secondary"], lambda: self.on_export_csv("pagos")),
                ("+ Registrar Cobro", THEME["primary"], self._modal_registrar_pago),
            ],
        )

        self.kpi_row = ctk.CTkFrame(self, fg_color="transparent", height=96)
        self.kpi_row.pack(fill="x", pady=(0, 12))
        self.kpi_row.grid_columnconfigure((0, 1, 2), weight=1)

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", pady=(0, 10))

        self.entry_search = ctk.CTkEntry(toolbar, width=230, height=34, placeholder_text="Buscar paciente o concepto...")
        self.entry_search.pack(side="left", padx=(0, 8))
        self.entry_search.bind("<KeyRelease>", lambda _e: self._apply_filters())

        self.combo_estado = ctk.CTkComboBox(
            toolbar, values=["Todos", "Pagado", "Pendiente"], width=140, height=34,
            command=lambda _: self._apply_filters(),
        )
        self.combo_estado.set("Todos")
        self.combo_estado.pack(side="left", padx=(0, 8))

        self.lbl_count = ctk.CTkLabel(toolbar, text="", font=ctk.CTkFont(size=11, weight="bold"), text_color=PALETTE["muted"])
        self.lbl_count.pack(side="left", padx=6)

        self.btn_pdf = ctk.CTkButton(
            toolbar, text="PDF Recibo", width=110, height=34, fg_color=("#CBD5E1", "#334155"),
            text_color=("#64748B", "#94A3B8"), state="disabled", command=self._recibo_seleccionado,
        )
        self.btn_pdf.pack(side="right", padx=(6, 0))

        self.btn_liq = ctk.CTkButton(
            toolbar, text="✓ Liquidar", width=95, height=34, fg_color=("#CBD5E1", "#334155"),
            hover_color="#059669", text_color=("#64748B", "#94A3B8"), state="disabled", command=self._liquidar_seleccionado,
        )
        self.btn_liq.pack(side="right")

        self.table = FastTable(
            self,
            columns=[
                ("id", "Folio", 65, "center"),
                ("fecha", "Fecha", 100, "center"),
                ("paciente", "Paciente", 210, "w"),
                ("concepto", "Concepto", 220, "w"),
                ("metodo", "Método", 110, "center"),
                ("monto", "Monto", 110, "center"),
                ("estado", "Estado", 105, "center"),
            ],
            on_select=self._on_row_select,
            on_double_click=lambda _r: self._recibo_seleccionado(),
        )
        self.table.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self) -> None:
        self.lbl_count.configure(text="Sincronizando...")
        run_parallel(
            self,
            {"resumen": PagoService.obtener_resumen_financiero, "pagos": PagoService.obtener_todos_los_pagos},
            self._on_loaded,
            lambda e: messagebox.showerror("Error", str(e)),
        )

    def _on_loaded(self, payload: Dict) -> None:
        resumen = payload["resumen"]
        self._pagos_cache = payload["pagos"]

        for w in self.kpi_row.winfo_children():
            w.destroy()
        create_kpi_card(self.kpi_row, "TOTAL RECAUDADO", f"${resumen['total_recaudado']:,.2f}", "#10B981", 0)
        create_kpi_card(self.kpi_row, "SALDO PENDIENTE", f"${resumen['total_pendiente']:,.2f}", "#F59E0B", 1)
        create_kpi_card(self.kpi_row, "MOVIMIENTOS", str(resumen["cantidad_pagos"]), "#0284C7", 2)

        self._apply_filters()

    def _apply_filters(self) -> None:
        q = self.entry_search.get().strip().lower()
        est = self.combo_estado.get()

        filtrados = []
        for p in self._pagos_cache:
            if est != "Todos" and p["estado"] != est:
                continue
            if q and q not in p["nombre_paciente"].lower() and q not in p["concepto"].lower():
                continue
            filtrados.append(p)

        rows = []
        for p in filtrados:
            tag = "ok" if p["estado"] == "Pagado" else "moderado"
            rows.append((
                str(p["id"]),
                (f"P-{p['id']}", p["fecha"], p["nombre_paciente"], p["concepto"], p["metodo_pago"], f"${p['monto']:,.2f}", p["estado"]),
                (tag,),
            ))
        self.table.set_rows(rows)
        self.lbl_count.configure(text=f"{len(filtrados)} movimientos")
        self._on_row_select(None)

    def _get_selected(self) -> Dict:
        iid = self.table.get_selected_iid()
        return next((p for p in self._pagos_cache if str(p["id"]) == iid), {}) if iid else {}

    def _on_row_select(self, selected) -> None:
        if not selected:
            self.btn_pdf.configure(state="disabled", fg_color=("#CBD5E1", "#334155"), text_color=("#64748B", "#94A3B8"))
            self.btn_liq.configure(state="disabled", fg_color=("#CBD5E1", "#334155"), text_color=("#64748B", "#94A3B8"))
            return
        pago = self._get_selected()
        self.btn_pdf.configure(state="normal", fg_color=THEME["primary"], text_color="#FFFFFF")
        if pago.get("estado") == "Pendiente":
            self.btn_liq.configure(state="normal", fg_color="#10B981", text_color="#FFFFFF")
        else:
            self.btn_liq.configure(state="disabled", fg_color=("#CBD5E1", "#334155"), text_color=("#64748B", "#94A3B8"))

    def _liquidar_seleccionado(self) -> None:
        pago = self._get_selected()
        if pago:
            run_async(self, lambda: PagoService.marcar_como_pagado(pago["id"]), lambda _: self.refresh())

    def _recibo_seleccionado(self) -> None:
        pago = self._get_selected()
        if not pago:
            return
        run_async(
            self,
            lambda: PDFService.generar_recibo_pago(
                paciente_nombre=pago["nombre_paciente"],
                concepto=pago["concepto"],
                monto=pago["monto"],
                metodo_pago=pago["metodo_pago"],
                estado=pago["estado"],
                fecha=pago["fecha"],
                folio=f"P-{pago['id']}",
            ),
            lambda path: (
                messagebox.showinfo("Recibo PDF", f"Recibo generado:\n\n{path}"),
                os.name == "nt" and os.startfile(path),
            ),
            lambda e: messagebox.showerror("Error PDF", str(e)),
        )

    def _modal_registrar_pago(self) -> None:
        modal = ctk.CTkToplevel(self)
        modal.title("Registrar Pago Odontológico")
        center_modal(modal, self, 420, 420)
        modal.grab_set()

        ctk.CTkLabel(modal, text="Nuevo Registro de Pago", font=ctk.CTkFont(size=17, weight="bold")).pack(pady=(18, 12))
        combo_pac = ctk.CTkComboBox(modal, values=["Cargando..."], width=350)
        combo_pac.pack(pady=6)

        run_async(
            modal,
            PacienteService.obtener_pacientes,
            lambda ps: combo_pac.configure(values=[p["nombre"] for p in ps] or ["Paciente General"]) or combo_pac.set(ps[0]["nombre"] if ps else "Paciente General"),
        )

        entry_conc = ctk.CTkEntry(modal, width=350, placeholder_text="Concepto (ej. Limpieza / Resina)")
        entry_conc.pack(pady=6)
        entry_monto = ctk.CTkEntry(modal, width=350, placeholder_text="Monto MXN (ej. 650.00)")
        entry_monto.pack(pady=6)
        combo_met = ctk.CTkComboBox(modal, values=["Efectivo", "Tarjeta", "Transferencia"], width=350)
        combo_met.set("Efectivo")
        combo_met.pack(pady=6)
        combo_est = ctk.CTkComboBox(modal, values=["Pagado", "Pendiente"], width=350)
        combo_est.set("Pagado")
        combo_est.pack(pady=6)

        btn_save = ctk.CTkButton(modal, text="Guardar Pago", fg_color=THEME["primary"], height=38, width=350)
        btn_save.pack(pady=15)

        def _guardar_pago():
            try:
                pac = combo_pac.get().strip()
                conc = entry_conc.get().strip()
                monto = float(entry_monto.get().strip())
                met, est = combo_met.get(), combo_est.get()
                if not pac or pac == "Cargando..." or not conc:
                    raise ValueError("Completa paciente y concepto.")
            except Exception as e:
                messagebox.showwarning("Validación", f"Verifica los datos: {e}")
                return

            btn_save.configure(state="disabled", text="Guardando...")
            run_async(
                modal,
                lambda: PagoService.registrar_pago(pac, conc, monto, met, est),
                lambda _: (modal.destroy(), self.refresh()),
                lambda e: (btn_save.configure(state="normal", text="Guardar Pago"), messagebox.showwarning("Error", str(e))),
            )

        btn_save.configure(command=_guardar_pago)
