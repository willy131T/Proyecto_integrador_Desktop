from datetime import datetime
from typing import Callable, Dict, List
import customtkinter as ctk
from tkinter import messagebox
from config.settings import THEME
from src.services.auth_service import AuthService
from src.services.cita_service import CitaService
from src.services.paciente_service import PacienteService
from src.ui.components.ui_kit import FastTable, PALETTE, center_modal, create_header
from src.ui.utils.async_ui import run_async, run_parallel


class CitasView(ctk.CTkFrame):
    """Agenda odontológica optimizada con tabla nativa y filtrado instantáneo en memoria."""

    def __init__(self, parent, on_export_csv: Callable[[str], None]):
        super().__init__(parent, fg_color="transparent")
        self.on_export_csv = on_export_csv
        self._citas_cache: List[Dict] = []
        self._doctores: List[str] = []
        self.pack(fill="both", expand=True)

        create_header(
            self,
            title="Agenda Odontológica",
            subtitle="Filtra en memoria en tiempo real  •  Doble clic para marcar completada",
            actions=[
                ("↻ Actualizar", "ghost", self.refresh),
                ("↓ Exportar CSV", THEME["secondary"], lambda: self.on_export_csv("citas")),
                ("+ Agendar Cita", THEME["primary"], self._modal_agendar_cita),
            ],
        )

        # Barra de filtros y acciones sobre selección
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", pady=(0, 10))

        self.entry_search = ctk.CTkEntry(
            toolbar, width=230, height=34, placeholder_text="Buscar paciente o motivo..."
        )
        self.entry_search.pack(side="left", padx=(0, 8))
        self.entry_search.bind("<KeyRelease>", lambda _e: self._apply_filters())

        self.combo_doc = ctk.CTkComboBox(
            toolbar, values=["Todos"], width=170, height=34, command=lambda _: self._apply_filters()
        )
        self.combo_doc.set("Todos")
        self.combo_doc.pack(side="left", padx=(0, 8))

        self.combo_estado = ctk.CTkComboBox(
            toolbar, values=["Todos", "Pendiente", "Completada"], width=140, height=34,
            command=lambda _: self._apply_filters(),
        )
        self.combo_estado.set("Todos")
        self.combo_estado.pack(side="left", padx=(0, 8))

        self.lbl_count = ctk.CTkLabel(
            toolbar, text="", font=ctk.CTkFont(size=11, weight="bold"), text_color=PALETTE["muted"]
        )
        self.lbl_count.pack(side="left", padx=8)

        self.btn_del = ctk.CTkButton(
            toolbar, text="✕ Cancelar", width=95, height=34, fg_color=("#CBD5E1", "#334155"),
            hover_color="#DC2626", text_color=("#64748B", "#94A3B8"), state="disabled", command=self._eliminar_seleccionada,
        )
        self.btn_del.pack(side="right", padx=(6, 0))

        self.btn_comp = ctk.CTkButton(
            toolbar, text="✓ Completar", width=105, height=34, fg_color=("#CBD5E1", "#334155"),
            hover_color="#059669", text_color=("#64748B", "#94A3B8"), state="disabled", command=self._completar_seleccionada,
        )
        self.btn_comp.pack(side="right")

        self.table = FastTable(
            self,
            columns=[
                ("id", "ID", 55, "center"),
                ("fecha", "Fecha", 105, "center"),
                ("hora", "Hora", 75, "center"),
                ("paciente", "Paciente", 210, "w"),
                ("doctor", "Odontólogo", 150, "w"),
                ("motivo", "Motivo de Consulta", 230, "w"),
                ("estado", "Estado", 125, "center"),
            ],
            on_select=self._on_row_select,
            on_double_click=lambda _r: self._completar_seleccionada(),
        )
        self.table.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self) -> None:
        self.lbl_count.configure(text="Sincronizando...")
        run_parallel(
            self,
            {
                "citas": CitaService.obtener_todas_las_citas,
                "doctores": AuthService.obtener_doctores,
            },
            self._on_loaded,
            lambda e: messagebox.showerror("Error", str(e)),
        )

    def _on_loaded(self, payload: Dict) -> None:
        self._citas_cache = payload["citas"]
        self._doctores = payload["doctores"]
        actual_doc = self.combo_doc.get()
        valores_doc = ["Todos"] + self._doctores
        self.combo_doc.configure(values=valores_doc)
        if actual_doc in valores_doc:
            self.combo_doc.set(actual_doc)
        else:
            self.combo_doc.set("Todos")
        self._apply_filters()

    def _apply_filters(self) -> None:
        q = self.entry_search.get().strip().lower()
        doc = self.combo_doc.get()
        est = self.combo_estado.get()

        filtradas = []
        for c in self._citas_cache:
            if doc != "Todos" and c["doctor"] != doc:
                continue
            if est != "Todos" and c["estado"] != est:
                continue
            if q and q not in c["paciente"].lower() and q not in c["motivo"].lower() and q not in c["doctor"].lower():
                continue
            filtradas.append(c)

        rows = []
        for c in filtradas:
            tag = "completada" if c["estado"] == "Completada" else "pendiente"
            rows.append((
                str(c["id"]),
                (c["id"], c["fecha"], c["hora"], c["paciente"], c["doctor"], c["motivo"], c["estado"]),
                (tag,),
            ))
        self.table.set_rows(rows)
        self.lbl_count.configure(text=f"{len(filtradas)} citas")
        self._on_row_select(None)

    def _on_row_select(self, selected) -> None:
        if not selected:
            self.btn_comp.configure(state="disabled", fg_color=("#CBD5E1", "#334155"), text_color=("#64748B", "#94A3B8"))
            self.btn_del.configure(state="disabled", fg_color=("#CBD5E1", "#334155"), text_color=("#64748B", "#94A3B8"))
            return
        _iid, vals = selected
        estado = vals[-1] if vals else ""
        self.btn_del.configure(state="normal", fg_color="#EF4444", text_color="#FFFFFF")
        if estado == "Pendiente":
            self.btn_comp.configure(state="normal", fg_color="#10B981", text_color="#FFFFFF")
        else:
            self.btn_comp.configure(state="disabled", fg_color=("#CBD5E1", "#334155"), text_color=("#64748B", "#94A3B8"))

    def _completar_seleccionada(self) -> None:
        iid = self.table.get_selected_iid()
        if not iid:
            return
        run_async(self, lambda: CitaService.cambiar_estado_cita(int(iid), "Completada"), lambda _: self.refresh())

    def _eliminar_seleccionada(self) -> None:
        iid = self.table.get_selected_iid()
        if not iid:
            return
        if messagebox.askyesno("Confirmar", "¿Deseas cancelar o eliminar la cita seleccionada?"):
            run_async(self, lambda: CitaService.eliminar_cita(int(iid)), lambda _: self.refresh())

    def _modal_agendar_cita(self) -> None:
        modal = ctk.CTkToplevel(self)
        modal.title("Agendar Cita Odontológica")
        center_modal(modal, self, 440, 490)
        modal.grab_set()

        ctk.CTkLabel(modal, text="Agendar Nueva Cita", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(20, 10))
        lbl_load = ctk.CTkLabel(modal, text="Cargando pacientes y doctores...", font=ctk.CTkFont(size=11), text_color=PALETTE["muted"])
        lbl_load.pack()

        ctk.CTkLabel(modal, text="Paciente:", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=30, pady=(6, 2))
        combo_pac = ctk.CTkComboBox(modal, values=["Cargando..."], width=380)
        combo_pac.pack(pady=(0, 8))

        ctk.CTkLabel(modal, text="Odontólogo Tratante:", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=30, pady=(4, 2))
        combo_doc = ctk.CTkComboBox(modal, values=self._doctores or ["Doctor Admin"], width=380)
        combo_doc.pack(pady=(0, 8))

        ctk.CTkLabel(modal, text="Fecha (DD/MM/YYYY):", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=30, pady=(4, 2))
        entry_fecha = ctk.CTkEntry(modal, width=380)
        entry_fecha.insert(0, datetime.now().strftime("%d/%m/%Y"))
        entry_fecha.pack(pady=(0, 8))

        ctk.CTkLabel(modal, text="Hora (HH:MM):", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=30, pady=(4, 2))
        entry_hora = ctk.CTkEntry(modal, width=380)
        entry_hora.insert(0, "10:00")
        entry_hora.pack(pady=(0, 8))

        ctk.CTkLabel(modal, text="Motivo:", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=30, pady=(4, 2))
        combo_motivo = ctk.CTkComboBox(
            modal,
            values=["Limpieza dental (Profilaxis)", "Ortodoncia (Ajuste / Revisión)", "Extracción dental", "Dolor agudo / Urgencia", "Revisión general", "Resina / Calce"],
            width=380,
        )
        combo_motivo.pack(pady=(0, 10))

        lbl_status = ctk.CTkLabel(modal, text="", font=ctk.CTkFont(size=11), text_color=THEME["danger"])
        lbl_status.pack(pady=2)

        def _fill_combos(res):
            nombres = [p["nombre"] for p in res["pacientes"]] or ["Paciente General"]
            docs = res["doctores"] or ["Doctor Admin"]
            combo_pac.configure(values=nombres)
            combo_pac.set(nombres[0])
            combo_doc.configure(values=docs)
            combo_doc.set(docs[0])
            lbl_load.configure(text="")

        run_parallel(modal, {"pacientes": PacienteService.obtener_pacientes, "doctores": AuthService.obtener_doctores}, _fill_combos)

        btn_save = ctk.CTkButton(modal, text="Confirmar y Guardar Cita", fg_color=THEME["primary"], height=38, width=380)
        btn_save.pack(pady=10)

        def _guardar():
            pac, doc = combo_pac.get().strip(), combo_doc.get().strip()
            fec, hor, mot = entry_fecha.get().strip(), entry_hora.get().strip(), combo_motivo.get().strip()
            if not pac or pac == "Cargando..." or not doc or not fec or not hor or not mot:
                lbl_status.configure(text="Todos los campos son obligatorios.")
                return
            btn_save.configure(state="disabled", text="Guardando...")

            def _do_save():
                if CitaService.verificar_disponibilidad(doc, fec, hor):
                    return False
                CitaService.agendar_cita(pac, doc, fec, hor, mot)
                return True

            def _after_save(ok):
                if not ok:
                    btn_save.configure(state="normal", text="Confirmar y Guardar Cita")
                    lbl_status.configure(text=f"❌ {doc} ya tiene cita el {fec} a las {hor}.")
                    return
                modal.destroy()
                self.refresh()

            run_async(modal, _do_save, _after_save)

        btn_save.configure(command=_guardar)
