from pyomo.core import ConcreteModel
import pyomo.environ as pyo
from pyomo.core.expr.visitor import replace_expressions
import re


def eliminate_fixed_vardata(model):
    """
    Substitute all fixed VarData objects by their values and
    remove only those fixed entries from indexed variables.

    Works with Blocks and IndexedVars.
    """

    # -------------------------------------------------
    # 1. Substitution map bauen
    # -------------------------------------------------

    sub_map = {}
    fixed_vardata = []

    for v in model.component_data_objects(
            pyo.Var,
            descend_into=True):

        if v.fixed:

            sub_map[id(v)] = pyo.value(v)
            fixed_vardata.append(v)

    if not fixed_vardata:
        return model

    # -------------------------------------------------
    # 2. Constraints ersetzen
    # -------------------------------------------------

    for c in model.component_data_objects(
            pyo.Constraint,
            active=True,
            descend_into=True):

        new_expr = replace_expressions(
            c.expr,
            substitution_map=sub_map
        )

        c.set_value(new_expr)

    # -------------------------------------------------
    # 3. Objectives ersetzen
    # -------------------------------------------------

    for obj in model.component_data_objects(
            pyo.Objective,
            active=True,
            descend_into=True):

        new_expr = replace_expressions(
            obj.expr,
            substitution_map=sub_map
        )

        obj.set_value(new_expr)

    # -------------------------------------------------
    # 4. Expressions ersetzen
    # -------------------------------------------------

    for expr in model.component_data_objects(
            pyo.Expression,
            descend_into=True):

        if expr.expr is None:
            continue

        new_expr = replace_expressions(
            expr.expr,
            substitution_map=sub_map
        )

        expr.set_value(new_expr)

    # -------------------------------------------------
    # 5. fixierte VarData entfernen
    # -------------------------------------------------

    touched_components = set()

    for v in fixed_vardata:

        comp = v.parent_component()
        touched_components.add(comp)

        idx = v.index()

        # einzelne VarData entfernen
        try:
            del comp._data[idx]
        except KeyError:
            pass

    # -------------------------------------------------
    # 6. leere Container entfernen
    # -------------------------------------------------

    for comp in touched_components:

        if len(comp._data) == 0:

            parent = comp.parent_block()

            if parent is not None:
                parent.del_component(comp)

    return model

def export_to_mod(model: ConcreteModel, filename: str ="network.mod",path: str = "app/opt_solver/network_math_model/"):
    """
    Exportiert ein Pyomo-Modell im AMPL/GAMS-Stil (wie ex3_1_1.mod),
    mit automatisch umbenannten Variablen (x/i/b) und Constraints (e1,e2,...).
    Variablenindizes werden fortlaufend vergeben: x1, x2, i3, b4, ...
    """

    with open(path + filename, "w") as f:
        # --- Header ---
        f.write(f"#  NLP written by Pyomo Export\n#\n")
        f.write("#  Automatically generated from Pyomo model\n\n\n")

        # --- Variablen sammeln ---
        cont_vars, int_vars, bin_vars = [], [], []

        for v in model.component_data_objects(pyo.Var, active=True):
            if v.domain == pyo.Binary:
                bin_vars.append(v)
            elif v.domain in [pyo.Integers, pyo.PositiveIntegers]:
                int_vars.append(v)
            else:
                cont_vars.append(v)

        # --- Namenszuordnung (fortlaufend) ---
        var_map = {}
        counter = 1

        for v in cont_vars:
            var_map[v.name] = f"x{counter}"
            counter += 1
        for v in int_vars:
            var_map[v.name] = f"i{counter}"
            counter += 1
        for v in bin_vars:
            var_map[v.name] = f"b{counter}"
            counter += 1

        # --- Variablenblock ---
        f.write("# Variables\n")
        for v in cont_vars + int_vars + bin_vars:
            name = var_map[v.name]
            if v.domain == pyo.Binary:
                dom = "binary"
            elif v.domain in [pyo.Integers, pyo.PositiveIntegers]:
                dom = "integer"
            else:
                dom = ""

            val = pyo.value(v) if v.value is not None else 0
            lb = v.lb if v.lb is not None else "minus Infinity"
            ub = v.ub if v.ub is not None else "Infinity"

            if ub == "Infinity" and lb == "minus Infinity":
                f.write(f"var {name} {dom} := {val:.6g};\n")
            elif ub == "Infinity":
                f.write(f"var {name} {dom} := {val:.6g}, >= {lb};\n")
            elif lb == "minus Infinity":
                f.write(f"var {name} {dom} := {val:.6g}, <= {ub};\n")
            else:
                f.write(f"var {name} {dom} := {val:.6g}, >= {lb}, <= {ub};\n")
        f.write("\n")

        # --- Zielfunktion(en) ---
        for obj in model.component_objects(pyo.Objective, active=True):
            sense = "minimize" if obj.sense == pyo.minimize else "maximize"
            expr_str = str(obj.expr)
            for oldname, newname in var_map.items():
                expr_str = expr_str.replace(oldname, newname)
            f.write(f"{sense} obj:    {expr_str};\n\n")

        # --- Constraints ---
        f.write("subject to\n\n")
        for i, c in enumerate(model.component_data_objects(pyo.Constraint, active=True), start=1):
            cname = f"e{i}"
            expr_str = str(c.body)
            for oldname, newname in var_map.items():
                expr_str = expr_str.replace(oldname, newname)

            if c.lower is not None and c.upper is not None and c.lower == c.upper:
                f.write(f"{cname}:    {expr_str} = {c.lower};\n")
            elif c.lower is not None:
                f.write(f"{cname}:    {c.lower} <= {expr_str};\n")
            elif c.upper is not None:
                f.write(f"{cname}:    {expr_str} <= {c.upper};\n")

    print(f"✅ Modell exportiert nach '{filename}' mit fortlaufenden Variablenindizes.")

