#!/usr/bin/env python3
"""C source obfuscator built on pycparser.

Provides both a high-level API for programmatic use and a CLI for standalone
invocation. Used by transform_bucket_b.py to replace regex-based identifier
renaming with robust AST-based obfuscation.

API usage:
    from interleavesynth.obfuscator import obfuscate_source, deobfuscate_source

    code, rename_map = obfuscate_source(source_text, input_path)
    restored = deobfuscate_source(obfuscated_text, input_path, rename_map)

CLI usage:
    python -m interleavesynth.obfuscator obfuscate input.c -o output/
    python -m interleavesynth.obfuscator deobfuscate input.c map.json -o output/
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

import pycparser
from pycparser import c_ast, c_generator

# C primitive type keywords that should never be renamed
C_PRIMITIVES = frozenset({
    "int", "char", "void", "float", "double", "long", "short",
    "unsigned", "signed", "_Bool", "_Complex", "_Imaginary",
    "size_t", "ptrdiff_t", "wchar_t", "NULL",
    "bool", "true", "false",
    "int8_t", "int16_t", "int32_t", "int64_t",
    "uint8_t", "uint16_t", "uint32_t", "uint64_t",
    "ssize_t", "off_t", "pid_t", "uid_t", "gid_t",
    "FILE", "stdin", "stdout", "stderr",
    "va_list", "jmp_buf", "sig_atomic_t",
    "intptr_t", "uintptr_t", "intmax_t", "uintmax_t",
})


def extract_system_includes(source):
    """Extract #include <...> directives from original source."""
    return re.findall(r'^\s*#\s*include\s+<[^>]+>', source, re.MULTILINE)


def find_fake_libc_include():
    """Find the path to pycparser's fake libc include directory.

    Searches (in order):
    1. fake_libc_include/ next to this module (package data)
    2. Project root fake_libc_include/
    3. pycparser package's utils/fake_libc_include/
    """
    module_dir = os.path.dirname(os.path.abspath(__file__))

    # Check next to this module (package data)
    pkg_data = os.path.join(module_dir, "fake_libc_include")
    if os.path.isdir(pkg_data):
        return pkg_data

    # Check project root (two levels up from interleavesynth/)
    project_root = os.path.dirname(module_dir)  # project/
    repo_root = os.path.dirname(project_root)    # repo root
    root_fake = os.path.join(repo_root, "fake_libc_include")
    if os.path.isdir(root_fake):
        return root_fake

    # Check inside pycparser package
    pycparser_dir = os.path.dirname(pycparser.__file__)
    pycparser_fake = os.path.join(pycparser_dir, "utils", "fake_libc_include")
    if os.path.isdir(pycparser_fake):
        return pycparser_fake

    raise FileNotFoundError(
        "fake libc headers not found. Place pycparser's fake_libc_include/ "
        "directory next to this module or at the project root."
    )


