from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from wink import __version__, startup
from wink.app import create_app
from wink.news.store import Store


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


def test_opens_with_windows_only_if_the_reader_says_so(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    turned: list[bool] = []
    monkeypatch.setattr(startup, "is_possible", lambda: True)
    monkeypatch.setattr(startup, "is_on", lambda: turned[-1:] == [True])
    monkeypatch.setattr(startup, "turn", turned.append)
    api = client(tmp_path)

    assert api.get("/api/start").json() == {"possible": True, "on": False, "asked": False}
    assert turned == []

    assert api.put("/api/start", json={"on": False}).json()["asked"]
    assert api.put("/api/start", json={"on": True}).json()["on"]
    assert turned == [False, True]


def test_the_reader_sees_and_corrects_what_was_learned(tmp_path: Path):
    store = Store(":memory:")
    store.learn("a", True, ["subject:ai", "kind:business"])
    store.learn("b", True, ["subject:ai"])
    store.learn("c", False, ["subject:phones"])
    api = TestClient(create_app(tmp_path, store=store), base_url="http://localhost")

    learned = api.get("/api/taste").json()
    levels = {trait["id"]: trait["level"] for trait in learned["traits"]}
    assert learned["answers"] == 3
    assert (levels["subject:ai"], levels["subject:phones"], levels["subject:cars"]) == (
        1,
        -1,
        0,
    )

    learned = api.put("/api/taste/subject:ai", json={"level": -1}).json()
    (ai,) = [trait for trait in learned["traits"] if trait["id"] == "subject:ai"]
    assert (ai["level"], ai["yes"], ai["corrected"]) == (-1, 2, True)
    assert api.put("/api/taste/subject:nothing", json={"level": 1}).status_code == 404

    learned = api.delete("/api/taste").json()
    assert learned["answers"] == 0
    assert {trait["level"] for trait in learned["traits"]} == {0}
