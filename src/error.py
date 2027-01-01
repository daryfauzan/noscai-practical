from typing import Any


class OutputParsingError(Exception):
    """The model replied, but the reply could not be turned into Output."""

    def __init__(self, error: BaseException | None, raw: Any) -> None:
        super().__init__(f"Could not parse model output: {error or 'no parsed result'}")
        self.raw = raw
