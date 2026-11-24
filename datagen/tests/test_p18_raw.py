"""P18 Anonymous Explorer - raw layer acceptance tests (gate 2): browsers with history but no account."""
import csv
import json
from collections import defaultdict

from datagen.build import build


def test_anonymous_browsers_leave_no_account_and_never_log_in():
    _, _, _, written, problems = build(["P18"], quiet=True)
    assert {k: v for k, v in problems.items() if v} == {}
    assert not list(csv.DictReader(written["contact"][0].open(encoding="utf-8")))
    assert not list(csv.DictReader(written["salesforce_order"][0].open(encoding="utf-8")))
    browsers = defaultdict(list)
    for line in written["clickstream_events"][0].read_text().splitlines():
        e = json.loads(line)
        assert e["userId"] is None and not e["userProperties"], e["eventId"]
        browsers[e["gaClientId"]].append(e)
    assert len(browsers) == 10
    assert all(len({e["visitId"] for e in ev}) >= 6 for ev in browsers.values())   # repeat visits across the months
