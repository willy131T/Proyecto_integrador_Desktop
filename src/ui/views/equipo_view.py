from typing import Dict
import customtkinter as ctk
from tkinter import messagebox
from config.settings import THEME
from src.services.auth_service import AuthService
from src.ui.components.ui_kit import PALETTE, create_header
from src.ui.utils.async_ui import run_async


class EquipoView(ctk.CTkFrame):
    """Gestión del equipo médico (alta y baja de odontólogos) sin bloqueos UI."""

    def __init__(self, parent, usuario: Dict):
        super().__init__(parent, fg_color="transparent")
        self.usuario = usuario
        self.pack(fill="both", expand=True)

        create_header(
            self,
            title="Gestión del Equipo Médico",
            subtitle="Alta y control de acceso de odontólogos",
            actions=[("↻ Actualizar", "ghost", self.refresh)],
        )

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="both", expand=True)
        grid.grid_columnconfigure(0, weight=3)
        grid.grid_columnconfigure(1, weight=2)
        grid.grid_rowconfigure(0, weight=1)

        # Columna izquierda: Lista
        col_lista = ctk.CTkFrame(
            grid, fg_color=PALETTE["surface"], corner_radius=12, border_width=1, border_color=PALETTE["border"]
        )
        col_lista.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        ctk.CTkLabel(
            col_lista, text="Odontólogos Registrados", font=ctk.CTkFont(size=15, weight="bold")
        ).pack(anchor="w", padx=16, pady=(14, 8))

        self.scroll_docs = ctk.CTkScrollableFrame(col_lista, fg_color="transparent")
        self.scroll_docs.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Columna derecha: Formulario
        col_form = ctk.CTkFrame(
            grid, fg_color=PALETTE["surface"], corner_radius=12, border_width=1, border_color=PALETTE["border"]
        )
        col_form.grid(row=0, column=1, sticky="nsew")

        ctk.CTkLabel(
            col_form, text="+ Registrar Nuevo Doctor", font=ctk.CTkFont(size=15, weight="bold")
        ).pack(anchor="w", padx=16, pady=(14, 4))
        ctk.CTkLabel(
            col_form, text="Crea credenciales para un nuevo odontólogo.", font=ctk.CTkFont(size=11), text_color=PALETTE["muted"]
        ).pack(anchor="w", padx=16, pady=(0, 14))

        self.entry_nom = ctk.CTkEntry(col_form, height=38, placeholder_text="Nombre completo (ej: Dr. Carlos Mendoza)")
        self.entry_nom.pack(padx=16, pady=6, fill="x")
        self.entry_usr = ctk.CTkEntry(col_form, height=38, placeholder_text="Nombre de usuario único")
        self.entry_usr.pack(padx=16, pady=6, fill="x")
        self.entry_pwd = ctk.CTkEntry(col_form, height=38, placeholder_text="Contraseña", show="•")
        self.entry_pwd.pack(padx=16, pady=6, fill="x")

        self.lbl_msg = ctk.CTkLabel(col_form, text="", font=ctk.CTkFont(size=11), text_color=THEME["danger"])
        self.lbl_msg.pack(pady=4)

        self.btn_crear = ctk.CTkButton(
            col_form, text="✓ Crear y Activar Doctor", fg_color=THEME["secondary"],
            height=40, font=ctk.CTkFont(size=13, weight="bold"), command=self._crear_doctor,
        )
        self.btn_crear.pack(padx=16, pady=(10, 16), fill="x")

        self.refresh()

    def refresh(self) -> None:
        for w in self.scroll_docs.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.scroll_docs, text="⏳ Cargando equipo médico...", text_color=PALETTE["muted"]).pack(pady=24)
        run_async(self, AuthService.obtener_doctores_detalle, self._paint_docs)

    def _paint_docs(self, doctores) -> None:
        for w in self.scroll_docs.winfo_children():
            w.destroy()

        usr_actual = self.usuario.get("usuario", "")
        for doc in doctores:
            card = ctk.CTkFrame(
                self.scroll_docs, fg_color=PALETTE["surface_alt"], corner_radius=10,
                border_width=1, border_color=PALETTE["border"],
            )
            card.pack(fill="x", padx=4, pady=4)

            info = ctk.CTkFrame(card, fg_color="transparent")
            info.pack(side="left", padx=12, pady=10, fill="x", expand=True)
            ctk.CTkLabel(info, text=f"🩺 {doc['nombre']}", font=ctk.CTkFont(size=13, weight="bold"), anchor="w").pack(anchor="w")
            ctk.CTkLabel(info, text=f"@{doc['usuario']}", font=ctk.CTkFont(size=11), text_color=PALETTE["muted"], anchor="w").pack(anchor="w")

            if doc.get("es_admin_principal"):
                ctk.CTkLabel(card, text="★ Dueño / Admin", font=ctk.CTkFont(size=11, weight="bold"), text_color="#F59E0B").pack(side="right", padx=12)
            elif doc["usuario"] == usr_actual:
                ctk.CTkLabel(card, text="● Sesión Activa", font=ctk.CTkFont(size=11, weight="bold"), text_color="#0284C7").pack(side="right", padx=12)
            else:
                ctk.CTkButton(
                    card, text="✕ Dar de Baja", width=100, height=30,
                    font=ctk.CTkFont(size=11, weight="bold"), fg_color="#EF4444", hover_color="#DC2626",
                    command=lambda did=doc["id"], dnom=doc["nombre"]: self._dar_de_baja(did, dnom),
                ).pack(side="right", padx=12)

    def _crear_doctor(self) -> None:
        nom = self.entry_nom.get().strip()
        usr = self.entry_usr.get().strip()
        pwd = self.entry_pwd.get().strip()
        if not nom or not usr or not pwd:
            self.lbl_msg.configure(text="Todos los campos son requeridos.")
            return

        self.lbl_msg.configure(text="")
        self.btn_crear.configure(state="disabled", text="Guardando...")

        def _done(ok: bool) -> None:
            self.btn_crear.configure(state="normal", text="✓ Crear y Activar Doctor")
            if ok:
                self.entry_nom.delete(0, "end")
                self.entry_usr.delete(0, "end")
                self.entry_pwd.delete(0, "end")
                messagebox.showinfo("Éxito", f"¡Doctor '{nom}' dado de alta exitosamente!")
                self.refresh()
            else:
                self.lbl_msg.configure(text="Error: El usuario ya existe.")

        run_async(self, lambda: AuthService.registrar_doctor(nom, usr, pwd), _done)

    def _dar_de_baja(self, id_doctor: int, nombre: str) -> None:
        if not messagebox.askyesno("Confirmar Baja", f"¿Dar de baja al doctor '{nombre}'?"):
            return
        usr_act = self.usuario.get("usuario", "")
        run_async(
            self,
            lambda: AuthService.eliminar_doctor(id_doctor, usr_act),
            lambda res: (
                messagebox.showinfo("Baja Exitosa", res[1]) if res[0] else messagebox.showerror("Error", res[1]),
                res[0] and self.refresh(),
            ),
        )
