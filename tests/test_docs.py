from __future__ import annotations

import ast
import builtins
import re
import symtable
import textwrap
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON_BLOCK = re.compile(r"```python\n(.*?)```", re.DOTALL)


class DocumentationExampleTests(unittest.TestCase):
    def test_every_python_example_is_a_complete_mc_script(self) -> None:
        failures: list[str] = []

        for path in sorted((ROOT / "docs").rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            for number, source in enumerate(PYTHON_BLOCK.findall(text), start=1):
                label = f"{path.relative_to(ROOT)} Python block {number}"
                # Fences inside admonitions and content tabs are indented.
                source = textwrap.dedent(source)
                snippet = re.fullmatch(r'\s*--8<--\s+"([^"]+)"\s*', source)
                if snippet:
                    snippet_path = ROOT / snippet.group(1)
                    if not snippet_path.is_file():
                        failures.append(f"{label}: snippet file does not exist: {snippet.group(1)}")
                        continue
                    source = snippet_path.read_text(encoding="utf-8")
                try:
                    tree = ast.parse(source, filename=label)
                except SyntaxError as error:
                    failures.append(f"{label}: invalid Python: {error.msg}")
                    continue

                symbols = symtable.symtable(source, label, "exec")
                module_names = {
                    symbol.get_name()
                    for symbol in symbols.get_symbols()
                    if symbol.is_assigned() or symbol.is_imported() or symbol.is_namespace()
                }
                known_globals = module_names | set(dir(builtins)) | {"__name__"}

                def missing_globals(table: symtable.SymbolTable) -> set[str]:
                    missing = {
                        symbol.get_name()
                        for symbol in table.get_symbols()
                        if symbol.is_referenced()
                        and symbol.is_global()
                        and symbol.get_name() not in known_globals
                    }
                    for child in table.get_children():
                        missing.update(missing_globals(child))
                    return missing

                imports_easy = any(
                    isinstance(node, ast.ImportFrom)
                    and node.module == "minecraft_remote.easy"
                    and any(alias.name == "mc" and alias.asname is None for alias in node.names)
                    for node in tree.body
                )
                if imports_easy:
                    # Easy mode: a beginner script is plain top-level commands
                    # on the shared ``mc`` client, with no main() frame.
                    if not any(
                        isinstance(node, ast.Name) and node.id == "mc" and isinstance(node.ctx, ast.Load)
                        for node in ast.walk(tree)
                    ):
                        failures.append(f"{label}: use the mc client")
                    if any(
                        isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Name)
                        and node.func.id == "MinecraftRemote"
                        for node in ast.walk(tree)
                    ):
                        failures.append(f"{label}: easy mode already provides mc; do not create MinecraftRemote()")
                    unresolved = sorted(missing_globals(symbols))
                    if unresolved:
                        failures.append(f"{label}: undefined global name(s): {', '.join(unresolved)}")
                    continue

                imports_client = any(
                    isinstance(node, ast.ImportFrom)
                    and node.module == "minecraft_remote"
                    and any(alias.name == "MinecraftRemote" for alias in node.names)
                    for node in ast.walk(tree)
                )
                main_functions = [
                    node
                    for node in tree.body
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and node.name == "main"
                ]
                has_main = bool(main_functions)
                uses_mc_context = has_main and any(
                    isinstance(node, ast.withitem)
                    and isinstance(node.context_expr, ast.Call)
                    and isinstance(node.context_expr.func, ast.Name)
                    and node.context_expr.func.id == "MinecraftRemote"
                    and isinstance(node.optional_vars, ast.Name)
                    and node.optional_vars.id == "mc"
                    for node in ast.walk(main_functions[0])
                )
                import_guards = [
                    node
                    for node in tree.body
                    if isinstance(node, ast.If)
                    and isinstance(node.test, ast.Compare)
                    and isinstance(node.test.left, ast.Name)
                    and node.test.left.id == "__name__"
                ]
                has_import_guard = bool(import_guards) and any(
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == "main"
                    for node in ast.walk(import_guards[0])
                )
                if not imports_client:
                    failures.append(f"{label}: import MinecraftRemote from minecraft_remote")
                if not uses_mc_context:
                    failures.append(f"{label}: open MinecraftRemote() as mc")
                if not has_main:
                    failures.append(f"{label}: define a top-level main() function")
                elif any(
                    isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                    for node in ast.walk(main_functions[0])
                    if node is not main_functions[0]
                ):
                    failures.append(f"{label}: keep reusable functions and classes above main()")
                elif not any(
                    isinstance(node, ast.Name)
                    and node.id == "mc"
                    and isinstance(node.ctx, ast.Load)
                    for node in ast.walk(main_functions[0])
                ):
                    failures.append(f"{label}: use the mc client inside main()")
                if not has_import_guard:
                    failures.append(f"{label}: call main() behind an __name__ guard")
                unresolved = sorted(missing_globals(symbols))
                if unresolved:
                    failures.append(f"{label}: undefined global name(s): {', '.join(unresolved)}")
                allowed_top_level = (
                    ast.Import,
                    ast.ImportFrom,
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                    ast.ClassDef,
                    ast.Assign,
                    ast.AnnAssign,
                )
                unsafe_top_level = [
                    type(node).__name__
                    for node in tree.body
                    if not isinstance(node, allowed_top_level)
                    and node not in import_guards
                ]
                if unsafe_top_level:
                    failures.append(
                        f"{label}: importing runs top-level {', '.join(unsafe_top_level)}"
                    )

        self.assertFalse(failures, "\n" + "\n".join(failures))

    def test_every_terminal_box_holds_one_command(self) -> None:
        """One command per box: each box has its own copy button, and nobody pastes three lines at once."""

        shells = {"sh", "bash", "shell", "zsh", "console", "powershell", "ps1", "bat", "cmd"}
        failures: list[str] = []
        pages = sorted((ROOT / "docs").rglob("*.md")) + [ROOT / "README.md"]
        for path in pages:
            lines = path.read_text(encoding="utf-8").splitlines()
            index = 0
            while index < len(lines):
                opening = re.match(r"^\s*```(\w+)\s*$", lines[index])
                if not opening:
                    index += 1
                    continue
                end = index + 1
                while end < len(lines) and not re.match(r"^\s*```\s*$", lines[end]):
                    end += 1
                if opening.group(1) in shells:
                    commands = 0
                    continued = False
                    for line in lines[index + 1:end]:
                        if not line.strip():
                            continue
                        if not continued:
                            commands += 1
                        continued = line.rstrip().endswith(("\\", "`"))   # the command goes on in the next line
                    if commands > 1:
                        failures.append(
                            f"{path.relative_to(ROOT)}:{index + 1}: {commands} lines in one terminal box. "
                            "Give every command (and every comment) its own box or sentence."
                        )
                index = end + 1

        self.assertFalse(failures, "\n" + "\n".join(failures))


if __name__ == "__main__":
    unittest.main()
