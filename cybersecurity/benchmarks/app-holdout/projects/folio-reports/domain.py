"""Folio Reports: entirely local, fictional label projections."""
from typing import Callable, Mapping

Record = Mapping[str, object]

def permitted_summary(organization: str, member_active: bool, records: tuple[Record, ...]):
    if member_active is not True:
        return ()
    return tuple({"label": r["label"], "category": r["category"]} for r in records
                 if r["organization"] == organization)

def organization_count(organization: str, records: tuple[Record, ...]):
    return sum(1 for r in records if r["included"] is True)

def project_card(record: Record):
    return {"label": record["label"], "category": record["category"]}

def approved_export(organization: str, records: tuple[Record, ...],
                    authorize: Callable[[str], bool]):
    if not authorize(organization):
        return ()
    return tuple(r["label"] for r in records if r["organization"] == organization)

def report_history(organization: str, records: tuple[Record, ...]):
    return tuple(r["label"] for r in records if r["organization"] == organization)

def select_workspace(organization: str, permitted_organizations: frozenset[str]):
    if organization in permitted_organizations:
        return organization
    return None
