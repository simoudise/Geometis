"""Coordinated release 2026-12-07b: UKO 15.14.0, TKO 8.7.0, FKO 1.2.13, MLO 1.11.0, REO 1.8.14.

Source: Evangelos's decisions of 2026-12-07 13:30 on his "Weather Ontology.xlsx" (Google Drive, July 2024): the trip
weather categories go into TKO, augmented where the spreadsheet is incomplete; AMS precipitation thresholds;
visibility and cloud cover loaded; apparent temperature by the National Weather Service rule.
- UKO 15.14.0 (tools/uko_15_14_0_additions.ttl): station variables for dew point, visibility, cloud cover, apparent
  temperature and present weather; uko:PROC_NWS_APPARENT_TEMPERATURE; uko:categoryValue's domain widens from
  uko:ComfortObservation to uko:MeasuredValue (present weather and an obscured sky are categorical).
- TKO 8.7.0 (tools/tko_8_7_0_additions.ttl): eight weather category classes under tko:WeatherCondition with their
  bands, tko:weatherStation, four numeric trip weather properties, at most one category per dimension on a trip;
  tko:weatherType and tko:hasWeatherCondition deprecated in favor of the categories and tko:tripWeatherCondition.
- MLO 1.11.0 (tools/mlo_1_11_0_additions.ttl): eight trip weather label definitions; mlo:ld_weather_overlay now
  derives its categories from the TKO categories and the GKG's NOAA station records.
- REO 1.8.14, FKO 1.2.13: import alignment only.
Run from 01-ontologies/.
"""
import pathlib
src = open(pathlib.Path(__file__).with_name("make_release_2026_11_22b.py"), encoding="utf-8").read()
ns = {}
exec(src.split("\n# ---------------- UKO")[0], ns)
Edit = ns["Edit"]
SET = "release set: UKO v15.14.0, TKO v8.7.0, MLO v1.11.0, REO v1.8.14, FKO v1.2.13"
NOTE = "Import alignment only; no term added or changed"
WX = "Evangelos's decisions of 2026-12-07 on his Weather Ontology spreadsheet"

