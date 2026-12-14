from geoalchemy2 import Geography
from sqlalchemy import cast, func, select
from sqlalchemy.orm import Session


def distance_m(
    session: Session, lat1: float, lng1: float, lat2: float, lng2: float
) -> float:

    point_1 = func.ST_SetSRID(func.ST_MakePoint(lng1, lat1), 4326)
    point_2 = func.ST_SetSRID(func.ST_MakePoint(lng2, lat2), 4326)

    geog_point_1 = cast(point_1, Geography)
    geog_point_2 = cast(point_2, Geography)

    stmt = select(func.ST_Distance(geog_point_1, geog_point_2))

    return float(session.execute(stmt).scalar_one())
