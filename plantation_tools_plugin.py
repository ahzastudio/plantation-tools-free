# -*- coding: utf-8 -*-

import os
import traceback
from qgis.PyQt.QtGui import QIcon
try:
    from qgis.PyQt.QtGui import QAction
except ImportError:
    from qgis.PyQt.QtWidgets import QAction
from qgis.PyQt.QtWidgets import QMessageBox

from qgis.core import QgsApplication, QgsMessageLog, Qgis
from .license_guard import LicenseDashboardDialog, CURRENT_VERSION
from .plantation_provider import PlantationProvider


class PlantationToolsPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.provider = None
        self.action = None
        self.about_action = None
        self.menu_name = "Plantation Tools"

    def initProcessing(self):
        """Register the Plantation Tools Processing Provider safely."""
        try:
            registry = QgsApplication.processingRegistry()
            if registry is None:
                return
            existing = registry.providerById("plantation_tools")
            if existing is not None:
                registry.removeProvider(existing)
            self.provider = PlantationProvider()
            registry.addProvider(self.provider)
        except Exception as e:
            QgsMessageLog.logMessage(
                f"Gagal mendaftarkan Processing Provider Plantation Tools: {e}\n{traceback.format_exc()}",
                "PlantationTools",
                Qgis.Critical,
            )

    def initGui(self):
        # 1. Register Processing Provider (isolated so GUI always loads too)
        self.initProcessing()

        # 2. Add actions to Plugins menu and Toolbar
        try:
            icon_path = os.path.join(os.path.dirname(__file__), "icon.png")
            icon = QIcon(icon_path) if os.path.exists(icon_path) else QIcon()

            parent_win = self.iface.mainWindow() if self.iface else None

            self.action = QAction(
                icon,
                "Cek Status Lisensi",
                parent_win,
            )
            self.action.triggered.connect(self.run)

            self.about_action = QAction(
                icon,
                "Tentang (About)",
                parent_win,
            )
            self.about_action.triggered.connect(self.show_about)

            self.iface.addPluginToMenu(self.menu_name, self.action)
            self.iface.addPluginToMenu(self.menu_name, self.about_action)
            self.iface.addToolBarIcon(self.action)

            # Set icon for the parent 'Plantation Tools' menu if available
            try:
                plugin_menu = self.iface.pluginMenu()
                if plugin_menu is not None:
                    for act in plugin_menu.actions():
                        if act.text() == self.menu_name:
                            act.setIcon(icon)
                            break
            except Exception as menu_err:
                QgsMessageLog.logMessage(
                    f"Gagal mengatur ikon menu induk Plantation Tools: {menu_err}",
                    "PlantationTools",
                    Qgis.Warning,
                )
        except Exception as e:
            QgsMessageLog.logMessage(
                f"Gagal membuat menu/toolbar Plantation Tools: {e}\n{traceback.format_exc()}",
                "PlantationTools",
                Qgis.Critical,
            )

    def show_about(self):
        QMessageBox.information(
            self.iface.mainWindow(),
            "Tentang Plantation Tools",
            f"Plantation Tools v{CURRENT_VERSION}\n\n"
            "Alat Analisis Spasial Profesional untuk Perkebunan Kelapa Sawit.\n\n"
            "Hak Cipta (c) 2026 Ahza Studio\n"
            "Dikembangkan oleh: Ardi Abu Ridho\n\n"
            "Mendukung analisis jalan, drainase, hidrologi, pemetaan jarak tanam,\n"
            "deteksi AI, dan perencanaan logistik panen.",
        )

    def unload(self):
        # 1. Remove menu actions and toolbar icon
        try:
            if self.action:
                self.iface.removePluginMenu(self.menu_name, self.action)
                self.iface.removeToolBarIcon(self.action)
            if self.about_action:
                self.iface.removePluginMenu(self.menu_name, self.about_action)
        except Exception as unload_err:
            QgsMessageLog.logMessage(
                f"Gagal menghapus menu/ikon Plantation Tools saat unload: {unload_err}",
                "PlantationTools",
                Qgis.Warning,
            )

        # 2. Unregister Processing Provider
        try:
            if self.provider:
                registry = QgsApplication.processingRegistry()
                if registry is not None:
                    registry.removeProvider(self.provider)
                self.provider = None
        except Exception as prov_err:
            QgsMessageLog.logMessage(
                f"Gagal melepas Processing Provider Plantation Tools saat unload: {prov_err}",
                "PlantationTools",
                Qgis.Warning,
            )

    def run(self, *args):
        dialog = LicenseDashboardDialog(self.iface.mainWindow() if self.iface else None)
        if hasattr(dialog, "exec"):
            dialog.exec()
        else:
            dialog.exec_()
