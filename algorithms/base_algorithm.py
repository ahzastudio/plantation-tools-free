# -*- coding: utf-8 -*-

from qgis.core import (
    Qgis,
    QgsField,
    QgsProcessingAlgorithm,
    QgsProcessingException
)
from ..license_guard import SupabaseGuard, LicenseDashboardDialog

IS_FREE_VERSION = True


def create_qgs_field(name, kind, length=None, prec=None):
    """Create a QgsField compatible with QGIS 3.16+ (Qt5 QVariant) and QGIS 3.38+/4.x (Qt6 QMetaType)."""
    kwargs = {}
    if length is not None:
        kwargs["len"] = int(length)
    if prec is not None:
        kwargs["prec"] = int(prec)

    from qgis.PyQt import QtCore
    qmeta = getattr(QtCore, "QMetaType", None)
    qmeta_type = getattr(qmeta, "Type", None) if qmeta is not None else None
    if getattr(Qgis, "QGIS_VERSION_INT", 0) >= 33800 and qmeta_type is not None:
        mt_map = {
            "int": getattr(qmeta_type, "Int", None),
            "long": getattr(qmeta_type, "LongLong", None),
            "double": getattr(qmeta_type, "Double", None),
            "string": getattr(qmeta_type, "QString", None),
        }
        target_type = mt_map.get(kind)
        if target_type is not None:
            return QgsField(name, target_type, **kwargs)

    from qgis.PyQt.QtCore import QVariant
    qv_map = {
        "int": QVariant.Int,
        "long": QVariant.LongLong,
        "double": QVariant.Double,
        "string": QVariant.String,
    }
    return QgsField(name, qv_map[kind], **kwargs)


class BasePlantationAlgorithm(QgsProcessingAlgorithm):
    """
    Base class for all Plantation Tools QGIS processing algorithms.
    Ensures license gating is checked before running.
    """
    
    def get_minimum_tier(self):
        """
        Return the minimum required tier.
        To be overridden by subclasses. Values: 'free', 'basic', 'pro', 'pro+'.
        """
        return "basic"

    def check_license_gate(self):
        """
        Validates current machine license against required tier.
        Raises QgsProcessingException if access is denied.
        """
        if IS_FREE_VERSION and self.get_minimum_tier() != 'free':
            raise QgsProcessingException("FITUR PRO: Ini adalah versi Community/Free Edition. Silakan hubungi Admin via WhatsApp untuk aktivasi.")

        is_valid, msg, info = SupabaseGuard.check_license("plantation_tools_qgis", self.get_minimum_tier())
        if not is_valid:
            # Display detailed licensing error inside QGIS processing console
            raise QgsProcessingException(msg)
        return info

    def checkParameterValues(self, parameters, context):
        """
        Called when the algorithm dialog opens and when parameters change.
        We use this to show a popup and block execution if unlicensed.
        """
        if not hasattr(self, '_license_checked'):
            if IS_FREE_VERSION and self.get_minimum_tier() != 'free':
                self._license_valid = False
                self._license_msg = "FITUR PRO: Ini adalah versi Community/Free Edition. Silakan unduh versi PRO di plantationtools.web.id atau hubungi Admin via WhatsApp (+62 851-5622-0008) untuk aktivasi."
                self._license_info = None
            else:
                self._license_valid, self._license_msg, self._license_info = SupabaseGuard.check_license("plantation_tools_qgis", self.get_minimum_tier())
            
            self._license_checked = True
            
            if not self._license_valid:
                # Show popup exactly once when dialog opens
                try:
                    import qgis.utils
                    parent = qgis.utils.iface.mainWindow() if qgis.utils.iface else None
                    dlg = LicenseDashboardDialog(parent, error_msg=self._license_msg)
                    if hasattr(dlg, 'exec'):
                        dlg.exec()
                    else:
                        dlg.exec_()
                except Exception as e:
                    from qgis.core import QgsMessageLog, Qgis
                    QgsMessageLog.logMessage("Error popup License Dashboard: " + str(e), "PlantationTools", Qgis.Warning)
        
        if not self._license_valid:
            return False, self._license_msg
            
        return super(BasePlantationAlgorithm, self).checkParameterValues(parameters, context)
