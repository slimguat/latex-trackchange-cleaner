r"""Strip custom LaTeX track-change macros.

Transforms the body of a LaTeX document (after ``\begin{document}``) by:
- ``\added{...}`` -> keep the content
- ``\deleted{...}`` / ``\deletedmath{...}`` -> remove entirely
- ``\replaced{new}{old}`` -> keep only the first argument

Usage:
    python trackchange_reducer.py path/to/main.tex -o path/to/main_final.tex -v 1

Defaults to ``main.tex`` in the current directory and writes ``main_final.tex``
alongside the input file when ``-o`` is omitted. Refuses to overwrite an
existing output file. Verbosity:
- ``0`` (default): silent
- ``1``: show red "before" and green "after" for every change
- ``2``: like 1, plus notes on malformed macros that are left untouched
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, Tuple

# Macros to handle and how many braced arguments they take
MACROS = {
    "\\added": ("keep", 1),
    "\\deleted": ("drop", 1),
    "\\deletedmath": ("drop", 1),
    "\\replaced": ("keep_first", 2),
}

RED = "\033[31m"
GREEN = "\033[32m"
RESET = "\033[0m"


def parse_braced(text: str, start: int) -> Tuple[str, int]:
    """Return (content, next_index) for a braced group starting at ``start``.

    ``start`` must point to the opening ``{``. Handles nested braces.
    Raises ``ValueError`` if braces are unbalanced.
    """
    if start >= len(text) or text[start] != "{":
        raise ValueError(f"Expected '{{' at position {start}")

    depth = 0
    content: list[str] = []
    i = start
    while i < len(text):
        ch = text[i]
        if ch == "{":
            depth += 1
            if depth > 1:
                content.append(ch)
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return "".join(content), i + 1
            content.append(ch)
        else:
            content.append(ch)
        i += 1

    raise ValueError("Unbalanced braces in input")


def _preview(snippet: str, limit: int = 120) -> str:
    """Return a single-line preview with newlines escaped and length capped."""
    flat = snippet.replace("\n", "\\n")
    if len(flat) > limit:
        return flat[: limit - 3] + "..."
    return flat


def transform_body(body: str, verbose: int = 0, stats: Dict[str, int] | None = None) -> str:
    """Apply macro stripping on the LaTeX body text.

    ``stats`` is an optional dict that will be populated with counts per action.
    """
    out: list[str] = []
    i = 0
    n = len(body)
    if stats is None:
        stats = {}

    def log_change(old: str, new: str) -> None:
        stats["changes"] = stats.get("changes", 0) + 1
        if verbose == 0:
            return
        before = _preview(old)
        after = _preview(new)
        print(f"{RED}{before}{RESET} -> {GREEN}{after}{RESET}")

    while i < n:
        ch = body[i]
        if ch == "\\":
            # Read macro name (letters only)
            j = i + 1
            while j < n and body[j].isalpha():
                j += 1
            macro = body[i:j]
            action_arity = MACROS.get(macro)
            if action_arity is None:
                out.append(ch)
                i += 1
                continue

            stats_key = macro.lstrip("\\")
            stats[stats_key] = stats.get(stats_key, 0) + 1

            action, arity = action_arity
            k = j
            while k < n and body[k].isspace():
                k += 1

            # First argument must start with '{'
            if k >= n or body[k] != "{":
                if verbose == 2:
                    snippet = _preview(body[i: min(n, i + 60)])
                    print(
                        f"{RED}Malformed {macro}{RESET}: missing opening '{{' after macro; left untouched: {snippet}")
                out.append(ch)
                i += 1
                continue

            try:
                arg1, next_pos = parse_braced(body, k)
            except ValueError:
                if verbose == 2:
                    snippet = _preview(body[i: min(n, i + 60)])
                    print(
                        f"{RED}Malformed {macro}{RESET}: unbalanced braces; left untouched: {snippet}")
                out.append(ch)
                i += 1
                continue

            original_start = i

            if arity == 1:
                original = body[original_start:next_pos]
                if action == "keep":
                    arg1_clean = transform_body(
                        arg1, verbose=verbose, stats=stats)
                    log_change(original, arg1_clean)
                    out.append(arg1_clean)
                else:  # drop
                    log_change(original, "")
                i = next_pos
                continue

            # Arity 2 (\replaced)
            k2 = next_pos
            while k2 < n and body[k2].isspace():
                k2 += 1
            if k2 >= n or body[k2] != "{":
                if verbose == 2:
                    snippet = _preview(body[i: min(n, i + 60)])
                    print(
                        f"{RED}Malformed {macro}{RESET}: missing second argument; left untouched: {snippet}")
                out.append(ch)
                i += 1
                continue
            try:
                arg2, end_pos = parse_braced(body, k2)
            except ValueError:
                if verbose == 2:
                    snippet = _preview(body[i: min(n, i + 60)])
                    print(
                        f"{RED}Malformed {macro}{RESET}: unbalanced braces in second arg; left untouched: {snippet}")
                out.append(ch)
                i += 1
                continue

            original = body[original_start:end_pos]
            arg1_clean = transform_body(arg1, verbose=verbose, stats=stats)
            if action == "keep_first":
                log_change(original, arg1_clean)
                out.append(arg1_clean)
            else:
                log_change(original, arg1_clean)
                out.append(arg1_clean)
            i = end_pos
            continue

        # Default: copy character
        out.append(ch)
        i += 1

    return "".join(out)


def process(text: str, verbose: int = 0, stats: Dict[str, int] | None = None) -> str:
    """Strip track-change macros only inside the document environment."""
    marker = "\\begin{document}"
    idx = text.find(marker)
    if idx == -1:
        return transform_body(text, verbose=verbose, stats=stats)

    prefix = text[: idx + len(marker)]
    body = text[idx + len(marker):]
    return prefix + transform_body(body, verbose=verbose, stats=stats)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Strip LaTeX track-change macros")
    parser.add_argument("input", nargs="?",
                        default="main.tex", help="input .tex file")
    parser.add_argument(
        "-o",
        "--output",
        help="output file (default: <input>_final.tex)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        type=int,
        choices=[0, 1, 2],
        default=0,
        help="verbosity: 0 silent, 1 show replacements, 2 plus malformed macro warnings",
    )
    args = parser.parse_args()

    in_path = Path(args.input)
    if args.output:
        out_path = Path(args.output)
    else:
        out_path = in_path.with_name(f"{in_path.stem}_final.tex")

    if out_path.exists():
        print(
            f"Error: output file already exists: {out_path}", file=sys.stderr)
        sys.exit(1)

    text = in_path.read_text(encoding="utf-8")
    stats: Dict[str, int] = {}
    cleaned = process(text, verbose=args.verbose, stats=stats)
    out_path.write_text(cleaned, encoding="utf-8")
    if args.verbose:
        total = stats.get("changes", 0)
        print(f"Total changes applied: {total}")
        breakdown_keys = ["added", "deleted", "deletedmath", "replaced"]
        parts = [f"{k}={stats.get(k, 0)}" for k in breakdown_keys]
        print("Breakdown: " + ", ".join(parts))
    print(f"Wrote cleaned file to {out_path}")


if __name__ == "__main__":
    main()
