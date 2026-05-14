"""
analyzer.py
-----------
Core analysis engine for the Realtime Source Code Analyzer.
Performs rule-based static analysis on source code and returns
a quality score, list of issues, and improvement suggestions.

Author: ScholarX ML Internship Project
"""

import re
import logging
from typing import List

# Configure module-level logger
logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────

MAX_FUNCTION_LINES = 20       # Functions longer than this are flagged
MAX_LINE_LENGTH    = 79       # PEP 8 recommended limit
MIN_SCORE          = 0.0
MAX_SCORE          = 10.0

# Regex patterns for Python analysis
PYTHON_PATTERNS = {
    "function_def"   : re.compile(r"^\s*def\s+(\w+)\s*\(", re.MULTILINE),
    "class_def"      : re.compile(r"^\s*class\s+(\w+)\s*[:\(]", re.MULTILINE),
    "docstring"      : re.compile(r'"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\''),
    "inline_comment" : re.compile(r"#.+"),
    "bad_name_single": re.compile(r"^\s*def\s+([a-z])\s*\(", re.MULTILINE),   # single-letter func names
    "bad_name_caps"  : re.compile(r"^\s*def\s+([A-Z]\w+)\s*\(", re.MULTILINE), # CamelCase func (non-PEP8)
    "trailing_space" : re.compile(r"[ \t]+$", re.MULTILINE),
    "todo_comment"   : re.compile(r"#\s*(TODO|FIXME|HACK|XXX)", re.IGNORECASE),
}

SUPPORTED_LANGUAGES = {"python", "javascript", "java", "cpp", "c"}


# ─────────────────────────────────────────────
# HELPER UTILITIES
# ─────────────────────────────────────────────

def _get_lines(code: str) -> list[str]:
    """Split code into individual lines."""
    return code.splitlines()


def _detect_duplicate_lines(lines: List[str]) -> List[str]:
    """
    Detect duplicate non-empty lines in the source code.
    Returns the duplicated line content (stripped).
    """
    seen = set()
    duplicates = []
    for line in lines:
        stripped = line.strip()
        if stripped and stripped in seen:
            duplicates.append(stripped)
        seen.add(stripped)
    return list(set(duplicates))  # unique duplicates only


def _extract_functions(code: str, language: str) -> List[dict]:
    """
    Extract function definitions and their approximate line spans.
    Currently supports Python; other languages get a basic count.
    """
    functions = []
    if language == "python":
        lines = _get_lines(code)
        current_func = None
        current_start = 0
        func_body_lines = 0

        for i, line in enumerate(lines):
            match = PYTHON_PATTERNS["function_def"].match(line)
            if match:
                if current_func:
                    functions.append({
                        "name"       : current_func,
                        "start_line" : current_start + 1,
                        "line_count" : func_body_lines,
                    })
                current_func      = match.group(1)
                current_start     = i
                func_body_lines   = 1
            elif current_func:
                func_body_lines += 1

        # Capture the last function
        if current_func:
            functions.append({
                "name"       : current_func,
                "start_line" : current_start + 1,
                "line_count" : func_body_lines,
            })

    return functions


# ─────────────────────────────────────────────
# ISSUE CHECKERS — each returns (issues, deductions)
# ─────────────────────────────────────────────

def check_missing_docstrings(code: str, language: str) -> tuple:
    """Flag Python functions that lack docstrings."""
    issues = []
    deduction = 0.0

    if language != "python":
        return issues, deduction

    functions = PYTHON_PATTERNS["function_def"].findall(code)
    docstrings = PYTHON_PATTERNS["docstring"].findall(code)

    # Rough heuristic: if fewer docstrings than functions, some are undocumented
    missing = len(functions) - len(docstrings)
    if missing > 0:
        issues.append(
            f"Missing docstrings: {missing} function(s) appear to lack documentation."
        )
        deduction += min(missing * 0.4, 2.0)  # cap at -2.0

    return issues, deduction


