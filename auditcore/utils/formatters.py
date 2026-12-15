"""
Formatters
==========

Utilities for formatting output.
"""


def format_duration(seconds: float) -> str:
    """Format duration in human-readable form."""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = seconds % 60
        return f"{minutes}m {secs:.0f}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"


def format_score(score: float) -> str:
    """Format score with color indicator."""
    if score >= 90:
        return f"🟢 {score:.1f}"
    elif score >= 70:
        return f"🟡 {score:.1f}"
    elif score >= 50:
        return f"🟠 {score:.1f}"
    else:
        return f"🔴 {score:.1f}"


def format_severity(severity: str) -> str:
    """Format severity with label."""
    labels = {
        "critical": "🔴 Critique",
        "serious": "🟠 Grave",
        "moderate": "🟡 Modérée",
        "minor": "🟢 Mineure",
        "à vérifier": "🔵 À vérifier",
    }
    return labels.get(severity, severity)