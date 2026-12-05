"""readanydoc command line.

    readanydoc parse invoice.pdf [--mode engine|model-only] [--model claude-haiku-5-5] [--markdown]
    readanydoc extract invoice.pdf --schema schema.json [--instructions "..."]
    readanydoc serve [--port 8000]
    readanydoc cleanup
    readanydoc bench list | run <set> [--systems a,b] [--limit N] | mine <folder> --schema s.json
    readanydoc evals init <name> --docs <folder> --truth <file> | run <name> | view <name> | list
"""

from __future__ import annotations

import argparse
import json
import sys


def _model_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--mode", default="engine", choices=["engine", "model-only"])
    p.add_argument("--model", default="claude-haiku-5-5", help="page-reading model (default: %(default)s)")
    p.add_argument("--effort", default="high", help="the model's effort level (default: %(default)s)")
    p.add_argument("--model-options", type=json.loads, metavar="JSON", help="further request fields for the model")
    p.add_argument("--handwriting-model", default="claude-sonnet-5-5",
                   help="reader for handwritten pages in engine mode; 'none' reads them like other pages")
    p.add_argument("--pages", help="comma-separated 1-based page numbers")
    p.add_argument("--read-figures", action="store_true",
                   help="read every figure in full (flowchart connections, chart values); one more model call per figure")


def _common(args: argparse.Namespace) -> dict:
    return {"mode": args.mode, "model": args.model, "effort": args.effort, "model_options": args.model_options,
            "handwriting_model": None if args.handwriting_model.lower() == "none" else args.handwriting_model,
            "pages": [int(p) for p in args.pages.split(",")] if args.pages else None,
            **({"read_figures": True} if getattr(args, "read_figures", False) else {})}


def _warn(warnings: list[str]) -> None:
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)


def _parse(args: argparse.Namespace) -> int:
    if args.profile:  # a registered profile by name (development configurations, see research/)
        return _parse_profile(args)
    from .library import parse
    result = parse(args.input, citations=args.citations, **_common(args))
    _warn(result.warnings)
    if args.markdown:
        sys.stdout.write(result.markdown + "\n")
    else:
        json.dump(result.raw, sys.stdout, indent=2, ensure_ascii=False)
        sys.stdout.write("\n")
    print(f"{result.pages} pages, {result.usage.calls} model calls, "
          f"${result.usage.cost_usd if result.usage.cost_usd is not None else '?'}, {result.usage.seconds} s",
          file=sys.stderr)
    from .star import maybe_ask
    maybe_ask()
    return 0


