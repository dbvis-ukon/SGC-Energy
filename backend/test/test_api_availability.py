#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Main testing code
"""

__author__ = "Maximilian T. Fischer"
__copyright__ = "Copyright 2024, Maximilian T. Fischer, University of Konstanz"
__license__ = "MIT"
__version__ = "1.0.0"

from fastapi.testclient import TestClient
from application import app

client = TestClient(app)

#
# k8s
#
def test_k8s_health_endpoint():
    """Test import all code (regular startup) and k8s health"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "OK"}


def test_api_version_endpoint():
    response = client.get("/api/version")
    assert response.status_code == 200
    assert "version" in response.json()  # any version is fine


def test_api_status_endpoint():
    response = client.get("/api/status")
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0 # any result is fine


