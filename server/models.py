from datetime import date
from typing import Annotated, Literal
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

Reason = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
]
Code = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^[a-zA-Z0-9_-]{1,48}$")
]
Password = Annotated[str, Field(min_length=10, max_length=256)]
Kind = Literal["FOCUS", "SLEEP"]
Role = Literal["ADMIN", "PARTICIPANT"]
TimeZone = Annotated[str, Field(min_length=1, max_length=64)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    @field_validator("reason", "changeReason", check_fields=False)
    @classmethod
    def printable_reason(cls, v):
        if any(ord(ch) < 32 and ch not in "\n\t\r" for ch in v):
            raise ValueError("Lý do chứa ký tự không hợp lệ")
        return v

    @field_validator("defaultTimezone", "timezone", check_fields=False)
    @classmethod
    def known_zone(cls, v):
        try:
            ZoneInfo(v)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("Múi giờ không hợp lệ")
        return v


class Login(Input):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=256)


class Change(Input):
    currentPassword: str = Field(max_length=256)
    newPassword: Password


class Version(Input):
    version: int = Field(ge=1)


class StudyEdit(Version):
    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)
    ]


class Decision(Version):
    reason: Reason


class NewUser(Input):
    username: Code
    role: Role
    temporaryPassword: Password
    email: str | None = Field(None, max_length=254)


class Active(Version):
    active: bool


class Reset(Version):
    temporaryPassword: Password


class Participant(Input):
    participantCode: Code
    linkedUserId: UUID | None = None


class Study(Input):
    code: Code
    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)
    ]
    defaultTimezone: TimeZone
    description: str | None = Field(None, max_length=2000)


class Enroll(Input):
    participantId: UUID


class Revoke(Input):
    reason: Reason


class Expected(Input):
    experimentDate: date
    sessionType: Kind
    expectedCount: int = Field(ge=1, le=1000)


class Schedule(Version):
    items: list[Expected] = Field(max_length=10000)


class Audio(Input):
    condition: Literal["SOUND", "NO_SOUND", "UNKNOWN"]
    tracks: list[Annotated[str, Field(max_length=200)]] = Field(
        default_factory=list, max_length=100
    )
    expectedPlaybackSeconds: float | None = Field(None, ge=0)
    actualPlaybackSeconds: float | None = Field(None, ge=0)


class Metadata(Input):
    experimentDate: date
    timezone: TimeZone
    audio: Audio
    startedAt: AwareDatetime | None = None
    endedAt: AwareDatetime | None = None
    deviceModel: str | None = Field(None, max_length=100)
    firmware: str | None = Field(None, max_length=100)
    samplingRateHz: float | None = Field(None, ge=0.000001, lt=100000000)

    @model_validator(mode="after")
    def check_times(self):
        if self.endedAt and (not self.startedAt or self.endedAt <= self.startedAt):
            raise ValueError("Giờ kết thúc phải sau lúc bắt đầu")
        if (
            self.startedAt
            and self.startedAt.astimezone(ZoneInfo(self.timezone)).date()
            != self.experimentDate
        ):
            raise ValueError("Ngày bắt đầu khác ngày đo")
        return self


class NewSession(Metadata):
    studyId: UUID
    participantId: UUID
    sessionType: Kind


class Patch(Version):
    fields: dict = Field(min_length=1)
    changeReason: Reason


class Survey(Input):
    kind: Literal["BASELINE", "PRE", "FOCUS", "SLEEP"]
    templateVersion: int = 1
    experimentDate: date | None = None
    sessionId: UUID | None = None
    recordedAt: AwareDatetime
    priorId: UUID | None = None
    replacesId: UUID | None = None
    answers: dict[str, str | int | float] = Field(min_length=1, max_length=40)
