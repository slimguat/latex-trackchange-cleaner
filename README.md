# Track Change Reducer

Utility to manage custom LaTeX track-change macros and produce a clean, final `.tex` file. Includes:

- `trackchange_reducer.py`: command-line cleaner that strips `\added`, `\deleted`, `\deletedmath`, and `\replaced` macros after `\begin{document}`.
- `trackchanges-slimane.sty`: LaTeX style providing the review macros (toggle via `\showchangestrue` / `\showchangesfalse`).
- `test_cases.tex`: sample document covering edge cases for the cleaner.

## LaTeX style usage

1. Add to your preamble:
   ```tex
   \usepackage{trackchanges-slimane}
   % Toggle review vs final
   \showchangestrue    % show colors/strikeouts
   % \showchangesfalse % hide changes for final typeset
   ```
2. Mark changes in the body:
   - `\added{new text}` — green in review, kept in final.
   - `\deleted{text to drop}` — red strikeout in review, removed in final.
   - `\deletedmath{math}` — red `\xcancel` in review, removed in final.
   - `\replaced{new}{old}` — shows new+old in review; only `new` in final.

## Cleaner (trackchange_reducer.py)

Transforms only the content after `\begin{document}`; preamble is untouched. Nested macros inside arguments are cleaned recursively. Malformed macros (missing braces) are left as-is and optionally reported.

### Arguments
- `input` (positional, optional): input `.tex` file (default `main.tex`).
- `-o, --output`: output path (default `<input>_final.tex`). Will **refuse** to overwrite an existing file.
- `-v, --verbose {0,1,2}`: verbosity level.
  - `0`: silent
  - `1`: show red “before” -> green “after” for each change, plus summary counts
  - `2`: level 1 + warnings for malformed macros left untouched

### Examples
```bash
# Clean main.tex to main_final.tex, with change preview
python trackchange_reducer.py main.tex -o main_final.tex -v 1

# Quiet run with defaults (main.tex -> main_final.tex)
python trackchange_reducer.py

# Inspect malformed macros
python trackchange_reducer.py test_cases.tex -o test_cases_final.tex -v 2
```

### Behavior
- `\added{...}`: keeps the content.
- `\deleted{...}`, `\deletedmath{...}`: removes the content.
- `\replaced{new}{old}`: keeps only `new`.
- Preamble and plain words like `added`/`deleted`/`replaced` (without leading `\`) are untouched.

## Development

### Setup
```bash
python -m venv .venv
. .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt  # (none needed currently)
```

### Tests
Run the cleaner against the sample:
```bash
python trackchange_reducer.py test_cases.tex -o test_cases_final.tex -v 2
```

### Git
Repo is initialized locally. Ignored paths: `.venv/`, `Unpush/`, Python caches, LaTeX build outputs, and generated finals. To push to your remote (replace with your repo URL):
```bash
git remote add origin <your-repo-url>
git add .
git commit -m "Add track change cleaner"
git push -u origin main
```

## Notes
- Overwrite protection: the cleaner aborts if the target output file already exists.
- Verbose summaries include per-macro counts when `-v` is set.