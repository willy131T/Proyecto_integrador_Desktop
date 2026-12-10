# 📖 Manual de Usuario — OdontoCloud v2.1

Sistema Integral de Gestión Odontológica (Ejecutable Windows Desktop + API/Portal Web FastAPI + App Móvil Android).

---

## 1. Portal del Odontólogo / Administrador (Escritorio Windows `.exe` o Python)

1. **Inicio de Sesión:** Abre **OdontoCloud Desktop** desde el acceso directo del Escritorio (`OdontoCloud Desktop.lnk`), ejecuta `dist\OdontoCloudDesktop\OdontoCloudDesktop.exe` o `python main.py` (demo: `admin_doctor` / `12345`).
2. **Resumen:** Visualiza métricas en tiempo real (total de pacientes, citas pendientes, recaudación y alertas de stock bajo `<= 15`).
3. **Agenda de Citas:**
   - Filtra citas por **Odontólogo** o **Estado** (`Todos`, `Pendiente`, `Completada`).
   - Agenda nuevas citas con validación automática anti-colisiones.
   - Exporta la agenda completa a **CSV** con el botón `📥 Exportar CSV`.
4. **Expedientes Clínicos:** Consulta alergias, tratamientos activos, registra diagnósticos/recetas y descarga **Recetas Médicas en PDF**.
5. **Inventario:** Administra medicamentos, materiales, desechables e instrumental, con alertas visuales en rojo cuando el stock sea `<= 15`, y exportación a **CSV**.
6. **Pagos y Finanzas:**
   - Registra cobros en **Efectivo**, **Tarjeta** o **Transferencia** (`Pagado` o `Pendiente`).
   - Liquida saldos pendientes con `✓ Liquidar` y genera **Recibos Oficiales en PDF** (`🧾 Recibo PDF`).
7. **Precios Estimados:** Consulta el tabulador de precios referenciales por procedimiento odontológico (`GET /api/pagos/precios`).
8. **BI y Reportes:** Visualiza gráficas de citas por odontólogo, ingresos por método de pago, alertas críticas y exporta reportes CSV.
9. **Equipo Médico:** Da de alta o baja a otros odontólogos (la cuenta principal `admin_doctor` está protegida).

---

## 2. Portal del Paciente (Escritorio + App Móvil Android)

1. **Inicio de Sesión / Registro:** Ingresa con tu cuenta de paciente (`william_p` / `12345` en demo) o regístrate desde la app.
2. **Mi Portal:**
   - Consulta tus **Datos Médicos** (edad y alergias) y tu **Historial Clínico**.
   - Revisa tu **Próxima Cita** sincronizada desde la nube (`https://odontocloud-api.onrender.com`).
   - Consulta tu **Estado de Cuenta y Pagos**, realiza **pagos simulados** de adeudos pendientes (`Tarjeta`, `Transferencia` o `Efectivo`) y revisa el menú de **Precios Estimados**.
3. **Agendar Nueva Cita:** Selecciona doctor, fecha, hora y motivo (con badge de costo estimado en tiempo real); el sistema evita choques de horario.
4. **Detalle del Paciente (Vista Doctor en Android):** Muestra tarjeta clínica con iniciales, edad, alergias, tratamiento activo, buscador en expediente, actualización rápida de tratamiento en la nube y acciones rápidas (`Ver Citas e Historial`, `Registrar Diagnóstico / Tratamiento`, `Agendar Cita`).
5. **Contacto Directo:** Usa el botón **Contactar por WhatsApp** para enviar un mensaje directo a la clínica.

---

## 3. Portal Web de Respaldo (`/web`)

Si algún cliente nativo no está disponible, abre `https://odontocloud-api.onrender.com/web` (o `http://127.0.0.1:8000/web` en entorno local) para acceder con tu usuario (`Doctor Admin` o `Paciente`) a las mismas funciones de citas, expedientes, inventario, equipo médico, precios estimados y pago simulado.
