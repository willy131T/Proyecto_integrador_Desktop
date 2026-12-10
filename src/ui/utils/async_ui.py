import queue
import threading
from typing import Any, Callable, Dict, Optional

_CONCURRENCY = threading.Semaphore(4)


def run_async(
    widget: Any,
    task_fn: Callable[[], Any],
    on_success: Callable[[Any], None],
    on_error: Optional[Callable[[Exception], None]] = None,
) -> None:
    """Ejecuta task_fn en un hilo daemon acotado y sondea el resultado en el hilo principal."""
    result_q: "queue.Queue[tuple[bool, Any]]" = queue.Queue(maxsize=1)

    def _worker() -> None:
        with _CONCURRENCY:
            try:
                result_q.put((True, task_fn()))
            except Exception as exc:
                result_q.put((False, exc))

    def _poll() -> None:
        if not widget.winfo_exists():
            return
        try:
            ok, payload = result_q.get_nowait()
        except queue.Empty:
            widget.after(25, _poll)
            return
        if ok:
            on_success(payload)
        elif on_error:
            on_error(payload)

    threading.Thread(target=_worker, daemon=True).start()
    widget.after(25, _poll)


def run_parallel(
    widget: Any,
    tasks: Dict[str, Callable[[], Any]],
    on_success: Callable[[Dict[str, Any]], None],
    on_error: Optional[Callable[[Exception], None]] = None,
) -> None:
    """Ejecuta múltiples consultas en paralelo usando hilos daemon sin bloquear el cierre de la app."""
    def _bundle() -> Dict[str, Any]:
        results: Dict[str, Any] = {}
        errors: list[Exception] = []
        threads = []

        def _run_one(key: str, fn: Callable[[], Any]) -> None:
            with _CONCURRENCY:
                try:
                    results[key] = fn()
                except Exception as exc:
                    errors.append(exc)

        for k, fn in tasks.items():
            t = threading.Thread(target=_run_one, args=(k, fn), daemon=True)
            t.start()
            threads.append(t)

        for t in threads:
            t.join()

        if errors:
            raise errors[0]
        return results

    run_async(widget, _bundle, on_success, on_error)