def _parse_profile(args: argparse.Namespace) -> int:
    from .pipeline import Pipeline
    from .profiles import get_profile
    from .serialize import to_parse_response
    cfg = get_profile(args.profile)
    cfg.parse.return_citations = args.citations
    if args.pages:
        cfg.parse.page_range = [int(p) for p in args.pages.split(",")]
    doc = Pipeline(cfg).run(args.input)
    _warn([f"{n.stage}: {n.message}" for n in doc.notes if n.level in ("warning", "error")])
    json.dump(to_parse_response(doc), sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


def _fill(v):
    if v is None:
        return "choices"
    if v == []:
        return True
    if v == ["none"]:
        return False
    return v


def _extract(args: argparse.Namespace) -> int:
    from .library import extract
    with open(args.schema) as f:
        schema = json.load(f)
    instructions = args.instructions
    if instructions and instructions.startswith("@"):  # long rubrics live in a file: --instructions @rules.md
        with open(instructions[1:], encoding="utf-8") as f:
            instructions = f.read()
    alts = args.alternatives
    alts = True if alts == [] else (alts or False)
    result = extract(args.input, schema, instructions=instructions, citations=not args.no_citations,
                     extract_model=args.extract_model, review=args.review, alternatives=alts,
                     derived_values=not args.printed_only, fill_required=_fill(args.fill_required),
                     left_out_warnings=not args.no_left_out_warnings, **_common(args))
    _warn(result.warnings)
    out = {"data": result.data, "citations": {k: [c.model_dump() for c in v] for k, v in result.citations.items()},
           **({"review": result.review} if args.review else {}),
           **({"alternatives": result.alternatives} if alts else {}), "usage": result.usage.model_dump()}
    json.dump(out, sys.stdout, indent=2, ensure_ascii=False, default=str)
    sys.stdout.write("\n")
    from .star import maybe_ask
    maybe_ask()
    return 0


def _cleanup(args: argparse.Namespace) -> int:
    """Same pass the server's janitor runs every READANYDOC_JANITOR_SECONDS; safe while a server is running."""
    from .api.config import ServerSettings
    from .store import Database, FileStore, JobStore, cleanup
    s = ServerSettings()
    db = Database(s.data_dir / "readanydoc.sqlite3")
    rep = cleanup.clean(FileStore(db, s.data_dir / "files"), JobStore(db, s.data_dir / "jobs"), data_dir=s.data_dir,
                        cache_root=s.cache_dir, scratch_ttl=s.cache_ttl, reused_ttl=s.reused_cache_ttl,
                        max_data_bytes=s.max_data_bytes, max_cache_bytes=s.max_cache_bytes, min_age=s.clean_min_age)
    db.close()
    if args.json:
        print(json.dumps(rep.as_dict()))
    else:
        print(f"freed {rep.bytes_freed / 1e6:.1f} MB: {rep.jobs_expired} expired jobs, {rep.files_expired} expired "
              f"files, {rep.orphans_removed} orphan folders, {rep.jobs_evicted} jobs and {rep.files_evicted} files "
              f"over the storage limit, {rep.cache_files_removed} cache entries; data folder "
              f"{rep.data_bytes / 1e6:.1f} MB, caches {rep.cache_bytes / 1e6:.1f} MB")
        for n in rep.notes:
            print("note:", n)
    return 0


def _mcp(args) -> int:
    from .mcp_server import main as run
    run()
    return 0


def _evals(args: argparse.Namespace) -> int:
    from . import evals
    cmd = args.evals_cmd
    if cmd == "list":
        mine = evals.list_datasets()
        if args.json:
            print(json.dumps({"yours": [{"name": d.name, "examples": len(d.examples()), "pending": len(d.pending()),
                                         "folder": str(d.folder)} for d in mine], "public": evals.public_sets()}, indent=1))
            return 0
        print(f"Your eval sets ({evals.root()}):")
        for d in mine:
            print(f"  {d.name:24} {len(d.examples()):5} examples  {len(d.pending()):4} waiting for feedback")
        if not mine:
            print("  none yet: readanydoc evals init <name> --docs <folder> --truth <file>")
        print("\nPublic eval sets (downloaded on first use, pinned revisions):")
        for r in evals.public_sets():
            print(f"  {r['id']:24} {r['documents']:5} docs  {r['document_type']:28} {r['licence']}")
        return 0
    if cmd == "pull":
        n = evals.pull(args.name, args.limit)
        print(f"{args.name}: {n} documents ready in the cache")
        return 0
    if cmd == "init":
        fields = json.loads(open(args.fields).read()) if args.fields else None
        r = evals.init(args.name, args.docs, args.truth, schema=args.schema, fields=fields,
                       instructions=args.instructions, id_column=args.id_column, copy=args.copy)
        ds = r["dataset"]
        print(f"{ds.name}: {r['examples']} examples in {ds.folder}")
        for col, f in r["fields"].items():
            print(f"  {col:28} -> {f}")
        for col in r["unmapped_columns"]:
            print(f"  {col:28} -> (not mapped: set it under fields: in {ds.folder / 'evals.yaml'} and run init again)")
        if r["truth_without_document"]:
            print(f"  {len(r['truth_without_document'])} rows without a document, e.g. {r['truth_without_document'][:3]}")
        if r["documents_without_truth"]:
            print(f"  {len(r['documents_without_truth'])} documents without true values, e.g. {r['documents_without_truth'][:3]}")
        return 0
    if cmd == "add":
        ds = evals.get_dataset(args.name)
        exp = args.expected
        expected = json.loads(open(exp[1:]).read() if exp.startswith("@") else exp)
        ex = ds.add_example(args.doc, expected, copy=args.copy, id=args.id)
        print(f"{ds.name}: added {ex['id']} ({len(ds.examples())} examples)")
        return 0
    if cmd == "pending":
        for d in ([evals.get_dataset(args.name)] if args.name else evals.list_datasets()):
            for r in d.pending():
                print(f"{d.name:24} {r['id']}  {r['time']}  {r.get('name') or ''}")
        return 0
    if cmd == "feedback":
        exp = args.expected
        expected = json.loads(open(exp[1:]).read() if exp.startswith("@") else exp) if exp else None
        ex = evals.add_feedback(args.id, expected, correct=True if args.correct else (False if args.drop else None),
                                eval_set=args.name)
        print(f"added example {ex['id']}" if ex else "dropped")
        return 0
    if cmd == "view":
        rep = evals.latest_report(args.name)
        if not rep:
            print(f"no run of {args.name!r} yet: readanydoc evals run {args.name}")
            return 1
        print(rep)
        if not args.no_open:
            import webbrowser
            webbrowser.open(rep.resolve().as_uri())
        return 0
    # run
    specs = [x.strip() for x in args.system.split(",") if x.strip()] if args.system else None
    if getattr(args, "replay", None):
        import os
        os.environ["READANYDOC_REPLAY_DIR"] = os.path.abspath(args.replay)
    plan = evals.prepare(args.name, specs, args.outputs, args.limit, args.out)
    est = plan["estimate"]
    live = [n for n, usd in est["estimated_usd"].items() if usd > 0 and n not in plan["not_ready"]]
    print(f"{plan['title']}: {est['documents']} documents, {est['pages']} pages")
    for name, usd in est["estimated_usd"].items():
        why = plan["not_ready"].get(name)
        print(f"  {name:28} " + (f"about ${usd:.2f}" if usd else "no model call") + (f"   SKIPPED: {why}" if why else ""))
    if live and not args.yes:
        if not sys.stdin.isatty():
            print("Not run: add --yes to confirm the cost when there is no terminal to ask.")
            return 2
        if input("Run it? [y/N] ").strip().lower() not in ("y", "yes"):
            return 1
    try:
        summary = evals.run_prepared(plan, budget_usd=args.budget, workers=args.workers)
    except RuntimeError as err:  # no system can run (a key is not set)
        print(f"Not run: {err}")
        return 2
    print()
    for name, r in summary["systems"].items():
        if r.get("recall") is None:
            print(f"{name:28} no scored documents (failed {r.get('failed', 0)})")
            continue
        print(f"{name:28} values found {100 * r['recall']:.1f}%  right {100 * (r.get('precision') or 0):.1f}%  "
              f"documents all right {100 * (r.get('exact_documents') or 0):.0f}%  failed {r.get('failed', 0)}"
              + (f"  cost/doc ${r['cost_per_document_usd']:.4f}" if r.get("cost_per_document_usd") else ""))
    wrong = evals.failures(summary["out"])
    for w in wrong[:args.show]:
        print(f"  {w['system']}: {w['example']}: {w['field']} expected {w['expected']!r}, got {w['got']!r}")
    if len(wrong) > args.show:
        print(f"  ... {len(wrong) - args.show} more wrong values in the report")
    print(f"\nReport: {summary['report']}")
    if args.fail_under is not None and (summary.get("score") is None or 100 * summary["score"] < args.fail_under):
        print(f"FAILED: values found {100 * (summary.get('score') or 0):.1f}% is under --fail-under {args.fail_under}")
        return 1
    return 0


def _bench(args: argparse.Namespace) -> int:
    from . import bench
    if args.bench_cmd == "list":
        rows = bench.sets()
        if args.json:
            print(json.dumps(rows, indent=1))
            return 0
        for r in rows:
            print(f"{r['id']:20} {r['documents']:4} docs  {r['document_type']:28} {r['licence']}")
            print(f"{'':20} {r['what_it_tests']}")
        print("\nSystems: " + ", ".join(bench.systems.NAMES) + "   (your own keys: ANTHROPIC_API_KEY, REDUCTO_API_KEY)")
        return 0
    if args.bench_cmd == "rescore":
        summary = bench.rescore(args.out)
        for name, r in summary["systems"].items():
            print(f"{name:28} values found {100 * (r.get('recall') or 0):.1f}%  right {100 * (r.get('precision') or 0):.1f}%")
        print(f"Report: {summary['report']}")
        return 0
    specs = [s.strip() for s in args.systems.split(",") if s.strip()] if args.systems else None
    if getattr(args, "replay_only", False) and not args.replay:
        print("--replay-only needs --replay DIR (the recorded calls)")
        return 2
    if getattr(args, "replay", None):
        import os
        os.environ["READANYDOC_REPLAY_DIR"] = os.path.abspath(args.replay)
        if args.replay_only:
            os.environ["READANYDOC_REPLAY_ONLY"] = "1"
            args.budget = None  # nothing can be spent; reported costs are the recorded calls' costs
    if args.bench_cmd == "run":
        plan = bench.prepare(args.set, specs, args.limit, args.out)
    else:
        instr = args.instructions
        if instr and instr.startswith("@"):
            instr = open(instr[1:]).read()
        plan = bench.prepare(None, specs, args.limit, args.out, folder=args.folder, schema=args.schema,
                             answers=args.answers, instructions=instr)
    est = plan["estimate"]
    print(f"{plan['title']}: {est['documents']} documents, {est['pages']} pages")
    for name, usd in est["estimated_usd"].items():
        why = plan["not_ready"].get(name)
        print(f"  {name:28} about ${usd:.2f}" + (f"   SKIPPED: {why}" if why else ""))
    print(f"  ({est['note']})")
    if plan["info"]:
        print(f"Licence: {plan['info']['licence']}")
    if not args.yes:
        if not sys.stdin.isatty():
            print("Not run: add --yes to confirm the cost when there is no terminal to ask.")
            return 2
        if input("Run it? [y/N] ").strip().lower() not in ("y", "yes"):
            return 1

    def done(system: str, case: str, rec: dict) -> None:
        sc = rec.get("score")
        print(f"  {system:28} {case[:40]:40} " + (f"{100 * sc['recall']:5.1f}%" if sc else "     ") +
              f"  ${rec.get('cost_usd') or 0:.4f}  {rec.get('seconds')} s" + (f"  ERROR {rec['error'][:80]}" if rec.get("error") else ""),
              flush=True)
    summary = bench.run_prepared(plan, budget_usd=args.budget, workers=args.workers, fresh=args.fresh, on_done=done)
    print()
    for name, r in summary["systems"].items():
        rec = "" if r.get("recall") is None else f"values found {100 * r['recall']:.1f}%  right {100 * (r.get('precision') or 0):.1f}%  "
        if r.get("schema_valid") is not None:
            rec += f"schema valid {100 * r['schema_valid']:.0f}%  "
        print(f"{name:28} {rec}cost/doc ${r.get('cost_per_document_usd') or 0:.4f}  median {r.get('median_seconds')} s  "
              f"failed {r.get('failed', 0)}")
        cc = r.get("confidence_check")
        if cc and cc.get("high_right") is not None and cc.get("low_right") is not None:
            print(f"{'':28} confidence: high {100 * cc['high_right']:.1f}% right ({cc['high_values']}), "
                  f"low {100 * cc['low_right']:.1f}% right ({cc['low_values']})")
    if getattr(args, "replay", None):
        from . import replay
        print(f"replay: {replay.STATS['hits']} calls answered from {args.replay}, {replay.STATS['live']} sent to the API"
              " (costs above include recorded calls; real spend is in live.jsonl)")
    if summary.get("stopped_by_budget"):
        print("Stopped early: the budget was reached.")
    print(f"\nReport: {summary['report']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="readanydoc", description="Parse and extract documents with vision models.",
                                 epilog="Docs: https://readanydoc.com/docs/  Questions: "
                                        "https://github.com/arpitpatel25/ReadAnyDoc/discussions")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("parse", help="parse a document; prints Reducto-shaped JSON (or Markdown)")
    p.add_argument("input", help="a PDF, image, Office or text file")
    _model_args(p)
    p.add_argument("--citations", action="store_true", help="word and cell positions in the result")
    p.add_argument("--markdown", action="store_true", help="print the document as Markdown instead of JSON")
    p.add_argument("--profile", help=argparse.SUPPRESS)
    p.set_defaults(fn=_parse)

    x = sub.add_parser("extract", help="extract fields described by a JSON Schema; prints values and citations")
    x.add_argument("input")
    x.add_argument("--schema", required=True, help="path to a JSON Schema file")
    x.add_argument("--instructions", help="system prompt for the extraction model, or @file to read it from a file")
    x.add_argument("--extract-model", help="model that fills the schema (default: --model)")
    x.add_argument("--no-citations", action="store_true")
    x.add_argument("--review", action="store_true",
                   help="also list values to check (not printed as returned, ambiguous dates, crossed out, lists "
                        "shorter than their table); found by code, no extra model call")
    x.add_argument("--no-left-out-warnings", action="store_true",
                   help="do not warn about printed values the output left out (on by default; code only)")
    x.add_argument("--alternatives", nargs="*", metavar="FIELD",
                   help="also return other values the document gives for a field (a special term, an amendment); "
                        "for every field, or only the fields named")
    x.add_argument("--fill-required", nargs="*", metavar="FIELD",
                   help="always give a value to required fields: alone, every required field (numbers and text "
                        "too: the model may guess, and each guess is flagged in --review); with FIELDs, only those; "
                        "'none' for no field. Default: required yes/no and enum fields only")
    x.add_argument("--printed-only", action="store_true",
                   help="only values printed in the document: never one worked out or assumed")
    _model_args(x)
    x.set_defaults(fn=_extract)

    s = sub.add_parser("serve", help="run the HTTP API (Reducto-compatible)")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8000)
    s.set_defaults(fn=lambda a: __import__("readanydoc.api.__main__", fromlist=["serve"]).serve(a.host, a.port))

    c = sub.add_parser("cleanup", help="one clean-up pass over the server's data folder and working caches")
    c.add_argument("--json", action="store_true", help="print the report as JSON")
    c.set_defaults(fn=_cleanup)

    m = sub.add_parser("mcp", help="run as an MCP server (stdio) for Claude, Cursor and other agents")
    m.set_defaults(fn=_mcp)

    b = sub.add_parser("bench", help="test ReadAnyDoc against other systems on public test sets or your own documents")
    bs = b.add_subparsers(dest="bench_cmd", required=True)
    bl = bs.add_parser("list", help="the test sets and systems")
    bl.add_argument("--json", action="store_true")
    for name, hlp in (("run", "run a public test set"), ("mine", "run your own documents")):
        q = bs.add_parser(name, help=hlp)
        if name == "run":
            q.add_argument("set", help="a test set id (readanydoc bench list)")
        else:
            q.add_argument("folder", help="a folder of documents")
            q.add_argument("--schema", required=True, help="a JSON Schema file for every document")
            q.add_argument("--answers", help="a folder of answer keys, <file stem>.json (optional)")
            q.add_argument("--instructions", help="instructions for every system, or @file")
        q.add_argument("--systems", help="comma-separated: readanydoc, readanydoc-one-stage, readanydoc-model-only, "
                                         "plain:<model>, reducto (default: readanydoc,plain:claude-haiku-5-5)")
        q.add_argument("--limit", type=int, help="number of documents (default: the set's sample size)")
        q.add_argument("--budget", type=float, help="stop starting new documents once this many dollars are spent")
        q.add_argument("--workers", type=int, default=4)
        q.add_argument("--out", help="results folder (default: ./readanydoc-bench/<set>-<time>)")
        q.add_argument("--fresh", action="store_true", help="run documents again even if results exist")
        q.add_argument("--yes", action="store_true", help="do not ask before spending")
        q.add_argument("--replay", metavar="DIR", help="record every model call in DIR and answer repeats from it: "
                                                       "re-test a code change and pay only for calls that changed")
        q.add_argument("--replay-only", action="store_true", help="with --replay: refuse calls not recorded "
                                                                  "(a run that cannot spend anything)")
    rs = bs.add_parser("rescore", help="score a finished run again and rewrite its report (no model call)")
    rs.add_argument("out", help="the results folder of a run")
    b.set_defaults(fn=_bench)

    e = sub.add_parser("evals", help="eval sets from your own documents and records (and public ones), scored by code")
    es = e.add_subparsers(dest="evals_cmd", required=True)
    q = es.add_parser("list", help="your eval sets and the public ones")
    q.add_argument("--json", action="store_true")
    q = es.add_parser("init", help="build an eval set from a folder of documents and their true values")
    q.add_argument("name")
    q.add_argument("--docs", required=True, help="a folder of documents")
    q.add_argument("--truth", required=True, help="the true values: a CSV, JSON or JSONL file (one row per document, "
                                                  "named in a 'file' column), or a folder of <file stem>.json")
    q.add_argument("--schema", help="a JSON Schema file (default: written from the truth's columns)")
    q.add_argument("--fields", help="a JSON file mapping truth columns to schema fields (default: drafted by name)")
    q.add_argument("--id-column", help="the truth column that names the document (default: file, filename, ...)")
    q.add_argument("--instructions", help="instructions for every system")
    q.add_argument("--copy", action="store_true", help="copy the documents into the eval set")
    q = es.add_parser("run", help="run an eval set (yours or a public one) and score it")
    q.add_argument("name")
    q.add_argument("--system", help="comma-separated systems (default: readanydoc; see readanydoc bench list)")
    q.add_argument("--outputs", help="a folder of saved results from any parser, <example id>.json, to score "
                                     "(no model call)")
    q.add_argument("--limit", type=int)
    q.add_argument("--budget", type=float, help="stop starting new documents once this many dollars are spent")
    q.add_argument("--workers", type=int, default=4)
    q.add_argument("--out", help="results folder (default: <eval set>/runs/<time>)")
    q.add_argument("--yes", action="store_true", help="do not ask before spending")
    q.add_argument("--fail-under", type=float, metavar="PCT", help="exit 1 when values found is under this percent (CI)")
    q.add_argument("--show", type=int, default=10, help="wrong values to print (default 10)")
    q.add_argument("--replay", metavar="DIR", help="record model calls in DIR and answer repeats from it")
    q = es.add_parser("view", help="open the report of the latest run")
    q.add_argument("name")
    q.add_argument("--no-open", action="store_true", help="print the path only")
    q = es.add_parser("add", help="add one document and its true values")
    q.add_argument("name")
    q.add_argument("--doc", required=True)
    q.add_argument("--expected", required=True, help="the true values as JSON, or @file.json")
    q.add_argument("--id")
    q.add_argument("--copy", action="store_true")
    q = es.add_parser("pending", help="captured extractions waiting for feedback")
    q.add_argument("name", nargs="?")
    q = es.add_parser("feedback", help="give the true values for a captured extraction")
    q.add_argument("id", help="the extraction's id (result.id)")
    q.add_argument("--expected", help="the true values you checked, as JSON or @file.json")
    q.add_argument("--correct", action="store_true", help="the whole output was checked and is right")
    q.add_argument("--drop", action="store_true", help="discard the captured extraction")
    q.add_argument("--name", help="the eval set (default: found by id)")
    q = es.add_parser("pull", help="download a public eval set into the cache")
    q.add_argument("name")
    q.add_argument("--limit", type=int)
    e.set_defaults(fn=_evals)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
