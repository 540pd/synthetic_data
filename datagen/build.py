"""Build the raw sample from the profile specs.

    .venv/bin/python -m datagen.build            all specs in datagen/specs/
    .venv/bin/python -m datagen.build P01 P02    only these profiles

Every run regenerates the full extract of each source (one daily full extract per source), validates every file
against its raw contract, and prints per-user metrics against the spec constraints.
"""
from __future__ import annotations

import sys

from . import emit
from .model import load_config, load_profiles
from .raw_check import check_file
from .simulate import generate
from .realism import evaluate, report


def build(only: list[str] | None = None, quiet: bool = False):
    cfg = load_config()
    profiles = [p for p in load_profiles() if not only or p.profile_id in only]
    if not profiles:
        raise SystemExit(f"no profile specs match {only}")
    users = [generate(cfg, prof, no) for prof in profiles for no in range(1, prof.users.count + 1)]
    written = emit.write_all(cfg, users)
    problems = {}
    for dataset, (path, n) in written.items():
        folder, _ = emit.SOURCES[dataset]
        problems[dataset] = check_file(emit.RAW / folder / f"{dataset}.schema.json", path)
    if not quiet:
        print(f"extract {cfg.extract_date} (data through {cfg.data_through}); phases: "
              + ", ".join(f"{k} {v[0]}..{v[1]} = {cfg.months(k)[0][0]:%Y-%m}..{cfg.months(k)[-1][1]:%Y-%m-%d}" for k, v in cfg.phases.items()))
        for dataset, (path, n) in written.items():
            status = "contract ok" if not problems[dataset] else f"{len(problems[dataset])} contract issue(s): {problems[dataset][:3]}"
            print(f"  {dataset:22s} {n:5d} rows  {path.relative_to(emit.REPO)}  {status}")
        print("realism benchmarks (gate 3):")
        print(report(evaluate(cfg)))
        for u in users:
            m = u.metrics
            tag = " boundary" if u.is_boundary else ""
            print(f"  {u.profile.profile_id} user {u.no}{tag} (attempt {u.attempt}): "
                  + ", ".join(f"{k}={m.get(k)}" for k in u.profile.constraints_for(u.no)))
    return cfg, profiles, users, written, problems


if __name__ == "__main__":
    build(sys.argv[1:] or None)
