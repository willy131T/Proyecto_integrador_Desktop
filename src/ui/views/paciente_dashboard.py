from datetime import datetime
from typing import Dict
import customtkinter as ctk
from tkinter import messagebox
from config.settings import THEME
from src.services.auth_service import AuthService
from src.services.cita_service import CitaService
from src.services.diagnostico_service import DiagnosticoService
from src.services.paciente_service import PacienteService
from src.services.pago_service import PagoService
from src.ui.components.ui_kit import FastTable, PALETTE, center_modal, create_header, create_kpi_card
from src.ui.utils.async_ui import run_async, run_parallel
from src.ui.views.precios_view import PreciosView


class PacienteDashboard(ctk.CTkFrame):
    """Portal del paciente optimizado con carga paralela y pestañas de Citas, Historial y Pagos."""

    def __init__(self, parent, usuario: Dict):
        super().__init__(parent, fg_color=("white", "#0F172A"))
        self.usuario = usuario
        self._data: Dict = {}
        self._tab = "dashboard"

        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True, padx=24, pady=18)

        create_header(
            self.content_frame,
            title=f"¡Hola, {usuario.get('nombre', 'Paciente')}!",
            subtitle="Tu expediente dental, citas y estado de cuenta sincronizados en la nube",
            actions=[
                ("↻ Actualizar", "ghost", self.refresh),
                ("+ Agendar Cita", THEME["primary"], self._modal_agendar_cita),
            ],
        )

        self.body = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.body.pack(fill="both", expand=True)
        self.refresh()

    def show_view(self, view_id: str) -> None:
        if view_id == "agendar":
            self._modal_agendar_cita()
            return
        self._tab = view_id
        if self._data:
            self._paint(self._data)
        else:
            self.refresh()

    def refresh(self) -> None:
        for w in self.body.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.body, text="⏳ Cargando tu expediente desde la nube...", text_color=PALETTE["muted"]).pack(pady=40)

        nombre = self.usuario.get("nombre", "")
        run_parallel(
            self,
            {
                "paciente": lambda: PacienteService.obtener_paciente_por_nombre(nombre),
                "proxima": lambda: CitaService.obtener_proxima_cita_paciente(nombre),
                "citas": lambda: CitaService.obtener_citas_por_paciente(nombre),
                "diagnosticos": lambda: DiagnosticoService.obtener_diagnosticos_por_paciente(nombre),
                "pagos": lambda: PagoService.obtener_pagos_por_paciente(nombre),
                "finanzas": lambda: PagoService.obtener_resumen_financiero(nombre),
            },
            self._on_loaded,
            lambda e: messagebox.showerror("Error", str(e)),
        )

    def _on_loaded(self, payload: Dict) -> None:
        self._data = payload
        self._paint(payload)

    def _paint(self, data: Dict) -> None:
        for w in self.body.winfo_children():
            w.destroy()

        pac = data.get("paciente") or {}
        edad = pac.get("edad", self.usuario.get("edad", 0))
        alergias = pac.get("alergias", self.usuario.get("alergias", "Ninguna"))
        finanzas = data.get("finanzas") or {"total_recaudado": 0.0, "total_pendiente": 0.0}
        proxima = data.get("proxima")
        citas = data.get("citas") or []
        diags = data.get("diagnosticos") or []
        pagos = data.get("pagos") or []

        # KPIs superiores del paciente
        kpis = ctk.CTkFrame(self.body, fg_color="transparent")
        kpis.pack(fill="x", pady=(0, 14))
        kpis.grid_columnconfigure((0, 1, 2, 3), weight=1)

        create_kpi_card(kpis, "EDAD / ALERGIAS", f"{edad} años", "#EF4444" if alergias != "Ninguna" else "#10B981", 0, subtitle=f"Alergias: {alergias}")
        create_kpi_card(
            kpis, "PRÓXIMA CITA",
            f"{proxima['fecha']}" if proxima else "Sin citas", "#0284C7", 1,
            subtitle=f"{proxima['hora']} • {proxima['doctor']}" if proxima else "Agenda una cuando necesites",
        )
        create_kpi_card(kpis, "TOTAL PAGADO", f"${finanzas['total_recaudado']:,.2f}", "#10B981", 2, subtitle=f"{len(pagos)} movimientos")
        create_kpi_card(
            kpis, "SALDO PENDIENTE", f"${finanzas['total_pendiente']:,.2f}",
            "#F59E0B" if finanzas["total_pendiente"] > 0 else "#10B981", 3,
            subtitle="Al corriente" if finanzas["total_pendiente"] <= 0 else "Por liquidar en clínica",
        )

        # Vista según pestaña elegida en Sidebar
        if self._tab == "mis_pagos":
            self._render_pagos_table(pagos)
            return
        if self._tab == "precios":
            PreciosView(self.body, on_select_procedimiento=self._modal_agendar_cita)
            return

        # Vista principal (Citas + Diagnósticos en 2 columnas)
        grid = ctk.CTkFrame(self.body, fg_color="transparent")
        grid.pack(fill="both", expand=True)
        grid.grid_columnconfigure((0, 1), weight=1)
        grid.grid_rowconfigure(0, weight=1)

        # Columna 0: Diagnósticos
        left = ctk.CTkFrame(grid, fg_color=PALETTE["surface"], corner_radius=12, border_width=1, border_color=PALETTE["border"])
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        ctk.CTkLabel(left, text="🩺 Diagnósticos y Recetas", font=ctk.CTkFont(size=15, weight="bold")).pack(anchor="w", padx=16, pady=(14, 6))

        scroll_d = ctk.CTkScrollableFrame(left, fg_color="transparent")
        scroll_d.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        if not diags:
            ctk.CTkLabel(scroll_d, text="Sin diagnósticos registrados aún.", text_color=PALETTE["muted"]).pack(pady=24)
        else:
            for d in diags:
                card = ctk.CTkFrame(scroll_d, fg_color=PALETTE["surface_alt"], corner_radius=8, border_width=1, border_color=PALETTE["border"])
                card.pack(fill="x", pady=4)
                ctk.CTkLabel(card, text=f"🗓️ {d['fecha']}  •  {d['cita_info']}", font=ctk.CTkFont(size=11, weight="bold"), text_color=THEME["primary"], wraplength=275, justify="left", anchor="w").pack(anchor="w", padx=10, pady=(8, 2), fill="x")
                ctk.CTkLabel(card, text=f"🦷 {d['procedimiento']}", font=ctk.CTkFont(size=11), justify="left", wraplength=275, anchor="w").pack(anchor="w", padx=10, pady=2, fill="x")
                if d["medicamentos"] and d["medicamentos"] != "Ninguno":
                    ctk.CTkLabel(card, text=f"💊 {d['medicamentos']}", font=ctk.CTkFont(size=11), text_color="#10B981", justify="left", wraplength=275, anchor="w").pack(anchor="w", padx=10, pady=(2, 8), fill="x")

        # Columna 1: Mis Citas (FastTable + Cancelar)
        right = ctk.CTkFrame(grid, fg_color=PALETTE["surface"], corner_radius=12, border_width=1, border_color=PALETTE["border"])
        right.grid(row=0, column=1, sticky="nsew")

        r_hdr = ctk.CTkFrame(right, fg_color="transparent")
        r_hdr.pack(fill="x", padx=14, pady=(12, 6))
        ctk.CTkLabel(r_hdr, text="📋 Historial de Citas", font=ctk.CTkFont(size=15, weight="bold")).pack(side="left")
        btn_cancel = ctk.CTkButton(
            r_hdr, text="✕ Cancelar Cita", width=110, height=28,
            fg_color=("#CBD5E1", "#334155"), text_color=("#64748B", "#94A3B8"), state="disabled",
        )
        btn_cancel.pack(side="right")

        def _on_sel_cita(sel):
            if sel and sel[1][-1] == "Pendiente":
                btn_cancel.configure(state="normal", fg_color="#EF4444", text_color="#FFFFFF")
            else:
                btn_cancel.configure(state="disabled", fg_color=("#CBD5E1", "#334155"), text_color=("#64748B", "#94A3B8"))

        tbl = FastTable(
            right,
            columns=[
                ("fecha", "Fecha", 90, "center"),
                ("hora", "Hora", 65, "center"),
                ("doctor", "Doctor", 120, "w"),
                ("motivo", "Motivo", 140, "w"),
                ("estado", "Estado", 85, "center"),
            ],
            on_select=_on_sel_cita,
            height=9,
        )
        tbl.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        tbl.set_rows([
            (str(c["id"]), (c["fecha"], c["hora"], c["doctor"], c["motivo"], c["estado"]), ("completada" if c["estado"] == "Completada" else "pendiente",))
            for c in citas
        ])

        def _cancelar():
            iid = tbl.get_selected_iid()
            if iid and messagebox.askyesno("Cancelar Cita", "¿Seguro que deseas cancelar esta cita?"):
                run_async(self, lambda: CitaService.eliminar_cita(int(iid)), lambda _: self.refresh())

        btn_cancel.configure(command=_cancelar)

    def _render_pagos_table(self, pagos) -> None:
        pendientes = [p for p in pagos if p["estado"] == "Pendiente"]

        bar = ctk.CTkFrame(self.body, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(
            bar,
            text="💳 Mis Movimientos y Pagos (Doble clic en un pendiente para simular pago)",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(side="left")

        btn_pagar = ctk.CTkButton(
            bar,
            text="💳 Pagar Pendiente (Simulado)",
            width=210,
            height=34,
            fg_color="#10B981" if pendientes else ("#CBD5E1", "#334155"),
            hover_color="#059669",
            text_color="#FFFFFF" if pendientes else ("#64748B", "#94A3B8"),
            font=ctk.CTkFont(size=12, weight="bold"),
            state="normal" if pendientes else "disabled",
        )
        btn_pagar.pack(side="right")

        def _on_sel(sel):
            if sel and sel[1][-1] == "Pendiente":
                btn_pagar.configure(state="normal", fg_color="#10B981", text_color="#FFFFFF")
            elif pendientes:
                btn_pagar.configure(state="normal", fg_color="#10B981", text_color="#FFFFFF")
            else:
                btn_pagar.configure(state="disabled", fg_color=("#CBD5E1", "#334155"), text_color=("#64748B", "#94A3B8"))

        def _abrir_pago(_row=None):
            iid = tbl.get_selected_iid()
            seleccion = next((p for p in pagos if str(p["id"]) == iid and p["estado"] == "Pendiente"), None)
            objetivo = seleccion or (pendientes[0] if pendientes else None)
            if objetivo:
                self._modal_pago_simulado(objetivo)
            else:
                messagebox.showinfo("Al corriente", "No tienes saldos pendientes por pagar.")

        tbl = FastTable(
            self.body,
            columns=[
                ("id", "Folio", 70, "center"),
                ("fecha", "Fecha", 110, "center"),
                ("concepto", "Concepto", 300, "w"),
                ("metodo", "Método", 130, "center"),
                ("monto", "Monto", 120, "center"),
                ("estado", "Estado", 120, "center"),
            ],
            on_select=_on_sel,
            on_double_click=_abrir_pago,
        )
        tbl.pack(fill="both", expand=True)
        tbl.set_rows([
            (str(p["id"]), (f"P-{p['id']}", p["fecha"], p["concepto"], p["metodo_pago"], f"${p['monto']:,.2f}", p["estado"]), ("ok" if p["estado"] == "Pagado" else "moderado",))
            for p in pagos
        ])
        btn_pagar.configure(command=_abrir_pago)

    def _modal_pago_simulado(self, pago: Dict) -> None:
        modal = ctk.CTkToplevel(self)
        modal.title("Pasarela de Pago Simulada (Demo)")
        center_modal(modal, self, 430, 440)
        modal.grab_set()

        ctk.CTkLabel(modal, text="💳 Checkout Simulado OdontoCloud", font=ctk.CTkFont(size=17, weight="bold")).pack(pady=(18, 4))
        ctk.CTkLabel(
            modal,
            text="Simulación escolar • No realiza cargos bancarios reales",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color="#F59E0B",
        ).pack(pady=(0, 12))

        resumen = ctk.CTkFrame(modal, fg_color=PALETTE["surface_alt"], corner_radius=10, border_width=1, border_color=PALETTE["border"])
        resumen.pack(fill="x", padx=28, pady=(0, 12))
        ctk.CTkLabel(resumen, text=f"Folio P-{pago['id']}  •  {pago['concepto']}", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=14, pady=(10, 2))
        ctk.CTkLabel(resumen, text=f"Total a pagar: ${pago['monto']:,.2f} MXN", font=ctk.CTkFont(size=16, weight="bold"), text_color="#10B981").pack(anchor="w", padx=14, pady=(0, 10))

        ctk.CTkLabel(modal, text="Método de Pago Simulado:", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=28, pady=(4, 2))
        combo_met = ctk.CTkComboBox(modal, values=["Tarjeta", "Transferencia"], width=374)
        combo_met.set("Tarjeta")
        combo_met.pack(pady=(0, 8))

        ctk.CTkLabel(modal, text="Tarjeta / Referencia Demo:", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=28, pady=(4, 2))
        entry_ref = ctk.CTkEntry(modal, width=374)
        entry_ref.insert(0, "4532 •••• •••• 8841 (Visa Demo)")
        entry_ref.pack(pady=(0, 14))

        btn_confirm = ctk.CTkButton(
            modal,
            text=f"✓ Pagar ${pago['monto']:,.2f} MXN (Simulado)",
            fg_color="#10B981",
            hover_color="#059669",
            height=40,
            width=374,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        btn_confirm.pack(pady=6)

        def _ejecutar():
            metodo = combo_met.get()
            btn_confirm.configure(state="disabled", text="Procesando simulación...")
            run_async(
                modal,
                lambda: PagoService.marcar_como_pagado(pago["id"], metodo_pago=metodo),
                lambda ok: (
                    modal.destroy(),
                    messagebox.showinfo("Pago Simulado Aprobado", f"✅ Pago P-{pago['id']} liquidado por ${pago['monto']:,.2f} MXN ({metodo}).") if ok else messagebox.showerror("Error", "No se pudo completar el pago."),
                    self.refresh(),
                ),
            )

        btn_confirm.configure(command=_ejecutar)

    def _modal_agendar_cita(self, motivo_inicial: str = "") -> None:
        modal = ctk.CTkToplevel(self)
        modal.title("Agendar Cita Odontológica")
        center_modal(modal, self, 420, 440)
        modal.grab_set()

        ctk.CTkLabel(modal, text="Agendar Nueva Cita", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(20, 12))

        ctk.CTkLabel(modal, text="Odontólogo Preferido:", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=30, pady=(4, 2))
        combo_doc = ctk.CTkComboBox(modal, values=["Cargando..."], width=360)
        combo_doc.pack(pady=(0, 8))
        run_async(modal, AuthService.obtener_doctores, lambda ds: combo_doc.configure(values=ds or ["Doctor Admin"]) or combo_doc.set(ds[0] if ds else "Doctor Admin"))

        ctk.CTkLabel(modal, text="Fecha (DD/MM/YYYY):", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=30, pady=(4, 2))
        entry_fecha = ctk.CTkEntry(modal, width=360)
        entry_fecha.insert(0, datetime.now().strftime("%d/%m/%Y"))
        entry_fecha.pack(pady=(0, 8))

        ctk.CTkLabel(modal, text="Hora (HH:MM):", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=30, pady=(4, 2))
        entry_hora = ctk.CTkEntry(modal, width=360)
        entry_hora.insert(0, "11:00")
        entry_hora.pack(pady=(0, 8))

        ctk.CTkLabel(modal, text="Motivo de la Cita:", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=30, pady=(4, 2))
        combo_motivo = ctk.CTkComboBox(
            modal,
            values=[
                "Limpieza dental (Profilaxis)",
                "Revisión general y diagnóstico",
                "Resina / Calce estético",
                "Ortodoncia (Ajuste / Revisión)",
                "Dolor agudo / Urgencia",
                "Extracción dental simple",
                "Blanqueamiento dental LED",
                "Endodoncia (Conductos)",
            ],
            width=360,
        )
        if motivo_inicial:
            combo_motivo.set(motivo_inicial)
        combo_motivo.pack(pady=(0, 12))

        lbl_status = ctk.CTkLabel(modal, text="", font=ctk.CTkFont(size=11), text_color=THEME["danger"])
        lbl_status.pack(pady=2)

        btn_save = ctk.CTkButton(modal, text="Confirmar Cita", fg_color=THEME["primary"], height=38, width=360)
        btn_save.pack(pady=10)

        def _guardar():
            doc, fec, hor, mot = combo_doc.get().strip(), entry_fecha.get().strip(), entry_hora.get().strip(), combo_motivo.get().strip()
            if not doc or doc == "Cargando..." or not fec or not hor or not mot:
                lbl_status.configure(text="Todos los campos son obligatorios.")
                return
            btn_save.configure(state="disabled", text="Agendando...")
            nombre = self.usuario.get("nombre", "")

            def _do():
                if CitaService.verificar_disponibilidad(doc, fec, hor):
                    return False
                CitaService.agendar_cita(nombre, doc, fec, hor, mot)
                return True

            run_async(
                modal,
                _do,
                lambda ok: (
                    (modal.destroy(), messagebox.showinfo("Cita Agendada", "¡Tu cita ha sido agendada con éxito!"), self.refresh())
                    if ok
                    else (btn_save.configure(state="normal", text="Confirmar Cita"), lbl_status.configure(text=f"❌ {doc} ya tiene cita el {fec} a las {hor}."))
                ),
            )

        btn_save.configure(command=_guardar)
