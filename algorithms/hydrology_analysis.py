# -*- coding: utf-8 -*-

import os
from qgis.core import (
    QgsProcessing,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterNumber,
    QgsProcessingParameterFeatureSink,
    QgsProcessingParameterRasterDestination,
    QgsFeatureSink,
    QgsRasterLayer
)
try:
    from qgis import processing
except ImportError:
    try:
        import processing
    except ImportError:
        processing = None
from .base_algorithm import BasePlantationAlgorithm

class HydrologyAnalysis(BasePlantationAlgorithm):
    """
    QGIS Implementation of Hydrology Analysis tool.
    Analyzes DEM to extract drainage networks and flow patterns.
    """

    P_IN_DEM = 'IN_DEM'
    P_THRESHOLD_HA = 'THRESHOLD_HA'
    P_OUT_STREAMS = 'OUT_STREAMS'
    P_OUT_FLOWDIR = 'OUT_FLOWDIR'
    P_OUT_FLOWACC = 'OUT_FLOWACC'

    def get_minimum_tier(self):
        return "pro"

    def name(self):
        return 'hydrologyanalysis'

    def displayName(self):
        return '06. Hydrology & Drainage Analysis (Analisis Hidrologi)'

    def group(self):
        return '02. Topography & Hydrology'

    def groupId(self):
        return 'topography'

    def createInstance(self):
        return HydrologyAnalysis()

    def shortHelpString(self):
        return (
            "Analyzes DEM to extract drainage networks and flow patterns using plantation standards.\n\n"
            "This tool utilizes GRASS GIS (r.watershed) to compute Flow Accumulation and Drainage Direction, "
            "then extracts vector streams based on a Catchment Area Threshold in Hectares."
        )

    def initAlgorithm(self, config=None):
        # 0. Input DEM
        self.addParameter(
            QgsProcessingParameterRasterLayer(
                self.P_IN_DEM,
                'Input DEM (Raster)'
            )
        )

        # 1. Flow Accumulation Threshold (Hectares)
        self.addParameter(
            QgsProcessingParameterNumber(
                self.P_THRESHOLD_HA,
                'Stream Definition Threshold (Hectares)',
                QgsProcessingParameterNumber.Double,
                defaultValue=5.0
            )
        )

        # 2. Output Drainage Lines
        self.addParameter(
            QgsProcessingParameterFeatureSink(
                self.P_OUT_STREAMS,
                'Output Drainage Lines (Polyline)',
                QgsProcessing.TypeVectorLine
            )
        )

        # 3. Output Flow Direction (Optional)
        self.addParameter(
            QgsProcessingParameterRasterDestination(
                self.P_OUT_FLOWDIR,
                'Output Flow Direction (Raster) [Optional]',
                optional=True
            )
        )

        # 4. Output Flow Accumulation (Optional)
        self.addParameter(
            QgsProcessingParameterRasterDestination(
                self.P_OUT_FLOWACC,
                'Output Flow Accumulation (Raster) [Optional]',
                optional=True
            )
        )

    def checkParameterValues(self, parameters, context):
        return super(HydrologyAnalysis, self).checkParameterValues(parameters, context)

    def processAlgorithm(self, parameters, context, feedback):
        # 1. License Check
        from qgis.core import QgsProcessingException
        try:
            import qgis.utils
            from ..license_guard import LicenseDashboardDialog
            parent = qgis.utils.iface.mainWindow() if qgis.utils.iface else None
            dlg = LicenseDashboardDialog(parent, error_msg='FITUR PRO: Ini adalah versi Community/Free Edition. Silakan klik tombol di bawah untuk aktivasi/upgrade ke PRO.')
            if hasattr(dlg, 'exec'): dlg.exec()
            else: dlg.exec_()
        except Exception as e:
            import qgis.core
            qgis.core.QgsMessageLog.logMessage('License Check Error: ' + str(e), 'PlantationTools', qgis.core.Qgis.Warning)
        raise QgsProcessingException('FITUR PRO: Ini adalah versi Community/Free Edition. Silakan hubungi Admin via WhatsApp (+62 851-5622-0008) atau link wa.me/6285156220008 untuk aktivasi PRO.')

