import customtkinter as ctk
from tkinter import messagebox
from config.settings import THEME
from src.services.export_service import ExportService
from src.ui.utils.async_ui import run_async


class BIView(ctk.CTkFrame):
    def __init__(self, parent, on_export_csv):
        super().__init__(parent, fg_color="transparent")
        self.on_export_csv = on_export_csv
        self.pack(fill="both", expand=True)
        self._build_shell()
        self._load_data()

    def _build_shell(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(header, text="Business Intelligence y Reportes", font=ctk.CTkFont(size=20, weight="bold")).pack(side="left")
        ctk.CTkButton(
            header, text="🔄 Actualizar", width=100, fg_color=("#E2E8F0", "#334155"),
            text_color=("#0F172A", "#F8FAFC"), command=self._load_data,
        ).pack(side="right")

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True)

    def _load_data(self):
        for w in self.body.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.body, text="⏳ Calculando indicadores BI...", text_color="#64748B").pack(pady=30)
        run_async(self, ExportService.obtener_estadisticas_bi, self._render_stats, lambda e: messagebox.showerror("Error", str(e)))

    def _render_stats(self, stats):
        for w in self.body.winfo_children():
            w.destroy()

        scroll = ctk.CTkScrollableFrame(self.body, fg_color=("#F8FAFC", "#1E293B"))
        scroll.pack(fill="both", expand=True)

        ctk.CTkLabel(scroll, text="📊 Distribución de Citas por Odontólogo", font=ctk.CTkFont(size=15, weight="bold")).pack(anchor="w", padx=14, pady=(12, 6))
        total_citas = max(stats["total_citas"], 1)
        for doc, cant in stats["citas_por_doctor"].items():
            row = ctk.CTkFrame(scroll, fg_color=("#FFFFFF", "#0F172A"), corner_radius=8)
            row.pack(fill="x", padx=14, pady=3)
            ctk.CTkLabel(row, text=f"{doc}: {cant} citas", font=ctk.CTkFont(size=11, weight="bold"), width=220, anchor="w").pack(side="left", padx=12, pady=8)
            bar = ctk.CTkProgressBar(row, progress_color=THEME["primary"])
            bar.set(cant / total_citas)
            bar.pack(side="left", fill="x", expand=True, padx=12)

        ctk.CTkLabel(scroll, text="💳 Ingresos Recaudados por Método de Pago", font=ctk.CTkFont(size=15, weight="bold")).pack(anchor="w", padx=14, pady=(16, 6))
        tot_rec = max(stats["resumen_financiero"]["total_recaudado"], 1.0)
        for met, monto in stats["resumen_financiero"]["por_metodo"].items():
            row = ctk.CTkFrame(scroll, fg_color=("#FFFFFF", "#0F172A"), corner_radius=8)
            row.pack(fill="x", padx=14, pady=3)
            ctk.CTkLabel(row, text=f"{met}: ${monto:,.2f}", font=ctk.CTkFont(size=11, weight="bold"), width=220, anchor="w").pack(side="left", padx=12, pady=8)
            bar = ctk.CTkProgressBar(row, progress_color="#10B981")
            bar.set(monto / tot_rec)
            bar.pack(side="left", fill="x", expand=True, padx=12)

        ctk.CTkLabel(scroll, text=f"⚠️ Alertas de Stock Crítico (<= 15 unidades): {len(stats['alertas_stock'])}", font=ctk.CTkFont(size=15, weight="bold"), text_color="#EF4444" if stats["alertas_stock"] else "#10B981").pack(anchor="w", padx=14, pady=(16, 6))
        for item in stats["alertas_stock"][:6]:
            ctk.CTkLabel(scroll, text=f"• {item['nombre']} ({item['categoria']}): {item['cantidad']} unidades", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=24, pady=2)

        exp_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        exp_frame.pack(fill="x", padx=14, pady=18)
        ctk.CTkButton(exp_frame, text="📥 Exportar Citas CSV", fg_color=THEME["primary"], command=lambda: self.on_export_csv("citas")).pack(side="left", padx=6)
        ctk.CTkButton(exp_frame, text="📥 Exportar Inventario CSV", fg_color=THEME["secondary"], command=lambda: self.on_export_csv("inventario")).pack(side="left", padx=6)
        ctk.CTkButton(exp_frame, text="📥 Exportar Pagos CSV", fg_color="#0F766E", command=lambda: self.on_export_csv("pagos")).pack(side="left", padx=6)
