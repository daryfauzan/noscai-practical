from typing import cast

from langchain.chat_models import BaseChatModel
from langchain.messages import HumanMessage, SystemMessage

from prompt import INSTRUCTION
from schema import Note, Output


def create_info_extractor(model: BaseChatModel):
    llm = model.with_structured_output(
        Output,
        strict=True,
    )

    async def extract_info(payload: Note) -> Output:
        messages = [
            SystemMessage(content=INSTRUCTION),
            HumanMessage(content=payload.text),
        ]

        result = cast(Output, await llm.ainvoke(messages))
        return result

    return extract_info
