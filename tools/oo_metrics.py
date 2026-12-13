"""Objektinių (CK) metrikų skaičiavimas Python projektui.

Naudojimas:
    python tools/oo_metrics.py biblioteka

Skaičiuojamos metrikos kiekvienai klasei:
    NOM   - metodų skaičius
    WMC   - Weighted Methods per Class: metodų ciklomatinių sudėtingumų suma (CC iš radon)
    DIT   - Depth of Inheritance Tree: gylis paveldėjimo medyje (object = 0)
    NOC   - Number of Children: tiesioginių poklasių skaičius
    CBO   - Coupling Between Objects: kiek kitų projekto klasių/funkcijų klasė naudoja
            arba kiek jų naudoja šią klasę (abi kryptys)
    RFC   - Response For a Class: savų metodų + skirtingų iškviečiamų metodų/funkcijų skaičius
    LCOM4 - Lack of Cohesion of Methods (Hitz & Montazeri): susijusių metodų grupių skaičius.
            1 = klasė vientisa (cohesive), >1 = klasę būtų galima skaidyti

Apribojimai: Python yra dinamiškai tipizuota kalba, todėl CBO skaičiuojamas pagal
vardų naudojimą kode (pvz. Book(...), isinstance(x, Magazine)). Priklausomybės,
perduodamos per parametrus be tipo anotacijų (pvz. storage objektas), nėra matomos.
"""

import ast
import os
import sys

from radon.complexity import cc_visit


def collect_classes(root):
    classes = {}
    functions = set()
    for dirpath, _, files in os.walk(root):
        for name in sorted(files):
            if not name.endswith(".py"):
                continue
            path = os.path.join(dirpath, name)
            with open(path, encoding="utf-8") as f:
                source = f.read()
            tree = ast.parse(source)
            cc_by_name = {}
            for block in cc_visit(source):
                if hasattr(block, "methods"):
                    for m in block.methods:
                        cc_by_name[(block.name, m.name)] = m.complexity
            for node in tree.body:
                if isinstance(node, ast.ClassDef):
                    classes[node.name] = {"node": node, "file": path, "cc": cc_by_name}
                elif isinstance(node, ast.FunctionDef):
                    functions.add(node.name)
    return classes, functions


def methods_of(class_node):
    return [n for n in class_node.body if isinstance(n, ast.FunctionDef)]


def base_names(class_node):
    return [b.id for b in class_node.bases if isinstance(b, ast.Name)]


def dit(name, classes):
    depth = 1
    bases = [b for b in base_names(classes[name]["node"]) if b in classes]
    if not bases:
        return depth
    return depth + max(dit(b, classes) for b in bases)


def used_names(node):
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def called(node):
    calls = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            if isinstance(n.func, ast.Attribute):
                calls.add(n.func.attr)
            elif isinstance(n.func, ast.Name):
                calls.add(n.func.id)
    return calls


def self_attrs(method):
    attrs = set()
    for n in ast.walk(method):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "self":
            attrs.add(n.attr)
    return attrs


def lcom4(class_node):
    methods = [m for m in methods_of(class_node) if m.name != "__init__"]
    if not methods:
        return 0
    names = {m.name for m in methods}
    uses = {m.name: self_attrs(m) for m in methods}
    graph = {m: set() for m in names}
    for a in names:
        for b in names:
            if a == b:
                continue
            fields_a = uses[a] - names
            fields_b = uses[b] - names
            if fields_a & fields_b or b in uses[a]:
                graph[a].add(b)
                graph[b].add(a)
    seen, components = set(), 0
    for start in names:
        if start in seen:
            continue
        components += 1
        stack = [start]
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            stack.extend(graph[cur] - seen)
    return components


def main(root):
    classes, functions = collect_classes(root)
    project_names = set(classes) | functions
    uses = {}
    for name, info in classes.items():
        uses[name] = (used_names(info["node"]) & project_names) - {name}
    rows = []
    for name, info in classes.items():
        node = info["node"]
        methods = methods_of(node)
        own = {m.name for m in methods}
        wmc = sum(info["cc"].get((name, m.name), 1) for m in methods)
        noc = sum(1 for other in classes.values() if name in base_names(other["node"]))
        used_by = {other for other, deps in uses.items() if name in deps}
        cbo = len(uses[name] | used_by)
        rfc = len(own | called(node))
        rows.append((name, os.path.relpath(info["file"]), len(methods), wmc, dit(name, classes),
                     noc, cbo, rfc, lcom4(node)))
    header = ("Klasė", "Failas", "NOM", "WMC", "DIT", "NOC", "CBO", "RFC", "LCOM4")
    widths = [max(len(str(r[i])) for r in rows + [header]) for i in range(len(header))]
    line = "  ".join(str(h).ljust(w) for h, w in zip(header, widths))
    print(line)
    print("-" * len(line))
    for r in sorted(rows, key=lambda r: r[1]):
        print("  ".join(str(v).ljust(w) for v, w in zip(r, widths)))
    print()
    print("Priklausomybės (klasė -> naudojamos projekto klasės/funkcijos):")
    for name in sorted(uses):
        print(f"  {name} -> {', '.join(sorted(uses[name])) or '-'}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "biblioteka")
