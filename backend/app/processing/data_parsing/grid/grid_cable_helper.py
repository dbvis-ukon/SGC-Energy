import re

import pandas as pd

from app.processing.data_parsing.grid.grid_geometry_categorization_helper import to_int, to_float, to_bool
from app.processing.data_parsing.grid.grid_types.graph_types import CableTypeLookup, CableType


def clean_cable_name(new_name: str) -> str:
    cleaned_name = (new_name.replace('(HA)', '')
                    .replace('_intern', '')
                    .strip()  # trim whitespaces from either end
                    .replace(' ', '_'))  # replace internal whitespaces with an underscore

    return cleaned_name


def extract_cable_dimensions_from_name(cable_name: str):
    name_segments = cable_name.split(sep='_', maxsplit=1)

    n_cores = None
    main_size = None
    extra_size = None
    has_extra = False

    if len(name_segments) > 1:

        # Main pattern: 3X95 or 3X95/95
        match = re.search(r'(\d+)[xX](\d+(?:\.\d+)?)(?:/(\d+(?:\.\d+)?))?', name_segments[1])
        if match:
            n_cores = int(match.group(1))
            main_size = float(match.group(2))
            extra_size = float(match.group(3)) if match.group(3) else None  # mark as not valid

        has_extra = bool(extra_size or '-J' in name_segments[0])

    return {
        "cores": n_cores,
        "main_size": main_size,  # sizes always in mm^2
        "extra_size": extra_size,  # None if unknown
        "has_extra_conductor": has_extra,  # PE or ground
    }


def simplify_cable_types(cable_types_df: pd.DataFrame) -> tuple[list[CableType], dict[str, int]]:
    local_copy = cable_types_df.copy()

    new_cable_types: CableTypeLookup = {}
    combined_key_map = {}  # just used when creating the new unique cable types
    new_id_translation_map: dict[str, int] = {}  # for later to translate the old cable type refs to the new unique ids

    for _, row in local_copy.iterrows():
        curr_name = clean_cable_name(row['name'])
        parsed_cable_name = extract_cable_dimensions_from_name(curr_name)
        combined_key = (str(round(float(row['resistance']), 3))
                        + '_' + str(round(float(row['ampacity']), 3))
                        + '_' + str(round(float(row['reactance']), 3))
                        + '_' + str(parsed_cable_name['cores'])
                        + '_' + str(parsed_cable_name['main_size'])
                        + '_' + str(parsed_cable_name['extra_size'])
                        + '_' + str(parsed_cable_name['has_extra_conductor'])
                        )  # basically, our grouping criteria, as a combined string key to use a map easily for O(1)

        curr_entry_id = combined_key_map.get(combined_key)  # either the index of the new cable type or None

        if curr_entry_id is not None:

            # handle names for cables
            curr_names_list = new_cable_types[curr_entry_id]["names"]
            if curr_name not in curr_names_list:
                curr_names_list.append(curr_name)

            # add translation entry for duplicate
            new_id_translation_map.update({str(row['sub_net_id']) + '#' + str(row['local_type_id']): curr_entry_id})

        else:
            # add new entry for a unique combined key
            new_id = len(new_cable_types)
            combined_key_map.update(
                {combined_key: new_id})  # track that we now added this combined key under the new id

            new_cable_type: CableType = {
                "cable_id": new_id,
                "names": [curr_name],
                "core_num": to_int(parsed_cable_name['cores']),
                "main_diameter": to_float(parsed_cable_name['main_size']),  # cross-section of the main lines in mm^2
                "extra_diameter": to_float(parsed_cable_name['extra_size']),  # cross-section of the extra line in mm^2
                "has_extra_conductor": to_bool(parsed_cable_name['has_extra_conductor']),
                "ampacity_earth": float(row["ampacity"]),  # Maximum ampere capacity, if in earth, U from U = R*I in kA
                "resistance": float(row['resistance']),  # R (Resistance) from U=R*I in Ohm per km
                "reactance": float(row['reactance']),  # X (Reactance / complex Resistance) from Im Z_ in Ohm per km
                "voltage": float(row['voltage']),  # I (Voltage) from U = R*I in kV
                "rated_temperature_C": float(row['rated_temperature'])  # Maximum allowed temperature T in °C
            }

            new_cable_types.update({new_id: new_cable_type})

            # leave a way to translate from the old local_type_id to the new unique id
            new_id_translation_map.update({str(row['sub_net_id']) + '#' + str(row['local_type_id']): new_id})

    return list(new_cable_types.values()), new_id_translation_map
