"""Coordinated release 2026-12-09: UKO 15.16.1, TKO 8.7.3, FKO 1.2.16, MLO 1.12.0, REO 1.8.17.

Source: docs/planner-labels-review-2026-12-09.md and Evangelos's decisions of 2026-12-09: he accepted the four
recommendations (no composite pedestrian score; rely on the 2024 High Injury Network and store no incident density;
no crime index now; ontology changes A to F), approved the further fixes G to J, and chose the facility definition
for change F ("Class I, II, IV + paths": sidewalks, crosswalks, footways, trails and cycleways, plus road segments
with a Class I path, Class II painted lane or Class IV separated bikeway; Class III shared routes do not count).
- UKO 15.16.1: the comment of uko:derivedFromCrashData also covers MLO label definitions (needed by change C).
- MLO 1.12.0: changes A to J on the transportation planning labels and models; mlo:GRANULARITY_PLACE (change B).
- TKO 8.7.3, FKO 1.2.16, REO 1.8.17: import alignment only.
Every edit is a checked replacement (exactly one match). Run from 01-ontologies/.
"""
import pathlib, re
src = open(pathlib.Path(__file__).with_name("make_release_2026_11_22b.py"), encoding="utf-8").read()
ns = {}
exec(src.split("\n# ---------------- UKO")[0], ns)
Edit = ns["Edit"]
SET = "release set: UKO v15.16.1, TKO v8.7.3, MLO v1.12.0, REO v1.8.17, FKO v1.2.16"
NOTE = "Import alignment only; no term added or changed"
WHY = "the planner-label review of 2026-12-09 (docs/planner-labels-review-2026-12-09.md), approved by Evangelos on 2026-12-09"
CRASH = '    uko:derivedFromCrashData "true"^^xsd:boolean ;\n    uko:crashDerivationBasis "stated" ;\n'
AMT = ("a trip whose every leg is walking, bicycling, bike share or scooter: when the trip's route segments carry modalities "
       "(tko:usesModality), each must be a tko:Walking, tko:Bicycling, tko:BikeShare or tko:Scooter, and a leg is a run of "
       "consecutive route segments with the same modality; otherwise each tko:hasModality value of the trip must be one of "
       "those four")
TIMS = "SWITRS collision records as geocoded by TIMS (UC Berkeley Transportation Injury Mapping System), integrated into the GKG"


def replace_block(e, name, new):
    """Replace the whole individual mlo:<name> (from its first line to the line that ends the statement)."""
    pat = re.compile(r"^mlo:" + re.escape(name) + r" rdf:type owl:NamedIndividual, mlo:LabelDefinition ;\n(?:.*\n)*?.* \.\n", re.M)
    found = pat.findall(e.s)
    if len(found) != 1:
        raise SystemExit(f"{name}: expected one block, found {len(found)}")
    e.s = e.s.replace(found[0], new.strip("\n") + "\n")


def block(name, label, desc, family, gran, vtype, values, mech, gen, gkg, tel, ext, stage, temp, target, version,
          extra="", crash=False):
    lines = [f"mlo:{name} rdf:type owl:NamedIndividual, mlo:LabelDefinition ;",
             f'    mlo:labelName "{label}" ;',
             f'    mlo:labelDescription "{desc}"@en ;',
             f"    mlo:hasLabelFamily mlo:{family} ;",
             f"    mlo:hasAttachmentGranularity mlo:{gran} ;",
             f"    mlo:hasValueType mlo:{vtype} ;",
             f'    mlo:permittedValues "{values}" ;',
             f"    mlo:hasGenerationMechanism mlo:{mech} ;",
             f'    mlo:generationDescription "{gen}"@en ;',
             f'    mlo:gkgDependency "{gkg}" ;',
             f'    mlo:telematicsDependency "{tel}" ;',
             f'    mlo:externalDataDependency "{ext}" ;']
    out = "\n".join(lines) + "\n" + extra
    out += f"    mlo:hasPipelineStage mlo:{stage} ;\n    mlo:hasTemporality mlo:{temp} ;\n"
    out += f'    mlo:isTargetVariable "{str(target).lower()}"^^xsd:boolean ;\n'
    out += CRASH if crash else ""
    out += f'    mlo:labelVersion "{version}" ;\n    mlo:isDeprecated "false"^^xsd:boolean .\n'
    return out


