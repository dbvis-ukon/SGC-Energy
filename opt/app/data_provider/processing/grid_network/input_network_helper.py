# from app.data_models.back_end_model_data import GridEdge, CableTypeLookup
# from app.data_models.input_grid_model import InputNetworkVertex, InputNetworkEdge
# from app.data_provider.processing.processing_types import ClusterDemandValues, ClusterEdgeProperties

# # TODO: Outsource to processing_constants and use NetworkConstants from processing_types!

# # general constants
# DEFAULT_HEIGHT_ABOVE_SEA_LEVEL = 405

# # power-grid constants
# FULL_LOAD_HOUR_YEARLY = 1200

# # heating constants
# DISTRICT_HEATING_DIAMETER = 0.15
# DISTRICT_HEATING_MAX_VELOCITY = 2.5
# DISTRICT_HEATING_ROUGHNESS = 0.1
# DISTRICT_HEATING_LOSS_COEFFICIENT = 0
# DISTRICT_HEATING_THERMAL_TRANSMITTANCE = 0.403

# # changing order of magnitude: Kilowatt to Gigawatt
# KWTOGW = 1e-06

# # parameters for source nodes
# SLENGTH = 0.001
# SMAXIKA = 10.0 # also used for max ampacity if zero edge
# SRES = 0.0  #default resistance

# def get_node_attributes_from_cluster(curr_cluster: Cluster,
#                                      house_specs: HouseSpecMap,
#                                      node_to_spec: NodeToHouseSpecMap) -> ClusterDemandValues:
#     all_energy_consumption_list: list[float] = []
#     all_electricity_consumption_list: list[float] = []
#     house_id_set: set[HouseSpecId_int] = set()
#
#     consumer_node_num = len(curr_cluster["consumers"])
#     house_with_values_num = 0
#
#     # collect houses (ids) the consumer nodes contain
#     for consumer_node_id in curr_cluster["consumers"]:
#
#         houses_under_consumer = node_to_spec.get(consumer_node_id)
#         if houses_under_consumer is None:
#             # some nodes have houses that don't have any specs, so node_to_spec returns None!
#             continue
#         house_id_set.update(houses_under_consumer)  # update since we have a list of house_spec_ids
#
#     # collect the consumption data per house
#     for house_id in house_id_set:
#         curr_energy_pa = house_specs[house_id]["all_energy_consumption_pa"]
#         curr_electricity_pa = house_specs[house_id]["power_consumption_pa"]
#
#         assert curr_energy_pa >= curr_electricity_pa, "More electricity consumption than all energy consumption!"
#
#         if curr_energy_pa > 0 and curr_electricity_pa > 0:
#             house_with_values_num += 1  # there are houses and we actually have values
#
#         all_energy_consumption_list.append(curr_energy_pa)
#         all_electricity_consumption_list.append(curr_electricity_pa)
#
#     # get the full consumption by adding all house-specific values together in Gigawatt
#     energy_consumption_pa = sum(all_energy_consumption_list) * KWTOGW
#     electricity_consumption_pa = sum(all_electricity_consumption_list) * KWTOGW
#     heat_consumption_py = energy_consumption_pa
#     # heat is what's left over from the combined energy demand minus the specific electricity demand
#
#     # Assumption: load calculated from per annum (yearly) consumption divided by 1200 in Megawatt
#     energy_load = energy_consumption_pa / FULL_LOAD_HOUR_YEARLY * 1000
#     electricity_load = electricity_consumption_pa / FULL_LOAD_HOUR_YEARLY * 1000
#     heat_load = heat_consumption_py / FULL_LOAD_HOUR_YEARLY * 1000
#
#     # TODO: check units of the original 'strom_hs' (-> power_consumption_pa) and ev (-> all_energy_consumption_pa)
#
#     # Reminder: a node can have multiple houses, but at least one, and some houses don't have consumptions!
#     #print(f"nodes: {consumer_node_num}, houses: {len(house_id_set)}, house values (>0): {house_with_values_num}")
#
#     return {
#         "energy_consumption_pa": energy_consumption_pa,
#         "energy_load": energy_load,
#         "electricity_consumption_pa": electricity_consumption_pa,
#         "electricity_load": electricity_load,
#         "heat_consumption_pa": heat_consumption_py,
#         "heat_load": heat_load,
#         "house_num": house_with_values_num,
#     }


