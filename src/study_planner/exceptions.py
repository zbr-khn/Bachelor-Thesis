"""Application-specific exception hierarchy."""


class StudyPlannerError(Exception):
    """Base exception for expected application errors."""


class InputValidationError(StudyPlannerError):
    """Raised when a goal or constraint is invalid."""


class ToolError(StudyPlannerError):
    """Raised when an allowlisted local tool cannot complete safely."""


class OutputError(StudyPlannerError):
    """Raised when a result cannot be saved in the approved directory."""


class LLMProviderError(StudyPlannerError):
    """Raised when optional LLM output is unavailable or invalid."""
