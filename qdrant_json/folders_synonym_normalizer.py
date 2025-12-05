import os
from pathlib import Path
from json_part_Normalize import JsonPartNormalize

# Нормализация всех файлов во всех под папках

class SynonymNormalizer:
    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir)

    def run(self):
        """
        Ищет ВСЕ папки 'synonyms' в дереве каталогов и обрабатывает их.
        """
        for dirpath, dirnames, filenames in os.walk(self.root_dir):
            current = Path(dirpath)

            # ищем папку synonyms
            if current.name == "synonyms":
                print(f"🔍 Найдена папка: {current}")

                output_dir = current / "normalize"
                output_dir.mkdir(exist_ok=True)

                processor = JsonPartNormalize(
                    input_dir=current,
                    output_dir=output_dir
                )
                processor.run()
                print(f"✅ Обработано: {current} → {output_dir}")

if __name__ == "__main__":
    root = "/root/Catalog/BD/work_dir/bmw_pars"   # ← корневая папка, где куча подпапок

    sn = SynonymNormalizer(root)
    sn.run()

    print("🎉 Готово — все папки synonyms обработаны.")
