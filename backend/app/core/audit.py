from hashlib import sha256

from .models import canonical


def digest(prev, event):
    return sha256(canonical([prev, event])).hexdigest()


def verify(records):
    prev = "0" * 64
    for event, prior, value in records:
        if prior != prev or digest(prev, event) != value:
            return False
        prev = value
    return True
