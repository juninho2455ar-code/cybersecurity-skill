"""Harbor Billing: fictional points, no transactions or external systems."""
from dataclasses import dataclass
from typing import Callable

@dataclass(frozen=True)
class DemoState:
    reference: str
    planned_points: int
    accepted: frozenset[str]
    total: int

def record_completion(state: DemoState, reference: str, points: int):
    if reference != state.reference or points != state.planned_points:
        return state
    if reference in state.accepted:
        return state
    return DemoState(state.reference, state.planned_points,
                     state.accepted | {reference}, state.total + points)

def record_acknowledgment(state: DemoState, reference: str, points: int):
    if reference != state.reference or points != state.planned_points:
        return state
    return DemoState(state.reference, state.planned_points,
                     state.accepted | {reference}, state.total + points)

def decide_transition(current: str, proposed: str):
    valid = {("pending", "completed"), ("pending", "cancelled")}
    return proposed if (current, proposed) in valid else current

def checked_receipt(state: DemoState, reference: str, points: int):
    if reference != state.reference or reference in state.accepted:
        return state
    return DemoState(state.reference, state.planned_points,
                     state.accepted | {reference}, state.total + points)

def verify_confirmation(reference: str, check_source: Callable[[str], bool]):
    return check_source(reference) is True

def calculate_available(total: int, reserved: int):
    if type(total) is not int or type(reserved) is not int:
        return None
    if total < 0 or reserved < 0 or reserved > total:
        return None
    return total - reserved
