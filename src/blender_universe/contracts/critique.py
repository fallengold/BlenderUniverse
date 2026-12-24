from __future__ import annotations

from pydantic import BaseModel, ConfigDict, model_validator

STRICT = ConfigDict(extra="forbid", strict=True)


class CritiqueDecision(BaseModel):
    model_config = STRICT

    satisfied: bool
    feedback: str

    @model_validator(mode="after")
    def validate_feedback(self) -> CritiqueDecision:
        if not self.satisfied and not self.feedback.strip():
            raise ValueError("feedback must not be empty when satisfied is false")
        return self


def parse_critique_decision(document: object) -> CritiqueDecision:
    return CritiqueDecision.model_validate(document)
