import pyomo.environ as pyo

def get_nonlinear_constraints(model):
    for c in model.component_data_objects(pyo.Constraint, active=True):
        if c.body.polynomial_degree() not in (0, 1):
            print(f"{c.name}: {'nonlinear'}")

def save_solution(model,name ="network", path = "/"):
    with open(name+"_solution.txt", "w") as f:
        for v in model.component_data_objects(Var):
            f.write(f"{v.name} = {v.value}\n")