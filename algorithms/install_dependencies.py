# -*- coding: utf-8 -*-

import os
import sys
import subprocess  # nosec B404
from qgis.core import (
    QgsProcessing,
    QgsProcessingException,
    QgsProcessingParameterBoolean,
    QgsMessageLog,
    Qgis
)
from .base_algorithm import BasePlantationAlgorithm

class InstallDependencies(BasePlantationAlgorithm):

    def get_minimum_tier(self):
        return "free" # Utilitas instalasi dependensi sistem

    def name(self):
        return 'installdependencies'

    def displayName(self):
        return '00c. Install / Repair Dependencies'

    def group(self):
        return '00. System & Licensing'

    def groupId(self):
        return 'system'

    def createInstance(self):
        return InstallDependencies()

    def shortHelpString(self):
        return "Installs missing Python libraries required by advanced tools (like AI & Deep Learning) directly into QGIS."

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterBoolean(
            'CONFIRM',
            'Saya mengerti alat ini akan mengunduh file dari internet (Memerlukan koneksi aktif)',
            defaultValue=True
        ))

    def processAlgorithm(self, parameters, context, feedback):
        self.check_license_gate()
        
        required_packages = ['onnxruntime', 'opencv-python<4.11', 'scikit-learn']
        
        python_exe = sys.executable
        if 'qgis' in python_exe.lower() or not python_exe.lower().endswith('python.exe'):
            python_exe = os.path.join(sys.exec_prefix, 'python.exe')
            
        feedback.pushInfo(f"Mendeteksi Python QGIS: {python_exe}")
        
        # Mengecek satu per satu
        missing_packages = []
        
        feedback.pushInfo("Mengecek dependensi ONNX Runtime...")
        try:
            import onnxruntime
            feedback.pushInfo(" - ONNX Runtime terinstal.")
        except ImportError:
            missing_packages.append('onnxruntime')
            
        feedback.pushInfo("Mengecek dependensi OpenCV...")
        try:
            import cv2
            feedback.pushInfo(" - OpenCV terinstal.")
        except ImportError:
            missing_packages.append('opencv-python<4.11')
            
        feedback.pushInfo("Mengecek dependensi Scikit-Learn...")
        try:
            import sklearn
            feedback.pushInfo(" - Scikit-Learn terinstal.")
        except ImportError:
            missing_packages.append('scikit-learn')
            
        if not missing_packages:
            feedback.pushInfo("="*50)
            feedback.pushInfo("Semua dependensi sudah terinstal dengan baik!")
            feedback.pushInfo("Sistem siap digunakan untuk modul AI.")
            feedback.pushInfo("="*50)
            return {}
            
        feedback.pushInfo("="*50)
        feedback.pushInfo(f"Menginstal paket berikut: {', '.join(missing_packages)}")
        feedback.pushInfo("Tunggu beberapa menit, QGIS mungkin akan terasa sedikit 'hang' saat men-download.")
        
        try:
            cmd = [python_exe, "-m", "pip", "install"] + missing_packages + ["--user"]
            feedback.pushInfo(f"Mengeksekusi perintah: {' '.join(cmd)}")
            
            # Run subprocess and capture output
            process = subprocess.Popen(  # nosec B603
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            
            for line in process.stdout:
                feedback.pushInfo(line.strip())
                if feedback.isCanceled():
                    process.terminate()
                    raise QgsProcessingException("Instalasi dibatalkan oleh pengguna.")
                    
            process.wait()
            
            if process.returncode == 0:
                feedback.pushInfo("="*50)
                feedback.pushInfo("INSTALASI SUKSES!")
                feedback.pushInfo("Penting: Sebaiknya restart QGIS Anda agar modul baru terdeteksi dengan sempurna.")
                feedback.pushInfo("="*50)
            else:
                raise QgsProcessingException("Proses instalasi gagal. Silakan lihat log untuk detailnya.")
                
        except Exception as e:
            raise QgsProcessingException(f"Gagal mengeksekusi PIP: {str(e)}")

        return {}
