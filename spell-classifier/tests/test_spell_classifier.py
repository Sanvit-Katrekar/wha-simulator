# tests/test_spell_classifier.py

from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO

import pytest
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from main import analyse_glyph  # adjust import


TEST_CASES = [
    {
        "file": "fire-example.png",
        "element": "fire",
        "signs": ["column"],
    },
    {
        "file": "fire-example-2.png",
        "element": "fire",
        "signs": ["column"],
    },
    {
        "file": "fire-example-3.png",
        "element": "fire",
        "signs": ["column"],
    },
    {
        "file": "fire-example-4.png",
        "element": "fire",
        "signs": ["column"],
    },
    {
        "file": "fire-example-5.png",
        "element": "fire",
        "signs": ["column"],
    },
    {
        "file": "fire-example-6.png",
        "element": "fire",
        "signs": ["column"],
    },
    {
        "file": "fire-example-7.png",
        "element": "fire",
        "signs": ["levitation"],
    },
    {
        "file": "water-example.png",
        "element": "water",
        "signs": ["levitation"],
    },
    {
        "file": "water-example-2.png",
        "element": "water",
        "signs": ["levitation"],
    },
    {
        "file": "water-example-3.png",
        "element": "water",
        "signs": ["levitation"],
    },
    {
        "file": "water-example-4.png",
        "element": "water",
        "signs": ["levitation"],
    },
    {
        "file": "water-example-5.png",
        "element": "water",
        "signs": ["levitation"],
    },
    {
        "file": "water-example-6.png",
        "element": "water",
        "signs": ["column"],
    },
    {
        "file": "water-example-7.png",
        "element": "water",
        "signs": ["column"],
    },
    {
        "file": "light-example.png",
        "element": "light",
        "signs": ["column"],
    },
    {
        "file": "light-example-2.png",
        "element": "light",
        "signs": ["column"],
    },
    {
        "file": "light-example-3.png",
        "element": "light",
        "signs": ["column"],
    },
    {
        "file": "light-example-4.png",
        "element": "light",
        "signs": ["column"],
    },
    {
        "file": "light-example-5.png",
        "element": "light",
        "signs": ["column"],
    },
    {
        "file": "light-example-6.png",
        "element": "light",
        "signs": ["column"],
    },
    {
        "file": "light-example-7.png",
        "element": "light",
        "signs": ["column"],
    },
    {
        "file": "light-example-8.png",
        "element": "light",
        "signs": ["column"],
    }
]


TEST_IMAGE_DIR = Path(r"C:\Users\katre_w6oyf13\Desktop\Atelier")


def run_classifier(image_path: Path):
    """
    Runs classifier while capturing all stdout.
    This includes:
      - SPOKE DEBUG
      - ROI DEBUG
      - any future print() diagnostics
    """

    stdout = StringIO()

    with open(image_path, "rb") as f:
        image_bytes = f.read()

    with redirect_stdout(stdout):
        result = analyse_glyph(image_bytes)

    return result, stdout.getvalue()


def format_failure(
    filename: str,
    expected_element: str,
    expected_signs: list[str],
    result,
    stdout: str,
):
    lines = [
        "",
        "=" * 80,
        f"FILE: {filename}",
        "=" * 80,
        "",
        f"EXPECTED ELEMENT : {expected_element}",
        f"ACTUAL ELEMENT   : {result.element}",
        "",
        f"EXPECTED SIGNS   : {sorted(expected_signs)}",
        f"ACTUAL SIGNS     : {sorted(result.signs)}",
        "",
        "--- CLASSIFIER DIAGNOSTICS ---",
    ]

    if result.diagnostics:
        lines.extend(result.diagnostics)
    else:
        lines.append("(none)")

    lines.extend(
        [
            "",
            "--- STDOUT DEBUG ---",
            stdout if stdout.strip() else "(no stdout)",
            "",
        ]
    )

    return "\n".join(lines)


@pytest.mark.parametrize("case", TEST_CASES, ids=lambda x: x["file"])
def test_spell_classifier(case):
    image_path = TEST_IMAGE_DIR / case["file"]

    assert image_path.exists(), f"Missing test image: {image_path}"

    result, stdout = run_classifier(image_path)

    failure_msg = format_failure(
        filename=case["file"],
        expected_element=case["element"],
        expected_signs=case["signs"],
        result=result,
        stdout=stdout,
    )

    assert result.element == case["element"], failure_msg
    assert sorted(result.signs) == sorted(case["signs"]), failure_msg
