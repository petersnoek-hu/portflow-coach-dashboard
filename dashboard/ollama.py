"""The local AI model (spec 040): talking to Ollama on the laptop itself, and the checks of the wizard (F12).

Only an address on the laptop itself is accepted (F11, privacy): nothing about students leaves the
laptop. Plain urllib, no extra package. Labels are Dutch: they are shown to the user.
"""

import ctypes
import http.client
import json
import os
import platform
import queue
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse

DEFAULT_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = "gemma4:12b-it-qat"     # spec 040, Onderzoek (2026-11-22)
DEFAULT_MODEL_SIZE = "7,2 GB"
MIN_MEMORY_GB = 16
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
S_URL = "ai_ollama_url"
S_MODEL = "ai_model"
S_THREADS = "ai_threads"        # F29: processor cores for the model
S_CONTEXT = "ai_context"        # F30: how much material per advice
S_UNLOAD = "ai_unload"          # F31: "1": unload the model right after the advice
S_WAIT = "ai_wait_minutes"      # F33: how long the model may stay silent
WAIT_MINUTES = (5, 60)
DEFAULT_WAIT = 15
# F30: per choice the tokens the model may use (memory) and the characters of material (F8).
CONTEXTS = {"weinig": (8192, 20000), "normaal": (16384, 40000), "veel": (32768, 80000)}
DEFAULT_CONTEXT = "veel"


def cores() -> int:
    """F29: the number of processor cores (threads) of the laptop."""
    return max(1, os.cpu_count() or 1)


def default_threads() -> int:
    """F29: all cores but one, so the laptop keeps responding."""
    return max(1, cores() - 1)
DOWNLOAD_URL = "https://ollama.com/download"

# F28: the models tested for the advice (spec 040, Onderzoek), offered for download in Instellingen.
TESTED_MODELS = [
    {"name": DEFAULT_MODEL, "size": DEFAULT_MODEL_SIZE, "memory": "16 GB of meer",
     "note": "Aangeraden: de beste balans tussen kwaliteit en snelheid."},
    {"name": "gemma4:e4b", "size": "9,6 GB", "memory": "16 GB",
     "note": "Lichter: ongeveer twee keer zo snel, het advies is iets minder goed. Voor een laptop waarop het aangeraden model zwaar is."},
    {"name": "gemma4:26b", "size": "18 GB", "memory": "32 GB of meer",
     "note": "Zwaarder: het zorgvuldigst, maar traag en alleen voor een laptop met veel geheugen."},
]
MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._\-/]*(:[A-Za-z0-9._\-]+)?")


def valid_name(name: str) -> bool:
    """F28: a model name as `ollama pull` takes it (e.g. gemma4:e4b)."""
    return len(name) <= 100 and bool(MODEL_NAME.fullmatch(name))


class OllamaError(Exception):
    """`message` is shown to the user (Dutch); `detail` is the technical message of the system, for the
    log of spec 042 (F2)."""

    def __init__(self, message: str, detail: str = ""):
        super().__init__(message)
        self.message = message
        self.detail = detail


def _reason(error: BaseException, timeout: float) -> str:
    """Spec 042, F2: what the system said, e.g. "Connection refused" or "timed out na 5 s"."""
    reason = getattr(error, "reason", error)
    if isinstance(reason, (TimeoutError,)) or "timed out" in str(reason).lower():
        return f"timed out na {timeout:g} s"
    name = type(reason).__name__
    text = getattr(reason, "strerror", None) or str(reason)
    return f"{name}: {text}" if text else name


def is_local(url: str) -> bool:
    parsed = urlparse(url or "")
    return parsed.scheme == "http" and (parsed.hostname or "") in LOCAL_HOSTS and not parsed.path.strip("/")


