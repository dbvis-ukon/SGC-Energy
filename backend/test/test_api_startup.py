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


def test_api_with_startup_events():
    """test api with startup event firing (using async startup)"""
    with TestClient(app) as async_client:
        response = async_client.get("/api/")
        assert response.status_code == 200
