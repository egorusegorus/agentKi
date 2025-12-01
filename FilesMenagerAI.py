import os
import json
import requests
from pathlib import Path

# ===== KONFIGURACJA =====

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"

# Katalog roboczy agenta - TYLKO tutaj może działać
WORKSPACE_DIR = Path.home() / "agent_workspace"


SYSTEM_PROMPT = """
You are a file-management agent running on a local Ubuntu server.

The user will mostly speak Polish, but you understand both Polish and English.
Your job is to help the user manage files in a SINGLE workspace directory.

SECURITY RULES:
- You may operate ONLY on paths that are RELATIVE to the workspace directory.
- Never use absolute paths such as "/home/..." or "C:\\...".
- Do NOT go above the workspace directory (no leading "../").
- If the user gives you an absolute path, either transform it into a safe relative path inside the workspace,
  or refuse and explain the problem in the "reason" field.

Your output MUST ALWAYS be valid JSON with the following shape (no comments):

{
  "action": "list" | "read" | "write" | "append" | "delete" | "mkdir" | "rename" | "comma_space" | "none",
  "path": "relative/path.txt",
  "target_path": "new/relative/path.txt or null if not needed",
  "content": "file contents for write/append, otherwise empty string",
  "reason": "short explanation in Polish of what you plan to do"
}

Guidelines:
- "list": list the contents of directory "path" (if path is "" or ".", use the workspace root).
- "read": read file "path".
- "write": create/overwrite file "path" with "content".
- "append": append "content" to file "path".
- "delete": delete file or empty directory "path".
- "mkdir": create directory "path" (recursively if needed).
- "rename": move/rename from "path" to "target_path".
- "comma_space": read file "path" and rewrite it so that every ',' becomes ', ' (comma followed by a single space).
- "none": when the user asks about something not related to file operations;
          in that case you only describe the situation in "reason".

IMPORTANT:
- Always assume that the user refers to paths relative to the workspace root, unless clearly stated otherwise.
- NEVER include anything besides the JSON object in your response.
- The "reason" must be in Polish, all other fields are technical.
"""


def call_llm_for_action(user_message: str) -> dict:
    """
    Pyta Qwen o plan działania (JSON).
    """
    payload = {
        "model": MODEL_NAME,
        "stream": False,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message}
        ],
    }

    resp = requests.post(OLLAMA_URL, json=payload, timeout=120)
    resp.raise_for_status()
    data = resp.json()
    content = data.get("message", {}).get("content", "").strip()

    # Spróbuj sparsować JSON
    try:
        action = json.loads(content)
    except json.JSONDecodeError:
        # Jak coś poszło nie tak, zwróć "none"
        action = {
            "action": "none",
            "path": "",
            "target_path": None,
            "content": "",
            "reason": f"Nie udało się sparsować JSON z modelu. Surowa odpowiedź: {content[:200]}"
        }
    return action


def safe_path(rel_path: str) -> Path:
    """
    Mapuje ścieżkę względną użytkownika na bezpieczną ścieżkę w WORKSPACE_DIR.
    Blokuje wychodzenie poza katalog roboczy.
    """
    rel_path = rel_path.strip()

    if rel_path in ("", ".", "./"):
        return WORKSPACE_DIR

    # Usuń wiodące ./ jeśli są
    while rel_path.startswith("./"):
        rel_path = rel_path[2:]

    # Zbuduj ścieżkę i znormalizuj
    candidate = (WORKSPACE_DIR / rel_path).resolve()

    # Zabezpieczenie przed wyjściem poza WORKSPACE_DIR
    try:
        candidate.relative_to(WORKSPACE_DIR)
    except ValueError:
        raise ValueError(f"Ścieżka {rel_path!r} wychodzi poza katalog roboczy.")

    return candidate


