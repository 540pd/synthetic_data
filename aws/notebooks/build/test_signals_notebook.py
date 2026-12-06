"""Run the signals notebook against a fake S3 holding the curated domain tables and the harmonized Google Trends extract;
compare the 2 curated market tables and the 7 signal tables with the repo's reference build."""
import io, json, shutil, sys, tempfile, types
from pathlib import Path

REPO = Path(sys.argv[1]).resolve()
NB = Path(sys.argv[2]).resolve()
fake = Path(tempfile.mkdtemp()) / "bucket"
C = REPO / "data" / "curated"
for dom in ("customer", "commerce", "engagement"):
    for f in sorted((C / dom).glob("*.csv")):
        p = fake / "test" / "curated" / dom / f.name
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(f, p)
GT = "intelligence/market_intelligence/google_trends/search_trends"
p = fake / "test" / "harmonized" / GT / "google_trends_20261124_1.csv"      # the raw -> harmonized notebook's output name
p.parent.mkdir(parents=True, exist_ok=True)
shutil.copy(REPO / "data" / "harmonized" / GT / "google_trends.csv", p)
SP = "intelligence/social_intelligence/sprinklr/social_listening"
p = fake / "test" / "harmonized" / SP / "social_interactions_20261124_1.csv"
p.parent.mkdir(parents=True, exist_ok=True)
shutil.copy(REPO / "data" / "harmonized" / SP / "social_interactions.csv", p)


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

# built by a repo script, not by this notebook: build_curated_benefit.py
NOT_NOTEBOOK = {"customer_benefit_monthly"}
ok, n = True, 0
for ref in sorted((C / "signals").glob("*.csv")) + sorted((C / "intelligence").rglob("*.csv")):
    if ref.stem in NOT_NOTEBOOK:
        continue
    got = fake / "test" / "curated" / ref.relative_to(C)
    same = got.exists() and got.read_bytes() == ref.read_bytes()
    ok &= same
    n += 1
    print("SAME " if same else "DIFF ", ref.stem)
print(f"ALL {n} IDENTICAL" if ok else "MISMATCH")
sys.exit(0 if ok else 1)