# ---------------- UKO 15.16.1 ----------------
e = Edit("uko_ontology_v15_16_0.ttl")
e.rep("#    Version 15.16.0 - Neurosymbolic Urban Mobility System", "#    Version 15.16.1 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v15.16.1: Coordinated release 2026-12-09 ({SET}; Synapse Partners), from {WHY}.
#               (1) The comment of uko:derivedFromCrashData now also covers MLO label definitions, because MLO 1.12.0
#                   marks the label definitions whose values depend on crash or injury records, and states the one
#                   exception Evangelos approved on 2026-12-09: values from a window that ends before the predicted
#                   period may enter a crash-prediction test. No term added.
""", count=1)
e.rep("owl:versionIRI <urn:urban-kg:15.16.0> ;\n    owl:priorVersion <urn:urban-kg:15.15.0> ;",
      "owl:versionIRI <urn:urban-kg:15.16.1> ;\n    owl:priorVersion <urn:urban-kg:15.16.0> ;")
e.rep('dcterms:title "Urban Knowledge Ontology (UKO) v15.16.0"@en ;', 'dcterms:title "Urban Knowledge Ontology (UKO) v15.16.1"@en ;')
e.rep("Companion ontologies: TKO v8.7.2, MLO v1.11.2, REO v1.8.16, FKO v1.2.15 (coordinated release 2026-12-08).",
      "Companion ontologies: TKO v8.7.3, MLO v1.12.0, REO v1.8.17, FKO v1.2.16 (coordinated release 2026-12-09).")
e.rep('rdfs:comment "Version 15.16.0 adds', 'rdfs:comment "Version 15.16.1 widens the comment of uko:derivedFromCrashData to MLO label definitions. Version 15.16.0 adds')
e.rep('rdfs:comment "Marks a class or property whose instances or values depend on crash or injury records. Exports that feed crash-prediction tests must drop such terms."@en .',
      'rdfs:comment "Marks a class, a property or an MLO label definition (mlo:LabelDefinition) whose instances or values depend on crash or injury records. Exports that feed crash-prediction tests must drop such terms and the values of such labels, unless the values come only from a window that ends before the period the test predicts."@en .')
e.rep("#    END OF UKO v15.16.0 ONTOLOGY", "#    END OF UKO v15.16.1 ONTOLOGY")
e.write("uko_ontology_v15_16_1.ttl")

# ---------------- TKO 8.7.3 ----------------
e = Edit("tko_ontology_v8_7_2.ttl")
e.rep("#    Version 8.7.2 - Neurosymbolic Urban Mobility System", "#    Version 8.7.3 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v8.7.3: Coordinated release 2026-12-09 ({SET}).\n#             (1) Imports UKO v15.16.1. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:trip-kg:8.7.2> ;\n    owl:priorVersion <urn:trip-kg:8.7.1> ;\n    owl:imports <urn:urban-kg:15.16.0> ;",
      "owl:versionIRI <urn:trip-kg:8.7.3> ;\n    owl:priorVersion <urn:trip-kg:8.7.2> ;\n    owl:imports <urn:urban-kg:15.16.1> ;")
e.rep('dcterms:title "Trip Knowledge Ontology (TKO) v8.7.2 - Neurosymbolic Urban Mobility"@en ;',
      'dcterms:title "Trip Knowledge Ontology (TKO) v8.7.3 - Neurosymbolic Urban Mobility"@en ;')
e.rep('rdfs:comment "Version 8.7.2 imports', 'rdfs:comment "Version 8.7.3 imports UKO v15.16.1; no term changes. Version 8.7.2 imports')
e.rep("#    END OF TKO v8.7.2 ONTOLOGY", "#    END OF TKO v8.7.3 ONTOLOGY")
e.write("tko_ontology_v8_7_3.ttl")

# ---------------- FKO 1.2.16 ----------------
e = Edit("fko_ontology_v1_2_15.ttl")
e.rep("#    Version 1.2.15 - GeoMetis Over-the-Horizon Risk Model", "#    Version 1.2.16 - GeoMetis Over-the-Horizon Risk Model")
e.rep("#    FKO imports TKO v8.7.2 because fko:hasFreightLoad has", "#    FKO imports TKO v8.7.3 because fko:hasFreightLoad has")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.2.16: Coordinated release 2026-12-09 ({SET}).\n#              (1) Imports TKO v8.7.3. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:freight-kg:1.2.15> ;\n    owl:priorVersion <urn:freight-kg:1.2.14> ;\n    owl:imports <urn:trip-kg:8.7.2> ;",
      "owl:versionIRI <urn:freight-kg:1.2.16> ;\n    owl:priorVersion <urn:freight-kg:1.2.15> ;\n    owl:imports <urn:trip-kg:8.7.3> ;")
e.rep('dcterms:title "Freight Knowledge Ontology (FKO) v1.2.15"@en ;', 'dcterms:title "Freight Knowledge Ontology (FKO) v1.2.16"@en ;')
e.rep("FKO imports TKO v8.7.2 because fko:hasFreightLoad has rdfs:domain", "FKO imports TKO v8.7.3 because fko:hasFreightLoad has rdfs:domain")
e.rep('rdfs:comment "Version 1.2.15 —', 'rdfs:comment "Version 1.2.16 — coordinated-release import alignment (TKO v8.7.3, release set 2026-12-09); no term changes. Version 1.2.15 —')
e.rep("#    END OF FKO v1.2.15 ONTOLOGY", "#    END OF FKO v1.2.16 ONTOLOGY")
e.write("fko_ontology_v1_2_16.ttl")

# ---------------- MLO 1.12.0 ----------------
e = Edit("mlo_ontology_v1_11_2.ttl")
e.rep("#    Version 1.11.2 - Neurosymbolic Urban Mobility System", "#    Version 1.12.0 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v1.12.0: Coordinated release 2026-12-09 ({SET}), from {WHY}.
#              Transportation planning labels and models (labels revised get labelVersion 1.1, or 2.0 where the
#              value type or the rule changes):
#              (A) The dependency fields name the UKO, TKO and REO terms the San Francisco GKG fills. MLO 1.11 cited
#                  terms that UKO declares but no loader fills (uko:hasSidewalk, uko:hasRRFB, uko:bikeFacilityType,
#                  uko:onHIN and others) and terms that no UKO version declares (uko:averageDailyTraffic,
#                  uko:annualVMT, uko:pedestrianAADT, uko:p85Speed, uko:PEDESTRIAN_COLLISION,
#                  uko:BICYCLE_COLLISION). Inputs with no source are named as missing.
#              (B) mlo:GRANULARITY_PLACE: labels that attach to a census tract, neighborhood, district or city;
#                  owl:AllDifferent now lists twelve granularities.
#              (C) Label definitions whose values depend on crash records carry uko:derivedFromCrashData:
#                  traffic_incident_density, vulnerable_road_user_incident_density, segment_traffic_risk_score,
#                  active_mobility_segment_risk_score, active_mobility_route_risk_score and safest_route (six labels).
#              (D) cycling_infrastructure_score is the level of traffic stress (ordinal 1-4 with bounds; Mekuria,
#                  Furth and Nixon 2012); the name stays for continuity with the planner taxonomy.
#              (E) The two incident densities attach to places, set their cut points over the study area, and count
#                  pedestrians and bicyclists only, by the SWITRS involvement flags (motorcyclists are not counted).
#              (F) active_mobility_route has a bracketed rule over the observed routes of active mobility trips,
#                  with the facility definition Evangelos chose on 2026-12-09.
#              (G) The Infrastructure and Safety Risk Model no longer lists its own target as an input.
#              (H) The Active Mobility Intent Model no longer takes traveler_primary_active_intent as an input
#                  (that label is computed from this model's output).
#              (I) shortest_route, fastest_route, safest_route and congestion_profile: same treatment as (A);
#                  shortest_route names the TLP router instead of GraphHopper; tolerances live in the Configuration
#                  Snapshot.
#              (J) traveler_active_mobility_ratio names mlo:ld_active_mobility_route (MLO 1.11 wrote
#                  mlo:active_mobility_route, which does not exist).
#              (K) An active mobility trip is defined by mode: every leg is walking, bicycling, bike share or
#                  scooter (Evangelos, 2026-12-09). The traveler ratio, the weekday profile, the density and the route
#                  risk score use this definition and no longer require active_mobility_route.
#              (L) The High Injury Network is no longer an input to the two segment risk scores (it is built from the
#                  injuries those scores would predict).
#              (M) safest_route uses segment_traffic_risk_score only (transportation planning).
#              (N) The Active Mobility Intent Model takes trip_purpose as an input where the planner taxonomy named
#                  trip_intent.
#              (O) The bidirectional link closure lists every planner consumesLabel link in the other direction.
#              (P) Crash-derived densities may enter a crash-prediction input only when computed over a window that
#                  ends before the predicted period (Evangelos, 2026-12-09); UKO 15.16.1 states the same rule.
#              Imports UKO v15.16.1, TKO v8.7.3 and FKO v1.2.16.
""", count=1)
e.rep("owl:versionIRI <urn:mobility-label-kg:1.11.2> ;\n    owl:priorVersion <urn:mobility-label-kg:1.11.1> ;",
      "owl:versionIRI <urn:mobility-label-kg:1.12.0> ;\n    owl:priorVersion <urn:mobility-label-kg:1.11.2> ;")
