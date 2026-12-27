# SPDX-License-Identifier: Apache-2.0
"""Score a chatter-tagger on handwritten sets, the way slopdam runs it (guard and message extraction).

    python hf/model/score_hand.py 8 9                       # the released model, at chatter.REVISION
    python hf/model/score_hand.py 8 9 --model out/v3-tagger # a local candidate

A line with an opener counts if the output equals `target`; a content line counts if it comes out
exactly as `reader`. Misses are printed so they can be read, not only counted.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))

from slopdam.chatter import MODEL, ChatterTagger  # noqa: E402


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("sets", nargs="+", help="set numbers, such as 8 9")
    p.add_argument("--model", default=MODEL, help="Hub repo or a folder relative to hf/model/")
    p.add_argument("--device", default="cpu")
    p.add_argument("--quiet", action="store_true", help="print only the totals")
    args = p.parse_args(argv)
    path = args.model if args.model == MODEL else str(HERE / args.model)
    tagger = ChatterTagger(path, device=args.device)
    result = {}
    for n in args.sets:
        rows = [json.loads(line) for line in open(HERE / f"handwritten{n}.jsonl", encoding="utf-8")]
        out = tagger([r["reader"] for r in rows])
        openers = [y == r["target"] for r, y in zip(rows, out) if r["chatter"]]
        content = [y == r["reader"] for r, y in zip(rows, out) if not r["chatter"]]
        for r, y in zip(rows, out):
            want = r["target"] if r["chatter"] else r["reader"]
            if y != want and not args.quiet:
                print(f"MISS {r['id']} {r['reader']!r}\n     -> {y!r}\n     want {want!r}")
        result[f"set {n}"] = {"openers removed": f"{sum(openers)} of {len(openers)}",
                              "content left alone": f"{sum(content)} of {len(content)}"}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
