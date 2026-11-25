from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Identity = Annotated[str, Field(pattern=r"^s[0-9]{3}$")]
Scenario = Literal["genuine", "impostor"]


class Attempt(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    claimed: Identity
    scenario: Scenario
    probe: Identity | None = None
    session: int = Field(default=5, ge=5, le=8)
    repetition: int = Field(default=1, ge=1, le=50)


class Result(BaseModel):
    claimed: Identity
    scenario: Scenario
    probe: Identity
    session: int
    repetition: int
    similarity: float
    threshold: float
    accepted: bool
    genuine: bool
    correct: bool
    model: str


class ModelInfo(BaseModel):
    model: str
    architecture: str
    threshold: float
    roc_auc: float
    far: float
    frr: float
    population: int
    scope: str


class Enrollment(BaseModel):
    identities: list[str]
    samples_per_identity: int


class Interval(BaseModel):
    lower: float = Field(ge=0, le=1)
    upper: float = Field(ge=0, le=1)


class SubjectErrors(BaseModel):
    identity: Identity
    false_accepts: int = 0
    impostor_trials: int = 0
    false_rejects: int = 0
    genuine_trials: int = 0


class Evidence(BaseModel):
    genuine_bins: list[int]
    impostor_bins: list[int]
    intervals: dict[str, Interval]
    subject_errors: list[SubjectErrors]
    hard_cases: dict[Literal["false_accept", "false_reject"], Attempt]


class Health(BaseModel):
    ready: bool
