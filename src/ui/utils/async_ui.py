import threading


def run_async(widget, task_fn, on_success, on_error=None):
    """Ejecuta task_fn en un hilo daemon y devuelve el resultado al hilo UI de Tkinter sin congelar la ventana."""
    def _worker():
        try:
            result = task_fn()
            if widget.winfo_exists():
                widget.after(0, lambda: widget.winfo_exists() and on_success(result))
        except Exception as exc:
            if on_error and widget.winfo_exists():
                widget.after(0, lambda e=exc: widget.winfo_exists() and on_error(e))

    threading.Thread(target=_worker, daemon=True).start()
