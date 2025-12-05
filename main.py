
from pathlib import Path
import sys
from breaking_into_parts.json_splitter import JsonSplitter

if __name__ == "__main__":
    # Папка с исходными большими JSON-файлами (каждый файл — источник каталога)
    INPUT_DIRECTORY = "/root/Catalog/BD/sources/GM"

    # Базовая папка, куда будут записываться подпапки per-file
    OUTPUT_BASE_DIR = "/root/Catalog/BD/work_dir/GM_pars"

    # Опциональная папка для сохранения пропущенных (debug). Можно оставить None.
    DEBUG_SKIP_DIR = None

    input_dir = Path(INPUT_DIRECTORY)
    if not input_dir.exists() or not input_dir.is_dir():
        raise RuntimeError(f"INPUT_DIRECTORY не найдена или не директория: {INPUT_DIRECTORY}")

    json_files = sorted(input_dir.glob("*.json"))
    if not json_files:
        print("Нет json-файлов в INPUT_DIRECTORY, ничего не делаю.")
        sys.exit(0)

    total_processed = 0
    for src_file in json_files:
        try:
            # Создаём папку с именем исходного файла (без .json)
            out_dir = Path(OUTPUT_BASE_DIR) / src_file.stem
            out_dir.mkdir(parents=True, exist_ok=True)

            print(f"\n--- Обработка входного файла: {src_file.name} -> {out_dir} ---")

            splitter = JsonSplitter(
                input_path=str(src_file),
                output_dir=str(out_dir),
                debug_skip_dir=str(Path(DEBUG_SKIP_DIR) / src_file.stem) if DEBUG_SKIP_DIR else None
            )

            splitter.run()
            print(f"Разделение {src_file.name} завершено. Создано: {splitter.created_count}, пропущено: {splitter.skipped_count}")
            total_processed += 1

        except Exception as e:
            print(f"ОШИБКА при обработке {src_file.name}: {e}")
            # не прерываем весь цикл — продолжаем следующие файлы
            continue

    print(f"\nГотово. Обработано файлов: {total_processed}/{len(json_files)}")

