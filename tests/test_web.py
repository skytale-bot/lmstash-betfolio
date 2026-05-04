from __future__ import annotations

from starlette.testclient import TestClient


def test_today_empty_state(web_app):
    client = TestClient(web_app)

    response = client.get("/today")

    assert response.status_code == 200
    assert "No bets yet" in response.text


def test_board_create_and_detail_flow(web_app):
    client = TestClient(web_app)

    response = client.post(
        "/bets",
        data={"name": "Launch Radar", "slug": ""},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/bets/launch-radar"
    detail = client.get("/bets/launch-radar")
    assert "Launch Radar" in detail.text
    assert "Tiny-build gate" in detail.text


def test_detail_stage_gate_failure_preserves_page(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Quiet Builder", "slug": ""})

    response = client.post("/bets/quiet-builder/advance", data={"stage": "tiny-build"})

    assert response.status_code == 200
    assert "Stage gate requirements missing" in response.text
    assert "price_hypothesis" in response.text


def test_detail_logs_exposure_and_signal(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Signal Board", "slug": ""})

    exposure = client.post(
        "/bets/signal-board/exposures",
        data={"channel": "reddit", "audience": "", "reference": "", "notes": "", "count": "2"},
        follow_redirects=False,
    )
    signal = client.post(
        "/bets/signal-board/signals",
        data={"kind": "revenue", "source": "stripe", "notes": "", "value": "$9", "weight": ""},
        follow_redirects=False,
    )
    detail = client.get("/bets/signal-board")

    assert exposure.status_code == 303
    assert signal.status_code == 303
    assert "reddit" in detail.text
    assert "revenue" in detail.text


def test_today_prioritizes_neglected_marketing(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Exposed Bet", "slug": ""})
    client.post("/bets", data={"name": "Neglected Bet", "slug": ""})
    client.post(
        "/bets/exposed-bet/exposures",
        data={"channel": "x", "audience": "", "reference": "", "notes": "", "count": "1"},
    )

    response = client.get("/today")

    assert response.text.index("Neglected Bet") < response.text.index("Exposed Bet")
