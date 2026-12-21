"""Local Windows credential entry. Never display saved values or call a provider."""
import os
from pathlib import Path
import sys
import tempfile

STORE = Path(__file__).resolve().parent / ".local-keys"
SERVICES = {
    "HF_KEY": "Higgsfield",
    "ELEVENLABS_API_KEY": "ElevenLabs",
    "PERPLEXITY_API_KEY": "Perplexity",
}


def target(name):
    if name not in SERVICES:
        raise ValueError("Unknown service")
    return STORE / (name + ".dpapi")


def get_key(name):
    path = target(name)
    if not path.exists():
        return os.environ.get(name, "").strip()
    import win32crypt
    try:
        data = win32crypt.CryptUnprotectData(path.read_bytes(), None, None, None, 1)[1]
        return data.decode("utf-8")
    except Exception:
        raise RuntimeError("Cannot open local key. Save it again under this Windows account.") from None


def save(name, value):
    import win32crypt
    path = target(name)
    value = value.strip()
    if not value or not value.isascii() or not value.isprintable() or " " in value:
        raise ValueError("Paste only the complete key, without spaces or header text.")
    data = win32crypt.CryptProtectData(value.encode(), SERVICES[name], None, None, None, 1)
    STORE.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=STORE, delete=False) as f:
        f.write(data)
    Path(f.name).replace(path)


def status(name):
    try:
        if not get_key(name):
            return "Empty"
        return "Saved locally" if target(name).exists() else "From environment"
    except RuntimeError:
        return "Re-enter key"


def window():
    import tkinter as tk
    from tkinter import ttk, messagebox
    app = tk.Tk()
    app.title("Tamriel Expanded | API keys")
    box = ttk.Frame(app, padding=24)
    box.pack(fill="both", expand=True)
    box.columnconfigure(0, weight=1)
    ttk.Label(box, text="Connect services", font=("Segoe UI", 16, "bold")).grid(sticky="w")
    ttk.Label(box, text="Paste each complete key. Leave a field blank to keep its saved value.").grid(
        row=1, columnspan=2, sticky="w", pady=(5, 10))
    fields, states = {}, {}
    def refresh():
        for name in SERVICES:
            states[name].configure(text=status(name))
            fields[name].delete(0, "end")
    def remove(name):
        if messagebox.askyesno("Remove local key", "Forget the saved "+SERVICES[name]+" key on this PC?"):
            target(name).unlink(missing_ok=True)
            states[name].configure(text=status(name))
            fields[name].delete(0, "end")
    def submit():
        changed = []
        try:
            for name, field in fields.items():
                if field.get().strip():
                    save(name, field.get())
                    changed.append(SERVICES[name])
        except ValueError as exc:
            messagebox.showerror("Check input", str(exc))
        except Exception:
            messagebox.showerror("Save failed", "Check folder permissions and Windows encryption.")
        finally:
            refresh()
        if changed:
            note.configure(text="Saved locally • "+", ".join(changed)+". No API calls made.")
    for i, (name, label) in enumerate(SERVICES.items()):
        row = i*2+2
        ttk.Label(box, text=label, font=("Segoe UI", 10, "bold")).grid(row=row,column=0,sticky="w",pady=(10,4))
        states[name] = ttk.Label(box)
        states[name].grid(row=row, column=1, sticky="e")
        fields[name] = ttk.Entry(box, show="*", width=54, exportselection=False)
        fields[name].grid(row=row+1, column=0, sticky="ew", ipady=4)
        ttk.Button(box, text="Forget", command=lambda n=name: remove(n)).grid(row=row+1,column=1,padx=(12,0))
    note = ttk.Label(box, text="Windows encryption • Local storage only • No API calls")
    note.grid(row=len(SERVICES) * 2 + 2, columnspan=2, sticky="w", pady=(20, 12))
    ttk.Button(box, text="Save keys", command=submit).grid(row=len(SERVICES) * 2 + 3, column=0, sticky="w")
    ttk.Button(box, text="Close", command=app.destroy).grid(row=len(SERVICES) * 2 + 3, column=1, sticky="e")
    refresh()
    fields["HF_KEY"].focus_set()
    return app


if __name__ == "__main__":
    if sys.argv[1:] == ["--status"]:
        for name, label in SERVICES.items():
            print(label, status(name))
    else:
        window().mainloop()
