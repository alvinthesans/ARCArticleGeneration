import ast
from pathlib import Path, PureWindowsPath

PROJECT_ROOT = Path(__file__).resolve().parent

OLD_ROOT = PureWindowsPath(
    r"D:\ProgramData\ARCArticleGeneration"
)

DRY_RUN = True

EXCLUDED_DIRS = {
    ".venv", "venv", ".git",
    "__pycache__", "site-packages",
    "build", "dist"
}

def migrate_file(file: Path):
    source = file.read_text(encoding="utf-8")
    tree = ast.parse(source)

    # AST column offsets are UTF-8 byte offsets.
    data = source.encode("utf-8")
    lines = data.splitlines(keepends=True)

    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))

    replacements = []

    # Exclude docstrings and formatted strings.
    excluded_nodes = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            excluded_nodes.update(ast.walk(node))

        if isinstance(node, (
            ast.Module, ast.ClassDef,
            ast.FunctionDef, ast.AsyncFunctionDef
        )):
            if node.body:
                first = node.body[0]
                if isinstance(first, ast.Expr):
                    if isinstance(first.value, ast.Constant):
                        if isinstance(first.value.value, str):
                            excluded_nodes.add(first.value)

    for node in ast.walk(tree):
        if node in excluded_nodes:
            continue

        if not isinstance(node, ast.Constant):
            continue

        if not isinstance(node.value, str):
            continue

        path = PureWindowsPath(node.value)

        if not path.is_absolute():
            continue

        try:
            relative = path.relative_to(OLD_ROOT)
        except ValueError:
            continue

        relative = relative.as_posix()

        replacement = (
            "str(ROOT_DIR)"
            if relative == "."
            else f"str(ROOT_DIR / {relative!r})"
        )

        start = offsets[node.lineno - 1] + node.col_offset
        end = offsets[node.end_lineno - 1] + node.end_col_offset

        replacements.append(
            (start, end, replacement.encode("utf-8"))
        )

        print(f"  {node.value} -> {replacement}")

    if not replacements:
        return

    # Check whether ROOT_DIR is already imported.
    has_import = any(
        isinstance(node, ast.ImportFrom)
        and node.module == "paths"
        and node.level == 0
        and any(
            alias.name == "ROOT_DIR"
            and alias.asname in (None, "ROOT_DIR")
            for alias in node.names
        )
        for node in tree.body
    )

    if not has_import:
        insert_line = 0

        # Preserve leading comments, shebang and encoding.
        if tree.body:
            first = tree.body[0]
            decorators = getattr(first, "decorator_list", [])
            insert_line = min(
                [first.lineno] +
                [d.lineno for d in decorators]
            ) - 1

        # Preserve module docstring and future imports.
        for index, node in enumerate(tree.body):
            if index == 0 and isinstance(node, ast.Expr):
                if isinstance(node.value, ast.Constant):
                    if isinstance(node.value.value, str):
                        insert_line = node.end_lineno
                        continue

            if (
                isinstance(node, ast.ImportFrom)
                and node.module == "__future__"
            ):
                insert_line = node.end_lineno
                continue

            break

        pos = offsets[insert_line]

        replacements.append((
            pos,
            pos,
            b"from paths import ROOT_DIR\n"
        ))

    # Apply replacements backwards to preserve offsets.
    for start, end, replacement in sorted(
        replacements, reverse=True
    ):
        data = data[:start] + replacement + data[end:]

    updated = data.decode("utf-8")

    # Validate Python syntax before saving.
    compile(updated, str(file), "exec")

    if not DRY_RUN:
        file.write_text(updated, encoding="utf-8")

    print(f"{'[PREVIEW]' if DRY_RUN else '[UPDATED]'} {file}")


for file in PROJECT_ROOT.rglob("*.py"):
    if any(part in EXCLUDED_DIRS for part in file.parts):
        continue

    if file in {
        PROJECT_ROOT / "paths.py",
        Path(__file__).resolve()
    }:
        continue

    try:
        migrate_file(file)
    except Exception as error:
        print(f"[ERROR] {file}: {error}")