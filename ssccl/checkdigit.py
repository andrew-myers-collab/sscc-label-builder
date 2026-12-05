"""GS1 mod-10 check digit and SSCC assembly."""


def is_digits(s):
    """Return True when s is a non-empty string of ASCII digits."""
    return bool(s) and all(c in "0123456789" for c in s)


def compute(data):
    """Return the check digit for a digit string that has no check digit."""
    if not is_digits(data):
        raise ValueError(f"not digits: {data!r}")
    # Weights 3,1,3,1... start at the rightmost data digit.
    total = sum(int(c) * (3 if i % 2 == 0 else 1) for i, c in enumerate(reversed(data)))
    return (10 - total % 10) % 10


def complete(data):
    """Return the data digits with the check digit added."""
    return data + str(compute(data))


def verify(number):
    """Return (expected, got) check digits for a full number."""
    if not is_digits(number) or len(number) < 2:
        raise ValueError(f"not a number with a check digit: {number!r}")
    return compute(number[:-1]), int(number[-1])


def sscc_from_parts(extension, prefix, serial):
    """Return the 18-digit SSCC, or raise ValueError with the reason."""
    if not (len(extension) == 1 and is_digits(extension)):
        raise ValueError("extension digit must be one digit 0 to 9")
    if not (7 <= len(prefix) <= 10 and is_digits(prefix)):
        raise ValueError("company prefix must be 7 to 10 digits")
    if not is_digits(serial) or len(extension + prefix + serial) != 17:
        raise ValueError("extension, prefix and serial must add to 17 digits")
    return complete(extension + prefix + serial)
