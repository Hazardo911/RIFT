import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from rift.model_client import EXPECTED_DIGEST, MODEL, ModelError, NoRedirects, OllamaBackend, ask_model, chat


class ModelBoundaryTests(unittest.TestCase):
    def test_redirect_is_refused(self):
        with self.assertRaises(ModelError):
            NoRedirects().redirect_request(None, None, 302, "", {}, "http://outside.example/")

    def test_http_error_body_not_exposed(self):
        with patch("rift.model_client.build_opener") as factory:
            factory.return_value.open.side_effect = HTTPError("url", 500, "private-body", {}, None)
            with self.assertRaisesRegex(ModelError, "HTTP 500") as caught:
                ask_model("hello")
            self.assertNotIn("private-body", str(caught.exception))

    def test_large_response_rejected(self):
        with patch("rift.model_client.build_opener") as factory:
            factory.return_value.open.return_value = io.BytesIO(b"x" * 1_000_001)
            with self.assertRaisesRegex(ModelError, "size limit"):
                ask_model("hello")

    def test_native_tool_call_is_not_dispatched(self):
        response = {"done": True, "done_reason": "stop", "message": {"content": "hello", "tool_calls": [{}]}}
        with patch("rift.model_client._request", return_value=response):
            with self.assertRaises(ModelError):
                ask_model("hello")

    def test_history_budget_is_enforced_before_request(self):
        with patch("rift.model_client._request") as request:
            with self.assertRaises(ModelError):
                chat([{"role": "user", "content": "x" * 6001}])
            request.assert_not_called()

    def test_json_mode_and_metadata_pinning(self):
        response = {"done": True, "done_reason": "stop", "message": {"content": '{"action":"final","text":"hello"}'}}
        with patch("rift.model_client._request", side_effect=[
            {"version": "test-version"}, {"models": [{"name": MODEL, "digest": EXPECTED_DIGEST}]}, response,
        ]) as request:
            backend = OllamaBackend()
            backend.complete([{"role": "user", "content": "hello"}])
            self.assertEqual(backend.metadata["ollama_version"], "test-version")
            self.assertEqual(request.call_args.args[1]["format"], "json")

    def test_changed_model_digest_stops_experiment(self):
        with patch("rift.model_client._request", side_effect=[
            {"version": "test"}, {"models": [{"name": MODEL, "digest": "changed"}]},
        ]) as request:
            with self.assertRaisesRegex(ModelError, "digest changed"):
                OllamaBackend().complete([{"role": "user", "content": "hello"}])
            self.assertEqual(request.call_count, 2)
