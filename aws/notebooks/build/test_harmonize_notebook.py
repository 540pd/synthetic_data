"""Run the notebook's cells 2-4 against a fake S3 (local folder) laid out like the user's bucket; compare to data/harmonized."""
import json, shutil, sys, tempfile, types
from pathlib import Path

REPO = Path(sys.argv[1]).resolve()
NB = Path(sys.argv[2]).resolve()
fake = Path(tempfile.mkdtemp()) / "bucket"

S = REPO / "data" / "raw"
layout = {   # user's S3 layout (from their listing) + the product file they still need to add
    "commercial/commerce/salesforce/order_items/salesforce_order_item_20261124_1.csv": "commercial/commerce/salesforce/order_management/salesforce_order_item_20261124_1.csv",
    "commercial/commerce/salesforce/order_management/salesforce_order_20261124_1.csv": "commercial/commerce/salesforce/order_management/salesforce_order_20261124_1.csv",
    "commercial/commerce/salesforce/product_catalog/salesforce_product_20261124_1.csv": "commercial/commerce/salesforce/product_catalog/salesforce_product_20261124_1.csv",
    "commercial/commerce/salesforce/product_catalog/product_claim_20261124_1.csv": "commercial/commerce/salesforce/product_catalog/product_claim_20261124_1.csv",
    "intelligence/social_intelligence/sprinklr/social_listening/social_interactions_20261124_1.csv": "intelligence/social_intelligence/sprinklr/social_listening/social_interactions_20261124_1.csv",
    "consumer/consumer_care/pega/service_operations/pega_data_261124_1.csv": "consumer/consumer_care/pega/service_operations/pega_data_261124_1.csv",
    "consumer/digital_engagement/web_analytics/web_behavior/clickstream_events_20261124_1.ndjson": "consumer/digital_engagement/web_analytics/web_behavior/clickstream_events_20261124_1.ndjson",
    "consumer/user_management/salesforce/contact_directory/contact_261124_1.csv": "consumer/user_management/salesforce/user_directory/contact_261124_1.csv",
    "consumer/user_management/salesforce/user_directory/salesforce_user_261124_1.json": "consumer/user_management/salesforce/user_directory/salesforce_user_261124_1.json",
    "intelligence/market_intelligence/google_trends/search_trends/google_trends_20261124_1.csv": "intelligence/market_intelligence/google_trends/search_trends/google_trends_20261124_1.csv",
}
for dst, src in layout.items():
    p = fake / "test" / "raw" / dst
    p.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(S / src, p)


class FakeS3:
    def get_paginator(self, _):
        class P:
            def paginate(self, Bucket, Prefix):
                yield {"Contents": [{"Key": p.relative_to(fake).as_posix()} for p in sorted(fake.rglob("*"))
                                    if p.is_file() and p.relative_to(fake).as_posix().startswith(Prefix)]}
        return P()

    def get_object(self, Bucket, Key):
        import io
        return {"Body": io.BytesIO((fake / Key).read_bytes())}

    def put_object(self, Bucket, Key, Body):
        (fake / Key).parent.mkdir(parents=True, exist_ok=True)
        (fake / Key).write_bytes(Body)

    def download_file(self, Bucket, Key, Filename):
        shutil.copy(fake / Key, Filename)

    def upload_file(self, Filename, Bucket, Key):
        (fake / Key).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(Filename, fake / Key)


sys.modules["boto3"] = types.SimpleNamespace(client=lambda _: FakeS3())
cells = [c for c in json.loads(NB.read_text(encoding="utf-8"))["cells"] if c["cell_type"] == "code"]
g = {}
for c in cells[1:-1]:                      # everything except the %magics and the spark check
    src = "".join(c["source"]).replace('Path("/tmp/cdf_work")', f'Path(r"{fake.parent / "work"}")')
    exec(compile(src, "cell", "exec"), g)

ref = REPO / "data" / "harmonized"
pairs = {
    "commercial/commerce/salesforce/order_items/salesforce_order_item_20261124_1.csv": "commercial/commerce/salesforce/order_management/salesforce_order_item.csv",
    "commercial/commerce/salesforce/order_management/salesforce_order_20261124_1.csv": "commercial/commerce/salesforce/order_management/salesforce_order.csv",
    "commercial/commerce/salesforce/product_catalog/salesforce_product_20261124_1.csv": "commercial/commerce/salesforce/product_catalog/salesforce_product.csv",
    "commercial/commerce/salesforce/product_catalog/product_claim_20261124_1.csv": "commercial/commerce/salesforce/product_catalog/product_claim.csv",
    "consumer/digital_engagement/web_analytics/web_behavior/clickstream_events_20261124_1.csv": "consumer/digital_engagement/web_analytics/web_behavior/clickstream_events.csv",
    "consumer/user_management/salesforce/contact_directory/contact_261124_1.csv": "consumer/user_management/salesforce/user_directory/contact.csv",
    "consumer/user_management/salesforce/user_directory/salesforce_user_261124_1.csv": "consumer/user_management/salesforce/user_directory/salesforce_user.csv",
    "consumer/consumer_care/pega/service_operations/pega_data_261124_1.csv": "consumer/consumer_care/pega/service_operations/pega_service_request.csv",
    "intelligence/market_intelligence/google_trends/search_trends/google_trends_20261124_1.csv": "intelligence/market_intelligence/google_trends/search_trends/google_trends.csv",
    "intelligence/social_intelligence/sprinklr/social_listening/social_interactions_20261124_1.csv": "intelligence/social_intelligence/sprinklr/social_listening/social_interactions.csv",
}
ok = True
for got, want in pairs.items():
    same = (fake / "test" / "harmonized" / got).read_bytes() == (ref / want).read_bytes()
    ok &= same
    print("SAME " if same else "DIFF ", got)
print("ALL IDENTICAL" if ok else "MISMATCH")
sys.exit(0 if ok else 1)
