import os
import unittest
from unittest.mock import patch

from main import create_app


class ApiTest(unittest.TestCase):
    def setUp(self):
        with patch.dict(os.environ, {"ENVIRONMENT": "test", "APP_VERSION": "1.0.0"}):
            self.client = create_app().test_client()

    def assert_json(self, response, status, expected):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.get_json(), expected)

    def test_health(self):
        self.assert_json(self.client.get("/health"), 200, {"status": "ok"})

    def test_version(self):
        self.assert_json(self.client.get("/version"), 200, {"version": "1.0.0"})

    def test_env(self):
        self.assert_json(self.client.get("/env"), 200, {"environment": "test"})

    def test_config_lifecycle(self):
        data = {"name": "database_url", "value": "postgres://example"}
        self.assert_json(self.client.post("/config", json=data), 200, data)
        self.assert_json(self.client.get("/config/database_url"), 200, data)
        self.assert_json(self.client.delete("/config/database_url"), 200, {"deleted": True})
        self.assertEqual(self.client.get("/config/database_url").status_code, 404)

    def test_overwrite(self):
        self.client.post("/config", json={"name": "key", "value": "first"})
        self.client.post("/config", json={"name": "key", "value": "second"})
        self.assert_json(self.client.get("/config/key"), 200, {"name": "key", "value": "second"})

    def test_missing_config(self):
        self.assertEqual(self.client.get("/config/missing").status_code, 404)
        self.assertEqual(self.client.delete("/config/missing").status_code, 404)

    def test_invalid_input(self):
        for body in ({}, [], {"name": "", "value": "x"},
                     {"name": "a/b", "value": "x"}, {"name": "key", "value": 5}):
            with self.subTest(body=body):
                self.assertEqual(self.client.post("/config", json=body).status_code, 400)
        self.assertEqual(self.client.post("/config", data="{", content_type="application/json").status_code, 400)

    def test_empty_value(self):
        data = {"name": "key", "value": ""}
        self.assert_json(self.client.post("/config", json=data), 200, data)

    def test_request_size(self):
        self.assertEqual(self.client.post("/config", json={"name": "key", "value": "x" * 17000}).status_code, 413)

    def test_new_app_has_empty_store(self):
        self.client.post("/config", json={"name": "key", "value": "first"})
        self.assertEqual(create_app().test_client().get("/config/key").status_code, 404)


if __name__ == "__main__":
    unittest.main()
