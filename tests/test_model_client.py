import io
import json
import unittest
from unittest.mock import patch
from urllib.error import URLError

from rift.model_client import ModelError, ask_model


class ModelClientTests(unittest.TestCase):
    def invoke(self, result):
        with patch("rift.model_client.build_opener") as factory:
            factory.return_value.open.return_value = io.BytesIO(json.dumps(result).encode())
            answer = ask_model("Hello")
            request = factory.return_value.open.call_args.args[0]
            payload = json.loads(request.data)
            self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/chat")
            self.assertEqual(payload["options"]["num_ctx"], 2048)
            self.assertEqual(payload["keep_alive"], 0)
            return answer

    def test_completed_response(self):
        self.assertEqual(self.invoke({"done": True, "done_reason": "stop", "message": {"content": "Hello"}}), "Hello")

    def test_truncated_response_is_not_success(self):
        with self.assertRaises(ModelError):
            self.invoke({"done": True, "done_reason": "length", "message": {"content": "Partial"}})

    def test_unexpected_response_shapes(self):
        for result in [[], None, {}, {"message": None}]:
            with self.subTest(result=result), self.assertRaises(ModelError):
                self.invoke(result)

    def test_rejects_invalid_json(self):
        with patch("rift.model_client.build_opener") as factory:
            factory.return_value.open.return_value = io.BytesIO(b"not json")
            with self.assertRaises(ModelError):
                ask_model("Hello")

    def test_connection_failure_is_clear(self):
        with patch("rift.model_client.build_opener") as factory:
            factory.return_value.open.side_effect = URLError("refused")
            with self.assertRaisesRegex(ModelError, "Cannot reach local Ollama"):
                ask_model("Hello")

    def test_invalid_prompts_do_not_connect(self):
        with patch("rift.model_client.build_opener") as factory:
            for prompt in [None, "", " ", "x" * 6001]:
                with self.subTest(prompt_type=type(prompt)), self.assertRaises(ValueError):
                    ask_model(prompt)
            factory.assert_not_called()


if __name__ == "__main__":
    unittest.main()
