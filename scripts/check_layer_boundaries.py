"""AST-enforced 6-layer downward-only package boundary check (ADR-0001)."""

from __future__ import annotations

import ast
from pathlib import Path
import sys

PACKAGE_TIERS: dict[str, int] = {
    "comatrix_contracts": 0,
    "comatrix_kernel": 1,
    "comatrix_engine": 2,
    "comatrix_physics": 3,
    "comatrix_silicon": 4,
    "comatrix_portal": 5,
    "comatrix_mcp": 5,
}


def check_boundaries(repo_root: Path) -> list[str]:
    packages_dir = repo_root / "packages"
    violations: list[str] = []

    for pkg_name, pkg_tier in PACKAGE_TIERS.items():
        pkg_path = packages_dir / pkg_name
        if not pkg_path.exists():
            violations.append(f"Missing package directory: {pkg_path}")
            continue

        for py_file in sorted(pkg_path.rglob("*.py")):
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                imported: list[str] = []
                if isinstance(node, ast.Import):
                    imported = [alias.name.split(".")[0] for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    imported = [node.module.split(".")[0]]

                for target in imported:
                    if target in PACKAGE_TIERS:
                        target_tier = PACKAGE_TIERS[target]
                        if target != pkg_name and target_tier >= pkg_tier:
                            rel = py_file.relative_to(repo_root).as_posix()
                            violations.append(
                                f"{rel}:{node.lineno}: {pkg_name} (Tier {pkg_tier}) "
                                f"cannot import {target} (Tier {target_tier})"
                            )
    return violations


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    violations = check_boundaries(repo_root)
    if violations:
        print("LAYER BOUNDARY VIOLATIONS:")
        for v in violations:
            print(f"  - {v}")
        return 1
    print(f"OK: All {len(PACKAGE_TIERS)} packages satisfy strict 6-layer downward-only DAG.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
