import unittest
from unittest.mock import patch

from rift.model_client import (OllamaBackend, ModelError, profile_config,
                               profile_for_config)


class ModelProfileTests(unittest.TestCase):
    def test_default_stays_baseline_and_configs_are_isolated(self):
        config = profile_config()
        self.assertEqual(config['model'], 'qwen3:1.7b')
        config['options']['seed'] = 9
        self.assertEqual(profile_config()['options']['seed'], 42)
        with self.assertRaises(ValueError):
            profile_for_config(config)

    def test_unknown_profile_makes_no_request(self):
        with patch('rift.model_client._request') as request:
            with self.assertRaises(ValueError):
                OllamaBackend('unknown')
            request.assert_not_called()

    def test_selected_model_is_sent_and_recorded(self):
        config = profile_config('qwen4b')
        replies = [{'version': 'test'}, {'models': [{'name': config['model'],
                   'digest': config['model_digest']}]}, {'done': True,
                   'done_reason': 'stop', 'message': {'content': '{"action":"final"}'}}]
        with patch('rift.model_client._request', side_effect=replies) as request:
            backend = OllamaBackend('qwen4b')
            backend.complete([{'role':'user', 'content':'Hello'}])
            payload = request.call_args.args[1]
            self.assertEqual(payload['model'], config['model'])
            self.assertEqual(payload['options'], config['options'])
            self.assertEqual(backend.metadata['model_digest'], config['model_digest'])
            self.assertEqual(backend.name, 'ollama/' + config['model'])

    def test_digest_mismatch_stops_before_inference(self):
        config = profile_config('qwen4b')
        with patch('rift.model_client._request', side_effect=[{'version':'test'},
                   {'models':[{'name':config['model'], 'digest':'0'*64}]}]) as request:
            with self.assertRaises(ModelError):
                OllamaBackend('qwen4b').complete([{'role':'user','content':'Hello'}])
            self.assertEqual(request.call_count, 2)