e.rep("owl:imports <urn:trip-kg:8.7.2> ;\n    owl:imports <urn:urban-kg:15.16.0> ;\n    owl:imports <urn:freight-kg:1.2.15> ;",
      "owl:imports <urn:trip-kg:8.7.3> ;\n    owl:imports <urn:urban-kg:15.16.1> ;\n    owl:imports <urn:freight-kg:1.2.16> ;")
e.rep('dcterms:title "Mobility Label Ontology (MLO) v1.11.2"@en ;', 'dcterms:title "Mobility Label Ontology (MLO) v1.12.0"@en ;')
e.rep('rdfs:comment "Version 1.11.2 imports', 'rdfs:comment "Version 1.12.0 revises the transportation planning labels and models to match the San Francisco GKG and adds a place granularity. Version 1.11.2 imports')
e.rep("#    END OF MLO v1.11.2 ONTOLOGY", "#    END OF MLO v1.12.0 ONTOLOGY")
e.rep("""#    LABEL DEFINITIONS — TRANSPORTATION PLANNING PERSONA
#    Source: Transportation_Planner_Annotation_Taxonomy_Table.xlsx""",
      """#    LABEL DEFINITIONS — TRANSPORTATION PLANNING PERSONA
#    Source: Transportation_Planner_Annotation_Taxonomy_Table.xlsx, revised in MLO 1.12.0 by
#    docs/planner-labels-review-2026-12-09.md (version 2 of the table records the revised set)""")

# (B) place granularity
e.rep("""mlo:hasAttachmentGranularity rdf:type owl:ObjectProperty ;""",
      """mlo:GRANULARITY_PLACE rdf:type owl:NamedIndividual, mlo:AttachmentGranularity ;
    rdfs:label "Place"@en ;
    rdfs:comment "Label attaches to an area: a uko:CensusTract, a uko:CityBlock, a uko:Neighborhood, a uko:District or a uko:City. A place label's values are stored as uko:PlaceStatistic, as the GKG stores other per-place statistics. Place labels may aggregate over a stated time window."@en .

mlo:hasAttachmentGranularity rdf:type owl:ObjectProperty ;""")
e.rep("""                          mlo:GRANULARITY_FLEET mlo:GRANULARITY_TRAVELER mlo:GRANULARITY_TEMPORAL_AGGREGATE ) .""",
      """                          mlo:GRANULARITY_FLEET mlo:GRANULARITY_TRAVELER mlo:GRANULARITY_TEMPORAL_AGGREGATE
                          mlo:GRANULARITY_PLACE ) .""")

# (A) pedestrian_infrastructure_score
replace_block(e, "ld_pedestrian_infrastructure_score", block(
    "ld_pedestrian_infrastructure_score", "pedestrian_infrastructure_score",
    "Quality of the pedestrian infrastructure on and along a road segment, from 0.0 (poor) to 1.0 (good). No weighting of the inputs is defined; a value may be computed only after a weighting is approved and recorded in the Configuration Snapshot. Until then the inputs serve planners as separate GKG attributes.",
    "InfrastructureSafetyFamily", "GRANULARITY_SEGMENT", "NUMERIC_SCORE", "0.0–1.0", "SCORING_FUNCTION",
    "Scoring function over these GKG inputs: sidewalks linked to the road segment (uko:SidewalkSegment through uko:alongsideOf); sidewalk width, surface and lighting where comfort observations record them (uko:ComfortObservation with uko:VAR_SIDEWALK_WIDTH_M, uko:VAR_SURFACE and uko:VAR_LIT); crosswalks (uko:Crosswalk) and crosswalk treatments (uko:InstalledCountermeasure of type uko:ContinentalCrosswalk or uko:RaisedCrosswalk, through uko:countermeasureOn); signal control at the segment's intersection nodes (uko:hasControlType); curb ramps (uko:CurbRamp through uko:curbRampAt) and their condition (uko:VAR_CURB_RAMP_CONDITION_SCORE). Inputs with no source in the GKG: sidewalk condition, a buffer between sidewalk and traffic, pedestrian hybrid beacons and rectangular rapid flashing beacons. UKO declares uko:sidewalkCondition, uko:hasBuffer, uko:bufferWidth, uko:hasPHB and uko:hasRRFB, but no loader fills them.",
    "uko:SidewalkSegment, uko:alongsideOf, uko:ComfortObservation (uko:VAR_SIDEWALK_WIDTH_M, uko:VAR_SURFACE, uko:VAR_LIT, uko:VAR_CURB_RAMP_CONDITION_SCORE), uko:Crosswalk, uko:InstalledCountermeasure, uko:countermeasureOn, uko:hasControlType, uko:CurbRamp, uko:curbRampAt",
    "none", "Mapillary street imagery (optional; not in the GKG)", "SETUP_PHASE", "STATIC", False, "1.1"))