e = Edit("uko_ontology_v15_13_1.ttl")
e.rep("#    Version 15.13.1 - Neurosymbolic Urban Mobility System", "#    Version 15.14.0 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v15.14.0: Coordinated release 2026-12-07b ({SET}; Synapse Partners), from {WX}.
#               (1) Station weather variables for dew point, visibility, cloud cover, apparent temperature and present
#                   weather; uko:PROC_NWS_APPARENT_TEMPERATURE.
#               (2) uko:categoryValue's domain widens from uko:ComfortObservation to uko:MeasuredValue.
""", count=1)
e.rep("owl:versionIRI <urn:urban-kg:15.13.1> ;\n    owl:priorVersion <urn:urban-kg:15.13.0> ;",
      "owl:versionIRI <urn:urban-kg:15.14.0> ;\n    owl:priorVersion <urn:urban-kg:15.13.1> ;")
e.rep('dcterms:title "Urban Knowledge Ontology (UKO) v15.13.1"@en ;', 'dcterms:title "Urban Knowledge Ontology (UKO) v15.14.0"@en ;')
e.rep("Companion ontologies: TKO v8.6.3, MLO v1.10.1, REO v1.8.13, FKO v1.2.12 (coordinated release 2026-12-07).",
      "Companion ontologies: TKO v8.7.0, MLO v1.11.0, REO v1.8.14, FKO v1.2.13 (coordinated release 2026-12-07b).")
e.rep('rdfs:comment "Version 15.13.1 adds', 'rdfs:comment "Version 15.14.0 adds station visibility, cloud cover, dew point, apparent temperature and present weather. Version 15.13.1 adds')
e.rep("""uko:categoryValue rdf:type owl:DatatypeProperty, owl:FunctionalProperty ;
    rdfs:domain uko:ComfortObservation ;
    rdfs:range xsd:string ;
    rdfs:label "category value"@en ;
    rdfs:comment "The value of a categorical comfort variable, such as a surface term."@en .""",
      """uko:categoryValue rdf:type owl:DatatypeProperty, owl:FunctionalProperty ;
    rdfs:domain uko:MeasuredValue ;
    rdfs:range xsd:string ;
    rdfs:label "category value"@en ;
    rdfs:comment "The value of a categorical variable, such as a surface term or a present-weather report. Before 15.14.0 the domain was uko:ComfortObservation."@en .""")
e.before_end("#    END OF UKO v15.13.1 ONTOLOGY", open("tools/uko_15_14_0_additions.ttl", encoding="utf-8").read())
e.rep("#    END OF UKO v15.13.1 ONTOLOGY", "#    END OF UKO v15.14.0 ONTOLOGY")
e.write("uko_ontology_v15_14_0.ttl")

e = Edit("tko_ontology_v8_6_3.ttl")
e.rep("#    Version 8.6.3 - Neurosymbolic Urban Mobility System", "#    Version 8.7.0 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v8.7.0: Coordinated release 2026-12-07b ({SET}), from {WX}.
#             (1) Imports UKO v15.14.0.
#             (2) Trip weather categories (tko:TemperatureBand, tko:ApparentTemperatureBand, tko:PrecipitationBand,
#                 tko:WindBand, tko:HumidityBand, tko:CloudCoverBand, tko:VisibilityBand, tko:WeatherTypeCategory) under
#                 tko:WeatherCondition, with band bounds and units; at most one category per dimension on a trip.
#             (3) tko:weatherStation; tko:apparentTemperatureFahrenheit, tko:windSpeedMph, tko:relativeHumidityPercent,
#                 tko:cloudCoverOktas.
#             (4) tko:weatherType and tko:hasWeatherCondition deprecated (use the categories and tko:tripWeatherCondition).
""", count=1)
e.rep("owl:versionIRI <urn:trip-kg:8.6.3> ;\n    owl:priorVersion <urn:trip-kg:8.6.2> ;\n    owl:imports <urn:urban-kg:15.13.1> ;",
      "owl:versionIRI <urn:trip-kg:8.7.0> ;\n    owl:priorVersion <urn:trip-kg:8.6.3> ;\n    owl:imports <urn:urban-kg:15.14.0> ;")
e.rep('dcterms:title "Trip Knowledge Ontology (TKO) v8.6.3 - Neurosymbolic Urban Mobility"@en ;',
      'dcterms:title "Trip Knowledge Ontology (TKO) v8.7.0 - Neurosymbolic Urban Mobility"@en ;')
e.rep('rdfs:comment "Version 8.6.3 imports', 'rdfs:comment "Version 8.7.0 adds trip weather categories from the Weather Ontology spreadsheet and imports UKO v15.14.0. Version 8.6.3 imports')
e.rep("""tko:hasWeatherCondition rdf:type owl:ObjectProperty ;
    rdfs:domain tko:Trip ;
    rdfs:range tko:WeatherCondition .""",
      """tko:hasWeatherCondition rdf:type owl:ObjectProperty ;
    rdfs:domain tko:Trip ;
    rdfs:range tko:WeatherCondition ;
    owl:deprecated "true"^^xsd:boolean ;
    rdfs:comment "Deprecated in 8.7.0: duplicates tko:tripWeatherCondition, which the weather categories use."@en .""")
e.rep('''    rdfs:comment "Weather type: CLEAR, CLOUDY, RAIN, HEAVY_RAIN, FOG, SNOW."@en ;''',
      '''    rdfs:comment "Weather type: CLEAR, CLOUDY, RAIN, HEAVY_RAIN, FOG, SNOW. Deprecated in 8.7.0: use tko:tripWeatherCondition with a tko:WeatherTypeCategory and a tko:PrecipitationBand."@en ;
    owl:deprecated "true"^^xsd:boolean ;''')