def check_formatting(code: str, language: str) -> tuple:
    """Check for common formatting problems."""
    issues = []
    deduction = 0.0
    lines = _get_lines(code)

    # Trailing whitespace
    trailing = [i + 1 for i, l in enumerate(lines) if PYTHON_PATTERNS["trailing_space"].search(l)]
    if trailing:
        issues.append(f"Trailing whitespace found on lines: {trailing[:5]} (showing first 5).")
        deduction += 0.3

    # Lines exceeding max length
    long_lines = [i + 1 for i, l in enumerate(lines) if len(l) > MAX_LINE_LENGTH]
    if long_lines:
        issues.append(
            f"Lines exceeding {MAX_LINE_LENGTH} characters: {long_lines[:5]} (showing first 5)."
        )
        deduction += 0.4

    # Mixed indentation (tabs vs spaces)
    has_tabs   = any("\t" in l for l in lines)
    has_spaces = any(l.startswith("    ") for l in lines)
    if has_tabs and has_spaces:
        issues.append("Mixed tabs and spaces detected. Use spaces only (PEP 8).")
        deduction += 0.5

    return issues, deduction


def check_duplicate_lines(code: str, language: str) -> tuple:
    """Detect repeated lines that may indicate copy-paste code."""
    issues = []
    deduction = 0.0
    duplicates = _detect_duplicate_lines(_get_lines(code))

    if duplicates:
        examples = duplicates[:3]
        issues.append(
            f"Duplicate lines detected ({len(duplicates)} unique repetition(s)). "
            f"Examples: {examples}"
        )
        deduction += min(len(duplicates) * 0.2, 1.5)

    return issues, deduction


def check_long_functions(code: str, language: str) -> tuple:
    """Flag functions that exceed the recommended length."""
    issues = []
    deduction = 0.0

    functions = _extract_functions(code, language)
    for fn in functions:
        if fn["line_count"] > MAX_FUNCTION_LINES:
            issues.append(
                f"Function '{fn['name']}' is {fn['line_count']} lines long "
                f"(recommended max: {MAX_FUNCTION_LINES}). Consider breaking it up."
            )
            deduction += 0.5

    return issues, deduction


def check_naming_conventions(code: str, language: str) -> tuple:
    """Check for common naming anti-patterns in Python."""
    issues = []
    deduction = 0.0

    if language != "python":
        return issues, deduction

    # Single-letter function names
    bad_single = PYTHON_PATTERNS["bad_name_single"].findall(code)
    if bad_single:
        issues.append(
            f"Single-letter function name(s) detected: {bad_single}. Use descriptive names."
        )
        deduction += 0.4

    # CamelCase function names (should be snake_case in Python)
    bad_caps = PYTHON_PATTERNS["bad_name_caps"].findall(code)
    if bad_caps:
        issues.append(
            f"Function(s) using CamelCase: {bad_caps}. Use snake_case per PEP 8."
        )
        deduction += 0.3

    return issues, deduction


def check_complexity(code: str, language: str) -> tuple:
    """
    Simple cyclomatic-complexity estimate:
    count branching keywords (if, for, while, elif, except, and, or).
    """
    issues = []
    deduction = 0.0

    branch_keywords = ["if ", "elif ", "for ", "while ", "except ", " and ", " or "]
    count = sum(code.count(kw) for kw in branch_keywords)

    lines = _get_lines(code)
    total_lines = max(len(lines), 1)
    complexity_ratio = count / total_lines

    if count > 15:
        issues.append(
            f"High cyclomatic complexity detected ({count} branching points). "
            "Consider simplifying control flow."
        )
        deduction += min(complexity_ratio * 2, 2.0)
    elif count > 8:
        issues.append(
            f"Moderate complexity ({count} branching points). "
            "Review nested conditions where possible."
        )
        deduction += 0.3

    return issues, deduction


