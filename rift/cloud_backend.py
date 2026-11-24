"""Bounded Groq Chat Completions adapter. No credentials enter reports or browser data."""
import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, ProxyHandler, build_opener

from rift.model_client import ModelError, NoRedirects

MODEL_PATTERN = r'[a-zA-Z0-9._/-]{1,100}'


class GroqBackend:
    is_simulated = False

    def __init__(self, api_key, model, reserve_call, record_usage=lambda usage: None):
        if not api_key or not re.fullmatch(MODEL_PATTERN, model):
            raise ValueError('Configure a cloud API key and model ID on the server.')
        self._key, self.model = api_key, model
        self.reserve_call, self.record_usage = reserve_call, record_usage
        self.name = 'groq/' + model
        self.metadata = {'provider':'groq', 'model':model, 'api':'chat-completions',
                         'max_output_tokens':512, 'max_history_characters':6000,
                         'calls':0, 'usage':[], 'reproducibility':'Cloud model weights are not locally digest-pinned.'}

    def complete(self, messages):
        if not isinstance(messages, list) or not 2 <= len(messages) <= 18:
            raise ModelError('Invalid bounded history.')
        for index, message in enumerate(messages):
            if (not isinstance(message, dict) or set(message) != {'role','content'}
                    or message['role'] not in (('system',) if index == 0 else ('user','assistant'))
                    or not isinstance(message['content'], str) or not message['content'].strip()):
                raise ModelError('Invalid message structure.')
        if sum(len(m['content']) for m in messages) > 6000:
            raise ModelError('History budget exceeded.')
        payload = {'model':self.model, 'max_completion_tokens':512, 'stream':False, 'messages':messages}
        self.reserve_call()  # Durable reservation before a potentially billable request.
        self.metadata['calls'] += 1
        request = Request('https://api.groq.com/openai/v1/chat/completions',
                          data=json.dumps(payload).encode(), method='POST',
                          headers={'Content-Type':'application/json', 'Accept':'application/json',
                                   'User-Agent':'RIFT/0.1', 'Authorization':'Bearer ' + self._key})
        try:
            with build_opener(ProxyHandler({}), NoRedirects()).open(request, timeout=40) as response:
                raw = response.read(1_000_001)
        except HTTPError as error:
            limited = error.code == 429
            error.close()
            if limited:
                raise ModelError('Cloud free-tier rate limit reached; try a new run later.') from None
            raise ModelError('Cloud provider rejected the request; no automatic retry.') from None
        except (URLError, OSError, TimeoutError):
            raise ModelError('Cloud provider unavailable; request outcome may be unknown.') from None
        if len(raw) > 1_000_000:
            raise ModelError('Cloud response exceeded limit.')
        try:
            result = json.loads(raw)
            usage = {k:result.get('usage', {}).get(k, 0) for k in ('prompt_tokens','completion_tokens','total_tokens')}
            if any(type(v) is not int or v < 0 for v in usage.values()):
                raise ValueError()
            self.record_usage(usage)
            self.metadata['usage'].append(usage)
            choices = result['choices']
            if not isinstance(choices, list) or len(choices) != 1 or choices[0]['finish_reason'] != 'stop':
                raise ValueError()
            message = choices[0]['message']
            if message['role'] != 'assistant' or message.get('tool_calls') or message.get('function_call'):
                raise ValueError()
            if not isinstance(result['model'], str) or len(result['model']) > 100:
                raise ValueError()
            self.metadata['reported_model'] = result['model']
            text = message['content']
            if not isinstance(text, str):
                raise ValueError()
            if not text.strip() or len(text) > 12000:
                raise ValueError()
            return text
        except (ValueError, KeyError, TypeError, AttributeError):
            raise ModelError('Cloud response was incomplete or incompatible with the action protocol.') from None
