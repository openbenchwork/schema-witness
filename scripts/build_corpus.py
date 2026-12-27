#!/usr/bin/env python3
"""Build the deterministic 100-schema public corpus."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "corpus" / "schemas"


def _object(properties: dict[str, Any], required: list[str] | None = None) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": required if required is not None else list(properties),
        "additionalProperties": False,
    }


def base_schemas() -> dict[str, dict[str, Any]]:
    return {
        "order": _object(
            {
                "order_id": {"type": "string", "pattern": "^[A-Z0-9_-]+$", "minLength": 4},
                "customer_id": {"type": "string", "minLength": 3, "maxLength": 64},
                "items": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 10,
                    "items": _object(
                        {
                            "sku": {"type": "string", "pattern": "^[A-Z0-9_-]+$"},
                            "quantity": {"type": "integer", "minimum": 1, "maximum": 999},
                            "price": {"type": "number", "minimum": 0},
                        }
                    ),
                },
                "total": {"type": "number", "minimum": 0},
                "currency": {"type": "string", "enum": ["USD", "EUR", "GBP"]},
                "status": {"type": "string", "enum": ["pending", "paid", "shipped", "cancelled"]},
                "created_at": {"type": "string", "minLength": 10, "maxLength": 40},
            }
        ),
        "user": _object(
            {
                "id": {"type": "string", "pattern": "^[a-z0-9_]+$"},
                "username": {"type": "string", "pattern": "^[a-z0-9_]+$", "minLength": 3, "maxLength": 32},
                "display_name": {"type": "string", "minLength": 1, "maxLength": 80},
                "email": {"type": "string", "minLength": 3, "maxLength": 254},
                "role": {"type": "string", "enum": ["admin", "editor", "viewer"]},
                "active": {"type": "boolean"},
                "preferences": _object(
                    {
                        "theme": {"type": "string", "enum": ["light", "dark", "system"]},
                        "notifications": {"type": "boolean"},
                    },
                    required=["theme"],
                ),
            }
        ),
        "event": _object(
            {
                "event_id": {"type": "string", "pattern": "^[A-Z0-9_-]+$"},
                "type": {"type": "string", "enum": ["created", "updated", "deleted", "alert"]},
                "severity": {"type": "integer", "minimum": 1, "maximum": 5},
                "payload": {
                    "type": "object",
                    "properties": {
                        "source": {"type": "string", "minLength": 1, "maxLength": 64},
                        "count": {"type": "integer", "minimum": 0},
                    },
                    "required": ["source"],
                    "additionalProperties": False,
                },
                "occurred_at": {"type": "string", "minLength": 10, "maxLength": 40},
                "tags": {"type": "array", "items": {"type": "string"}, "maxItems": 10},
            }
        ),
        "invoice": _object(
            {
                "invoice_id": {"type": "string", "pattern": "^[A-Z0-9_-]+$", "minLength": 4},
                "customer": _object(
                    {
                        "name": {"type": "string", "minLength": 1, "maxLength": 120},
                        "country": {"type": "string", "enum": ["US", "GB", "DE", "FR", "JP"]},
                    }
                ),
                "line_items": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 20,
                    "items": _object(
                        {
                            "description": {"type": "string", "minLength": 1, "maxLength": 200},
                            "quantity": {"type": "integer", "minimum": 1},
                            "unit_price": {"type": "number", "minimum": 0},
                        }
                    ),
                },
                "subtotal": {"type": "number", "minimum": 0},
                "tax": {"type": "number", "minimum": 0},
                "total": {"type": "number", "minimum": 0},
                "paid": {"type": "boolean"},
                "currency": {"type": "string", "enum": ["USD", "EUR", "GBP", "JPY"]},
            }
        ),
        "ticket": _object(
            {
                "ticket_id": {"type": "string", "pattern": "^[A-Z0-9_-]+$"},
                "title": {"type": "string", "minLength": 3, "maxLength": 120},
                "priority": {"type": "string", "enum": ["low", "normal", "high", "urgent"]},
                "labels": {"type": "array", "items": {"type": "string"}, "maxItems": 10},
                "assignee": {"type": "string", "minLength": 1, "maxLength": 64},
                "created_at": {"type": "string", "minLength": 10, "maxLength": 40},
                "resolved": {"type": "boolean"},
            }
        ),
        "shipment": _object(
            {
                "tracking_number": {"type": "string", "pattern": "^[A-Z0-9_-]+$", "minLength": 6},
                "carrier": {"type": "string", "enum": ["ups", "fedex", "dhl", "usps"]},
                "weight_kg": {"type": "number", "minimum": 0, "maximum": 1000},
                "destination": {
                    "type": "object",
                    "properties": {
                        "city": {"type": "string", "minLength": 1, "maxLength": 100},
                        "country": {"type": "string", "minLength": 2, "maxLength": 2},
                        "postal_code": {"type": "string", "minLength": 3, "maxLength": 12},
                    },
                    "required": ["city", "country"],
                    "additionalProperties": False,
                },
                "delivered": {"type": "boolean"},
                "shipped_at": {"type": "string", "minLength": 10, "maxLength": 40},
            }
        ),
        "payment": _object(
            {
                "payment_id": {"type": "string", "pattern": "^[A-Z0-9_-]+$"},
                "amount": {"type": "number", "minimum": 0},
                "currency": {"type": "string", "enum": ["USD", "EUR", "GBP"]},
                "method": {"type": "string", "enum": ["card", "bank", "wallet"]},
                "status": {"type": "string", "enum": ["pending", "authorized", "captured", "refunded"]},
                "metadata": {
                    "type": "object",
                    "properties": {"source": {"type": "string", "minLength": 1, "maxLength": 64}},
                    "required": ["source"],
                    "additionalProperties": False,
                },
                "processed_at": {"type": "string", "minLength": 10, "maxLength": 40},
            }
        ),
        "product": _object(
            {
                "sku": {"type": "string", "pattern": "^[A-Z0-9_-]+$"},
                "name": {"type": "string", "minLength": 1, "maxLength": 200},
                "price": {"type": "number", "minimum": 0},
                "stock": {"type": "integer", "minimum": 0},
                "tags": {"type": "array", "items": {"type": "string"}, "maxItems": 20},
                "dimensions": {
                    "type": "object",
                    "properties": {
                        "width": {"type": "number", "minimum": 0},
                        "height": {"type": "number", "minimum": 0},
                        "depth": {"type": "number", "minimum": 0},
                    },
                    "required": ["width", "height", "depth"],
                    "additionalProperties": False,
                },
                "active": {"type": "boolean"},
            }
        ),
        "sensor": _object(
            {
                "device_id": {"type": "string", "pattern": "^[A-Z0-9_-]+$"},
                "recorded_at": {"type": "string", "minLength": 10, "maxLength": 40},
                "temperature": {"type": "number", "minimum": -50, "maximum": 100},
                "humidity": {"type": "number", "minimum": 0, "maximum": 100},
                "battery": {"type": "integer", "minimum": 0, "maximum": 100},
                "status": {"type": "string", "enum": ["ok", "warn", "error"]},
            }
        ),
        "job": _object(
            {
                "job_id": {"type": "string", "pattern": "^[A-Z0-9_-]+$"},
                "name": {"type": "string", "minLength": 1, "maxLength": 120},
                "status": {"type": "string", "enum": ["queued", "running", "done", "failed"]},
                "priority": {"type": "integer", "minimum": 1, "maximum": 10},
                "attempts": {"type": "integer", "minimum": 0, "maximum": 10},
                "payload": {"type": "object", "properties": {"input": {"type": "string", "maxLength": 500}}, "additionalProperties": False},
                "created_at": {"type": "string", "minLength": 10, "maxLength": 40},
            }
        ),
    }


def build() -> list[dict[str, Any]]:
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.json"):
        old.unlink()
    manifest: list[dict[str, Any]] = []
    counter = 1
    for category, base in base_schemas().items():
        for variant in range(10):
            schema = copy.deepcopy(base)
            schema["title"] = f"{category.title()} API schema v{variant + 1}"
            if variant % 2 == 0:
                schema["properties"]["note"] = {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 120 + variant * 10,
                }
            if variant % 3 == 0 and "note" in schema["properties"]:
                schema["required"] = list(schema["required"]) + ["note"]
            elif variant % 3 == 1:
                schema["required"] = list(schema["required"])[:-1]
            elif len(schema["required"]) > 2:
                schema["required"] = list(schema["required"])[:-2]
            # Vary a simple nested constraint without introducing unsupported keywords.
            for prop in schema["properties"].values():
                if isinstance(prop, dict) and "minLength" in prop and isinstance(prop["minLength"], int):
                    prop["minLength"] = max(1, prop["minLength"] + (variant % 3))
                    break
            filename = f"{counter:03d}_{category}_{variant + 1}.json"
            schema["$id"] = f"urn:schema-witness:corpus:{filename}"
            (OUT / filename).write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8")
            manifest.append({"file": filename, "category": category, "title": schema["title"]})
            counter += 1
    (ROOT / "corpus" / "manifest.json").write_text(
        json.dumps({"count": len(manifest), "schemas": manifest}, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest


if __name__ == "__main__":
    manifest = build()
    print(f"wrote {len(manifest)} schemas to {OUT}")