# def get_edge_attributes_from_cluster(curr_cluster: Cluster,
#                                      edges: list[GridEdge],
#                                      edge_type: str,
#                                      cable_type_map: CableTypeLookup) -> ClusterEdgeProperties:
#     curr_edge_ids = []
#
#     if edge_type == "consumer":
#         curr_edge_ids = curr_cluster["house_edges"]
#     elif edge_type == "feeder":
#         curr_edge_ids = curr_cluster["feeder_edges"]
#     else:
#         print("[processing] Unknown edge type:", edge_type)
#
#     combined_length: float = 0
#     combined_resistance: float = 0
#     all_ampacity_limits: list[float] = []  # handled differently as only the weakest link counts
#     all_resistance: list[float] = []
#
#     for edge_id in curr_edge_ids:
#         curr_edge = edges[edge_id]
#         curr_length = curr_edge["length"]
#         curr_cable_type = cable_type_map.get(curr_edge["cable_type"])
#
#         if not curr_cable_type:
#             continue
#
#         combined_length += curr_length
#         all_resistance.append(curr_cable_type["resistance"])
#         all_ampacity_limits.append(curr_cable_type["ampacity_earth"])
#
#     combined_length /= 1000  # since we want km
#     cluster_wide_resistance = max(all_resistance) if all_resistance else SRES
#     valid_ampacities = [a for a in all_ampacity_limits if
#                         a > 0.01]  # exclude very small values as these are likely placeholders
#     cluster_wide_ampacity = min(valid_ampacities) if valid_ampacities else SMAXIKA
#
#     return {
#         "length": combined_length,
#         "resistance": cluster_wide_resistance,
#         "electrical_current": cluster_wide_ampacity
#     }


