"""AnyJev L0 debiasing - numpy-only port of the two label-free corrections.

    from tools.anyjev import shift_marginalize, correct_prior, flip_rate

See README.md for the cost warning, the limitations, and the RED-first test
evidence. Nothing in `ui/` or `build_theme_matrix.py` calls this yet.
"""
from .debias import (  # noqa: F401
    MIN_PRIOR_N,
    correct_prior,
    estimate_prior_from_logprobs,
    flip_rate,
    shift_marginalize,
)

__all__ = [
    "shift_marginalize",
    "correct_prior",
    "estimate_prior_from_logprobs",
    "flip_rate",
    "MIN_PRIOR_N",
]