def _request(url: str, path: str, body: dict | None = None, timeout: float = 5.0):
    if not is_local(url):
        raise OllamaError("Het adres van Ollama moet op deze laptop zijn (bijvoorbeeld http://127.0.0.1:11434).")
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url.rstrip("/") + path, data=data,
                                     headers={"Content-Type": "application/json"} if data else {})
    try:
        return urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError as error:
        try:
            detail = json.loads(error.read() or b"{}").get("error") or ""
        except ValueError:
            detail = ""
        raise OllamaError(f"Ollama gaf een fout ({error.code}){': ' + detail if detail else ''}.",
                          f"HTTP {error.code} op {path}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise OllamaError("Ollama is niet bereikbaar. Is Ollama gestart?", _reason(error, timeout)) from None


def _json(url: str, path: str, body: dict | None = None, timeout: float = 5.0) -> dict:
    with _request(url, path, body, timeout) as response:
        try:
            return json.loads(response.read() or b"{}")
        except ValueError:
            raise OllamaError("Ollama gaf een onverwacht antwoord.") from None


# The checks of the wizard (F12) ----------------------------------------------------------------

def memory_gb() -> float | None:
    """Step 1: the working memory of the laptop, in GB (None if unknown)."""
    try:
        if sys.platform == "win32":
            class Status(ctypes.Structure):
                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                            ("avail", ctypes.c_ulonglong), ("page_total", ctypes.c_ulonglong),
                            ("page_avail", ctypes.c_ulonglong), ("virtual_total", ctypes.c_ulonglong),
                            ("virtual_avail", ctypes.c_ulonglong), ("extended", ctypes.c_ulonglong)]
            status = Status()
            status.length = ctypes.sizeof(Status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return status.total / 1024 ** 3
            return None
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1024 ** 3
    except (AttributeError, ValueError, OSError):
        return None


def system_name() -> str:
    return {"darwin": "macOS", "win32": "Windows"}.get(sys.platform, platform.system() or "onbekend")


def version(url: str) -> str:
    """Step 2: the version of Ollama; raises OllamaError when it does not answer."""
    return str(_json(url, "/api/version").get("version") or "onbekend")


# Spec 060, F11: names and families by which an embedding model is known when Ollama does not tell.
EMBEDDING_NAMES = ("embed", "bge-", "minilm", "e5-", "gte-", "paraphrase-")
EMBEDDING_FAMILIES = {"bert", "nomic-bert", "xlm-roberta", "roberta"}


def _tags(url: str) -> list[dict]:
    return [m for m in _json(url, "/api/tags").get("models") or [] if m.get("name")]


def is_embedding(url: str, name: str, families: list | None = None) -> bool:
    """Spec 060, F11: an embedding model makes vectors and cannot write an advice. Ollama says so in its
    capabilities ('embedding' without 'completion'); older versions do not, then the name and family decide."""
    found = capabilities(url, name)
    if found:
        return "embedding" in found and "completion" not in found
    base = name.lower().split("/")[-1]
    return any(part in base for part in EMBEDDING_NAMES) or bool(EMBEDDING_FAMILIES & set(families or []))


def models(url: str) -> list[dict]:
    """Step 3, F11: the installed models: name, size in GB and whether it is an embedding model (spec 060, F11)."""
    return [{"name": m["name"], "size_gb": round((m.get("size") or 0) / 1e9, 1),
             "embedding": is_embedding(url, m["name"], (m.get("details") or {}).get("families"))}
            for m in _tags(url)]


def language_models(found: list[dict]) -> list[dict]:
    """Spec 060, F11: the models that can write an advice."""
    return [m for m in found if not m.get("embedding")]


def embedding_models(found: list[dict]) -> list[dict]:
    return [m for m in found if m.get("embedding")]


def has_model(url: str, model: str) -> bool:
    names = {m["name"] for m in _tags(url)}
    return model in names or (":" not in model and f"{model}:latest" in names)


def capabilities(url: str, model: str) -> set[str]:
    """F7: whether the model reads images ('vision')."""
    try:
        return set(_json(url, "/api/show", {"model": model}).get("capabilities") or [])
    except OllamaError:
        return set()


class Pull:
    """Step 3: let Ollama download a model, with progress; one at a time."""

    def __init__(self):
        self.lock = threading.Lock()
        self.state = {"running": False, "model": "", "done": 0, "total": 0, "status": "", "error": ""}

    def start(self, url: str, model: str, log=None) -> bool:
        """`log(ok, text, detail)` (spec 042): called when the download ends."""
        with self.lock:
            if self.state["running"]:
                return False
            self.state = {"running": True, "model": model, "done": 0, "total": 0, "status": "Starten…", "error": ""}
        threading.Thread(target=self._run, args=(url, model, log), daemon=True).start()
        return True

    def _run(self, url: str, model: str, log=None) -> None:
        started = time.monotonic()
        error_seen: OllamaError | None = None
        try:
            with _request(url, "/api/pull", {"model": model, "stream": True}, timeout=600) as response:
                for line in response:
                    try:
                        part = json.loads(line)
                    except ValueError:
                        continue
                    if part.get("error"):
                        raise OllamaError(f"Downloaden is niet gelukt: {part['error']}")
                    with self.lock:
                        self.state["status"] = str(part.get("status") or "")
                        if part.get("total"):
                            self.state["total"], self.state["done"] = part["total"], part.get("completed") or 0
        except OllamaError as error:
            error_seen = error
            with self.lock:
                self.state["error"] = error.message
        finally:
            if log:   # spec 042: the log line first, then "not running" any more
                seconds = round(time.monotonic() - started)
                if error_seen:
                    log(False, f"Downloaden van {model} mislukt na {seconds} s: {error_seen.message}", error_seen.detail)
                else:
                    log(True, f"{model} gedownload in {seconds} s")
            with self.lock:
                self.state["running"] = False

    def status(self) -> dict:
        with self.lock:
            return dict(self.state)


# Embeddings (spec 060) -------------------------------------------------------------------------

def embed(url: str, model: str, texts: list[str], *, num_thread: int | None = None, timeout: float = 600) -> list[list[float]]:
    """Spec 060: one vector per text, from an embedding model in Ollama (/api/embed). Raises OllamaError."""
    if not texts:
        return []
    body = {"model": model, "input": list(texts), "truncate": True}
    if num_thread:
        body["options"] = {"num_thread": num_thread}
    vectors = _json(url, "/api/embed", body, timeout=timeout).get("embeddings")
    if not isinstance(vectors, list) or len(vectors) != len(texts):
        raise OllamaError("Het embeddingmodel gaf een onverwacht antwoord.")
    return vectors


# Asking the model ----------------------------------------------------------------------------

def silence_message(timeout: float) -> str:
    """F33: the model gave no sign of life within the waiting time."""
    minutes = max(1, round(timeout / 60))
    return (f"Het model gaf {minutes} minu{'ut' if minutes == 1 else 'ten'} geen teken van leven. Kies een lichter model, "
            "minder materiaal (Instellingen), of wacht langer.")


def chat(url: str, model: str, system: str, user: str, schema: dict | None, *, images: list[str] = (),
         history: list[dict] = (), num_ctx: int = 16384, cancel: threading.Event | None = None, progress=None,
         timeout: float = 900, num_thread: int | None = None, keep_alive: int | str | None = None):
    """F5: a question with a fixed JSON answer (Ollama's `format`); without a schema a free text answer
    (F21, with `history`: earlier user/assistant messages after the first). Streams; `progress(text)`
    gets the text written so far (F34, F35). `timeout` (F33) is the longest silence allowed: while
    the model reads the question Ollama sends nothing, and the waiting starts again with every word.
    Stopping (F4) works at any moment, also while Ollama is silent: the connection is then closed.
    Returns the parsed JSON or the text; raises OllamaError."""
    if not is_local(url):
        raise OllamaError("Het adres van Ollama moet op deze laptop zijn (bijvoorbeeld http://127.0.0.1:11434).")
    first = {"role": "user", "content": user}
    if images:
        first["images"] = list(images)
    options = {"temperature": 0.2, "num_ctx": num_ctx}
    if num_thread:
        options["num_thread"] = num_thread          # F29
    body = {"model": model, "stream": True, "think": False, "options": options,
            "messages": [{"role": "system", "content": system}, first, *history]}
    if keep_alive is not None:
        body["keep_alive"] = keep_alive              # F31
    if schema is not None:
        body["format"] = schema
    parsed = urlparse(url)
    connection = http.client.HTTPConnection(parsed.hostname, parsed.port or 80, timeout=timeout)
    # The waiting happens in a separate thread that passes on what Ollama sends. This thread checks
    # every half second whether the user stopped (F4), so stopping works at once on every system,
    # also while Ollama is still silent (on Windows closing a socket does not wake a waiting read).
    lines: "queue.Queue[tuple[str, object]]" = queue.Queue()

    def read():
        try:
            connection.request("POST", "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
            response = connection.getresponse()
            try:
                if response.status >= 400:
                    lines.put(("status", (response.status, response.read())))
                    return
                for line in response:
                    lines.put(("line", line))
            finally:
                response.close()
            lines.put(("end", None))
        except BaseException as error:   # passed on to the waiting thread
            lines.put(("error", error))

    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    text, part_done = "", False
    try:
        while True:
            try:
                kind, value = lines.get(timeout=0.5)
            except queue.Empty:
                if cancel is not None and cancel.is_set():
                    raise OllamaError("Gestopt.") from None
                continue
            if cancel is not None and cancel.is_set():
                raise OllamaError("Gestopt.")
            if kind == "status":
                status, raw = value
                try:
                    detail = json.loads(raw or b"{}").get("error") or ""
                except ValueError:
                    detail = ""
                raise OllamaError(f"Ollama gaf een fout ({status}){': ' + detail if detail else ''}.",
                                  f"HTTP {status} op /api/chat")
            if kind == "error":
                error = value
                if not isinstance(error, (TimeoutError, OSError, http.client.HTTPException)):
                    raise OllamaError("De verbinding met Ollama viel weg. Probeer het opnieuw.", type(error).__name__)
                reason = _reason(error, timeout)
                if reason.startswith("timed out"):
                    raise OllamaError(silence_message(timeout), reason)
                if not text and isinstance(error, (ConnectionRefusedError, socket.gaierror)):
                    raise OllamaError("Ollama is niet bereikbaar. Is Ollama gestart?", reason)
                raise OllamaError("De verbinding met Ollama viel weg. Probeer het opnieuw.", reason)
            if kind == "end":
                break
            try:
                part = json.loads(value)
            except ValueError:
                continue
            if part.get("error"):
                raise OllamaError(f"Het model gaf een fout: {part['error']}")
            text += (part.get("message") or {}).get("content") or ""
            if progress:
                progress(text)
            if part.get("done"):
                part_done = True
                break
    finally:
        # Close the connection, so Ollama stops working on an answer nobody waits for any more.
        try:
            if connection.sock is not None:
                connection.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        connection.close()
        if not reader.is_alive():
            reader.join()
    if schema is None:
        return text.strip()
    try:
        return json.loads(text)
    except ValueError:   # spec 042, F6: the size, not the content
        raise OllamaError("Het model gaf geen geldig antwoord. Probeer het opnieuw.",
                          f"antwoord van {len(text)} tekens was geen geldige JSON; "
                          f"{'Ollama meldde klaar' if part_done else 'de stroom stopte zonder klaar-melding'}") from None
