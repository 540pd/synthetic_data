"""Harmonized columns curated does not read are kept on purpose (OD19): the harmonize spec says why, and harmonize reports fill rates."""
import json
from pathlib import Path

from datagen.catalog import REPO

SPECS = sorted((REPO / "data_model/mappings/cpg_demo/harmonized").glob("*/*.harmonize.json"))


def schema_of(spec):
    s = json.loads(spec.read_text(encoding="utf-8"))
    raw = Path(s["source_contract"]).parent.relative_to("data_model/data_schema/raw")
    return s, json.loads((REPO / "data_model/data_schema/harmonized" / raw / f"{s['dataset']}.schema.json").read_text(encoding="utf-8"))


def test_declared_roles_are_on_the_harmonized_schema():
    for spec in SPECS:
        s, schema = schema_of(spec)
        for role, grp in s.get("column_roles", {}).items():
            assert role in ("identity", "reserved") and grp["why"], (spec.name, role)
            for col in grp["columns"]:
                assert schema["properties"][col]["x-role"] == role, (s["dataset"], col)


def test_identity_columns_are_kept_for_every_person_source():
    want = {"pega_service_request": {"consumer_email", "consumer_phone", "consumer_first_name", "consumer_last_name", "consumer_address"},
            "contact": {"email", "phone", "master_record_id", "first_name", "last_name", "mailing_street", "mailing_postal_code"},
            "salesforce_order": {"bill_to_contact_id", "ship_to_contact_id", "shipping_street", "shipping_postal_code"}}
    for spec in SPECS:
        s, schema = schema_of(spec)
        if s["dataset"] in want:
            have = {c for c, p in schema["properties"].items() if p.get("x-role") == "identity"}
            assert want[s["dataset"]] <= have, (s["dataset"], want[s["dataset"]] - have)


def test_audit_role_marks_the_raw_value_next_to_a_mapped_column():
    _, schema = schema_of(REPO / "data_model/mappings/cpg_demo/harmonized/pega/service_request.harmonize.json")
    audit = {c for c, p in schema["properties"].items() if p.get("x-role") == "audit"}
    assert {"service_request_status", "reason_code", "resolution_type"} <= audit


def test_harmonize_reports_a_fill_rate_profile():
    report = json.loads((REPO / "data/harmonized/_run_report.json").read_text(encoding="utf-8"))
    for ent, t in report["tables"].items():
        assert t["fill_rate"] and all(0 <= v <= 1 for v in t["fill_rate"].values()), ent
        assert t["sparse_columns"] == [c for c, v in t["fill_rate"].items() if v < 0.05], ent