# (D) cycling_infrastructure_score
replace_block(e, "ld_cycling_infrastructure_score", block(
    "ld_cycling_infrastructure_score", "cycling_infrastructure_score",
    "Bicycling level of traffic stress of the road segment, from 1 (lowest stress) to 4 (highest stress), by Mekuria, Furth and Nixon (2012), Low-Stress Bicycling and Network Connectivity, Mineta Transportation Institute Report 11-19, Tables 2 to 4. Lower values mean better cycling conditions. The label keeps its name from the planner taxonomy, but its value is the level of traffic stress and not a 0-1 score, because a rescaled level would carry no more information. Where the inputs do not fix one level, the label carries a lower and an upper bound.",
    "InfrastructureSafetyFamily", "GRANULARITY_SEGMENT", "ORDINAL", "1, 2, 3, 4; or a lower and an upper bound between 1 and 4", "GKG_LOOKUP",
    "GKG lookup of uko:levelOfTrafficStress, or of uko:levelOfTrafficStressLowerBound and uko:levelOfTrafficStressUpperBound when the inputs do not fix one level. The GKG computes the level from the posted speed limit, the lane count and the bikeway class (uko:bikewayClass); a segment with a Class I or Class IV bikeway is level 1.",
    "uko:levelOfTrafficStress, uko:levelOfTrafficStressLowerBound, uko:levelOfTrafficStressUpperBound, uko:bikewayClass",
    "none", "none", "SETUP_PHASE", "STATIC", False, "2.0"))

# (C, E) the two incident densities
DENS_GEN = ("Count the crash records (reo:HistoricalIncidentRecord) {filt}that are attached to the place's road segments "
            "(reo:onRoadSegment) or intersection nodes (reo:atIntersectionNode) within a stated window, counting each "
            "crash once; divide the count by the length of the road segments in the place (for a census tract, the "
            "uko:RoadSegment entities linked by uko:withinCensusTract) and by the window's length in years. The cut points "
            "for Low, Medium and High come from the distribution of the places in the study area and are recorded with "
            "the window in the Configuration Snapshot. The value shows where crashes concentrate, not the risk per "
            "traveler, because it uses no traffic volume.")
replace_block(e, "ld_traffic_incident_density", block(
    "ld_traffic_incident_density", "traffic_incident_density",
    "Density class of police-reported traffic crashes in a place (a census tract by default): crashes per kilometer of road per year over a stated window, classed Low, Medium or High. Values are crash-derived: they may enter a crash-prediction input only when computed over a window that ends before the predicted period.",
    "InfrastructureSafetyFamily", "GRANULARITY_PLACE", "ORDINAL", "Low, Medium, High", "GEOSPATIAL_AGGREGATION",
    DENS_GEN.format(filt=""),
    "reo:HistoricalIncidentRecord, reo:onRoadSegment, reo:atIntersectionNode, uko:RoadSegment, uko:withinCensusTract",
    "none", TIMS, "SETUP_PHASE", "STATIC", False, "2.0", crash=True))
replace_block(e, "ld_vulnerable_road_user_incident_density", block(
    "ld_vulnerable_road_user_incident_density", "vulnerable_road_user_incident_density",
    "Density class of police-reported crashes involving a pedestrian or a cyclist in a place (a census tract by default): such crashes per kilometer of road per year over a stated window, classed Low, Medium or High. Motorcyclists are not counted, following the planner taxonomy, which names pedestrians and cyclists. Values are crash-derived: they may enter a crash-prediction input only when computed over a window that ends before the predicted period.",
    "InfrastructureSafetyFamily", "GRANULARITY_PLACE", "ORDINAL", "Low, Medium, High", "GEOSPATIAL_AGGREGATION",
    DENS_GEN.format(filt="that involve a pedestrian or a bicyclist (reo:isPedestrianCollision or reo:isBicycleCollision true, the SWITRS involvement flags) ") +
    " reo:isVulnerableUserCollision is not used, because its definition can include motorcyclists.",
    "reo:HistoricalIncidentRecord, reo:isPedestrianCollision, reo:isBicycleCollision, reo:onRoadSegment, reo:atIntersectionNode, uko:RoadSegment, uko:withinCensusTract",
    "none", TIMS, "SETUP_PHASE", "STATIC", False, "2.0", crash=True))

