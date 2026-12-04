import json
import unittest
from test_analyze import fixture
from firecrawl_adapter import convert


def manifest():
    data = fixture()
    asset = data['assets'][0]
    rows = asset.pop('rows')
    asset['response'] = {'answer': json.dumps(rows), 'creditsCost': 2}
    return {'as_of': data['as_of'], 'last_session': data['last_session'], 'pages': [asset]}


class AdapterTests(unittest.TestCase):
    def test_convert(self):
        result = convert(manifest())
        self.assertEqual(result['credits'], 2)
        self.assertEqual(result['provider'], 'firecrawl')
        self.assertEqual(len(result['assets'][0]['rows']), 65)

    def test_missing_credits(self):
        data = manifest()
        del data['pages'][0]['response']['creditsCost']
        self.assertIsNone(convert(data)['credits'])

    def test_invalid_json(self):
        data = manifest()
        data['pages'][0]['response']['answer'] = 'unstructured text'
        with self.assertRaises(ValueError):
            convert(data)

    def test_failed_response(self):
        data = manifest()
        data['pages'][0]['response']['error'] = 'failed'
        with self.assertRaises(ValueError):
            convert(data)

    def test_short_history(self):
        data = manifest()
        data['pages'][0]['response']['answer'] = '[]'
        with self.assertRaises(ValueError):
            convert(data)