def convert_mod_to_gms(mod_file: str, gms_file: str, path: str  = "app/opt_solver/network_math_model/"):
    """
    Converts an AMPL/Pyomo .mod file into a GAMS .gms file.
    Keeps variable definitions, bounds, initial values, constraints, and objective.
    """

    with open(path + mod_file, "r", encoding="utf-8") as f:
        mod_text = f.read()

    # Convert '#' comments to '*' comments
    gms_text = re.sub(r"^#(.*)$", r"*\1", mod_text, flags=re.MULTILINE)

    # Extract variables with optional bounds and initial values
    var_pattern = re.compile(
        r"var\s+([a-zA-Z_]\w*)(?:\s+([a-zA-Z_]\w*))?\s*:?=\s*([0-9eE.+-]+)?(?:,\s*>=\s*([0-9eE.+-]+))?(?:,\s*<=\s*([0-9eE.+-]+))?;",
        re.MULTILINE
    )

    var_defs = var_pattern.findall(mod_text)
    variables = []
    var_bin = []
    var_int = []
    bounds_statements = []

    for var, dom, val, lb, ub in var_defs:
        variables.append(var)
        if dom == "binary":
            var_bin.append(var)
        elif dom== "integer":
            var_int.append(var)
        if val:
            bounds_statements.append(f"{var}.l = {val};")
        if lb:
            bounds_statements.append(f"{var}.lo = {lb};")
        if ub:
            bounds_statements.append(f"{var}.up = {ub};")

    # Add objvar (used in GAMS for the objective function)
    if "objvar" not in variables:
        variables.append("objvar")

    var_decl = "Variables " + ",".join(variables) + ";\n\n"
    var_bin_decl = "Binary Variables " + ",".join(var_bin) + ";\n\n"
    var_int_decl = "Integer Variables " + ",".join(var_int) + ";\n\n"

    # Detect equation names
    eq_names = re.findall(r"(?m)^\s*(e\d+)\s*:", mod_text)
    eq_decl = ""
    if eq_names:
        eq_decl = "Equations " + ",".join(eq_names) + ";\n\n"

    # Extract objective function
    obj_match = re.search(r"minimize\s+(\w+):\s*(.*?);", mod_text, re.DOTALL)
    obj_name = None
    obj_expr = None
    if obj_match:
        obj_name = obj_match.group(1)
        obj_expr = obj_match.group(2).strip()

    # Build constraint equations
    constraints_block = ""
    for eq_name in eq_names:
        match = re.search(
            rf"{eq_name}:\s*(.*?)\s*(<=|>=|=)\s*(.*?);", mod_text)
        if match:
            expr, sign, rhs = match.groups()
            sign_map = {"<=": "=L=", ">=": "=G=", "=": "=E="}
            constraints_block += f"{eq_name}.. {expr.strip()} {sign_map[sign]} {rhs.strip()};\n"

    # Add the objective definition in GAMS form
    if obj_expr:
        constraints_block = f"objdef.. objvar =E= {obj_expr};\n" + constraints_block
        eq_decl = "Equations objdef," + ",".join(eq_names) + ";\n\n"

    # Assemble final GAMS file
    header = (
        "$offlisting\n"
        "* Automatically converted from .mod to .gms\n\n"
    )

    gms_body = (
        header
        + var_decl
        + var_bin_decl
        + var_int_decl
        + eq_decl
        + constraints_block
        + "\n* Variable bounds and initial values\n"
        + "\n".join(bounds_statements)
        + "\n\nModel m / all /;\n\n$if NOT '%gams.u1%' == '' $include '%gams.u1%'\n\n$if not set MINLP $set MINLP MINLP\nSolve m using %MINLP% minimizing objvar;"
    )

    with open(path + gms_file, "w", encoding="utf-8") as f:
        f.write(gms_body)

    print(f"Conversion complete: '{gms_file}'")
    print(f"Detected {len(variables)} variables and {len(eq_names)} constraints.")

def export_model(model:ConcreteModel, filename,path:str = "app/opt_solver/network_math_model/"):
    with open(path + filename, "w") as f:
        #model.pprint(ostream=f)
        for c in model.component_data_objects(
                pyo.Constraint,
                active=True,
                descend_into=True):
            c.pprint(ostream=f)