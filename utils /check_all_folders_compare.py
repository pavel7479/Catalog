import os
from pathlib import Path

def check_single_folder(folder: Path):
    """Проверяет одну папку: сравнивает *.json и synonyms/*_sym.json"""
    if not folder.is_dir():
        return

    synonyms_dir = folder / "synonyms"

    print(f"\n=== Проверка папки: {folder.name} ===")

    if not synonyms_dir.is_dir():
        print("  ❌ Нет папки synonyms — пропуск")
        return

    # Оригинальные файлы (без расширения)
    original_files = {
        f.name.replace(".json", "")
        for f in folder.glob("*.json")
        if f.is_file()
    }

    # Файлы в synonyms (удаляем "_sym.json" → остаётся ID)
    synonym_files = {
        f.name.replace("_sym.json", "")
        for f in synonyms_dir.glob("*_sym.json")
        if f.is_file()
    }

    missing = original_files - synonym_files
    if missing:
        print("  ❗ Файлы, отсутствующие в synonyms:")
        for name in sorted(missing):
            print(f"     {name}.json")
    else:
        print("  ✔ Все файлы присутствуют в synonyms")


def check_all_folders(root_dir: str):
    """Проходит по всем папкам в root_dir и проверяет каждую."""
    root = Path(root_dir)
    if not root.is_dir():
        print(f"Ошибка: корневая директория не найдена — {root}")
        return

    # Получаем все **папки** в корне (не файлы)
    subfolders = [p for p in root.iterdir() if p.is_dir()]
    subfolders.sort()

    print(f"Найдено {len(subfolders)} папок для проверки.\n")

    for folder in subfolders:
        check_single_folder(folder)


if __name__ == "__main__":
    check_all_folders("/root/Catalog/BD/work_dir/bmw_pars")