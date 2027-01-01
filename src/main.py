import os
from pathlib import Path

from loader import (
    read_file,
)


def main():
    file_path = Path(os.getenv("FILE_PATH", "../data/clinical_notes.json"))
    notes = read_file(file_path)

    print(*[note.model_dump_json(indent=2) for note in notes], sep="\n\n")


if __name__ == "__main__":
    main()