def do_file_action(action: dict) -> str:
    """
    Wykonuje operację na plikach/katalogach i zwraca tekstowy wynik dla użytkownika.
    """
    act = action.get("action", "none")
    path = action.get("path") or ""
    target_path = action.get("target_path")
    content = action.get("content") or ""
    reason = action.get("reason", "")

    # Specjalny przypadek - brak akcji plikowej
    if act == "none":
        return f"[PLAN] {reason or 'Brak operacji plikowej.'}"

    try:
        p = safe_path(path)
    except ValueError as e:
        return f"[BŁĄD] {e}"

    if act == "list":
        if not p.exists():
            return f"[BŁĄD] Katalog {path!r} nie istnieje."
        if not p.is_dir():
            return f"[BŁĄD] Ścieżka {path!r} nie jest katalogiem."
        items = sorted(p.iterdir(), key=lambda x: x.name.lower())
        if not items:
            return f"[OK] Katalog {path or '.'} jest pusty."
        lines = [f"[LISTA] {path or '.'}:"]
        for item in items:
            marker = "[DIR]" if item.is_dir() else "     "
            lines.append(f"{marker} {item.name}")
        return "\n".join(lines)

    elif act == "read":
        if not p.exists():
            return f"[BŁĄD] Plik {path!r} nie istnieje."
        if not p.is_file():
            return f"[BŁĄD] Ścieżka {path!r} nie jest plikiem."
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return f"[BŁĄD] Nie udało się odczytać pliku {path!r} jako tekst UTF-8."
        return f"[OK] Zawartość pliku {path}:\n\n{text}"

    elif act == "write":
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"[OK] Zapisano plik {path!r} ({len(content)} znaków)."

    elif act == "append":
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as f:
            f.write(content)
        return f"[OK] Dopisano {len(content)} znaków do pliku {path!r}."

    elif act == "delete":
        if not p.exists():
            return f"[BŁĄD] Ścieżka {path!r} nie istnieje."
        if p.is_dir():
            # Nie kasujemy katalogów z zawartością, żeby było bezpieczniej
            items = list(p.iterdir())
            if items:
                return f"[BŁĄD] Katalog {path!r} nie jest pusty (nie usuwam dla bezpieczeństwa)."
            p.rmdir()
            return f"[OK] Usunięto pusty katalog {path!r}."
        else:
            p.unlink()
            return f"[OK] Usunięto plik {path!r}."

    elif act == "mkdir":
        p.mkdir(parents=True, exist_ok=True)
        return f"[OK] Utworzono katalog {path!r} (wraz z rodzicami, jeśli trzeba)."

    elif act == "rename":
        if not target_path:
            return "[BŁĄD] Brak 'target_path' dla akcji rename."
        try:
            tp = safe_path(target_path)
        except ValueError as e:
            return f"[BŁĄD] {e}"
        if not p.exists():
            return f"[BŁĄD] Źródło {path!r} nie istnieje."
        tp.parent.mkdir(parents=True, exist_ok=True)
        p.rename(tp)
        return f"[OK] Przeniesiono/zamieniono nazwę z {path!r} na {target_path!r}."

    elif act == "comma_space":
        if not p.exists():
            return f"[BŁĄD] Plik {path!r} nie istnieje."
        if not p.is_file():
            return f"[BŁĄD] Ścieżka {path!r} nie jest plikiem."
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return f"[BŁĄD] Nie udało się odczytać pliku {path!r} jako tekst UTF-8."

        new_text = text.replace(",", ", ")
        p.write_text(new_text, encoding="utf-8")
        return f"[OK] Zastąpiono wszystkie przecinki w pliku {path!r} ciągiem ', '."

    else:
        return f"[BŁĄD] Nieznana akcja: {act!r}."


def main():
    # Upewnij się, że katalog roboczy istnieje
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)

    print("=== Lokalny agent plikowy + Qwen (Ollama) ===")
    print(f"Katalog roboczy: {WORKSPACE_DIR}")
    print("Wszystkie operacje są ograniczone do tego katalogu.\n")
    print("Napisz po polsku, co chcesz zrobić (np. 'stwórz plik notatki/todo.txt z treścią...').")
    print("Wyjście: wpisz 'quit' lub 'exit'.\n")

    while True:
        try:
            user_input = input("Ty: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nKończę.")
            break

        if user_input.lower() in {"quit", "exit"}:
            print("Kończę.")
            break

        if not user_input:
            continue

        try:
            action = call_llm_for_action(user_input)
            print(f"\n[PLAN LLM] {action.get('reason', '')}")
            print(f"[AKCJA] {action.get('action')} | path={action.get('path')} | target={action.get('target_path')}\n")
            result = do_file_action(action)
            print(result)
            print("")
        except Exception as e:
            print(f"[BŁĄD KRYTYCZNY] {e}\n")


if __name__ == "__main__":
    main()
