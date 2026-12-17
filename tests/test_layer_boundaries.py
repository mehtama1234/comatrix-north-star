"""ADR-0001 verification: strict 6-layer downward-only AST package boundaries."""

from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from check_layer_boundaries import check_boundaries  # noqa: E402


def test_six_layer_ast_boundaries() -> None:
    violations = check_boundaries(REPO_ROOT)
    assert violations == [], f"Layer boundary violations detected: {violations}"
