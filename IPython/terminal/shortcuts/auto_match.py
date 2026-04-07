"""
Utilities function for keybinding with prompt toolkit.

This will be bound to specific key press and filter modes,
like whether we are in edit mode, and whether the completer is open.
"""

import re
from prompt_toolkit.key_binding import KeyPressEvent


def parenthesis(event: KeyPressEvent):
    """Auto-close parenthesis"""
    pass


def brackets(event: KeyPressEvent):
    """Auto-close brackets"""
    pass


def braces(event: KeyPressEvent):
    """Auto-close braces"""
    pass


def double_quote(event: KeyPressEvent):
    """Auto-close double quotes"""
    pass


def single_quote(event: KeyPressEvent):
    """Auto-close single quotes"""
    pass


def docstring_double_quotes(event: KeyPressEvent):
    """Auto-close docstring (double quotes)"""
    pass


def docstring_single_quotes(event: KeyPressEvent):
    """Auto-close docstring (single quotes)"""
    pass


def raw_string_parenthesis(event: KeyPressEvent):
    """Auto-close parenthesis in raw strings"""
    pass


def raw_string_bracket(event: KeyPressEvent):
    """Auto-close bracker in raw strings"""
    pass


def raw_string_braces(event: KeyPressEvent):
    """Auto-close braces in raw strings"""
    pass


def skip_over(event: KeyPressEvent):
    """Skip over automatically added parenthesis/quote.

    (rather than adding another parenthesis/quote)"""
    pass


def delete_pair(event: KeyPressEvent):
    """Delete auto-closed parenthesis"""
    pass


auto_match_parens = {"(": parenthesis, "[": brackets, "{": braces}
auto_match_parens_raw_string = {
    "(": raw_string_parenthesis,
    "[": raw_string_bracket,
    "{": raw_string_braces,
}