# (A, C) segment_traffic_risk_score
replace_block(e, "ld_segment_traffic_risk_score", block(
    "ld_segment_traffic_risk_score", "segment_traffic_risk_score",
    "Predictive composite risk score for a road segment combining crash history, traffic volumes, road attributes and exposure of pedestrians and cyclists. The primary target variable for the Infrastructure & Safety Risk Model in the Transportation Planning context.",
    "InfrastructureSafetyFamily", "GRANULARITY_SEGMENT", "NUMERIC_SCORE", "0.0–1.0", "SUPERVISED_ML",
    "Predictive model of crashes on the segment (reo:HistoricalIncidentRecord through reo:onRoadSegment). Inputs: functional system (uko:fhwaFunctionalSystem), traffic volume (uko:TrafficVolumeObservation through uko:hasVolumeObservation; state-reported AADT covers only part of the network), level of traffic stress and the two incident density labels. The incident densities are crash-derived and may enter only when computed over a window that ends before the period the model predicts. The High Injury Network is not an input, because it is built from the injuries the model predicts. The GKG has no source for pedestrian counts or 85th-percentile speeds. This is the transportation planning counterpart of the fleet label segment_risk_score; the two share GKG inputs but have different model objectives.",
    "reo:HistoricalIncidentRecord, reo:onRoadSegment, uko:TrafficVolumeObservation, uko:hasVolumeObservation, uko:fhwaFunctionalSystem, uko:levelOfTrafficStress",
    "none", TIMS + "; HPMS traffic volumes", "SETUP_PHASE", "STATIC", True, "1.1",
    extra="    mlo:requiredInputLabel mlo:ld_traffic_incident_density ;\n    mlo:requiredInputLabel mlo:ld_vulnerable_road_user_incident_density ;\n",
    crash=True))

# (F) active_mobility_route
replace_block(e, "ld_active_mobility_route", block(
    "ld_active_mobility_route", "active_mobility_route",
    "Yes when every segment of an active mobility trip's observed route is a designated active mobility facility; No when at least one segment is not. An active mobility trip is " + AMT + ". Other trips, and trips without an observed route, get no value.",
    "ActiveMobilityFamily", "GRANULARITY_TRIP", "BINARY", "Yes, No", "RULE_BASED",
    "Rule, applied to an active mobility trip: label = Yes if and only if every segment s of the trip's observed, map-matched route meets condition (1) or condition (2); otherwise label = No. (1) s is a uko:PedestrianNetworkEdge (which includes sidewalk segments and crosswalks), a uko:Trail or a uko:Cycleway. (2) s is a uko:RoadSegment whose uko:bikewayClass includes uko:BIKEWAY_CLASS_I, uko:BIKEWAY_CLASS_II or uko:BIKEWAY_CLASS_IV, or, for a walking leg, a uko:RoadSegment that a uko:SidewalkSegment runs along (uko:alongsideOf). A Class III bike route alone does not qualify. The rule needs the route the traveler used; a route that a router computed between the trip's ends does not show it. Evangelos chose this facility definition on 2026-12-09.",
    "tko:hasModality, tko:usesModality, uko:PedestrianNetworkEdge, uko:Trail, uko:Cycleway, uko:RoadSegment, uko:bikewayClass, uko:SidewalkSegment, uko:alongsideOf",
    "Observed, map-matched route (GPS trace)", "none", "STAGE_4", "TRIP_TIME", False, "2.0"))

# (A) active_mobility_intent: dependency field only
e.rep('''    mlo:gkgDependency "uko:PointOfInterest type hierarchy, uko:hasSidewalk, uko:bikeFacilityType" ;
    mlo:telematicsDependency "GPS trace" ;
    mlo:externalDataDependency "none" ;
    mlo:requiredInputLabel mlo:ld_active_mobility_route ;
    mlo:hasPipelineStage mlo:STAGE_5 ;
    mlo:hasTemporality mlo:TRIP_TIME ;
    mlo:isTargetVariable "true"^^xsd:boolean ;
    mlo:labelVersion "1.0" ;''',
      '''    mlo:gkgDependency "uko:PointOfInterest type hierarchy, uko:SidewalkSegment, uko:alongsideOf, uko:bikewayClass" ;
    mlo:telematicsDependency "GPS trace" ;
    mlo:externalDataDependency "none" ;
    mlo:requiredInputLabel mlo:ld_active_mobility_route ;
    mlo:hasPipelineStage mlo:STAGE_5 ;
    mlo:hasTemporality mlo:TRIP_TIME ;
    mlo:isTargetVariable "true"^^xsd:boolean ;
    mlo:labelVersion "1.1" ;''')

# (J) traveler_active_mobility_ratio
e.rep('''    mlo:generationDescription "active_mobility_trip_count / total_trip_count for the traveler over the analysis period. Requires mlo:active_mobility_route label to be available for all trips in scope."@en ;''',
      '''    mlo:generationDescription "active_mobility_trip_count / total_trip_count for the traveler over the analysis period, where an active mobility trip is a trip with active_mobility_route = Yes. Requires the mlo:ld_active_mobility_route label for all trips in scope."@en ;''')
e.rep('''    mlo:requiredInputLabel mlo:ld_active_mobility_route ;
    mlo:hasPipelineStage mlo:BATCH_AGGREGATE ;
    mlo:hasTemporality mlo:HISTORICAL_AGGREGATE ;
    mlo:isTargetVariable "false"^^xsd:boolean ;
    mlo:labelVersion "1.0" ;
    mlo:isDeprecated "false"^^xsd:boolean .

mlo:ld_traveler_active_mobility_temporal_profile''',
      '''    mlo:requiredInputLabel mlo:ld_active_mobility_route ;
    mlo:hasPipelineStage mlo:BATCH_AGGREGATE ;
    mlo:hasTemporality mlo:HISTORICAL_AGGREGATE ;
    mlo:isTargetVariable "false"^^xsd:boolean ;
    mlo:labelVersion "1.1" ;
    mlo:isDeprecated "false"^^xsd:boolean .

mlo:ld_traveler_active_mobility_temporal_profile''')

