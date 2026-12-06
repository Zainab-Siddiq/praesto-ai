"""Unit tests for the Resource Agent (deterministic inventory comparison)."""

from app.agents.resource_agent import ResourceAgent

FIRE_INVENTORY = [
    {"id": 1, "name": "Drinking Water", "category": "water", "available_quantity": 100},
    {"id": 5, "name": "Portable Fire Extinguisher", "category": "fire", "available_quantity": 20},
]


def test_fire_matches_fire_resource():
    rec = ResourceAgent().run("fire", 2, FIRE_INVENTORY)
    assert rec.inventory_available is True
    assert rec.requires_approval is True
    top = rec.requirements[0]
    assert top.resource_id == 5
    assert top.required == 2
    assert top.available == 20
    assert top.shortage == 0


def test_shortage_is_calculated():
    inv = [{"id": 1, "name": "Water", "category": "water", "available_quantity": 4}]
    rec = ResourceAgent().run("flood", 6, inv)
    top = rec.requirements[0]
    assert top.resource_id == 1
    assert top.required == 6
    assert top.available == 4
    assert top.shortage == 2


def test_no_inventory_is_not_fabricated():
    rec = ResourceAgent().run("fire", 2, [])
    assert rec.inventory_available is False
    assert rec.requirements == []


def test_unknown_category_falls_back_to_first_stocked():
    rec = ResourceAgent().run(None, None, FIRE_INVENTORY)
    assert len(rec.requirements) == 1
    assert rec.requirements[0].required == 1  # default when count unknown
