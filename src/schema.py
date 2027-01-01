from typing import Literal

from pydantic import BaseModel, Field


class Note(BaseModel):
    id: str
    language: str
    text: str


class Medication(BaseModel):
    name: str = Field(
        description=(
            "Name of the medication mentioned in the source text. "
            "Preserve the medication name as stated. Do not infer or "
            "substitute medication names."
        )
    )

    dose: str | None = Field(
        description=(
            "Medication dosage, strength, and/or administration instructions "
            "if explicitly mentioned (e.g., '500 mg', '1 tablet twice daily'). "
            "Use null if the dose is not provided, is unclear, or cannot be "
            "reliably extracted. Do not infer dosage."
        )
    )
    status: Literal["active", "stopped", "prescribed", "uncertain"] = Field(
        description=(
            "Medication status based on the source text: "
            "'active' = currently being taken; "
            "'stopped' = explicitly discontinued or no longer being taken; "
            "'prescribed' = newly prescribed or recommended but not confirmed "
            "as currently being taken; "
            "'uncertain' = status is unclear or cannot be determined."
        )
    )


class Output(BaseModel):
    symptoms: list[str] = Field(
        description=(
            "Symptoms, complaints, and clinical manifestations explicitly "
            "reported in the source text. Include relevant positive symptoms "
            "and explicitly reported negative symptoms when clinically relevant. "
            "Preserve the original meaning without adding diagnoses or "
            "inferring symptoms."
        )
    )

    medications: list[Medication] = Field(
        description=(
            "All medications mentioned in the source text, including current "
            "medications, discontinued medications, and newly prescribed "
            "medications. Extract the name, dose, and status for each medication. "
            "Do not invent missing information."
        )
    )

    allergies_or_warnings: list[str] = Field(
        description=(
            "Known allergies, adverse drug reactions, contraindications, "
            "precautions, and clinically relevant safety warnings explicitly "
            "mentioned in the source text. Include the substance and reaction "
            "when available. Do not assume an allergy or warning from missing "
            "information."
        )
    )

    follow_up_actions: list[str] = Field(
        description=(
            "Explicitly stated or recommended next steps related to patient "
            "care, such as follow-up appointments, laboratory tests, referrals, "
            "monitoring, medication changes, or further evaluation. Include "
            "timing when specified. Do not create new recommendations."
        )
    )

    uncertainty_flags: list[str] = Field(
        description=(
            "Information that is missing, ambiguous, contradictory, incomplete, "
            "or requires confirmation by a healthcare professional. Identify "
            "the specific uncertainty and its context. Include unclear "
            "medication names, doses, statuses, symptoms, allergies, or "
            "follow-up instructions. Do not use this field for information "
            "that is simply absent and clinically irrelevant."
        )
    )