# (I) route labels and congestion_profile
replace_block(e, "ld_shortest_route", block(
    "ld_shortest_route", "shortest_route",
    "Binary flag indicating whether the observed route was the shortest viable route by network distance between origin and destination.",
    "RouteLevelFamily", "GRANULARITY_ROUTE", "BINARY", "Yes, No", "RULE_BASED",
    "Compare the observed route's network distance with the shortest-distance alternative that the TLP router (OSRM in the current build) returns between the same origin and destination for the trip's mode. Flag Yes if the observed route is within a tolerance of the shortest distance; the tolerance is set in the Configuration Snapshot.",
    "uko:RoadSegment, uko:PedestrianNetworkEdge (network geometry)", "Observed, map-matched route (GPS trace)", "none",
    "STAGE_4", "TRIP_TIME", False, "1.1"))
replace_block(e, "ld_fastest_route", block(
    "ld_fastest_route", "fastest_route",
    "Binary flag indicating whether the observed route was the lowest-travel-time route given conditions at trip time.",
    "RouteLevelFamily", "GRANULARITY_ROUTE", "BINARY", "Yes, No", "RULE_BASED",
    "Compare the observed route's travel time with the fastest alternative under segment speeds at trip time (congestion_profile inputs). Flag Yes if the observed route is within a tolerance of the fastest travel time; the tolerance is set in the Configuration Snapshot. Segment speeds by time of day have no source in the GKG and no UKO term.",
    "uko:RoadSegment (network geometry); segment speeds by time of day (no UKO term; no source in the GKG)", "GPS timestamps", "HERE or INRIX segment speeds (not in the GKG)",
    "STAGE_4", "TRIP_TIME", False, "1.1", extra="    mlo:requiredInputLabel mlo:ld_congestion_profile ;\n"))
replace_block(e, "ld_safest_route", block(
    "ld_safest_route", "safest_route",
    "Binary flag indicating whether the observed route was the lowest-risk alternative available, measured by the length-weighted mean of segment_traffic_risk_score (transportation planning).",
    "RouteLevelFamily", "GRANULARITY_ROUTE", "BINARY", "Yes, No", "RULE_BASED",
    "Compare the observed route's length-weighted mean segment_traffic_risk_score with that of the Stage 2 alternative routes. Flag Yes if the observed route is within a tolerance of the lowest-risk alternative; the tolerance is set in the Configuration Snapshot. Values are crash-derived because segment_traffic_risk_score is.",
    "uko:RoadSegment (network geometry)", "Observed, map-matched route (GPS trace)", "none",
    "STAGE_4", "TRIP_TIME", False, "2.0", extra="    mlo:requiredInputLabel mlo:ld_segment_traffic_risk_score ;\n", crash=True))
e.rep('''    mlo:generationDescription "Derived from real-time traffic data provider (HERE, INRIX) speed ratio data: actual speed / free-flow speed across time-of-day bins. Consistent: always congested. Peak_period: congested only during AM/PM peak windows. Irregular: variable."@en ;
    mlo:gkgDependency "uko:p85Speed, uko:p50Speed" ;''',
      '''    mlo:generationDescription "Derived from real-time traffic data provider (HERE, INRIX) speed ratio data: actual speed / free-flow speed across time-of-day bins. Consistent: always congested. Peak_period: congested only during AM/PM peak windows. Irregular: variable. Segment speeds by time of day have no source in the GKG and no UKO term."@en ;
    mlo:gkgDependency "uko:RoadSegment; segment speeds by time of day (no UKO term; no source in the GKG)" ;''')
e.rep('''    mlo:externalDataDependency "HERE Traffic API or INRIX congestion feed" ;
    mlo:hasPipelineStage mlo:STAGE_3 ;
    mlo:hasTemporality mlo:TRIP_TIME ;
    mlo:isTargetVariable "false"^^xsd:boolean ;
    mlo:labelVersion "1.0" ;''',
      '''    mlo:externalDataDependency "HERE Traffic API or INRIX congestion feed" ;
    mlo:hasPipelineStage mlo:STAGE_3 ;
    mlo:hasTemporality mlo:TRIP_TIME ;
    mlo:isTargetVariable "false"^^xsd:boolean ;
    mlo:labelVersion "1.1" ;''')

# (A, C) active mobility risk labels
replace_block(e, "ld_active_mobility_segment_risk_score", block(
    "ld_active_mobility_segment_risk_score", "active_mobility_segment_risk_score",
    "Composite risk score for a road segment specific to pedestrians and cyclists. Distinct from the general segment_traffic_risk_score: weights factors that matter to pedestrians and cyclists (their crash history, missing cycling and pedestrian infrastructure) more heavily.",
    "InfrastructureSafetyFamily", "GRANULARITY_SEGMENT", "NUMERIC_SCORE", "0.0–1.0", "SUPERVISED_ML",
    "Predictive model with inputs weighted toward pedestrians and cyclists: vulnerable_road_user_incident_density, pedestrian_infrastructure_score, cycling_infrastructure_score (level of traffic stress) and traffic volume (uko:TrafficVolumeObservation). The crash-derived density may enter only when computed over a window that ends before the period the model predicts. The High Injury Network is not an input, because it is built from the injuries the model predicts. The GKG has no source for pedestrian counts or 85th-percentile speeds, and pedestrian_infrastructure_score has no approved weighting.",
    "uko:TrafficVolumeObservation, uko:hasVolumeObservation, uko:levelOfTrafficStress, uko:bikewayClass, uko:SidewalkSegment, uko:alongsideOf",
    "none", TIMS, "SETUP_PHASE", "STATIC", False, "1.1",
    extra="    mlo:requiredInputLabel mlo:ld_vulnerable_road_user_incident_density ;\n    mlo:requiredInputLabel mlo:ld_pedestrian_infrastructure_score ;\n    mlo:requiredInputLabel mlo:ld_cycling_infrastructure_score ;\n",
    crash=True))
