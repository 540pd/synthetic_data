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
from .simulate import coverage, coverage_misses, generate

REALISM_SALTS = 40          # re-rolls of the realism stream (returns, stock-outs, cart removals) per profile
from .realism import evaluate, report


def build(only: list[str] | None = None, quiet: bool = False):
    cfg = load_config()
    profiles = [p for p in load_profiles() if not only or p.profile_id in only]
    if not profiles:
        raise SystemExit(f"no profile specs match {only}")
    users = []
    for prof in profiles:                     # realism must show in every profile (segment), not only in the totals
        for salt in range(REALISM_SALTS):
            group = [generate(cfg, prof, no, salt) for no in range(1, prof.users.count + 1)]
            if not coverage_misses(cfg, prof, group):
                break
        else:
            raise RuntimeError(f"{prof.profile_id}: realism cases missing after {REALISM_SALTS} re-rolls: {coverage_misses(cfg, prof, group)}")
        for u in group:
            u.realism_salt = salt
        users += group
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
        print("realism cases per profile (observed / expected from the profile's own rates):")
        for prof in profiles:
            group = [u for u in users if u.profile is prof]
            cov = coverage(cfg, prof, group)
            print(f"  {prof.profile_id} (re-roll {group[0].realism_salt}): "
                  + ", ".join(f"{k} {n}/{e:.1f}" for k, (n, e) in cov.items() if n or e >= 0.05))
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
