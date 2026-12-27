from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

from .models import CandidateResult


@dataclass(frozen=True)
class MinimizedWitness:
    token_ids: tuple[int, ...]
    candidate: str
    result: CandidateResult
    original_token_count: int

    @property
    def removed_tokens(self) -> int:
        return self.original_token_count - len(self.token_ids)


def _split_chunks(items: list[int], parts: int) -> list[list[int]]:
    if not items:
        return []
    parts = max(1, min(parts, len(items)))
    size, remainder = divmod(len(items), parts)
    chunks: list[list[int]] = []
    start = 0
    for index in range(parts):
        length = size + (1 if index < remainder else 0)
        if length:
            chunks.append(items[start : start + length])
        start += length
    return chunks


def minimize_tokens(
    token_ids: Sequence[int],
    predicate: Callable[[tuple[int, ...]], CandidateResult | None],
) -> tuple[tuple[int, ...], CandidateResult | None]:
    """Deterministic delta-debugging minimization over a token sequence.

    The predicate must return a CandidateResult only when the candidate is a
    witness (engine accepts and schema rejects); otherwise None.
    """
    current = [int(token) for token in token_ids]
    current_result = predicate(tuple(current))
    if current_result is None:
        return tuple(current), None

    parts = 2
    while len(current) >= 2:
        chunks = _split_chunks(current, parts)
        reduced = False
        start = 0
        for chunk in chunks:
            end = start + len(chunk)
            candidate = current[:start] + current[end:]
            start = end
            if not candidate:
                continue
            result = predicate(tuple(candidate))
            if result is not None:
                current = candidate
                current_result = result
                parts = max(1, parts - 1)
                reduced = True
                break
        if not reduced:
            if parts >= len(current):
                break
            parts = min(len(current), parts * 2)

    return tuple(current), current_result


def minimize_witness(
    token_ids: Sequence[int],
    predicate: Callable[[tuple[int, ...]], CandidateResult | None],
) -> MinimizedWitness | None:
    """Return a minimized witness, or None if the input is not a witness."""
    original = tuple(int(token) for token in token_ids)
    result = predicate(original)
    if result is None:
        return None
    minimized_ids, minimized_result = minimize_tokens(original, predicate)
    if minimized_result is None:
        return None
    return MinimizedWitness(
        token_ids=minimized_ids,
        candidate=minimized_result.candidate,
        result=minimized_result,
        original_token_count=len(original),
    )