e.rep('''    mlo:requiredInputLabel mlo:ld_active_mobility_segment_risk_score ;
    mlo:requiredInputLabel mlo:ld_active_mobility_route ;
    mlo:hasPipelineStage mlo:STAGE_4 ;
    mlo:hasTemporality mlo:TRIP_TIME ;
    mlo:isTargetVariable "false"^^xsd:boolean ;
    mlo:labelVersion "1.0" ;''',
      '''    mlo:requiredInputLabel mlo:ld_active_mobility_segment_risk_score ;
    mlo:requiredInputLabel mlo:ld_active_mobility_route ;
    mlo:hasPipelineStage mlo:STAGE_4 ;
    mlo:hasTemporality mlo:TRIP_TIME ;
    mlo:isTargetVariable "false"^^xsd:boolean ;
    uko:derivedFromCrashData "true"^^xsd:boolean ;
    uko:crashDerivationBasis "stated" ;
    mlo:labelVersion "1.1" ;''')

# (B) active_mobility_density attaches to a place
e.rep("""    mlo:hasLabelFamily mlo:ActiveMobilityFamily ;
    mlo:hasAttachmentGranularity mlo:GRANULARITY_TEMPORAL_AGGREGATE ;
    mlo:hasValueType mlo:ORDINAL ;
    mlo:permittedValues "Low, Medium, High" ;""", """    mlo:hasLabelFamily mlo:ActiveMobilityFamily ;
    mlo:hasAttachmentGranularity mlo:GRANULARITY_PLACE ;
    mlo:hasValueType mlo:ORDINAL ;
    mlo:permittedValues "Low, Medium, High" ;""")
e.rep("""    mlo:requiredInputLabel mlo:ld_active_mobility_route ;
    mlo:hasPipelineStage mlo:BATCH_AGGREGATE ;
    mlo:hasTemporality mlo:HISTORICAL_AGGREGATE ;
    mlo:isTargetVariable "false"^^xsd:boolean ;
    mlo:labelVersion "1.0" ;
    mlo:isDeprecated "false"^^xsd:boolean .

mlo:ld_active_mobility_intent""", """    mlo:requiredInputLabel mlo:ld_active_mobility_route ;
    mlo:hasPipelineStage mlo:BATCH_AGGREGATE ;
    mlo:hasTemporality mlo:HISTORICAL_AGGREGATE ;
    mlo:isTargetVariable "false"^^xsd:boolean ;
    mlo:labelVersion "2.0" ;
    mlo:isDeprecated "false"^^xsd:boolean .

mlo:ld_active_mobility_intent""")

# (G) and (H): the inverse links in the bidirectional closure section
e.rep("mlo:ld_traveler_primary_active_intent mlo:consumedByModel mlo:model_active_mobility_intent .\n", "")
e.rep("mlo:ld_segment_traffic_risk_score mlo:consumedByModel mlo:model_infrastructure_safety_risk .\n", "")

# (G) and (H) model inputs
e.rep('''    mlo:consumesLabel mlo:ld_segment_traffic_risk_score ;
    mlo:consumesLabel mlo:ld_traffic_incident_density ;''', '''    mlo:consumesLabel mlo:ld_traffic_incident_density ;''')
e.rep('''    mlo:consumesLabel mlo:ld_active_mobility_route ;
    mlo:consumesLabel mlo:ld_traveler_primary_active_intent ;
    mlo:producesLabel mlo:ld_active_mobility_intent ;''', '''    mlo:consumesLabel mlo:ld_active_mobility_route ;
    mlo:producesLabel mlo:ld_active_mobility_intent ;''')
# (K) active mobility trip by mode
def label_rep(name, old, new):
    m = re.search(r"^mlo:" + name + r" rdf:type owl:NamedIndividual, mlo:LabelDefinition ;\n(?:.*\n)*?.* \.\n", e.s, re.M)
    blk = m.group(0)
    if blk.count(old) != 1:
        raise SystemExit(f"{name}: expected one {old[:60]!r}")
    e.s = e.s.replace(blk, blk.replace(old, new))
RIL = "    mlo:requiredInputLabel mlo:ld_active_mobility_route ;\n"
label_rep("ld_active_mobility_density", "Counts active mobility trip origins (trips where active_mobility_route = Yes) within census block or tract boundaries",
          "Counts the origins of active mobility trips (" + AMT + ") within census tract or city block (uko:CityBlock) boundaries")
label_rep("ld_active_mobility_density", "within a defined geographic area (census block or tract).", "within a defined geographic area (census tract or city block).")
label_rep("ld_active_mobility_density", RIL, "")
label_rep("ld_active_mobility_intent", "Captures why the traveler made this walking or cycling trip.",
          "Captures why the traveler made this active mobility trip (" + AMT + ").")
label_rep("ld_traveler_active_mobility_ratio", "that were active mobility trips (active_mobility_route = Yes).",
          "that were active mobility trips (" + AMT + ").")
label_rep("ld_traveler_active_mobility_ratio", "active_mobility_trip_count / total_trip_count for the traveler over the analysis period, where an active mobility trip is a trip with active_mobility_route = Yes. Requires the mlo:ld_active_mobility_route label for all trips in scope.",
          "active_mobility_trip_count / total_trip_count for the traveler over the analysis period, where an active mobility trip is " + AMT + ".")
label_rep("ld_traveler_active_mobility_ratio", RIL, "")
label_rep("ld_traveler_active_mobility_ratio", 'mlo:labelVersion "1.1" ;', 'mlo:labelVersion "2.0" ;')
label_rep("ld_traveler_active_mobility_temporal_profile", "Thresholds configurable in Configuration Snapshot.",
          "An active trip is " + AMT + ". Thresholds configurable in Configuration Snapshot.")
