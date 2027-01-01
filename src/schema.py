from pydantic import BaseModel


class Note(BaseModel):
    id: str
    language: str
    text: str
