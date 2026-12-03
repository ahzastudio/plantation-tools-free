# -*- coding: utf-8 -*-

import importlib
import os
import traceback

# pyrefly: ignore [missing-import]
from qgis.core import QgsProcessingProvider, QgsMessageLog, Qgis
# pyrefly: ignore [missing-import]
from qgis.PyQt.QtGui import QIcon


ALGORITHM_SPECS = [
    # 00. System & Licensing
    ("placeholders", "CheckLicenseStatus"),
    ("update_plugin", "UpdatePlugin"),
    ("install_dependencies", "InstallDependencies"),

    # 01. Land Preparation
    ("create_block_grid", "CreateBlockGrid"),
    ("placeholders", "TraverseToPolygon"),

    # 02. Topography & Hydrology
    ("create_kontur", "CreateKontur"),
    ("create_lereng", "CreateLereng"),
    ("create_morfologi", "CreateMorfologi"),
    ("hydrology_analysis", "HydrologyAnalysis"),

    # 03. Agronomy & Planting
    ("generate_planting_points", "GeneratePlantingPoints"),
    ("terrace_planting_points", "TerracePlantingPoints"),
    ("hitung_jarak_tanam", "HitungJarakTanam"),
    ("numbering_rows_points", "NumberingRowsAndPoints"),
    ("planting_cost_estimator", "PlantingCostEstimator"),
    ("fertilizer_calculator", "FertilizerCalculator"),
    ("calculate_sph", "CalculateSPH"),
    ("planting_distance_assessment", "PlantingDistanceAssessment"),
    ("ndvi_analysis", "NDVIAnalysis"),
    ("deteksi_klorosis_pokok", "DeteksiKlorosisPokok"),
    ("soil_moisture_analysis", "SoilMoistureAnalysis"),

    # 04. Plantation Intelligence (AI)
    ("oil_palm_detection", "OilPalmDetection"),
    ("land_clearing_detection", "LandClearingDetection"),

    # 05. Infrastructure & Logistics
    ("road_cut_fill_analysis", "RoadCutFillAnalysis"),
    ("harvest_route_optimizer", "HarvestRouteOptimizer"),
    ("road_stability_analysis", "RoadStabilityAnalysis"),
    ("drone_mission_planner", "DroneMissionPlanner"),

    # 06. Web & Reporting
    ("export_geojson", "ExportToGeoJSON"),

    # 07. Analisa Infrastruktur (Jalan & Parit)
    ("infrastructure_density_analysis", "InfrastructureDensityAnalysis"),
    ("infrastructure_buffer_analysis", "InfrastructureBufferAnalysis"),
    ("optimal_road_routing", "OptimalRoadRouting"),
    ("block_centroid_routing", "BlockCentroidRouting"),
    ("sink_detection", "SinkDetection"),

    # 08. Analisa Lingkungan & NKT
    ("flood_prediction_analysis", "FloodPredictionAnalysis"),
    ("placeholders", "AnalisisAreaKonservasi"),

    # 99. Testing & Utilities
    ("generate_dummy_data", "GenerateDummyData"),
]


class PlantationProvider(QgsProcessingProvider):
    def __init__(self):
        super().__init__()

    def loadAlgorithms(self):
        pkg_base = __package__ or "PlantationTools"
        for mod_name, cls_name in ALGORITHM_SPECS:
            try:
                module = importlib.import_module(f"{pkg_base}.algorithms.{mod_name}")
                alg_cls = getattr(module, cls_name)
                self.addAlgorithm(alg_cls())
            except Exception as e:
                QgsMessageLog.logMessage(
                    f"Gagal memuat algoritma {mod_name}.{cls_name}: {e}\n{traceback.format_exc()}",
                    "PlantationTools",
                    Qgis.Warning,
                )

    def id(self):
        return 'plantation_tools'

    def name(self):
        return 'Plantation Tools'

    def longName(self):
        return self.name()

    def icon(self):
        icon_path = os.path.join(os.path.dirname(__file__), "icon.png")
        if os.path.exists(icon_path):
            return QIcon(icon_path)
        return QIcon()
