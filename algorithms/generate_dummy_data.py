# -*- coding: utf-8 -*-

from qgis.core import (
    QgsProcessing,
    QgsProcessingParameterFileDestination,
    QgsProcessingException,
    QgsVectorLayer,
    QgsFeature,
    QgsGeometry,
    QgsPointXY,
    QgsField,
    QgsProject,
    QgsCoordinateReferenceSystem,
    QgsVectorFileWriter,
    QgsWkbTypes
)
import os
import random
try:
    import numpy as np
except ImportError:
    np = None

try:
    from osgeo import gdal, osr
except ImportError:
    gdal = None
    osr = None

from .base_algorithm import BasePlantationAlgorithm, create_qgs_field

class GenerateDummyData(BasePlantationAlgorithm):
    P_FOLDER = 'TARGET_FOLDER'

    def get_minimum_tier(self):
        return "free"

    def name(self):
        return 'generatedummydata'

    def displayName(self):
        return '99. Generate Dummy Data (All Tools)'

    def group(self):
        return '99. Testing & Utilities'

    def groupId(self):
        return 'testing_utilities'

    def createInstance(self):
        return GenerateDummyData()

    def shortHelpString(self):
        return "Membuat data spasial dummy (Blok 2x2, Jalan, Titik Panen, dan Raster DEM) untuk menguji alat-alat analisis Plantation Tools."

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterFileDestination(
            self.P_FOLDER, 
            'Target Output Folder (Pilih direktori/folder)', 
            fileFilter="Folder", 
            defaultValue=""
        ))

    def processAlgorithm(self, parameters, context, feedback):
        self.check_license_gate()
        
        target_folder = self.parameterAsString(parameters, self.P_FOLDER, context)
        
        if not target_folder or target_folder.endswith('.file'):
            project_path = QgsProject.instance().fileName()
            if project_path:
                target_folder = os.path.join(os.path.dirname(project_path), "DummyData")
            else:
                target_folder = os.path.join(os.path.expanduser("~"), "Plantation_DummyData")
                
        if not os.path.exists(target_folder):
            os.makedirs(target_folder)
            
        feedback.pushInfo(f"Menyimpan data Dummy di: {target_folder}")
        
        # CRS UTM Zone 50S (EPSG:32750)
        crs = QgsCoordinateReferenceSystem("EPSG:32750")
        
        xmin, xmax = 354508.0, 355508.0
        ymin, ymax = 9658639.0, 9659639.0
        mid_x = (xmin + xmax) / 2.0
        mid_y = (ymin + ymax) / 2.0
        
        # Helper function to save layer
        def save_layer(layer, file_name):
            path = os.path.join(target_folder, file_name)
            options = QgsVectorFileWriter.SaveVectorOptions()
            options.driverName = "ESRI Shapefile"
            options.fileEncoding = "UTF-8"
            QgsVectorFileWriter.writeAsVectorFormatV3(layer, path, context.transformContext(), options)
            return path

        # 1. Dummy_Block (Polygon 2x2 Grid)
        feedback.pushInfo("Membuat Poligon Blok...")
        block_layer = QgsVectorLayer("Polygon?crs=epsg:32750", "Dummy_Block", "memory")
        pr = block_layer.dataProvider()
        pr.addAttributes([
            create_qgs_field("BlockID", "string"),
            create_qgs_field("JML_POKOK", "int"),
            create_qgs_field("SPH", "double")
        ])
        block_layer.updateFields()
        
        blocks_data = [
            ([QgsPointXY(xmin, ymin), QgsPointXY(xmin, mid_y), QgsPointXY(mid_x, mid_y), QgsPointXY(mid_x, ymin)], "BLOCK_SW", 3500, 140),
            ([QgsPointXY(mid_x, ymin), QgsPointXY(mid_x, mid_y), QgsPointXY(xmax, mid_y), QgsPointXY(xmax, ymin)], "BLOCK_SE", 3500, 140),
            ([QgsPointXY(xmin, mid_y), QgsPointXY(xmin, ymax), QgsPointXY(mid_x, ymax), QgsPointXY(mid_x, mid_y)], "BLOCK_NW", 3250, 130),
            ([QgsPointXY(mid_x, mid_y), QgsPointXY(mid_x, ymax), QgsPointXY(xmax, ymax), QgsPointXY(xmax, mid_y)], "BLOCK_NE", 3250, 130)
        ]
        
        for pts, b_id, jml, sph in blocks_data:
            feat = QgsFeature()
            feat.setGeometry(QgsGeometry.fromPolygonXY([pts]))
            feat.setAttributes([b_id, jml, sph])
            pr.addFeature(feat)
            
        save_layer(block_layer, "Dummy_Block.shp")
        
        # 2. Dummy_Roads (Polyline)
        feedback.pushInfo("Membuat Garis Jalan...")
        road_layer = QgsVectorLayer("LineString?crs=epsg:32750", "Dummy_Roads", "memory")
        pr_road = road_layer.dataProvider()
        
        feat_v = QgsFeature()
        feat_v.setGeometry(QgsGeometry.fromPolylineXY([QgsPointXY(mid_x, ymin), QgsPointXY(mid_x, ymax)]))
        pr_road.addFeature(feat_v)
        
        feat_h = QgsFeature()
        feat_h.setGeometry(QgsGeometry.fromPolylineXY([QgsPointXY(xmin, mid_y), QgsPointXY(xmax, mid_y)]))
        pr_road.addFeature(feat_h)
        
        save_layer(road_layer, "Dummy_Roads.shp")
        
        # 3. Dummy_Trees (Points)
        feedback.pushInfo("Membuat Titik Pohon Acak...")
        tree_layer = QgsVectorLayer("Point?crs=epsg:32750", "Dummy_Trees", "memory")
        pr_tree = tree_layer.dataProvider()
        for _ in range(200):
            feat = QgsFeature()
            feat.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(random.uniform(xmin, xmax), random.uniform(ymin, ymax))))  # nosec B311
            pr_tree.addFeature(feat)
        save_layer(tree_layer, "Dummy_Trees.shp")
        
        # 4. Dummy_DEM (Raster TIF)
        feedback.pushInfo("Membuat Raster DEM menggunakan GDAL...")
        dem_path = os.path.join(target_folder, "Dummy_DEM.tif")
        
        try:
            # Resolusi 5 meter
            res = 5.0
            cols = int((xmax - xmin) / res)
            rows = int((ymax - ymin) / res)
            
            driver = gdal.GetDriverByName("GTiff")
            out_raster = driver.Create(dem_path, cols, rows, 1, gdal.GDT_Float32)
            out_raster.SetGeoTransform((xmin, res, 0, ymax, 0, -res))
            
            srs = osr.SpatialReference()
            srs.ImportFromEPSG(32750)
            out_raster.SetProjection(srs.ExportToWkt())
            
            # Buat permukaan DEM (matriks matematika)
            x_idx = np.linspace(xmin, xmax, cols)
            y_idx = np.linspace(ymax, ymin, rows)
            X, Y = np.meshgrid(x_idx, y_idx)
            
            # Dasar ketinggian miring (kemiringan bukit)
            Z = 10 + (X - xmin) * 0.02 + (ymax - Y) * 0.03
            # Tambahkan cekungan (Sink) di tengah
            dist_to_center = np.sqrt((X - mid_x)**2 + (Y - mid_y)**2)
            Z -= 15 * np.exp(-(dist_to_center**2) / (100**2))
            
            out_band = out_raster.GetRasterBand(1)
            out_band.WriteArray(Z)
            out_band.SetNoDataValue(-9999)
            
            out_band.FlushCache()
            out_raster = None # Close and save
            feedback.pushInfo("Berhasil membuat Dummy_DEM.tif")
            
            # Helper function for constant rasters
            def create_constant_raster(path, val):
                r = driver.Create(path, cols, rows, 1, gdal.GDT_Byte)
                r.SetGeoTransform((xmin, res, 0, ymax, 0, -res))
                r.SetProjection(srs.ExportToWkt())
                b = r.GetRasterBand(1)
                b.WriteArray(np.full((rows, cols), val, dtype=np.uint8))
                b.FlushCache()
                return r

            feedback.pushInfo("Membuat Raster Band Merah, Hijau, Biru, NIR...")
            create_constant_raster(os.path.join(target_folder, "Dummy_Band_Red.tif"), 50)
            create_constant_raster(os.path.join(target_folder, "Dummy_Band_Green.tif"), 100)
            create_constant_raster(os.path.join(target_folder, "Dummy_Band_Blue.tif"), 150)
            create_constant_raster(os.path.join(target_folder, "Dummy_Band_NIR.tif"), 200)

        except Exception as e:
            feedback.pushWarning(f"Gagal membuat Raster (pastikan GDAL/numpy terinstall): {str(e)}")
            
        # 5. Dummy_Start_Point (Routing Start)
        feedback.pushInfo("Membuat Titik Awal & Tujuan (Routing)...")
        start_layer = QgsVectorLayer("Point?crs=epsg:32750", "Dummy_Start_Point", "memory")
        pr_start = start_layer.dataProvider()
        feat_s = QgsFeature()
        feat_s.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(xmin + 50, ymin + 50)))
        pr_start.addFeature(feat_s)
        save_layer(start_layer, "Dummy_Start_Point.shp")

        # 6. Dummy_End_Point (Routing End)
        end_layer = QgsVectorLayer("Point?crs=epsg:32750", "Dummy_End_Point", "memory")
        pr_end = end_layer.dataProvider()
        feat_e = QgsFeature()
        feat_e.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(xmax - 50, ymax - 50)))
        pr_end.addFeature(feat_e)
        save_layer(end_layer, "Dummy_End_Point.shp")
            
        # Add to Canvas using context
        feedback.pushInfo("Menambahkan data ke QGIS...")
        layers_to_add = [
            ("Dummy_Block.shp", "Dummy_Block"),
            ("Dummy_Roads.shp", "Dummy_Roads"),
            ("Dummy_Trees.shp", "Dummy_Trees"),
            ("Dummy_DEM.tif", "Dummy_DEM"),
            ("Dummy_Band_Red.tif", "Dummy_Band_Red"),
            ("Dummy_Band_Green.tif", "Dummy_Band_Green"),
            ("Dummy_Band_Blue.tif", "Dummy_Band_Blue"),
            ("Dummy_Band_NIR.tif", "Dummy_Band_NIR"),
            ("Dummy_Start_Point.shp", "Dummy_Start_Point"),
            ("Dummy_End_Point.shp", "Dummy_End_Point")
        ]
        
        from qgis.core import QgsProcessingContext
        for fname, lname in layers_to_add:
            p = os.path.join(target_folder, fname)
            if os.path.exists(p):
                context.addLayerToLoadOnCompletion(
                    p, 
                    QgsProcessingContext.LayerDetails(lname, QgsProject.instance(), lname)
                )
                    
        feedback.pushInfo("="*50)
        feedback.pushInfo("ALAT DUMMY DATA SELESAI")
        feedback.pushInfo("="*50)
        
        return {self.P_FOLDER: target_folder}
