"""Domain data models."""

from dataclasses import asdict, dataclass, field


@dataclass(frozen=True, slots=True)
class ResumeData:
    """Structured output resume returned by the parser framework."""

    name: str
    email: str
    skills: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        """Return a JSON serializable dictionary."""
        return asdict(self)
