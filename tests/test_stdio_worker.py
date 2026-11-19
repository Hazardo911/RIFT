import io
import json
import unittest

from rift.model_client import ModelError
from rift.stdio_worker import StdioBackend


class BridgeTests(unittest.TestCase):
    def test_correlated_response_and_metadata(self):
        incoming = io.StringIO(json.dumps({"type": "model_response", "request_id": 1,
            "content": '{"action":"final","text":"hi"}', "metadata": {"model_digest": "test"}}) + "\n")
        outgoing = io.StringIO()
        backend = StdioBackend(incoming, outgoing)
        answer = backend.complete([{"role": "user", "content": "hello"}])
        self.assertEqual(json.loads(answer)["text"], "hi")
        self.assertEqual(json.loads(outgoing.getvalue())["request_id"], 1)
        self.assertEqual(backend.metadata["model_digest"], "test")
        self.assertFalse(backend.is_simulated)

    def test_disconnect_size_and_malformed_responses(self):
        for response in ["", "x" * 65_537, "bad\n", "[]\n", "null\n", "{}\n"]:
            with self.subTest(response=response[:10]), self.assertRaises(ModelError):
                StdioBackend(io.StringIO(response), io.StringIO()).complete([])

    def test_wrong_id_or_remote_failure_is_not_success(self):
        for change in [{"request_id": 2}, {"request_id": True}, {"error": True},
                       {"content": []}, {"metadata": []}, {"type": "other"}]:
            response = {"type": "model_response", "request_id": 1, "content": "hi"} | change
            with self.subTest(change=change), self.assertRaises(ModelError):
                StdioBackend(io.StringIO(json.dumps(response)+"\n"), io.StringIO()).complete([])
