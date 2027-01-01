"""Shared Pydantic helpers."""

from __future__ import annotations

import re
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

# Deliberately syntactic: deliverability is the identity provider's job, and
# the project uses reserved domains (@example.test) for demo accounts, which
# deliverability-focused validators reject.
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9.\-]{1,190}\.[A-Za-z]{2,24}$")


def validate_email(value: str) -> str:
    candidate = value.strip()
    if not EMAIL_PATTERN.match(candidate):
        raise ValueError("Enter a valid email address.")
    local, _, domain = candidate.partition("@")
    if ".." in domain or domain.startswith((".", "-")) or domain.endswith((".", "-")):
        raise ValueError("Enter a valid email address.")
    return candidate.lower()


Email = Annotated[str, AfterValidator(validate_email)]


class ApiModel(BaseModel):
    """Base model: camelCase on the wire, snake_case in Python."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class MessageOut(ApiModel):
    message: str


class ConnectionActionOut(MessageOut):
    conversation_id: str | None = None
