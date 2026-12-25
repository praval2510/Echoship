from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200, pattern=r"^[^\x00-\x1f\x7f]+$"),
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Workspace(StrictModel):
    name: Name
    allow_llm: bool = False


class ModelPermission(StrictModel):
    allow_llm: bool = Field(strict=True)


class TargetField(StrictModel):
    field_name: Name
    field_id: Name | None = None
    description: str = Field(default="", max_length=1500)
    datatype: str = Field(default="", max_length=80)
    category: str = Field(default="", max_length=160)
    required: bool = False
    condition: str = Field(default="", max_length=200)
    aliases: list[Name] = Field(default_factory=list, max_length=25)

    @field_validator("required", mode="before")
    @classmethod
    def parse_required(cls, value):
        marker = str(value).strip().casefold()
        if marker in {"y", "yes", "true", "1"}:
            return True
        if marker in {"n", "no", "false", "0", ""}:
            return False
        raise ValueError("Unknown required marker")

    @field_validator("aliases", mode="before")
    @classmethod
    def parse_aliases(cls, value):
        return [v.strip() for v in value.split("|") if v.strip()] if isinstance(value, str) else value


class Resolution(StrictModel):
    ordinal: int = Field(ge=0, strict=True)
    action: Literal["approve", "correct", "omit"]
    target: Name | None = None


class ReviewEdit(StrictModel):
    revision: int = Field(ge=0, strict=True)
    title: Name
    actions: list[Resolution] = Field(max_length=200)
    exceptions: dict[Name, Name] = Field(default_factory=dict, max_length=5000)
    learn: bool = False


class RuleEdit(StrictModel):
    revision: int = Field(ge=0, strict=True)
    source: Name
    target: Name | None
    template: Name = "default"


class CommitImport(StrictModel):
    revision: int = Field(ge=0, strict=True)
