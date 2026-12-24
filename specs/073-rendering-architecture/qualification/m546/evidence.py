"""Retain the canonical M5.44 writer format and all five bounds."""

from unittest.mock import patch

from m544 import evidence

from . import OUT
from .decode import decode


def report(*args):
    with patch.multiple(evidence, OUT=OUT, decode=decode):
        return evidence.report(*args)
