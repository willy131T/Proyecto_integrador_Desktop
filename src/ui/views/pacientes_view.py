import os
from typing import Dict, List
import customtkinter as ctk
from tkinter import messagebox
from config.settings import THEME
from src.services.cita_service import CitaService
from src.services.diagnostico_service import DiagnosticoService
from src.services.paciente_service import PacienteService
from src.services.pdf_service import PDFService
from src.ui.components.ui_kit import PALETTE, center_modal, create_header
from src.ui.utils.async_ui import run_async


class PacientesView(ctk.CTkFrame):
    """Expedientes clínicos maestro-detalle con búsqueda en memoria e historial asíncrono."""

    def __init__(self, parent, usuario: Dict):
        super().__init__(parent, fg_color="transparent")
        self.usuario = usuario
        self._pacientes_cache: List[Dict] = []
        self._filtro_chip = "todos"
        self._detail_token = 0
        self._selected_pac: Dict = {}
        self.pack(fill="both", expand=True)

        create_header(
            self,
            title="Expedientes Clínicos",
            subtitle="Búsqueda instantánea, alergias e historial de diagnósticos con PDF",
            actions=[("↻ Actualizar", "ghost", self.refresh)],
        )

        # Barra de búsqueda y chips
        top_bar = ctk.CTkFrame(self, fg_color="transparent")
        top_bar.pack(fill="x", pady=(0, 10))

        self.entry_buscar = ctk.CTkEntry(
            top_bar, width=260, height=34, placeholder_text="Buscar nombre, alergia o tratamiento..."
        )
        self.entry_buscar.pack(side="left", padx=(0, 10))
        self.entry_buscar.bind("<KeyRelease>", lambda _e: self._apply_filters())

        self.chip_btns = {}
        for key, label in [("todos", "Todos"), ("alergias", "Con Alergias"), ("tratamiento", "Con Tratamiento")]:
            btn = ctk.CTkButton(
                top_bar, text=label, width=115, height=32, corner_radius=16,
                font=ctk.CTkFont(size=11, weight="bold"),
                command=lambda k=key: self._set_chip(k),
            )
            btn.pack(side="left", padx=3)
            self.chip_btns[key] = btn

        self.lbl_count = ctk.CTkLabel(
            top_bar, text="", font=ctk.CTkFont(size=11, weight="bold"), text_color=PALETTE["muted"]
        )
        self.lbl_count.pack(side="right", padx=6)

        # Contenedor Maestro-Detalle
        split = ctk.CTkFrame(self, fg_color="transparent")
        split.pack(fill="both", expand=True)
        split.grid_columnconfigure(0, weight=2)
        split.grid_columnconfigure(1, weight=3)
        split.grid_rowconfigure(0, weight=1)

        self.list_frame = ctk.CTkScrollableFrame(
            split, fg_color=PALETTE["surface"], corner_radius=12, border_width=1, border_color=PALETTE["border"]
        )
        self.list_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        self.detail_frame = ctk.CTkFrame(
            split, fg_color=PALETTE["surface"], corner_radius=12, border_width=1, border_color=PALETTE["border"]
        )
        self.detail_frame.grid(row=0, column=1, sticky="nsew")

        self._paint_chip_styles()
        self.refresh()

    def _set_chip(self, chip: str) -> None:
        self._filtro_chip = chip
        self._paint_chip_styles()
        self._apply_filters()

    def _paint_chip_styles(self) -> None:
        for k, btn in self.chip_btns.items():
            activo = k == self._filtro_chip
            btn.configure(
                fg_color=THEME["primary"] if activo else ("#E2E8F0", "#334155"),
                text_color="#FFFFFF" if activo else PALETTE["text"],
            )

    def refresh(self) -> None:
        self.lbl_count.configure(text="Cargando...")
        run_async(self, PacienteService.obtener_pacientes, self._on_loaded, lambda e: messagebox.showerror("Error", str(e)))

    def _on_loaded(self, pacientes: List[Dict]) -> None:
        self._pacientes_cache = pacientes
        self._apply_filters()

    def _apply_filters(self) -> None:
        for w in self.list_frame.winfo_children():
            w.destroy()

        q = self.entry_buscar.get().strip().lower()
        filtrados = []
        for p in self._pacientes_cache:
            al = (p.get("alergias") or "Ninguna").lower()
            tr = (p.get("tratamiento") or "").lower()
            if self._filtro_chip == "alergias" and (al == "ninguna" or not al):
                continue
            if self._filtro_chip == "tratamiento" and ("sin tratamiento" in tr or not tr):
                continue
            if q and q not in p["nombre"].lower() and q not in al and q not in tr:
                continue
            filtrados.append(p)

        self.lbl_count.configure(text=f"{len(filtrados)} pacientes")

        if not filtrados:
            ctk.CTkLabel(self.list_frame, text="No se encontraron pacientes.", text_color=PALETTE["muted"]).pack(pady=30)
            return

        for p in filtrados:
            card = ctk.CTkFrame(
                self.list_frame, fg_color=PALETTE["surface_alt"], corner_radius=10,
                border_width=1, border_color=PALETTE["border"], cursor="hand2",
            )
            card.pack(fill="x", padx=4, pady=4)
            lbl_n = ctk.CTkLabel(card, text=f"👤 {p['nombre']}", font=ctk.CTkFont(size=13, weight="bold"), anchor="w")
            lbl_n.pack(anchor="w", padx=12, pady=(8, 2))
            has_alergy = (p.get("alergias") or "Ninguna").lower() != "ninguna"
            al_color = "#EF4444" if has_alergy else "#10B981"
            lbl_i = ctk.CTkLabel(
                card, text=f"🎂 {p['edad']} años  •  Alergias: {p['alergias']}",
                font=ctk.CTkFont(size=11), text_color=al_color if has_alergy else PALETTE["muted"], anchor="w",
            )
            lbl_i.pack(anchor="w", padx=12, pady=(0, 8))
            for w in (card, lbl_n, lbl_i):
                w.bind("<Button-1>", lambda _e, pac=p: self._select_paciente(pac))

        # Seleccionar el primero o mantener selección
        target = next((p for p in filtrados if p["nombre"] == self._selected_pac.get("nombre")), filtrados[0])
        self._select_paciente(target)

    def _select_paciente(self, pac: Dict) -> None:
        self._selected_pac = pac
        self._detail_token += 1
        token = self._detail_token

        for w in self.detail_frame.winfo_children():
            w.destroy()

        scroll = ctk.CTkScrollableFrame(self.detail_frame, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=16, pady=14)

        hdr = ctk.CTkFrame(scroll, fg_color="transparent")
        hdr.pack(fill="x", pady=(0, 6))
        ctk.CTkLabel(hdr, text=pac["nombre"], font=ctk.CTkFont(size=20, weight="bold")).pack(side="left")
        ctk.CTkButton(
            hdr, text="+ Nuevo Diagnóstico", fg_color=THEME["secondary"], height=32,
            font=ctk.CTkFont(size=12, weight="bold"), command=lambda: self._modal_nuevo_diagnostico(pac),
        ).pack(side="right")

        ctk.CTkLabel(
            scroll,
            text=f"🎂 {pac['edad']} años  •  📞 {pac['telefono']}  •  ✉️ {pac['correo']}",
            font=ctk.CTkFont(size=11), text_color=PALETTE["muted"],
        ).pack(anchor="w", pady=(0, 10))

        has_al = (pac.get("alergias") or "Ninguna").lower() != "ninguna"
        al_box = ctk.CTkFrame(
            scroll, fg_color=("#FEF2F2", "#450A0A") if has_al else ("#F0FDF4", "#052E16"), corner_radius=8
        )
        al_box.pack(fill="x", pady=4)
        ctk.CTkLabel(
            al_box, text=f"⚠️ Alergias: {pac['alergias']}", font=ctk.CTkFont(size=11, weight="bold"),
            text_color=THEME["danger"] if has_al else THEME["success"],
        ).pack(padx=12, pady=8, anchor="w")

        ctk.CTkLabel(scroll, text="🦷 Tratamiento Activo", font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w", pady=(10, 4))
        trat_card = ctk.CTkFrame(scroll, fg_color=PALETTE["surface_alt"], corner_radius=8, border_width=1, border_color=PALETTE["border"])
        trat_card.pack(fill="x", pady=2)
        ctk.CTkLabel(trat_card, text=pac["tratamiento"], font=ctk.CTkFont(size=11), justify="left", anchor="w", wraplength=440).pack(padx=12, pady=10, fill="x")

        ctk.CTkLabel(scroll, text="📜 Historial de Diagnósticos", font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w", pady=(14, 6))
        hist_box = ctk.CTkFrame(scroll, fg_color="transparent")
        hist_box.pack(fill="x")
        ctk.CTkLabel(hist_box, text="⏳ Cargando diagnósticos...", font=ctk.CTkFont(size=11), text_color=PALETTE["muted"]).pack(anchor="w")

        def _paint_hist(diags):
            if token != self._detail_token or not hist_box.winfo_exists():
                return
            for w in hist_box.winfo_children():
                w.destroy()
            if not diags:
                ctk.CTkLabel(hist_box, text="Sin diagnósticos previos.", font=ctk.CTkFont(size=11), text_color=PALETTE["muted"]).pack(anchor="w")
                return
            for d in diags:
                d_card = ctk.CTkFrame(hist_box, fg_color=PALETTE["surface_alt"], corner_radius=8, border_width=1, border_color=PALETTE["border"])
                d_card.pack(fill="x", pady=4)
                hd = ctk.CTkFrame(d_card, fg_color="transparent")
                hd.pack(fill="x", padx=10, pady=(8, 2))
                ctk.CTkLabel(hd, text=f"🗓️ {d['fecha']}  •  {d['cita_info']}", font=ctk.CTkFont(size=11, weight="bold"), text_color=THEME["primary"]).pack(side="left")
                ctk.CTkButton(
                    hd, text="📄 PDF", width=70, height=24, font=ctk.CTkFont(size=10, weight="bold"),
                    fg_color="#0284C7", command=lambda diag=d, pnom=pac["nombre"]: self._generar_pdf(pnom, diag),
                ).pack(side="right")
                ctk.CTkLabel(d_card, text=f"🩺 {d['procedimiento']}", font=ctk.CTkFont(size=11), justify="left", anchor="w", wraplength=430).pack(anchor="w", padx=10, pady=2)
                if d["medicamentos"] and d["medicamentos"] != "Ninguno":
                    ctk.CTkLabel(d_card, text=f"💊 {d['medicamentos']}", font=ctk.CTkFont(size=11), text_color="#10B981", justify="left", anchor="w", wraplength=430).pack(anchor="w", padx=10, pady=(2, 8))

        run_async(self, lambda: DiagnosticoService.obtener_diagnosticos_por_paciente(pac["nombre"]), _paint_hist)

    def _generar_pdf(self, pac_nombre: str, diag: Dict) -> None:
        run_async(
            self,
            lambda: PDFService.generar_receta_medica(
                paciente_nombre=pac_nombre,
                doctor_nombre=self.usuario.get("nombre", "Dr. Odontólogo"),
                procedimiento=diag["procedimiento"],
                medicamentos=diag["medicamentos"],
                fecha=diag["fecha"],
            ),
            lambda path: (
                messagebox.showinfo("PDF Generado", f"Receta generada:\n\n{path}"),
                os.name == "nt" and os.startfile(path),
            ),
            lambda e: messagebox.showerror("Error PDF", str(e)),
        )

    def _modal_nuevo_diagnostico(self, pac: Dict) -> None:
        modal = ctk.CTkToplevel(self)
        modal.title(f"Diagnóstico - {pac['nombre']}")
        center_modal(modal, self, 480, 470)
        modal.grab_set()

        ctk.CTkLabel(modal, text=f"Registrar Procedimiento: {pac['nombre']}", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(18, 10))
        ctk.CTkLabel(modal, text="Vincular a Cita:", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=30, pady=(4, 2))
        combo_citas = ctk.CTkComboBox(modal, values=["Consulta Directa / Sin Cita Previa"], width=420)
        combo_citas.pack(pady=(0, 10))

        run_async(
            modal,
            lambda: CitaService.obtener_citas_por_paciente(pac["nombre"]),
            lambda cs: combo_citas.configure(values=[f"Cita: {c['fecha']} [{c['hora']}] - {c['motivo']}" for c in cs] or ["Consulta Directa / Sin Cita Previa"]),
        )

        ctk.CTkLabel(modal, text="Procedimiento Realizado:", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=30, pady=(4, 2))
        txt_proc = ctk.CTkTextbox(modal, width=420, height=95)
        txt_proc.pack(pady=(0, 10))

        ctk.CTkLabel(modal, text="Prescripción Farmacológica:", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=30, pady=(4, 2))
        txt_meds = ctk.CTkTextbox(modal, width=420, height=80)
        txt_meds.pack(pady=(0, 14))

        btn_save = ctk.CTkButton(modal, text="Guardar Diagnóstico y Actualizar Ficha", fg_color=THEME["primary"], height=38, width=420)
        btn_save.pack(pady=8)

        def _guardar():
            proc = txt_proc.get("1.0", "end").strip()
            meds = txt_meds.get("1.0", "end").strip()
            cita_info = combo_citas.get()
            if not proc:
                messagebox.showwarning("Atención", "El procedimiento es obligatorio.")
                return
            btn_save.configure(state="disabled", text="Guardando...")
            run_async(
                modal,
                lambda: DiagnosticoService.insertar_diagnostico(pac["nombre"], cita_info, proc, meds),
                lambda _: (modal.destroy(), self.refresh()),
            )

        btn_save.configure(command=_guardar)
