"""Shell discovery and terminal profiles, independent of the UI."""

from .profiles import (
    TerminalProfile, discover_profiles, find_git_bash, profile_from_dict, profile_to_dict,
    validate_profile,
)

__all__ = ["TerminalProfile", "discover_profiles", "find_git_bash", "profile_from_dict",
           "profile_to_dict", "validate_profile"]
