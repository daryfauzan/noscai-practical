import os
from pathlib import Path

from langchain.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI
from pydantic import TypeAdapter

from schema import Note


def read_file(file_path: Path) -> list[Note]:
    with open(file_path) as f:
        raw = f.read()
    obj_type = TypeAdapter(list[Note])
    return obj_type.validate_json(raw)


def load_model() -> BaseChatModel:
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
    )
