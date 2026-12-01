import pytest

from app.domain.geo import CameraMeta, evaluate_positional_error, haversine_m, pixel_to_ground

CAM = CameraMeta(lat=13.0, lon=80.2, altitude_agl_m=100, heading_deg=0, hfov_deg=90)


def test_haversine_one_degree_latitude():
    assert abs(haversine_m(0, 0, 1, 0) - 111_195) < 50


def test_center_pixel_is_camera_position():
    pt, reason = pixel_to_ground(500, 400, 1000, 800, CAM)
    assert reason is None and haversine_m(*pt, CAM.lat, CAM.lon) < 0.01


def test_right_of_image_is_east_when_heading_north():
    pt, _ = pixel_to_ground(600, 400, 1000, 800, CAM)  # 100 px * 0.2 m/px = 20 m
    assert abs(haversine_m(*pt, CAM.lat, CAM.lon) - 20) < 0.05 and pt[1] > CAM.lon and abs(pt[0] - CAM.lat) < 1e-7


def test_heading_east_makes_image_right_point_south():
    cam = CameraMeta(13.0, 80.2, 100, 90, 90)
    pt, _ = pixel_to_ground(600, 400, 1000, 800, cam)
    assert pt[0] < 13.0 and abs(pt[1] - 80.2) < 1e-7


def test_up_in_image_is_forward():
    pt, _ = pixel_to_ground(500, 300, 1000, 800, CAM)
    assert pt[0] > 13.0


@pytest.mark.parametrize("cam,why", [(None, "no camera"), (CameraMeta(13, 80, 0, 0, 90), "height"), (CameraMeta(13, 80, 50, 0, 90, pitch_deg=-45), "nadir"), (CameraMeta(95, 80, 50, 0, 90), "GPS")])
def test_ungeoreferenced_when_not_defensible(cam, why):
    pt, reason = pixel_to_ground(10, 10, 100, 100, cam)
    assert pt is None and why in reason


def test_error_evaluation_mean_is_sum_over_n():
    t = (13.0, 80.2)
    p1 = (13.0 + 5 / 111_195, 80.2)   # ~5 m
    p2 = (13.0 + 15 / 111_195, 80.2)  # ~15 m
    r = evaluate_positional_error([(p1, t), (p2, t)])
    assert r["n"] == 2 and abs(r["mean_m"] - 10) < 0.05 and r["within_10m_fraction"] == 0.5
    assert evaluate_positional_error([])["mean_m"] is None
