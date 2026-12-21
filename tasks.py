"""Task runner. Same targets as the Makefile; works on Windows without `make`.

  python tasks.py schemas     regenerate schemas, gold YAML, edit cases, inherited prompt
  python tasks.py test        offline tests (no network)
  python tasks.py dryrun      call counts and $ per stage and vendor (full plan; --calibrate runs/pilot optional)
  python tasks.py pilot       live pilot run (needs keys) into runs/pilot
  python tasks.py full        live full run (needs keys, run AFTER the freeze-v1 tag) into runs/full
  python tasks.py score       score cached generations -> results/scores_generation.csv
  python tasks.py analyze     tables, headline, summary.md          (zero API calls)
  python tasks.py figures     figures from results/*.csv
  python tasks.py all         score + analyze + figures + manifest  (zero API calls)
  python tasks.py check       claims ledger + fresh-clone reproduction
  python tasks.py leakscan    leak scans (tools that are not installed are reported as SKIPPED, not as passed)
  python tasks.py bundle      zip results/, figures/, manifest, claims.md
Options: --run <id> (default full; `pilot` for pilot analysis), anything after is passed to the script.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable
SRC = ROOT / "src"


def sh(*args, cwd=ROOT, check=True, env=None):
    print("$", " ".join(str(a) for a in args))
    r = subprocess.run([str(a) for a in args], cwd=cwd, env=env)
    if check and r.returncode:
        sys.exit(r.returncode)
    return r.returncode


def py(script, *args, cwd=ROOT):
    return sh(PY, Path(cwd) / "src" / script, *args, cwd=cwd)    # scripts run from `cwd`'s own src, so a clone tests the clone


def run_dir(opts):
    return ROOT / "runs" / opts.get("run", "full")


def all_(opts, cwd=ROOT):
    rd = Path(cwd) / "runs" / opts.get("run", "full")
    py("post_freeze.py", rd, cwd=cwd)    # before analyze, so summary.md can include its tables
    py("analyze.py", rd, cwd=cwd)
    py("figures.py", cwd=cwd)
    py("manifest.py", rd, cwd=cwd)


def leakscan(opts):
    leak = ROOT / ".leakterms"
    status = {}

    def tool(name):
        return shutil.which(name) is not None

    if leak.exists():
        status["git grep leakterms"] = sh("git", "grep", "-n", "-i", "-f", ".leakterms", check=False) == 1
        p = subprocess.run("git log -p --all", cwd=ROOT, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
        terms = [t.strip().lower() for t in leak.read_text(encoding="utf-8").splitlines() if t.strip()]
        hits = [l for l in p.stdout.splitlines() if any(t in l.lower() for t in terms)]
        status["history leakterms"] = not hits
        if hits:
            print("HISTORY HITS:", len(hits))
    else:
        status["leakterms"] = "SKIPPED (.leakterms missing: create it, one term per line)"
    status["gitleaks"] = (sh("gitleaks", "detect", "--source", ".", "--log-opts=--all", check=False) == 0) \
        if tool("gitleaks") else "SKIPPED (gitleaks not installed)"
    imgs = subprocess.run(["git", "ls-files", "*.png", "*.jpg", "*.svg"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    if not imgs:
        status["image OCR"] = "ok (no images tracked)"
    elif tool("tesseract") and leak.exists():
        bad = 0
        for f in imgs:
            t = subprocess.run(["tesseract", f, "-"], cwd=ROOT, capture_output=True, text=True).stdout.lower()
            terms = [x.strip().lower() for x in leak.read_text(encoding="utf-8").splitlines() if x.strip()]
            bad += any(x in t for x in terms)
        status["image OCR"] = bad == 0
    else:
        status["image OCR"] = "SKIPPED (tesseract or .leakterms missing)"
    if imgs and tool("exiftool"):
        sh("exiftool", "-all=", "-overwrite_original", *imgs, check=False)
        status["exif stripped"] = True
    else:
        status["exif stripped"] = "ok (no images)" if not imgs else "SKIPPED (exiftool not installed)"
    authors = set(subprocess.run(["git", "log", "--all", "--format=%ae %ce"], cwd=ROOT, capture_output=True, text=True).stdout.split())
    status["git authors only rsandy94@gmail.com"] = authors <= {"rsandy94@gmail.com"}
    pat = re.compile(r"sk-[A-Za-z0-9]{10,}|sk-ant-")
    hits = []
    # only files that could be published: tracked files plus untracked-but-not-ignored ones (so the gitignored .env is excluded)
    listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    for rel in listed:
        p = ROOT / rel
        if p.is_file() and p.name != "tasks.py" and not rel.startswith("runs/"):
            try:
                if pat.search(p.read_text(encoding="utf-8", errors="ignore")):
                    hits.append(rel)
            except OSError:
                pass
    status["no API keys in files"] = not hits
    print("\nLEAK SCAN")
    for k, v in status.items():
        print(f"  {'PASS' if v is True else 'ok  ' if str(v).startswith('ok') else 'SKIP' if str(v).startswith('SKIP') else 'FAIL'}  {k}"
              + ("" if v is True or isinstance(v, bool) else f"  {v}"))
    if hits:
        print("  files with key-like strings:", hits)
    failed = [k for k, v in status.items() if v is False]
    sys.exit(1 if failed else 0)


def fresh_clone(opts):
    """Clone into a temp dir, copy in only runs/, run `all`, diff results/ against this working copy."""
    rid = opts.get("run", "full")
    with tempfile.TemporaryDirectory() as td:
        dst = Path(td) / "clone"
        sh("git", "clone", "-q", str(ROOT), str(dst))
        shutil.copytree(ROOT / "runs" / rid, dst / "runs" / rid, dirs_exist_ok=True)
        all_(opts, cwd=dst)
        diffs = []
        for f in sorted((ROOT / "results").rglob("*")):
            if f.is_file():
                g = dst / "results" / f.relative_to(ROOT / "results")
                if not g.exists() or f.read_bytes() != g.read_bytes():
                    diffs.append(str(f.relative_to(ROOT)))
        print("fresh-clone reproduction:", "IDENTICAL" if not diffs else f"DIFFERS: {diffs}")
        sys.exit(1 if diffs else 0)


def bundle(opts):
    out = ROOT / "results_bundle.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for d in ("results", "figures"):
            for f in sorted((ROOT / d).rglob("*")):
                if f.is_file():
                    z.write(f, f.relative_to(ROOT))
        z.write(ROOT / "claims.md", "claims.md")
    print("wrote", out)


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__); return
    target, rest = args[0], args[1:]
    opts = {}
    if "--run" in rest:
        i = rest.index("--run"); opts["run"] = rest[i + 1]; rest = rest[:i] + rest[i + 2:]
    if target == "schemas":
        for s in ("gen_schemas.py", "gold.py", "gen_edit_cases.py", "build_prompts.py"):
            py(s)
    elif target == "test":
        sh(PY, "-m", "pytest", "-q", "tests", *rest)
    elif target == "dryrun":
        py("run.py", "--run-id", "dry", "--dry-run", *rest)
    elif target == "pilot":
        py("run.py", "--run-id", "pilot", "--pilot", *rest)
    elif target == "full":
        py("run.py", "--run-id", "full", *rest)
    elif target == "score":
        py("score.py", run_dir(opts))
    elif target == "analyze":
        py("analyze.py", run_dir(opts))
    elif target == "figures":
        py("figures.py")
    elif target == "all":
        all_(opts)
    elif target == "check":
        py("check_claims.py")
        fresh_clone(opts)
    elif target == "leakscan":
        leakscan(opts)
    elif target == "bundle":
        bundle(opts)
    else:
        print(f"unknown target {target}\n{__doc__}")
        sys.exit(2)


if __name__ == "__main__":
    main()