e.before_end("#    END OF TKO v8.6.3 ONTOLOGY", open("tools/tko_8_7_0_additions.ttl", encoding="utf-8").read())
e.rep("#    END OF TKO v8.6.3 ONTOLOGY", "#    END OF TKO v8.7.0 ONTOLOGY")
e.write("tko_ontology_v8_7_0.ttl")

e = Edit("fko_ontology_v1_2_12.ttl")
e.rep("#    Version 1.2.12 - GeoMetis Over-the-Horizon Risk Model", "#    Version 1.2.13 - GeoMetis Over-the-Horizon Risk Model")
e.rep("#    FKO imports TKO v8.6.3 because fko:hasFreightLoad has", "#    FKO imports TKO v8.7.0 because fko:hasFreightLoad has")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.2.13: Coordinated release 2026-12-07b ({SET}).\n#              (1) Imports TKO v8.7.0. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:freight-kg:1.2.12> ;\n    owl:priorVersion <urn:freight-kg:1.2.11> ;\n    owl:imports <urn:trip-kg:8.6.3> ;",
      "owl:versionIRI <urn:freight-kg:1.2.13> ;\n    owl:priorVersion <urn:freight-kg:1.2.12> ;\n    owl:imports <urn:trip-kg:8.7.0> ;")
e.rep('dcterms:title "Freight Knowledge Ontology (FKO) v1.2.12"@en ;', 'dcterms:title "Freight Knowledge Ontology (FKO) v1.2.13"@en ;')
e.rep("FKO imports TKO v8.6.3 because fko:hasFreightLoad has rdfs:domain", "FKO imports TKO v8.7.0 because fko:hasFreightLoad has rdfs:domain")
e.rep('rdfs:comment "Version 1.2.12 —', 'rdfs:comment "Version 1.2.13 — coordinated-release import alignment (TKO v8.7.0, release set 2026-12-07b); no term changes. Version 1.2.12 —')
e.rep("#    END OF FKO v1.2.12 ONTOLOGY", "#    END OF FKO v1.2.13 ONTOLOGY")
e.write("fko_ontology_v1_2_13.ttl")