def preprocess(input_path, fake_libc_path):
    """Preprocess C source using gcc -E -P with fake libc headers."""
    result = subprocess.run(
        ["gcc", "-E", "-P", "-I", fake_libc_path, input_path],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Preprocessing failed:\n{result.stderr}")
    return result.stdout


def parse_source(preprocessed_text):
    """Parse preprocessed C source into a pycparser AST."""
    parser = pycparser.CParser()
    return parser.parse(preprocessed_text, filename="<preprocessed>")


class IdentifierCollector(c_ast.NodeVisitor):
    """Walk AST and collect user-defined identifier names."""

    def __init__(self, original_source, keep_names):
        self.identifiers = set()
        self.original_source = original_source
        self.keep_names = set(keep_names) | {"main"}
        self._original_tokens = set(re.findall(r'\b[A-Za-z_]\w*\b', original_source))

    def _should_collect(self, name):
        if name is None:
            return False
        if name.startswith("_"):
            return False
        if name in self.keep_names:
            return False
        if name in C_PRIMITIVES:
            return False
        if name not in self._original_tokens:
            return False
        return True

    def _collect(self, name):
        if self._should_collect(name):
            self.identifiers.add(name)

    def visit_Decl(self, node):
        self._collect(node.name)
        self.generic_visit(node)

    def visit_Typedef(self, node):
        self._collect(node.name)
        self.generic_visit(node)

    def visit_Struct(self, node):
        self._collect(node.name)
        self.generic_visit(node)

    def visit_Union(self, node):
        self._collect(node.name)
        self.generic_visit(node)

    def visit_Enum(self, node):
        self._collect(node.name)
        self.generic_visit(node)

    def visit_Enumerator(self, node):
        self._collect(node.name)
        self.generic_visit(node)

    def visit_IdentifierType(self, node):
        for name in node.names:
            self._collect(name)

    def visit_StructRef(self, node):
        if node.field:
            self._collect(node.field.name)
        self.generic_visit(node)


class IdentifierRenamer(c_ast.NodeVisitor):
    """Walk AST and rename identifiers in-place using a rename map."""

    def __init__(self, rename_map):
        self.rename_map = rename_map

    def _rename(self, name):
        return self.rename_map.get(name, name)

    def visit_Decl(self, node):
        if node.name and node.name in self.rename_map:
            node.name = self._rename(node.name)
        self.generic_visit(node)

    def visit_Typedef(self, node):
        if node.name and node.name in self.rename_map:
            node.name = self._rename(node.name)
        self.generic_visit(node)

    def visit_Struct(self, node):
        if node.name and node.name in self.rename_map:
            node.name = self._rename(node.name)
        self.generic_visit(node)

    def visit_Union(self, node):
        if node.name and node.name in self.rename_map:
            node.name = self._rename(node.name)
        self.generic_visit(node)

    def visit_Enum(self, node):
        if node.name and node.name in self.rename_map:
            node.name = self._rename(node.name)
        self.generic_visit(node)

    def visit_Enumerator(self, node):
        if node.name and node.name in self.rename_map:
            node.name = self._rename(node.name)
        self.generic_visit(node)

    def visit_ID(self, node):
        if node.name in self.rename_map:
            node.name = self._rename(node.name)

    def visit_IdentifierType(self, node):
        node.names = [self._rename(n) for n in node.names]

    def visit_TypeDecl(self, node):
        if node.declname and node.declname in self.rename_map:
            node.declname = self._rename(node.declname)
        self.generic_visit(node)

    def visit_StructRef(self, node):
        if node.field and node.field.name in self.rename_map:
            node.field.name = self._rename(node.field.name)
        self.generic_visit(node)


def filter_fake_libc_ast(ast, original_source):
    """Remove top-level AST nodes that came from fake libc headers.

    A typedef is kept only if the original source defines it (contains a
    'typedef' keyword near the name). A non-typedef declaration is kept if
    any of its declared names appear in the original source.
    """
    original_tokens = set(re.findall(r'\b[A-Za-z_]\w*\b', original_source))

    # Find names that are actually typedef-defined in the original source
    # Match struct/union/enum typedefs: } name ;
    original_typedefs = set(re.findall(r'}\s*(\w+)\s*;', original_source))
    # Match simple typedefs: typedef type name ;  (single line)
    original_typedefs |= set(re.findall(
        r'^\s*typedef\s+[\w\s*]+\b(\w+)\s*;', original_source, re.MULTILINE
    ))

    filtered = []
    for node in ast.ext:
        if isinstance(node, c_ast.Typedef):
            # Only keep typedefs that were defined in the original source
            if node.name and node.name in original_typedefs:
                filtered.append(node)
        elif isinstance(node, c_ast.Decl):
            names = set()
            if node.name:
                names.add(node.name)
            if isinstance(node.type, (c_ast.Struct, c_ast.Union, c_ast.Enum)):
                if node.type.name:
                    names.add(node.type.name)
            # Keep if any declared name was in the original source
            if not names or names & original_tokens:
                filtered.append(node)
        else:
            filtered.append(node)
    ast.ext = filtered


def _default_name_generator(identifiers):
    """Default naming: sorted alphabetically -> fn_001, fn_002, ..."""
    sorted_ids = sorted(identifiers)
    width = max(3, len(str(len(sorted_ids))))
    return {name: f"fn_{i + 1:0{width}d}" for i, name in enumerate(sorted_ids)}


# ─── High-level API ──────────────────────────────────────────────────


def obfuscate_source(source_text, input_path, keep_names=None, name_generator=None):
    """Obfuscate C source code using AST-based identifier renaming.

    Args:
        source_text: The original C source code string.
        input_path: Path to the C file (needed for gcc preprocessing).
        keep_names: List of identifier names to preserve (main is always kept).
        name_generator: Callable(set[str]) -> dict[str, str] that maps
            collected identifiers to new names. Defaults to sequential fn_NNN.

    Returns:
        (obfuscated_code, rename_map) where rename_map is {original: new_name}.
    """
    if keep_names is None:
        keep_names = []
    if name_generator is None:
        name_generator = _default_name_generator

    # Extract system includes from original
    system_includes = extract_system_includes(source_text)

    # Preprocess
    fake_libc = find_fake_libc_include()
    preprocessed = preprocess(input_path, fake_libc)

    # Parse & Collect
    ast = parse_source(preprocessed)
    collector = IdentifierCollector(source_text, keep_names)
    collector.visit(ast)

    # Filter fake-libc AST nodes
    filter_fake_libc_ast(ast, source_text)

    # Generate rename map via callback
    rename_map = name_generator(collector.identifiers)

    # Rename
    renamer = IdentifierRenamer(rename_map)
    renamer.visit(ast)

    # Emit
    generator = c_generator.CGenerator()
    obfuscated_code = generator.visit(ast)

    # Prepend system includes
    if system_includes:
        header = "\n".join(system_includes) + "\n\n"
        obfuscated_code = header + obfuscated_code

    return obfuscated_code, rename_map


def deobfuscate_source(source_text, input_path, rename_map):
    """Deobfuscate C source code using a rename map.

    Args:
        source_text: The obfuscated C source code string.
        input_path: Path to the obfuscated C file (needed for gcc preprocessing).
        rename_map: dict mapping obfuscated names -> original names.

    Returns:
        Restored C source code string.
    """
    system_includes = extract_system_includes(source_text)

    fake_libc = find_fake_libc_include()
    preprocessed = preprocess(input_path, fake_libc)

    ast = parse_source(preprocessed)
    filter_fake_libc_ast(ast, source_text)

    renamer = IdentifierRenamer(rename_map)
    renamer.visit(ast)

    generator = c_generator.CGenerator()
    restored_code = generator.visit(ast)

    if system_includes:
        header = "\n".join(system_includes) + "\n\n"
        restored_code = header + restored_code

    return restored_code


# ─── CLI ──────────────────────────────────────────────────────────────


def cmd_obfuscate(args):
    """CLI handler for obfuscate subcommand."""
    input_path = args.input
    output_dir = args.output
    keep_names = args.keep or []

    os.makedirs(output_dir, exist_ok=True)

    with open(input_path, "r") as f:
        source_text = f.read()

    obfuscated_code, rename_map = obfuscate_source(
        source_text, input_path, keep_names=keep_names,
    )

    out_c = os.path.join(output_dir, "preprocessed.c")
    out_map = os.path.join(output_dir, "obfuscation-map.json")

    with open(out_c, "w") as f:
        f.write(obfuscated_code)

    # Map file: obfuscated -> original (for deobfuscation)
    reverse_map = {v: k for k, v in rename_map.items()}
    with open(out_map, "w") as f:
        json.dump(reverse_map, f, indent=2, sort_keys=True)

    print(f"Obfuscated source: {out_c}")
    print(f"Obfuscation map:   {out_map}")
    print(f"Renamed {len(rename_map)} identifiers.")


def cmd_deobfuscate(args):
    """CLI handler for deobfuscate subcommand."""
    input_path = args.input
    map_path = args.map
    output_dir = args.output

    os.makedirs(output_dir, exist_ok=True)

    with open(map_path, "r") as f:
        obf_to_orig = json.load(f)

    with open(input_path, "r") as f:
        source_text = f.read()

    restored_code = deobfuscate_source(source_text, input_path, obf_to_orig)

    out_c = os.path.join(output_dir, "deobfuscated.c")
    with open(out_c, "w") as f:
        f.write(restored_code)

    print(f"Deobfuscated source: {out_c}")


def main():
    parser = argparse.ArgumentParser(
        description="C source obfuscator built on pycparser"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    obf_parser = subparsers.add_parser("obfuscate", help="Obfuscate C source")
    obf_parser.add_argument("input", help="Input .c file")
    obf_parser.add_argument("-o", "--output", default=".", help="Output directory")
    obf_parser.add_argument("--keep", nargs="+", default=[], help="Identifiers to preserve")

    deobf_parser = subparsers.add_parser("deobfuscate", help="Deobfuscate C source")
    deobf_parser.add_argument("input", help="Obfuscated .c file")
    deobf_parser.add_argument("map", help="Obfuscation map JSON file")
    deobf_parser.add_argument("-o", "--output", default=".", help="Output directory")

    args = parser.parse_args()

    if args.command == "obfuscate":
        cmd_obfuscate(args)
    elif args.command == "deobfuscate":
        cmd_deobfuscate(args)


if __name__ == "__main__":
    main()
