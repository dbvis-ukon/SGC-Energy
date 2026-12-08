import copy


def deep_update_dict(source: dict, overrides: dict) -> dict:
    result = copy.deepcopy(source)
    for key, value in overrides.items():
        if isinstance(value, dict) and key in result and isinstance(result[key], dict):
            result[key] = deep_update_dict(result[key], value)
        elif value is None:
            continue
        else:
            result[key] = value
    return result


import math


def sanitize_floats(obj):
    if isinstance(obj, (int, float)):
        if math.isinf(obj) or math.isnan(obj):
            return None
    elif isinstance(obj, dict):
        return {k: sanitize_floats(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [sanitize_floats(v) for v in obj]
    return obj
