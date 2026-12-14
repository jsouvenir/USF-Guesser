import pytest
from sqlalchemy.orm import Session

from app.services.geo import distance_m

LAT_A, LNG_A = 28.06212115975608, -82.41762294214797
LAT_B, LNG_B = 28.063117784329155, -82.41095833984578


def test_distance_m_between_campus_points(db_session: Session) -> None:

    result = distance_m(db_session, LAT_A, LNG_A, LAT_B, LNG_B)
    assert result == pytest.approx(663.27, abs=2)


# Google Maps (spherical): 663.27 m.
# PostGIS geography uses the WGS84 spheroid: about 664.4 m.
