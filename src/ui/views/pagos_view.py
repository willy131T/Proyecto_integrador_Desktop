import os
import customtkinter as ctk
from tkinter import messagebox
from config.settings import THEME
from src.services.pago_service import PagoService
from src.services.paciente_service import PacienteService
from src.services.pdf_service import PDFService
from src.ui.utils.async_ui import run_async


class PagosView(ctk.CTkFrame):
    def __init__(self, parent, on_export_csv):
        super().__init__(parent, fg_color="transparent")
        self.on_export_csv = on_export_csv
        self.pack(fill="both", expand=True)
        self._build_shell()
        self._load_data()

    def _build_shell(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(0, 14))

        ctk.CTkLabel(header, text="Pagos, Cobros y Facturación", font=ctk.CTkFont(size=20, weight="bold")).pack(side="left")

        ctk.CTkButton(
            header, text="➕ Registrar Cobro", font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=THEME["primary"], command=self._modal_registrar_pago,
        ).pack(side="right")

        ctk.CTkButton(
            header, text="📥 Exportar CSV", font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=THEME["secondary"], command=lambda: self.on_export_csv("pagos"),
        ).pack(side="right", padx=(0, 8))

        ctk.CTkButton(
            header, text="🔄", width=36, fg_color=("#E2E8F0", "#334155"),
            text_color=("#0F172A", "#F8FAFC"), command=self._load_data,
        ).pack(side="right", padx=(0, 8))

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True)

    def _load_data(self):
        for w in self.body.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.body, text="⏳ Cargando movimientos financieros...", text_color="#64748B").pack(pady=30)

        def _fetch():
            return PagoService.obtener_resumen_financiero(), PagoService.obtener_todos_los_pagos()

        run_async(self, _fetch, self._render_data, lambda e: messagebox.showerror("Error", str(e)))

    def _render_data(self, payload):
        resumen, pagos = payload
        for w in self.body.winfo_children():
            w.destroy()

        cards = ctk.CTkFrame(self.body, fg_color="transparent")
        cards.pack(fill="x", pady=(0, 14))
        cards.grid_columnconfigure((0, 1, 2), weight=1)

        kpis = [
            ("💰 Total Recaudado", f"${resumen['total_recaudado']:,.2f}", "#10B981", 0),
            ("⏳ Saldo Pendiente", f"${resumen['total_pendiente']:,.2f}", "#F59E0B", 1),
            ("🧾 Movimientos", str(resumen["cantidad_pagos"]), "#0284C7", 2),
        ]
        for titulo, valor, color, col in kpis:
            card = ctk.CTkFrame(cards, fg_color=("#F8FAFC", "#1E293B"), corner_radius=12, border_width=1, border_color=("#E2E8F0", "#334155"))
            card.grid(row=0, column=col, padx=6, sticky="ew")
            ctk.CTkLabel(card, text=titulo, font=ctk.CTkFont(size=11), text_color="#64748B").pack(anchor="w", padx=14, pady=(10, 2))
            ctk.CTkLabel(card, text=valor, font=ctk.CTkFont(size=22, weight="bold"), text_color=color).pack(anchor="w", padx=14, pady=(0, 10))

        scroll = ctk.CTkScrollableFrame(self.body, fg_color=("#F8FAFC", "#1E293B"))
        scroll.pack(fill="both", expand=True)

        if not pagos:
            ctk.CTkLabel(scroll, text="No hay pagos registrados todavía.").pack(pady=30)
            return

        for p in pagos:
            row = ctk.CTkFrame(scroll, fg_color=("#FFFFFF", "#0F172A"), corner_radius=8)
            row.pack(fill="x", padx=6, pady=4)
            ctk.CTkLabel(row, text=f"👤 {p['nombre_paciente']}", font=ctk.CTkFont(size=12, weight="bold"), width=180, anchor="w").pack(side="left", padx=10, pady=10)
            ctk.CTkLabel(row, text=f"{p['concepto']} ({p['metodo_pago']})", font=ctk.CTkFont(size=11), anchor="w").pack(side="left", padx=6, fill="x", expand=True)
            ctk.CTkLabel(row, text=f"${p['monto']:,.2f}", font=ctk.CTkFont(size=12, weight="bold"), text_color="#10B981" if p["estado"] == "Pagado" else "#F59E0B", width=95).pack(side="left", padx=6)

            if p["estado"] == "Pendiente":
                ctk.CTkButton(
                    row, text="✓ Liquidar", width=75, height=26, font=ctk.CTkFont(size=10),
                    fg_color="#10B981", command=lambda pid=p["id"]: self._liquidar(pid),
                ).pack(side="right", padx=6)

            ctk.CTkButton(
                row, text="🧾 Recibo PDF", width=90, height=26, font=ctk.CTkFont(size=10),
                fg_color="#0284C7", command=lambda pago=p: self._generar_recibo(pago),
            ).pack(side="right", padx=6)

    def _liquidar(self, id_pago: int):
        run_async(self, lambda: PagoService.marcar_como_pagado(id_pago), lambda _: self._load_data())

    def _generar_recibo(self, pago: dict):
        try:
            path = PDFService.generar_recibo_pago(
                paciente_nombre=pago["nombre_paciente"],
                concepto=pago["concepto"],
                monto=pago["monto"],
                metodo_pago=pago["metodo_pago"],
                estado=pago["estado"],
                fecha=pago["fecha"],
                folio=f"P-{pago['id']}",
            )
            messagebox.showinfo("Recibo PDF", f"Recibo generado:\n\n{path}")
            if os.name == "nt":
                os.startfile(path)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _modal_registrar_pago(self):
        modal = ctk.CTkToplevel(self)
        modal.title("Registrar Pago Odontológico")
        modal.geometry("420x430")
        modal.grab_set()

        ctk.CTkLabel(modal, text="Nuevo Registro de Pago", font=ctk.CTkFont(size=17, weight="bold")).pack(pady=(18, 12))
        pacientes = [p["nombre"] for p in PacienteService.obtener_pacientes()] or ["Paciente General"]

        combo_pac = ctk.CTkComboBox(modal, values=pacientes, width=350)
        combo_pac.pack(pady=6)
        entry_conc = ctk.CTkEntry(modal, width=350, placeholder_text="Concepto (ej. Limpieza / Resina)")
        entry_conc.pack(pady=6)
        entry_monto = ctk.CTkEntry(modal, width=350, placeholder_text="Monto MXN (ej. 650.00)")
        entry_monto.pack(pady=6)
        combo_met = ctk.CTkComboBox(modal, values=["Efectivo", "Tarjeta", "Transferencia"], width=350)
        combo_met.pack(pady=6)
        combo_est = ctk.CTkComboBox(modal, values=["Pagado", "Pendiente"], width=350)
        combo_est.pack(pady=6)

        def _guardar_pago():
            try:
                PagoService.registrar_pago(
                    nombre_paciente=combo_pac.get().strip(),
                    concepto=entry_conc.get().strip(),
                    monto=float(entry_monto.get().strip()),
                    metodo_pago=combo_met.get(),
                    estado=combo_est.get(),
                )
                modal.destroy()
                self._load_data()
            except Exception as e:
                messagebox.showwarning("Validación", f"Verifica los datos: {e}")

        ctk.CTkButton(modal, text="Guardar Pago", fg_color=THEME["primary"], height=36, command=_guardar_pago).pack(pady=15)
