"""Build the two context texts of the experiment.

Context A = the task prompt only.
Context B = the same task prompt + project structure + source code + development tests + data examples.

Run from the project root:  python experiment/build_contexts.py
Run it on the baseline commit (tag baseline-v1) so both contexts describe the same project version.
Evaluation tests are never read: only the listed folders are included.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "contexts"

SOURCE_GLOBS = ["src/aicapms/*.py"]
TEST_GLOBS = ["tests/dev/*.py"]
DATA_GLOBS = ["data/*.json"]
TREE_ROOTS = ["src", "tests/dev", "data"]


def files(globs):
    found = []
    for pattern in globs:
        found.extend(sorted(ROOT.glob(pattern)))
    return found


def block(path, language):
    rel = path.relative_to(ROOT).as_posix()
    text = path.read_text(encoding="utf-8").rstrip("\n")
    return f"### File: `{rel}`\n\n```{language}\n{text}\n```\n"


def tree():
    lines = ["aicapms/", "├── pytest.ini", "├── README.md"]
    entries = []
    for top in TREE_ROOTS:
        base = ROOT / top
        for p in sorted(base.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
                entries.append(p.relative_to(ROOT).as_posix())
    lines.extend(f"├── {e}" for e in entries)
    return "\n".join(lines)


def main():
    task = (Path(__file__).resolve().parent / "task_prompt.md").read_text(encoding="utf-8")
    OUT.mkdir(exist_ok=True)

    (OUT / "context_A.md").write_text(task, encoding="utf-8")

    parts = [task, "\n---\n",
             "# Existing project\n",
             "The function will be part of the existing project below. The structure, the source code of the "
             "existing components, the development tests and examples of the data formats are provided. "
             "Your answer must still be only the content of `src/aicapms/evaluate.py` in one Python code block.\n",
             "## Project structure\n\n```\n" + tree() + "\n```\n",
             "## Source code of the existing components\n"]
    parts += [block(p, "python") for p in files(SOURCE_GLOBS)]
    parts += ["## Development tests\n"]
    parts += [block(p, "python") for p in files(TEST_GLOBS)]
    parts += ["## Examples of the data formats (registries)\n"]
    parts += [block(p, "json") for p in files(DATA_GLOBS)]
    text_b = "\n".join(parts)

    forbidden = [p for p in ROOT.rglob("*") if "eval_private" in p.parts or p.name.startswith("test_evaluate_eval")]
    if forbidden or "test_evaluate_eval" in text_b:
        sys.exit("Evaluation tests found inside the project folder. Move them out before building the contexts.")
    (OUT / "context_B.md").write_text(text_b, encoding="utf-8")

    print(f"context_A.md: {len(task)} characters")
    print(f"context_B.md: {len(text_b)} characters")


if __name__ == "__main__":
    main()
