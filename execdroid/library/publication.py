"""Local AEP publication helpers. Static validation never imports generated code."""
import ast
import keyword
import os
import tempfile
from pathlib import Path

from execdroid.core.aep import AEP
from execdroid.core.parameter import ParameterType


def validate_name(name: str) -> None:
    if not isinstance(name, str) or not name.isidentifier() or keyword.iskeyword(name):
        raise ValueError(f"Invalid AEP or parameter name: {name!r}")


class _YieldFinder(ast.NodeVisitor):
    def __init__(self):
        self.found = False

    def visit_Yield(self, node):
        self.found = True

    visit_YieldFrom = visit_Yield

    def visit_FunctionDef(self, node):
        pass  # A nested generator does not make its enclosing function one.

    visit_AsyncFunctionDef = visit_FunctionDef
    visit_ClassDef = visit_FunctionDef
    visit_Lambda = visit_FunctionDef


def validate_candidate(aep: AEP, code: str) -> None:
    validate_name(aep.name)
    names = []
    for param in aep.parameters:
        validate_name(param.name)
        names.append(param.name)
        declared = param.param_type.value if isinstance(param.param_type, ParameterType) else param.param_type
        param._parse_type(declared)
    if len(names) != len(set(names)):
        raise ValueError("Duplicate parameter names")
    tree = ast.parse(code, filename=f"{aep.name}.py")
    compile(tree, f"{aep.name}.py", "exec")
    functions = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                 and n.name == aep.name]
    if len(functions) != 1 or not isinstance(functions[0], ast.FunctionDef):
        raise ValueError("AEP must define one matching synchronous function")
    function = functions[0]
    args = function.args
    actual = [arg.arg for arg in args.args + args.kwonlyargs]
    if args.posonlyargs or args.vararg or args.kwarg or set(actual) != set(names):
        raise ValueError("Generator signature does not match AEP parameters")
    finder = _YieldFinder()
    for statement in function.body:
        finder.visit(statement)
    if not finder.found:
        raise ValueError("AEP function must be a generator")


def replace_bytes(path: Path, data: bytes) -> None:
    """Replace one file atomically, with the temporary file on the same filesystem."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)
