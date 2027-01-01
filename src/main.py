import asyncio
import os
from pathlib import Path

from llm import create_info_extractor
from loader import load_model, read_file


async def main():
    file_path = Path(os.getenv("FILE_PATH", "../data/clinical_notes.json"))
    notes = read_file(file_path)
    model = load_model()

    extract_info = create_info_extractor(model)

    sample = await extract_info(notes[0])
    print(sample.model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())
