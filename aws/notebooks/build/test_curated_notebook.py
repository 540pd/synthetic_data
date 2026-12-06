"""Run the curated notebook against a fake S3 holding the harmonized files as the harmonized notebook names them;
compare every curated table with the repo's data/curated reference build."""
import io, json, shutil, sys, tempfile, types
from pathlib import Path

REPO = Path(sys.argv[1]).resolve()
NB = Path(sys.argv[2]).resolve()
fake = Path(tempfile.mkdtemp()) / "bucket"
H = REPO / "data" / "harmonized"
layout = {   # S3 key under test/harmonized/ (as the harmonized notebook writes it) -> repo harmonized file
    "commercial/commerce/salesforce/order_items/salesforce_order_item_20261124_1.csv": "commercial/commerce/salesforce/order_management/salesforce_order_item.csv",
    "commercial/commerce/salesforce/order_management/salesforce_order_20261124_1.csv": "commercial/commerce/salesforce/order_management/salesforce_order.csv",
    "commercial/commerce/salesforce/product_catalog/salesforce_product_20261124_1.csv": "commercial/commerce/salesforce/product_catalog/salesforce_product.csv",
    "commercial/commerce/salesforce/product_catalog/product_claim_20261124_1.csv": "commercial/commerce/salesforce/product_catalog/product_claim.csv",
    "consumer/digital_engagement/web_analytics/web_behavior/clickstream_events_20261124_1.csv": "consumer/digital_engagement/web_analytics/web_behavior/clickstream_events.csv",
    "consumer/user_management/salesforce/contact_directory/contact_261124_1.csv": "consumer/user_management/salesforce/user_directory/contact.csv",
    "consumer/user_management/salesforce/user_directory/salesforce_user_261124_1.csv": "consumer/user_management/salesforce/user_directory/salesforce_user.csv",
    "consumer/consumer_care/pega/service_operations/pega_data_261124_1.csv": "consumer/consumer_care/pega/service_operations/pega_service_request.csv",
}
for dst, src in layout.items():
    p = fake / "test" / "harmonized" / dst
    p.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(H / src, p)
(fake / "test/harmonized/_reports").mkdir(parents=True)
(fake / "test/harmonized/_reports/harmonize_run_report_20261124.json").write_text("{}")


class FakeS3:
    def get_paginator(self, _):
        class P:
            def paginate(self, Bucket, Prefix):
                yield {"Contents": [{"Key": p.relative_to(fake).as_posix()} for p in sorted(fake.rglob("*"))
                                    if p.is_file() and p.relative_to(fake).as_posix().startswith(Prefix)]}
        return P()

    def get_object(self, Bucket, Key):
        return {"Body": io.BytesIO((fake / Key).read_bytes())}

    def put_object(self, Bucket, Key, Body):
        (fake / Key).parent.mkdir(parents=True, exist_ok=True)
        (fake / Key).write_bytes(Body)


sys.modules["boto3"] = types.SimpleNamespace(client=lambda _: FakeS3())
cells = [c for c in json.loads(NB.read_text(encoding="utf-8"))["cells"] if c["cell_type"] == "code"]
g = {}
for c in cells[1:-1]:
    exec(compile("".join(c["source"]), "cell", "exec"), g)

# built by repo scripts, not by this notebook: build_curated_benefit.py, build_curated_use_case_map.py
NOT_NOTEBOOK = {"commerce/product_benefit", "reference/benefit_lookup", "use_case/customer_use_case_map"}
ok, n = True, 0
for ref in sorted((REPO / "data" / "curated").glob("*/*.csv")):
    dom, ent = ref.parent.name, ref.stem
    if dom in ("signals",) or f"{dom}/{ent}" in NOT_NOTEBOOK:
        continue
    got = fake / "test" / "curated" / dom / f"{ent}.csv"
    same = got.exists() and got.read_bytes() == ref.read_bytes()
    ok &= same
    n += 1
    print("SAME " if same else "DIFF ", f"{dom}/{ent}")
print(f"ALL {n} IDENTICAL" if ok else "MISMATCH")
sys.exit(0 if ok else 1)
