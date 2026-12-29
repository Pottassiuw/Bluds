"""Turns text such as "1h30m" into seconds."""

UNITS = {"h": 3600, "m": 60, "s": 1}


def parse_duration(text):
    total = 0
    number = ""
    for character in text:
        if character.isdigit():
            number += character
        elif character in UNITS and number:
            total = int(number) * UNITS[character]
            number = ""
        else:
            raise ValueError(f"not a duration: {text!r}")
    if number or not text:
        raise ValueError(f"not a duration: {text!r}")
    return total
