"""
validator.py
------------
Input validation layer using Pydantic v2 models.
All incoming /analyze requests are validated here before
reaching the analyzer engine.

Author: ScholarX ML Internship Project
"""

from pydantic import BaseModel, field_validator, model_validator
from typing import Optional, List
import logging

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# SUPPORTED LANGUAGES
# ─────────────────────────────────────────────

SUPPORTED_LANGUAGES = {"python", "javascript", "java", "cpp", "c"}

MAX_CODE_LENGTH = 10_000   # characters
MIN_CODE_LENGTH = 5        # characters


# ─────────────────────────────────────────────
# REQUEST MODEL
# ─────────────────────────────────────────────

class CodeAnalysisRequest(BaseModel):
    """
    Schema for the POST /analyze request body.

    Fields
    ------
    language : str  — programming language of the submitted code
    code     : str  — raw source code to be analyzed
    context  : str  — (optional) extra context or description from user
    """

    language: str
    code: str
    context: Optional[str] = None

    @field_validator("language")
    @classmethod
    def validate_language(cls, v: str) -> str:
        """Normalize and validate the language field."""
        normalized = v.strip().lower()
        if normalized not in SUPPORTED_LANGUAGES:
            raise ValueError(
                f"Unsupported language '{v}'. "
                f"Supported languages: {sorted(SUPPORTED_LANGUAGES)}"
            )
        logger.debug("Language validated: %s", normalized)
        return normalized

    @field_validator("code")
    @classmethod
    def validate_code(cls, v: str) -> str:
        """Ensure code is non-empty and within size limits."""
        stripped = v.strip()

        if len(stripped) < MIN_CODE_LENGTH:
            raise ValueError(
                f"Code is too short (minimum {MIN_CODE_LENGTH} characters). "
                "Please submit a meaningful code snippet."
            )

        if len(stripped) > MAX_CODE_LENGTH:
            raise ValueError(
                f"Code exceeds the maximum allowed length of {MAX_CODE_LENGTH} characters. "
                "Submit a smaller snippet or split your file."
            )

        logger.debug("Code validated: %d characters", len(stripped))
        return stripped

    @model_validator(mode="after")
    def check_code_matches_language(self) -> "CodeAnalysisRequest":
        """
        Basic sanity check: if language is Python, code should not look like
        Java/C++ (e.g., contain 'public static void main').
        This is a soft warning baked into validation metadata, not a hard error.
        """
        code = self.code.lower()
        lang = self.language

        mismatch_hints = {
            "python"     : ["public static void", "#include", "console.log"],
            "javascript" : ["def ", "import java", "#include"],
            "java"       : ["def ", "console.log", "#include"],
        }

        hints = mismatch_hints.get(lang, [])
        detected_mismatch = any(hint in code for hint in hints)

        if detected_mismatch:
            logger.warning(
                "Possible language mismatch: submitted as '%s' but code "
                "contains keywords from another language.", lang
            )
            # We don't raise — just log the warning; analysis continues

        return self


# ─────────────────────────────────────────────
# RESPONSE MODEL
# ─────────────────────────────────────────────

class AnalysisMetadata(BaseModel):
    """Embedded metadata within the analysis response."""
    function_count   : int
    total_deductions : float
    max_score        : float
    supported_lang   : bool


class CodeAnalysisResponse(BaseModel):
    """
    Schema for the POST /analyze response body.

    Fields
    ------
    status      : 'success' or 'error'
    language    : language that was analyzed
    score       : quality score out of 10.0
    total_lines : number of lines in the submitted code
    issues      : List of detected problems
    suggestions : actionable improvement suggestions
    metadata    : additional analysis metadata
    """

    status      : str
    language    : str
    score       : float
    total_lines : int
    issues      : List[str]
    suggestions : List[str]
    metadata    : AnalysisMetadata


# ─────────────────────────────────────────────
# HEALTH CHECK RESPONSE MODEL
# ─────────────────────────────────────────────

class HealthResponse(BaseModel):
    """Response model for GET /health."""
    status           : str
    service          : str
    version          : str
    supported_langs  : List[str]
