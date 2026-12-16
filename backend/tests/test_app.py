from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from wink import __version__
from wink.app import create_app


def client(interface: Path, host: str = "localhost") -> TestClient:
    return TestClient(create_app(interface), base_url=f"http://{host}")


def test_status_tells_the_version(tmp_path: Path):
    response = client(tmp_path).get("/api/status")

    assert response.status_code == 200
    assert response.json() == {"version": __version__}


def test_serves_the_interface(tmp_path: Path):
    (tmp_path / "index.html").write_text("<title>Wink</title>", encoding="utf-8")

    response = client(tmp_path).get("/")

    assert response.status_code == 200
    assert "<title>Wink</title>" in response.text


def test_the_api_works_before_the_interface_is_built(tmp_path: Path):
    unbuilt = client(tmp_path / "missing")

    assert unbuilt.get("/api/status").status_code == 200
    assert unbuilt.get("/").status_code == 404


def test_refuses_requests_addressed_to_another_host(tmp_path: Path):
    response = client(tmp_path, host="news.example").get("/api/status")

    assert response.status_code == 400


@pytest.mark.parametrize("page", ["/docs", "/redoc"])
def test_has_no_page_that_loads_scripts_from_the_internet(tmp_path: Path, page: str):
    assert client(tmp_path).get(page).status_code == 404
