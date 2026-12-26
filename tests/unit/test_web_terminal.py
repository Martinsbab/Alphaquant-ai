"""
AlphaQuant AI - Unit Tests for Milestone 6 Web Trading Terminal
"""

import pytest
from fastapi.testclient import TestClient

from alphaquant.presentation.api.main import app

client = TestClient(app)


def test_terminal_root_endpoint():
    res = client.get("/")
    assert res.status_code == 200
    assert "text/html" in res.headers["content-type"]
    assert "AlphaQuant AI - Institutional Trading Terminal" in res.text


def test_static_stylesheet_endpoint():
    res = client.get("/static/styles.css")
    assert res.status_code == 200
    assert "text/css" in res.headers["content-type"]
    assert "--bg-dark" in res.text


def test_static_javascript_endpoint():
    res = client.get("/static/app.js")
    assert res.status_code == 200
    assert "javascript" in res.headers["content-type"]
    assert "document.addEventListener" in res.text


def test_no_phantom_tabs_or_static_success_panels():
    html = client.get("/").text
    assert 'data-tab="orders"' not in html
    assert '100% ONLINE' not in html
    assert 'OANDA v20 adapter session authenticated' not in html