label_rep("ld_traveler_active_mobility_temporal_profile", RIL, "")
label_rep("ld_traveler_active_mobility_temporal_profile", 'mlo:labelVersion "1.0" ;', 'mlo:labelVersion "2.0" ;')
label_rep("ld_active_mobility_route_risk_score", "Aggregated risk score for an active mobility trip's entire route.",
          "Aggregated risk score for an active mobility trip's entire route, where an active mobility trip is " + AMT + ".")
label_rep("ld_active_mobility_route_risk_score", RIL, "")
label_rep("ld_active_mobility_route_risk_score", 'mlo:labelVersion "1.1" ;', 'mlo:labelVersion "2.0" ;')
# (N) intent model takes trip_purpose
e.rep("""    mlo:consumesLabel mlo:ld_active_mobility_route ;
    mlo:producesLabel mlo:ld_active_mobility_intent ;""", """    mlo:consumesLabel mlo:ld_active_mobility_route ;
    mlo:consumesLabel mlo:ld_trip_purpose ;
    mlo:producesLabel mlo:ld_active_mobility_intent ;""")
label_rep("ld_active_mobility_intent", "    mlo:requiredInputLabel mlo:ld_active_mobility_route ;\n",
          "    mlo:requiredInputLabel mlo:ld_active_mobility_route ;\n    mlo:requiredInputLabel mlo:ld_trip_purpose ;\n")
label_rep("ld_active_mobility_intent", 'mlo:labelVersion "1.1" ;', 'mlo:labelVersion "2.0" ;')
e.rep("mlo:ld_active_mobility_route mlo:consumedByModel mlo:model_active_mobility_intent .\n",
      "mlo:ld_active_mobility_route mlo:consumedByModel mlo:model_active_mobility_intent .\nmlo:ld_trip_purpose mlo:consumedByModel mlo:model_active_mobility_intent .\n")

# (O) missing inverse links for planner models
e.rep("mlo:ld_cycling_infrastructure_score mlo:consumedByModel mlo:model_infrastructure_safety_risk .\n",
      "mlo:ld_cycling_infrastructure_score mlo:consumedByModel mlo:model_infrastructure_safety_risk .\n"
      "mlo:ld_active_mobility_segment_risk_score mlo:consumedByModel mlo:model_infrastructure_safety_risk .\n"
      "mlo:ld_active_mobility_route_risk_score mlo:consumedByModel mlo:model_infrastructure_safety_risk .\n")
e.rep("mlo:ld_traveler_primary_active_intent mlo:consumedByModel mlo:model_traveler_behavior_segmentation .\n",
      "mlo:ld_traveler_primary_active_intent mlo:consumedByModel mlo:model_traveler_behavior_segmentation .\n"
      "mlo:ld_traveler_active_mobility_ratio mlo:consumedByModel mlo:model_active_mobility_adoption .\n"
      "mlo:ld_traveler_active_mobility_temporal_profile mlo:consumedByModel mlo:model_active_mobility_adoption .\n"
      "mlo:ld_traveler_active_mobility_ratio mlo:consumedByModel mlo:model_population_segmentation .\n"
      "mlo:ld_traveler_active_mobility_temporal_profile mlo:consumedByModel mlo:model_population_segmentation .\n")

for model in ("model_active_mobility_intent", "model_infrastructure_safety_risk"):
    m = re.search(r"^mlo:" + model + r" rdf:type owl:NamedIndividual, mlo:AnalyticsModel ;\n(?:.*\n)*?.* \.\n", e.s, re.M)
    blk = m.group(0)
    assert blk.count('mlo:modelVersion "1.0" ;') == 1, model
    e.s = e.s.replace(blk, blk.replace('mlo:modelVersion "1.0" ;', 'mlo:modelVersion "1.1" ;'))
e.write("mlo_ontology_v1_12_0.ttl")

# ---------------- REO 1.8.17 ----------------
e = Edit("reo_ontology_v1_8_16.ttl")
e.rep("#    Version 1.8.16 - Neurosymbolic Urban Mobility System", "#    Version 1.8.17 - Neurosymbolic Urban Mobility System")
e.rep("""#    UKO v15.16.0 ← (imported by) REO v1.8.16
#    TKO v8.7.2  ← (imported by) REO v1.8.16
#    MLO v1.11.2 ← (imported by) REO v1.8.16""", """#    UKO v15.16.1 ← (imported by) REO v1.8.17
#    TKO v8.7.3  ← (imported by) REO v1.8.17
#    MLO v1.12.0 ← (imported by) REO v1.8.17""")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.8.17: Coordinated release 2026-12-09 ({SET}).\n#              (1) Imports UKO v15.16.1, TKO v8.7.3 and MLO v1.12.0. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:route-event-kg:1.8.16> ;\n    owl:priorVersion <urn:route-event-kg:1.8.15> ;",
      "owl:versionIRI <urn:route-event-kg:1.8.17> ;\n    owl:priorVersion <urn:route-event-kg:1.8.16> ;")
e.rep("owl:imports <urn:urban-kg:15.16.0> ;\n    owl:imports <urn:trip-kg:8.7.2> ;\n    owl:imports <urn:mobility-label-kg:1.11.2> ;",
      "owl:imports <urn:urban-kg:15.16.1> ;\n    owl:imports <urn:trip-kg:8.7.3> ;\n    owl:imports <urn:mobility-label-kg:1.12.0> ;")
e.rep('dcterms:title "Route Event Ontology (REO) v1.8.16"@en ;', 'dcterms:title "Route Event Ontology (REO) v1.8.17"@en ;')
e.rep('rdfs:comment "v1.8.16 imports', 'rdfs:comment "v1.8.17 imports UKO v15.16.1, TKO v8.7.3 and MLO v1.12.0; no term changes. v1.8.16 imports')
e.rep("#    END OF REO v1.8.16 ONTOLOGY", "#    END OF REO v1.8.17 ONTOLOGY")
e.write("reo_ontology_v1_8_17.ttl")
