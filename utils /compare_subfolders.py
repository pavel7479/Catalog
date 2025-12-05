import os
from pathlib import Path


def compare_subfolders(main_folder: str):
    main_folder = Path(main_folder)

    if not main_folder.is_dir():
        print(f"Ошибка: директория не найдена — {main_folder}")
        return

    # Перебираем все подпапки
    for subdir in sorted(main_folder.iterdir()):
        if not subdir.is_dir():
            continue

        synonyms_dir = subdir / "synonyms"

        print(f"\n=== Проверка папки: {subdir.name} ===")

        if not synonyms_dir.is_dir():
            print("  ❌ Нет папки synonyms — пропуск")
            continue

        # Файлы оригинальные
        original_files = {
            f.name.replace(".json", "")
            for f in subdir.glob("*.json")
        }

        # Файлы из synonyms
        synonym_files = {
            f.name.replace("_sym.json", "")
            for f in synonyms_dir.glob("*_sym.json")
        }

        # Файлы, которых нет в synonyms
        missing = original_files - synonym_files

        if missing:
            print("  ❗ Файлы, отсутствующие в synonyms:")
            for name in sorted(missing):
                print(f"     {name}.json")
        else:
            print("  ✔ Все файлы присутствуют в synonyms")


if __name__ == "__main__":
    compare_subfolders("/root/Catalog/main")
