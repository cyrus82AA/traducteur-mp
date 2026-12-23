import base64
import json
import os
import threading
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_URL = "https://api.mistral.ai/v1/chat/completions"
MODEL = "voxtral-small-latest"


class TranslationError(Exception):
    pass


def build_prompt(source_language="", target_language="français"):
    target = target_language.strip() or "français"
    source = source_language.strip()
    if source:
        return (
            f"Cet enregistrement est en {source}. Traduisez-le fidèlement en {target}. "
            "Répondez uniquement avec la traduction, sans transcription originale, "
            "sans horodatage et sans commentaire."
        )
    return (
        f"Détectez la langue de cet enregistrement, puis traduisez-le fidèlement en {target}. "
        "Répondez uniquement avec la traduction, sans transcription originale, "
        "sans horodatage et sans commentaire."
    )


def build_payload(audio_base64, source_language="", target_language="français"):
    return {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "input_audio", "input_audio": audio_base64},
                    {
                        "type": "text",
                        "text": build_prompt(source_language, target_language),
                    },
                ],
            }
        ],
    }


def extract_translation(response_data):
    try:
        content = response_data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise TranslationError("Réponse API inattendue.") from exc
    if isinstance(content, str):
        translation = content.strip()
    elif isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict) and isinstance(part.get("text"), str):
                parts.append(part["text"])
        translation = "\n".join(parts).strip()
    else:
        translation = ""
    if not translation:
        raise TranslationError("L’API n’a renvoyé aucune traduction.")
    return translation


def _error_detail(error):
    try:
        body = error.read().decode("utf-8", errors="replace")
        data = json.loads(body)
        if isinstance(data, dict):
            return str(data.get("detail") or data.get("message") or body)
    except (ValueError, AttributeError, UnicodeDecodeError):
        pass
    return str(error)


def translate_audio_file(
    file_path,
    api_key,
    source_language="",
    target_language="français",
    timeout=300,
):
    if not api_key or not api_key.strip():
        raise TranslationError("Ajoutez votre clé API Mistral.")
    path = Path(file_path)
    if path.suffix.lower() != ".mp3":
        raise TranslationError("Choisissez un fichier MP3.")
    if not path.is_file():
        raise TranslationError("Le fichier MP3 est introuvable.")
    audio_base64 = base64.b64encode(path.read_bytes()).decode("ascii")
    payload = build_payload(audio_base64, source_language, target_language)
    request = Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key.strip()}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            response_data = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise TranslationError(f"Erreur API {exc.code} : {_error_detail(exc)}") from exc
    except URLError as exc:
        raise TranslationError(f"Impossible de contacter l’API : {exc.reason}") from exc
    except (ValueError, UnicodeDecodeError) as exc:
        raise TranslationError("Réponse API illisible.") from exc
    return extract_translation(response_data)


def save_translation(translation, output_path):
    Path(output_path).write_text(translation, encoding="utf-8")


def run_gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("Traducteur MP3 vers français")
    root.geometry("760x600")

    frame = ttk.Frame(root, padding=16)
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(1, weight=1)

    ttk.Label(frame, text="Clé API Mistral").grid(row=0, column=0, sticky="w", pady=6)
    api_key_entry = ttk.Entry(frame, show="•")
    api_key_entry.grid(row=0, column=1, columnspan=2, sticky="ew", pady=6)
    api_key_entry.insert(0, os.environ.get("MISTRAL_API_KEY", ""))

    ttk.Label(frame, text="Fichier MP3").grid(row=1, column=0, sticky="w", pady=6)
    file_entry = ttk.Entry(frame, state="readonly")
    file_entry.grid(row=1, column=1, sticky="ew", pady=6)
    ttk.Button(frame, text="Parcourir", command=lambda: choose_file()).grid(
        row=1, column=2, padx=(8, 0)
    )

    ttk.Label(frame, text="Langue du MP3 (facultatif)").grid(
        row=2, column=0, sticky="w", pady=6
    )
    source_entry = ttk.Entry(frame)
    source_entry.grid(row=2, column=1, columnspan=2, sticky="ew", pady=6)

    ttk.Label(frame, text="Langue de traduction").grid(row=3, column=0, sticky="w", pady=6)
    ttk.Label(frame, text="Français").grid(row=3, column=1, sticky="w", pady=6)

    translate_button = ttk.Button(frame, text="Traduire", state="disabled")
    translate_button.grid(row=4, column=0, columnspan=3, sticky="ew", pady=10)

    status_label = ttk.Label(frame, text="Choisissez un fichier MP3.")
    status_label.grid(row=5, column=0, columnspan=3, sticky="w", pady=6)

    output = tk.Text(frame, height=18, wrap="word")
    output.grid(row=6, column=0, columnspan=3, sticky="nsew", pady=6)
    frame.rowconfigure(6, weight=1)

    save_button = ttk.Button(frame, text="Enregistrer la traduction", state="disabled")
    save_button.grid(row=7, column=0, columnspan=3, sticky="ew", pady=6)

    selected = {"path": ""}
    result = {"text": ""}

    def choose_file():
        path = filedialog.askopenfilename(filetypes=[("Fichiers MP3", "*.mp3")])
        if path:
            selected["path"] = path
            file_entry.config(state="normal")
            file_entry.delete(0, "end")
            file_entry.insert(0, path)
            file_entry.config(state="readonly")
            translate_button.config(state="normal")
            status_label.config(text="Fichier prêt à être traduit.")

    def show_error(message):
        translate_button.config(state="normal")
        save_button.config(state="disabled")
        status_label.config(text="Échec de la traduction.")
        messagebox.showerror("Traducteur MP3", message)

    def show_success(translation):
        result["text"] = translation
        output.delete("1.0", "end")
        output.insert("1.0", translation)
        translate_button.config(state="normal")
        save_button.config(state="normal")
        status_label.config(text="Traduction terminée.")

    def worker(file_path, api_key, source_language):
        try:
            translation = translate_audio_file(
                file_path,
                api_key,
                source_language,
            )
        except TranslationError as exc:
            root.after(0, show_error, str(exc))
        except Exception:
            root.after(0, show_error, "Une erreur inattendue est survenue.")
        else:
            root.after(0, show_success, translation)

    def start_translation():
        if not selected["path"]:
            messagebox.showwarning("Traducteur MP3", "Choisissez d’abord un fichier MP3.")
            return
        file_path = selected["path"]
        api_key = api_key_entry.get()
        source_language = source_entry.get()
        translate_button.config(state="disabled")
        save_button.config(state="disabled")
        status_label.config(text="Traduction en cours, patientez...")
        threading.Thread(
            target=worker,
            args=(file_path, api_key, source_language),
            daemon=True,
        ).start()

    def save_result():
        if not result["text"]:
            return
        initial_name = f"{Path(selected['path']).stem}_traduction.txt"
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            initialfile=initial_name,
            filetypes=[("Texte", "*.txt")],
        )
        if path:
            try:
                save_translation(result["text"], path)
            except OSError as exc:
                messagebox.showerror("Traducteur MP3", str(exc))
            else:
                status_label.config(text=f"Traduction enregistrée : {path}")

    translate_button.config(command=start_translation)
    save_button.config(command=save_result)
    root.mainloop()


if __name__ == "__main__":
    run_gui()