# def create_provider_vertex(new_id: int,
#                            new_name: str) -> tuple[InputNetworkVertex, int]:
#     # very basic node with no additional attributes
#     return InputNetworkVertex(
#         id=new_id,
#         name=new_name,
#         load_h_mw=0,
#         load_e_mw=0,
#         conspt_h_gwh_pa=0,
#         conspt_e_gwh_pa=0,
#         demand_node=False,
#         injection_elec=False,
#         injection_dh=False,
#         height_m_MSL=DEFAULT_HEIGHT_ABOVE_SEA_LEVEL,
#         buildings_per_cluster=0
#     ), new_id + 1  # return incremented id
#
# def create_source_vertex(new_id: int,
#                            new_name: str) -> tuple[InputNetworkVertex, int]:
#     # very basic node with no additional attributes
#     return InputNetworkVertex(
#         id=new_id,
#         name=new_name,
#         load_h_mw=0,
#         load_e_mw=0,
#         conspt_h_gwh_pa=0,
#         conspt_e_gwh_pa=0,
#         demand_node=False,
#         injection_elec=True,
#         injection_dh=True,
#         height_m_MSL=DEFAULT_HEIGHT_ABOVE_SEA_LEVEL,
#         buildings_per_cluster=0
#     ), new_id + 1  # return incremented id
#
#
# def create_consumer_vertex(new_id: int,
#                            new_name: str,
#                            curr_cluster: Cluster,
#                            house_specs: HouseSpecMap,
#                            node_to_spec: NodeToHouseSpecMap) -> tuple[InputNetworkVertex, int]:
#     curr_cluster_demand: ClusterDemandValues = get_node_attributes_from_cluster(curr_cluster,
#                                                                                 house_specs,
#                                                                                 node_to_spec)
#     return InputNetworkVertex(
#         id=new_id,
#         name=new_name,
#         load_h_mw=curr_cluster_demand["heat_load"],
#         load_e_mw=curr_cluster_demand["electricity_load"],
#         conspt_h_gwh_pa=curr_cluster_demand["heat_consumption_pa"],
#         conspt_e_gwh_pa=curr_cluster_demand["electricity_consumption_pa"],
#         demand_node=True,  # important distinction!
#         injection_elec=False,
#         injection_dh=False,
#         height_m_MSL=DEFAULT_HEIGHT_ABOVE_SEA_LEVEL,
#         buildings_per_cluster=curr_cluster_demand["house_num"]
#         # is sometimes significantly less than the number of provider nodes!
#     ), new_id + 1  # return incremented id
#
#
# def create_general_edge(new_id: int,
#                         vertex_1_id: int,
#                         vertex_2_id: int,
#                         curr_cluster: Cluster,
#                         edges: list[GridEdge],
#                         edge_type: str,
#                         cable_type_map: CableTypeLookup) -> tuple[InputNetworkEdge, int]:
#     curr_line_attributes: ClusterEdgeProperties = get_edge_attributes_from_cluster(curr_cluster,
#                                                                                    edges,
#                                                                                    edge_type,
#                                                                                    cable_type_map)
#
#     return InputNetworkEdge(
#         id=new_id,
#         name="Edge " + str(new_id),
#         from_vertex_id=vertex_1_id,
#         to_vertex_id=vertex_2_id,
#         length_km=curr_line_attributes["length"],
#         ohm_per_km=curr_line_attributes["resistance"],
#         max_i_ka=curr_line_attributes["electrical_current"],
#         parallel_elec=curr_cluster["sub_comp_num"],
#         # distinct topological subgraphs between the same providers (landmarks)!
#         no_elec=False,
#         diameter_dh_m=DISTRICT_HEATING_DIAMETER,
#         maxv_m_per_s=DISTRICT_HEATING_MAX_VELOCITY,
#         roughness_dh_mm=DISTRICT_HEATING_ROUGHNESS,
#         loss_coefficient_dh=DISTRICT_HEATING_LOSS_COEFFICIENT,
#         u_dh_w_per_mk=DISTRICT_HEATING_THERMAL_TRANSMITTANCE,
#         parallel_dh=0,  # currently no district heating lines
#         no_dh=False,
#     ), new_id + 1
#
# def create_source_edge(new_id: int,
#                         vertex_1_id: int,
#                         vertex_2_id: int) -> tuple[InputNetworkEdge, int]:
#
#     return InputNetworkEdge(
#         id=new_id,
#         name="Edge " + str(new_id),
#         from_vertex_id=vertex_1_id,
#         to_vertex_id=vertex_2_id,
#         length_km=SLENGTH,
#         ohm_per_km=0,
#         max_i_ka=SMAXIKA,
#         parallel_elec=1,
#         # distinct topological subgraphs between the same providers (landmarks)!
#         no_elec=False,
#         diameter_dh_m=DISTRICT_HEATING_DIAMETER,
#         maxv_m_per_s=DISTRICT_HEATING_MAX_VELOCITY,
#         roughness_dh_mm=DISTRICT_HEATING_ROUGHNESS,
#         loss_coefficient_dh=DISTRICT_HEATING_LOSS_COEFFICIENT,
#         u_dh_w_per_mk=DISTRICT_HEATING_THERMAL_TRANSMITTANCE,
#         parallel_dh=0,  # currently no district heating lines
#         no_dh=False,
#     ), new_id + 1
#
#
# # TODO: as these are actually parallel connections between providers we can theoretically treat them distinctly and
# #  aggregate the capacity instead of taking the whole clusters minimum (cable capacity)
#
# # TODO: this could actually reaplce the general method above
# def create_multiple_edges_from_hub(curr_new_id: int,
#                                    hub_node_index: int,
#                                    provider_node_indices: list[int],  # currently we always have at least 2
#                                    curr_cluster: Cluster,
#                                    edges: list[GridEdge],
#                                    edge_type: str,
#                                    cable_type_map: CableTypeLookup
#                                    ) -> tuple[list[InputNetworkEdge], int]:
#     curr_line_attributes: ClusterEdgeProperties = get_edge_attributes_from_cluster(curr_cluster,
#                                                                                    edges,
#                                                                                    edge_type,
#                                                                                    cable_type_map)
#
#     number_of_new_edges = len(provider_node_indices)
#     new_edges: list[InputNetworkEdge] = []
#
#     per_line_length = curr_line_attributes["length"] / number_of_new_edges
#     per_line_resistance = curr_line_attributes["resistance"] / number_of_new_edges
#     per_line_max_current = curr_line_attributes["electrical_current"]  # keep as is since the weakest link still stands
#
#     for provider_id in provider_node_indices:
#         new_edges.append(InputNetworkEdge(
#             id=curr_new_id,
#             name="Edge " + str(curr_new_id),
#             from_vertex_id=provider_id,
#             to_vertex_id=hub_node_index,
#             length_km=per_line_length,
#             ohm_per_km=per_line_resistance,
#             max_i_ka=per_line_max_current,
#             parallel_elec=curr_cluster["sub_comp_num"],
#             # distinct topological subgraphs between the same providers (landmarks)!
#             no_elec=False,
#             diameter_dh_m=DISTRICT_HEATING_DIAMETER,
#             maxv_m_per_s=DISTRICT_HEATING_MAX_VELOCITY,
#             roughness_dh_mm=DISTRICT_HEATING_ROUGHNESS,
#             loss_coefficient_dh=DISTRICT_HEATING_LOSS_COEFFICIENT,
#             u_dh_w_per_mk=DISTRICT_HEATING_THERMAL_TRANSMITTANCE,
#             parallel_dh=0,  # currently no district heating lines
#             no_dh=False,
#         ))
#
#         curr_new_id += 1 # always increment for the next iteration
#
#     return new_edges, curr_new_id
