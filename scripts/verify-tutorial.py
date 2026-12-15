#!/usr/bin/env python3
"""
Automated verifier for all runnable `.pons` and `.infal` code blocks in `docs/tutorial/`.

Extracts every fenced code block tagged `pons` or `infal` (skipping `syntax-only`,
`skip-run`, or `expect-error` annotated fences), writes it to a temporary directory,
and executes:
  1. `infal check <file>` (static types, effects, taint, bounded symbolic proof)
  2. `infal test <file>`  (if `#测试` / `test ` / `#性质` / `property ` is present)
  3. `infal run <file>`   (executes top-level statements cleanly)

Exits 0 only if 100% of runnable tutorial examples pass!
"""

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

FENCE_RE = re.compile(
    r"^```(?P<lang>pons|infal)(?P<meta>[^\n]*)\r?\n(?P<body>.*?)^```",
    re.MULTILINE | re.DOTALL,
)


def find_infal_binary(repo_root: Path, explicit: str | None) -> Path:
    if explicit:
        p = Path(explicit).resolve()
        if not p.is_file():
            raise FileNotFoundError(f"Specified infal binary not found: {p}")
        return p
    candidates = [
        repo_root / "dist" / "windows-x86_64" / "infal.exe",
        repo_root / "target" / "release" / "infal.exe",
        repo_root / "target" / "debug" / "infal.exe",
        repo_root / "dist" / "linux-x86_64" / "infal",
        repo_root / "target" / "release" / "infal",
        repo_root / "target" / "debug" / "infal",
    ]
    for c in candidates:
        if c.is_file():
            return c
    raise FileNotFoundError(
        "Could not find `infal` binary. Build with `cargo build -p infal-cli --bin infal` or pass --infal."
    )


def run_cmd(cmd: list[str], cwd: Path) -> tuple[int, str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, out.strip()


def has_tests(lang: str, body: str) -> bool:
    if lang == "pons":
        return ("#测试" in body) or ("#性质" in body)
    return bool(re.search(r"^\s*(test|property)\s+", body, re.MULTILINE))


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify all runnable Infal tutorial examples.")
    parser.add_argument("--infal", default=None, help="Path to infal executable.")
    parser.add_argument(
        "--dir",
        default=None,
        help="Path to tutorial markdown directory (defaults to docs/tutorial).",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    tut_dir = Path(args.dir) if args.dir else (repo_root / "docs" / "tutorial")
    infal_bin = find_infal_binary(repo_root, args.infal)

    md_files = sorted(p for p in tut_dir.glob("*.md") if p.name != "README.md")
    if not md_files:
        print(f"No tutorial chapters found in {tut_dir}", file=sys.stderr)
        return 1

    print(f"Using infal binary: {infal_bin}")
    print(f"Scanning {len(md_files)} tutorial chapters in {tut_dir}...\n")

    total = 0
    skipped = 0
    passed = 0
    failures: list[str] = []

    with tempfile.TemporaryDirectory(prefix="infal_tutorial_verify_") as tmp:
        tmp_path = Path(tmp)
        for md in md_files:
            text = md.read_text(encoding="utf-8")
            for idx, m in enumerate(FENCE_RE.finditer(text), start=1):
                lang = m.group("lang")
                meta = m.group("meta").strip().lower()
                body = m.group("body")

                if any(tok in meta for tok in ("syntax-only", "skip-run", "no-run", "expect-error")):
                    skipped += 1
                    continue

                total += 1
                ext = ".pons" if lang == "pons" else ".infal"
                sample_dir = tmp_path / f"{md.stem}_blk{idx}"
                sample_dir.mkdir(parents=True, exist_ok=True)
                src_file = sample_dir / f"example{ext}"
                src_file.write_text(body, encoding="utf-8")

                label = f"{md.name}#{idx} ({lang})"
                rc_chk, out_chk = run_cmd([str(infal_bin), "check", str(src_file)], sample_dir)
                if rc_chk != 0:
                    failures.append(f"[FAIL check] {label}\n{out_chk}")
                    print(f"  FAIL  {label} (check)")
                    continue

                if has_tests(lang, body):
                    rc_tst, out_tst = run_cmd([str(infal_bin), "test", str(src_file)], sample_dir)
                    if rc_tst != 0:
                        failures.append(f"[FAIL test] {label}\n{out_tst}")
                        print(f"  FAIL  {label} (test)")
                        continue

                rc_run, out_run = run_cmd([str(infal_bin), "run", str(src_file)], sample_dir)
                if rc_run != 0:
                    failures.append(f"[FAIL run] {label}\n{out_run}")
                    print(f"  FAIL  {label} (run)")
                    continue

                passed += 1
                print(f"  PASS  {label} (check + {'test + ' if has_tests(lang, body) else ''}run)")

    print(
        f"\nSummary: {passed}/{total} runnable tutorial examples passed ({skipped} syntax-only skipped)."
    )
    if failures:
        print("\n--- FAILURE DETAILS ---")
        for f in failures:
            print(f)
            print("-" * 60)
        return 1
    if total == 0:
        print("Error: zero runnable tutorial examples were verified!", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
