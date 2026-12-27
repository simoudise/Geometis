"""What each column and property key of a GKG export does in the loader (gkgload.py). One explicit entry per field: the
loader stops on a field that has none, so nothing is skipped without a record.

Actions
  num    number: sign(x)*log1p(|x|) plus a missing mark             bool   true, false or missing
  cat    category: every value its own code, no hashing             multi  ';'-separated list: one code per member
  date   age in years on 2024-01-01; a date inside 2024-2025 is removed (time rule, Q5) and counted as missing
  clock  time of day in hours
  each   a mixed field that a named function splits into the kinds above (gkgload.SPLIT)
  geom   shape numbers only; position never enters (v20 M3)
Left out, always with the rule that requires it
  key    identifier used to join tables and edges                   text   name or free text (register v57 D2)
  place  coordinate or location code (v20 M3, register v19)         label  held-back task variable (task rule, Dec 12)
  meta   bookkeeping: the build, the download or the source of a row, not the city
  link   entity at the other end of a relation that no edge file holds; read as an edge (gkgload.LINKS)
"""
N, B, C, M, D, T, J, G = "num", "bool", "cat", "multi", "date", "clock", "each", "geom"
K, X, P, L, Z = "key", "text", "place", "label", "meta"
LEFT_OUT = {K, X, P, L, Z}
E = "link"


def f(**kw):
    out = {}
    for act, names in kw.items():
        for n in names.split():
            assert n not in out, n
            out[n] = act
    return out


KEYS = "geofence_id urn gers_id gers_from_frac gers_to_frac"
TABLES = {
    "road_segment": f(cat="road_classification subclass speed_limit_unit surface_type speed_limit_source",
                      num="speed_limit_value length_m elev_from_m elev_to_m grade max_abs_grade speed_limit_mph level_of_traffic_stress lts_low lts_high",
                      bool="is_bridge is_tunnel", each="access_restrictions lts_inputs", geom="geom_wkb_hex", text="name", place="in_core",
                      key=f"eid {KEYS}", link="from_node to_node", meta="build_id"),
    "intersection_node": f(num="degree elevation_m", cat="node_kind", geom="geom_wkb_hex", place="in_core", key="eid geofence_id urn connector_id", meta="build_id"),
    "pedestrian_edge": f(cat="edge_class subclass surface_type", num="length_m elev_from_m elev_to_m grade max_abs_grade", bool="is_bridge is_tunnel",
                         geom="geom_wkb_hex", place="in_core", key=f"eid {KEYS}", link="from_node to_node", meta="build_id"),
    "pedestrian_node": f(num="degree elevation_m", geom="geom_wkb_hex", place="in_core", key="eid geofence_id urn connector_id", meta="build_id"),
    "rail_segment": f(cat="rail_class", num="length_m", geom="geom_wkb_hex", place="in_core", text="name", key=f"eid {KEYS}", link="from_connector to_connector", meta="build_id"),
    "access_point": f(geom="geom_wkb_hex", key="eid geofence_id urn intersection_node pedestrian_node", meta="build_id"),
    "building": f(cat="subtype class", num="height num_floors area_m2", geom="geom_wkb_hex", place="in_core", key=f"eid {KEYS}", meta="build_id"),
    "place": f(cat="basic_category taxonomy_primary operating_status brand uko_class uko_class_via classified_by", num="confidence", geom="geom_wkb_hex",
               place="in_core", text="name taxonomy_hierarchy", key=f"eid {KEYS}", meta="build_id"),
    "transit_stop": f(cat="uko_class location_type wheelchair_boarding", num="departures_on_service_day", geom="geom_wkb_hex", place="in_core", text="name",
                      key="eid geofence_id urn feed_id stop_id parent_urn route_urns", meta="build_id"),
    "transit_route": f(cat="route_type uko_class", num="trips_on_service_day", date="service_day", text="short_name long_name", key="eid geofence_id urn feed_id route_id agency_urn", meta="build_id"),
    "transit_agency": f(text="name url", key="eid geofence_id urn feed_id agency_id", meta="build_id"),
    "service_calendar": f(date="service_day", key="eid geofence_id urn feed_id service_id", meta="build_id"),
    "walkshed_area": f(cat="decay_method", num="distance_threshold_m beta snap_m nodes_reached decay_weighted_nodes area_m2", geom="geom_wkb_hex",
                       key="eid geofence_id urn origin_urn", meta="build_id"),
    "census_tract": f(num="population households", geom="geom_wkb_hex", place="share_in_core geoid",
                      label="median_household_income zero_vehicle_share households_below_35k households_100k_plus", key="eid geofence_id urn", meta="build_id acs5_end_year"),
    "segment_city_attr": f(num="city_speed_limit_mph school_zone_limit_mph pci", multi="bikeway_classes", date="speed_limit_mtab_date pci_date bikeway_install_date",
                           key="seg_eid", place="cnn"),
    "node_city_attr": f(cat="signal_type ped_signal rlcam", each="aps", key="node_eid sig_num", place="cnn"),
    # Low only (thin_low.py): the OpenStreetMap signal places; the mark itself is the edge uko:hasControlType.
    "signal_place": f(num="points node_m", key="osm_place_id node_eid", place="in_core band"),
    # Tables without an entity of their own: joined to one, or read as edges (see LINKS in gkgload.py).
    "transit_stop_time": f(clock="arrival_time departure_time", num="stop_sequence", date="service_day", key="geofence_id stop_urn route_urn feed_id trip_id", meta="build_id"),
    "osm_crosswalk": f(num="seg_from_frac seg_to_frac", key="geofence_id segment_urn osm_way_id", meta="layer osm_version build_id"),
    "place_building": f(key="geofence_id place_urn building_urn", meta="build_id"),
    "stop_road": f(num="distance_m", key="geofence_id segment_urn stop_urn", meta="build_id"),
}
CITY_JOIN = {"segment_city_attr": ("seg_eid", "road_segment"), "node_city_attr": ("node_eid", "intersection_node")}