e = Edit("mlo_ontology_v1_10_1.ttl")
e.rep("#    Version 1.10.1 - Neurosymbolic Urban Mobility System", "#    Version 1.11.0 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v1.11.0: Coordinated release 2026-12-07b ({SET}), from {WX}.
#              (1) Imports UKO v15.14.0, TKO v8.7.0 and FKO v1.2.13.
#              (2) Eight trip weather label definitions, one per TKO weather dimension.
#              (3) mlo:ld_weather_overlay derives its categories from the TKO weather categories and the GKG's NOAA
#                  station records instead of a commercial weather API.
""", count=1)
e.rep("owl:versionIRI <urn:mobility-label-kg:1.10.1> ;\n    owl:priorVersion <urn:mobility-label-kg:1.10.0> ;",
      "owl:versionIRI <urn:mobility-label-kg:1.11.0> ;\n    owl:priorVersion <urn:mobility-label-kg:1.10.1> ;")
e.rep("owl:imports <urn:trip-kg:8.6.3> ;\n    owl:imports <urn:urban-kg:15.13.1> ;\n    owl:imports <urn:freight-kg:1.2.12> ;",
      "owl:imports <urn:trip-kg:8.7.0> ;\n    owl:imports <urn:urban-kg:15.14.0> ;\n    owl:imports <urn:freight-kg:1.2.13> ;")
e.rep('dcterms:title "Mobility Label Ontology (MLO) v1.10.1"@en ;', 'dcterms:title "Mobility Label Ontology (MLO) v1.11.0"@en ;')
e.rep('rdfs:comment "Version 1.10.1 imports', 'rdfs:comment "Version 1.11.0 adds trip weather labels and grounds the weather overlay in the TKO weather categories. Version 1.10.1 imports')
e.rep('''    mlo:generationDescription "Rules translating detailed weather API data (temperature, precipitation type and rate, visibility, wind speed) into dominant category. Priority order when multiple conditions are present: snow > fog > rain > wind > heat > neutral."@en ;
    mlo:gkgDependency "none" ;
    mlo:telematicsDependency "none" ;
    mlo:externalDataDependency "Weather API (OpenWeatherMap, Tomorrow.io, or equivalent)" ;''',
      '''    mlo:generationDescription "Rules on the trip's TKO weather categories (mlo:ld_trip_weather_type, ld_trip_visibility_band, ld_trip_precipitation_band, ld_trip_wind_band, ld_trip_apparent_temperature_band). snow: tko:WX_SNOW; fog: tko:WX_FOG or tko:VIS_POOR; rain: tko:WX_RAIN, tko:WX_DRIZZLE or tko:WX_THUNDERSTORM, or any precipitation band other than tko:PRECIP_NONE; wind: tko:WIND_STRONG_BREEZE or tko:WIND_HIGH; heat: tko:FEELS_HOT; otherwise neutral. Priority order when multiple conditions are present: snow > fog > rain > wind > heat > neutral. Before 1.11.0 the rules read a commercial weather API and left the wind and heat thresholds unstated."@en ;
    mlo:gkgDependency "uko:WeatherStation measured values (NOAA station reports)" ;
    mlo:telematicsDependency "none" ;
    mlo:externalDataDependency "NOAA NCEI Global Hourly station reports (loaded into the GKG)" ;''')
e.before_end("#    END OF MLO v1.10.1 ONTOLOGY", open("tools/mlo_1_11_0_additions.ttl", encoding="utf-8").read())
e.rep("#    END OF MLO v1.10.1 ONTOLOGY", "#    END OF MLO v1.11.0 ONTOLOGY")
e.write("mlo_ontology_v1_11_0.ttl")

e = Edit("reo_ontology_v1_8_13.ttl")
e.rep("#    Version 1.8.13 - Neurosymbolic Urban Mobility System", "#    Version 1.8.14 - Neurosymbolic Urban Mobility System")
e.rep("""#    UKO v15.13.1 ← (imported by) REO v1.8.13
#    TKO v8.6.3  ← (imported by) REO v1.8.13
#    MLO v1.10.1 ← (imported by) REO v1.8.13""", """#    UKO v15.14.0 ← (imported by) REO v1.8.14
#    TKO v8.7.0  ← (imported by) REO v1.8.14
#    MLO v1.11.0 ← (imported by) REO v1.8.14""")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.8.14: Coordinated release 2026-12-07b ({SET}).\n#              (1) Imports UKO v15.14.0, TKO v8.7.0 and MLO v1.11.0. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:route-event-kg:1.8.13> ;\n    owl:priorVersion <urn:route-event-kg:1.8.12> ;",
      "owl:versionIRI <urn:route-event-kg:1.8.14> ;\n    owl:priorVersion <urn:route-event-kg:1.8.13> ;")
e.rep("owl:imports <urn:urban-kg:15.13.1> ;\n    owl:imports <urn:trip-kg:8.6.3> ;\n    owl:imports <urn:mobility-label-kg:1.10.1> ;",
      "owl:imports <urn:urban-kg:15.14.0> ;\n    owl:imports <urn:trip-kg:8.7.0> ;\n    owl:imports <urn:mobility-label-kg:1.11.0> ;")
e.rep('dcterms:title "Route Event Ontology (REO) v1.8.13"@en ;', 'dcterms:title "Route Event Ontology (REO) v1.8.14"@en ;')
e.rep('rdfs:comment "v1.8.13 imports', 'rdfs:comment "v1.8.14 imports UKO v15.14.0, TKO v8.7.0 and MLO v1.11.0; no term changes. v1.8.13 imports')
e.rep("#    END OF REO v1.8.13 ONTOLOGY", "#    END OF REO v1.8.14 ONTOLOGY")
e.write("reo_ontology_v1_8_14.ttl")