def check_todo_comments(code: str, language: str) -> tuple:
    """Flag TODO / FIXME / HACK markers that indicate unfinished work."""
    issues = []
    deduction = 0.0

    todos = PYTHON_PATTERNS["todo_comment"].findall(code)
    if todos:
        issues.append(
            f"Found {len(todos)} unresolved comment marker(s): {list(set(todos))}. "
            "Resolve before production deployment."
        )
        deduction += 0.2

    return issues, deduction


# ─────────────────────────────────────────────
# SUGGESTION GENERATOR
# ─────────────────────────────────────────────

def _generate_suggestions(issues: List[str]) -> List[str]:
    """
    Map detected issue keywords to human-readable suggestions.
    """
    suggestions = []
    keyword_map = {
        "docstring"    : "Add docstrings to all functions using triple-quoted strings.",
        "trailing"     : "Remove trailing whitespace (most editors do this automatically).",
        "exceeding"    : "Break long lines using Python's implicit line continuation or backslash.",
        "Mixed tabs"   : "Run `autopep8` or `black` to auto-fix indentation.",
        "Duplicate"    : "Refactor repeated code into helper functions.",
        "lines long"   : "Break large functions into smaller, single-responsibility functions.",
        "Single-letter": "Use descriptive variable/function names (e.g., `calculate_sum` not `s`).",
        "CamelCase"    : "Rename functions to snake_case (e.g., `myFunction` → `my_function`).",
        "complexity"   : "Reduce nesting with early returns or extract sub-logic into functions.",
        "Moderate comp": "Review and simplify conditional branches.",
        "TODO"         : "Resolve all TODO/FIXME items before submitting.",
    }

    for issue in issues:
        for keyword, suggestion in keyword_map.items():
            if keyword.lower() in issue.lower() and suggestion not in suggestions:
                suggestions.append(suggestion)

    # Always include a general best-practice tip
    if not suggestions:
        suggestions.append("Code looks good! Continue following PEP 8 and write unit tests.")
    else:
        suggestions.append(
            "Run `flake8` or `pylint` for a full automated style report."
        )

    return suggestions


# ─────────────────────────────────────────────
# MAIN ANALYSIS FUNCTION
# ─────────────────────────────────────────────

def analyze_code(code: str, language: str) -> dict:
    """
    Main entry point. Runs all checks and returns a structured report.

    Parameters
    ----------
    code     : str  — raw source code string
    language : str  — programming language (e.g. 'python')

    Returns
    -------
    dict with keys: status, language, score, total_lines,
                    issues, suggestions, metadata
    """
    language = language.lower().strip()
    logger.info("Starting analysis | language=%s | code_length=%d", language, len(code))

    # Collect issues and deductions from all checkers
    all_issues: List[str] = []
    total_deduction: float = 0.0

    checkers = [
        check_missing_docstrings,
        check_formatting,
        check_duplicate_lines,
        check_long_functions,
        check_naming_conventions,
        check_complexity,
        check_todo_comments,
    ]

    for checker in checkers:
        try:
            issues, deduction = checker(code, language)
            all_issues.extend(issues)
            total_deduction += deduction
        except Exception as exc:
            logger.warning("Checker %s failed: %s", checker.__name__, exc)

    # Compute final score
    raw_score = MAX_SCORE - total_deduction
    final_score = round(max(MIN_SCORE, min(MAX_SCORE, raw_score)), 2)

    # Derive suggestions
    suggestions = _generate_suggestions(all_issues)

    lines = _get_lines(code)
    functions = _extract_functions(code, language)

    result = {
        "status"      : "success",
        "language"    : language,
        "score"       : final_score,
        "total_lines" : len(lines),
        "issues"      : all_issues,
        "suggestions" : suggestions,
        "metadata"    : {
            "function_count"   : len(functions),
            "total_deductions" : round(total_deduction, 2),
            "max_score"        : MAX_SCORE,
            "supported_lang"   : language in SUPPORTED_LANGUAGES,
        },
    }

    logger.info(
        "Analysis complete | score=%.2f | issues=%d | suggestions=%d",
        final_score, len(all_issues), len(suggestions)
    )
    return result