# Property keys of the auxiliary entities, by kind (export specification appendix C).
RULE = f(cat="curbActivity", multi="curbUserClass ruleDayOfWeek", num="hourlyRateUSD maxStayMinutes", clock="ruleStartTime ruleEndTime", place="permitArea")
DATA_SOURCE = f(num="spatialResolutionM", meta="archives downloaded fields_requested files received retrievedOn rows_in_table rows_san_francisco sourceDate",
                text="dataset doi licence sourceLicense sourceQualityNote url")
PROPS = {
    "city": f(place="geoid"), "county": f(place="geoid"), "city_block": f(num="area_m2"), "common_space": f(cat="leisure"), "natural_area": f(cat="natural"),
    "neighborhood": f(cat="scheme"), "supervisor_district": f(cat="scheme"), "organization": f(cat="role"), "pda": f(text="jurisdiction"),
    "countermeasure": f(cat="city_measure countermeasureStatus countermeasureType installDatePrecision dataset", num="units", date="installDate", place="cnn", meta="source"),
    "curb_policy": f(cat="meter_cap_class", each="policyEnactedBy", date="policyValidFrom policyValidTo", num="unmapped_schedule_rows", key="rules", meta="source"),
    "curb_rule": RULE, "dc_curb_rule": {**RULE, "not_in_uko": J},
    "curb_zone": f(cat="curbSide locationPrecision length_from", num="curbZoneLengthM mapped_rows regulation_rows snap_distance_m", key="segment", meta="source"),
    "dc_curb_policy": f(cat="policy_category policy_super_category", each="policy_sub_category", date="policyValidFrom policyValidTo", key="rules sfmta_curb_policy_id", meta="source"),
    "dc_curb_zone": f(cat="curbSide locationPrecision primary_policy_category side_of_street", num="curbZoneLengthM num_spaces snap_distance_m",
                      key="segment sfmta_curb_zone_id", place="blockface_id street_cnn", meta="source"),
    "data_source": DATA_SOURCE,
    "fare_product": f(num="price", cat="currency", key="agency", meta="gtfs_fares_version"), "gbfs_station": f(num="capacity", key="station_id"),
    "gbfs_system": {}, "grid_cell": f(place="gridIndex", meta="gridResolution gridSystem"),
    "parking_meter": f(cat="meterCapColor meterStatus", key="meterPostId parkingSpaceId zone"),
    "service_area": f(num="buffer_m", key="route"), "service_exception": f(cat="exception_type", key="calendar"),
    "stop_time": f(key="stop trip"), "trip": f(key="calendar route"), "truck_constraint": f(cat="rule", key="segment"),
    "weather_station": f(num="elevation_m", key="ghcnh_id isd_id"), "parking": {},
    "work_zone": f(cat="vehicle_impact workZonePurpose dataset", date="workZoneStart workZoneEnd", key="record_id", place="cnn", meta="source"),
    # Appendix C lists these three only in part; job 622 listed every key of the export.
    "comfort_curb_ramp": f(cat="crexist surfcond slopewing crpossible liptoohigh paintedred crtoonarrow heavytraffic levellandtop sloperangeid topclearance colorcontrast "
                               "curbreturnloc flushtocorner sideclearance detectablesurf insidecrosswalk levellandbottom vitalfacilities positiononreturn probstreetmeetcr "
                               "signalpoleinwing catchbasinfrontofcr possbasementobstacle prob", num="conditionscore", key="invenid locid", text="locationdescription",
                           place="xloc yloc cnn latitude longitude location_address location_city location_state location_zip", meta="lastupdate"),
    "comfort_entrance": f(cat="entrance door level wheelchair button_operated foot access barrier ramp highway ramp:wheelchair automatic_door amenity indoor bicycle dog fee "
                              "emergency lit colour material locked door:colour male female toilets:disposal motor_vehicle man_made takeaway tactile_paving exit cuisine leisure sport "
                              "office tourism healthcare:speciality brand maxheight opening_hours repeat_on access:conditional layer", num="door:wings",
                          key="@id ref brand:wikidata operator:wikidata mapillary", meta="@type source source:position check_date survey:date",
                          place="level:ref addr:street addr:housenumber addr:city addr:state addr:postcode addr:country addr:unit addr:flats addr:floor addr:housename",
                          text="fixme note name name:ja name:ko description email phone website website:calendar contact:facebook contact:instagram contact:email contact:phone "
                               "contact:website wikimedia_commons inscription note:inscription"),
    "comfort_seating": f(cat="amenity lit access material backrest leisure colour covered armrest tourism layer maxlength level bench barrier two_sided surface historic memorial "
                             "artwork_type indoor bench:type wheelchair sport natural seats:separated informal reservation", num="seats height capacity ele ele:ellipsoid",
                         each="direction", date="start_date", key="@id ref subject:wikidata operator:wikidata", meta="@type source check_date",
                         place="level:ref addr:state addr:street addr:postcode addr:housenumber addr:unit",
                         text="wpt_description image note fixme inscription flickr phone name name:zh manufacturer url artist_name subject website subject:wikipedia description "
                              "note:inscription operator"),
}

# Measured values: every column of gkg.measured_value.
VALUES = f(num="value moe moe_level threshold_min standardized scaling_residual", cat="kind variable unit procedure travel_mode component formula_version derivation category_value "
           "local_hour street_side volume_direction count_hour count_dow category origin location_precision", bool="on_one_carriageway", date="period_start period_end observed_at ref_date", key="eid feature_eid source_eid fingerprint_eid source_record", meta="source_table crash_derived")
# Edge files: relation, provenance code (a relation can have several, and they mean different things) and value.
EDGES = f(key="rid subj obj target", num="value_m straight_m walk_m", cat="pid measured_to", bool="inside_target")
