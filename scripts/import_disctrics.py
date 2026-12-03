
import logging
from pathlib import Path

import geopandas as gpd
from sqlalchemy import create_engine, text
from geoalchemy2 import Geometry
from shapely.geometry import MultiPolygon

from app.config.environment import get_settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --------------------------------------------------
# CONFIGURACIÓN
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]

GPKG_PATH = BASE_DIR / "locations" / "DISTRITO.gpkg"

LAYER_NAME = "DISTRITO"
SCHEMA_NAME = "geography"
TABLE_NAME = "districts"

# --------------------------------------------------
# IMPORTACIÓN
# --------------------------------------------------

def import_districts():

    if not GPKG_PATH.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo: {GPKG_PATH}"
        )

    settings = get_settings()

    logger.info("Leyendo GeoPackage: %s", GPKG_PATH)

    gdf = gpd.read_file(
        GPKG_PATH,
        layer=LAYER_NAME
    )

    logger.info("Registros encontrados: %s", len(gdf))
    logger.info("CRS original: %s", gdf.crs)

    if gdf.empty:
        raise ValueError("El GeoPackage no contiene registros.")

    # Validar CRS
    if gdf.crs is None:
        raise ValueError("El GeoPackage no tiene un CRS definido.")

    # Normalizar CRS
    gdf = gdf.to_crs(epsg=4326)

    # Normalizar geometrías
    def to_multipolygon(geom):

        if geom is None or geom.is_empty:
            return None

        if geom.geom_type == "Polygon":
            return MultiPolygon([geom])

        if geom.geom_type == "MultiPolygon":
            return geom

        raise ValueError(
            f"Geometría no soportada: {geom.geom_type}"
        )

    gdf.geometry = gdf.geometry.apply(to_multipolygon)

    # Validar geometrías
    if gdf.geometry.isna().any():
        raise ValueError("Existen geometrías nulas.")

    gdf = gdf.rename_geometry("geom")

    # Conexión mediante configuración del backend
    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True
    )

    try:

        with engine.begin() as connection:

            # Crear esquema si no existe
            connection.execute(
                text(
                    f'CREATE SCHEMA IF NOT EXISTS "{SCHEMA_NAME}"'
                )
            )

            # Importar datos
            gdf.to_postgis(
                name=TABLE_NAME,
                con=connection,
                schema=SCHEMA_NAME,
                if_exists="replace",
                index=False,
                dtype={
                    "geom": Geometry(
                        "MULTIPOLYGON",
                        srid=4326
                    )
                }
            )

        logger.info(
            "Importación completada: %s registros.",
            len(gdf)
        )

    finally:
        engine.dispose()


if __name__ == "__main__":
    import_districts()
