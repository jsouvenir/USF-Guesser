import json
from pathlib import Path

from geoalchemy2.shape import from_shape
from shapely.geometry import shape
from sqlalchemy.dialects.postgresql import insert

from app.db import session_local
from app.models import Campus

GEOJSON_PATH = Path(__file__).parent / "usf_tampa.geojson"


def main() -> None:
    data = json.loads(GEOJSON_PATH.read_text())
    geometry = data["features"][0]["geometry"]
    polygon = shape(geometry)
    boundary = from_shape(polygon, srid=4326)

    stmt = insert(Campus).values(slug="usf-tampa", name="USF Tampa", boundary=boundary)
    stmt = stmt.on_conflict_do_update(
        index_elements=["slug"],
        set_={"name": stmt.excluded.name, "boundary": stmt.excluded.boundary},
    )
    with session_local() as session:
        session.execute(stmt)
        session.commit()
        print("Seeded campus usf-tampa")


if __name__ == "__main__":
    main()
