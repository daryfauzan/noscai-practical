from pathlib import Path

from pydantic import TypeAdapter
from schema import Note


def read_file(file_path: Path) -> list[Note]:
    with open(file_path) as f:
        raw = f.read()
    obj_type = TypeAdapter(list[Note])
    return obj_type.validate_json(raw)
