from typing import Literal

from pydantic import BaseModel


class Note(BaseModel):
    id: str
    language: str
    text: str


class Medication(BaseModel):
    name: str
    dose: str | None
    status: Literal["active", "stopped", "prescribed", "uncertain"]


class Output(BaseModel):
    symptoms: list[str]
    medications: list[Medication]
    allergies_or_warnings: list[str]
    follow_up_actions: list[str]
    uncertainty_flags: list[str]
