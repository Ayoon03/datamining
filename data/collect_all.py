"""Run the four collectors sequentially. Re-run the identical command to resume."""
import argparse
import json
from collection_common import Context, ROOT, now


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=["all", "chembl", "ctd", "aop", "pubchem"], default="all")
    parser.add_argument("--retry-failed", action="store_true", help="Retry terminal failures; completed data remain skipped")
    args = parser.parse_args()
    import collect_chembl
    import collect_ctd
    import collect_aop
    import collect_pubchem
    ctx = Context(args.retry_failed)
    results = []
    try:
        for name, module in [("chembl", collect_chembl), ("ctd", collect_ctd), ("aop", collect_aop), ("pubchem", collect_pubchem)]:
            if args.stage not in ("all", name):
                continue
            print(f"=== {now()} START {name} ===", flush=True)
            results.append(module.run(ctx))
        (ROOT / "data/collection/collection_run.json").write_text(json.dumps({"finished": now(), "stages": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    finally:
        ctx.close()


if __name__ == "__main__":
    main()
