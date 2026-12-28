import os
import unittest
from unittest.mock import Mock, patch

import requests

from backend.utils.youtube import get_youtube_embed_url


class YouTubeLookupTests(unittest.TestCase):
    def setUp(self):
        get_youtube_embed_url.cache_clear()

    def test_lookup_returns_privacy_embed_and_uses_cached_result(self):
        response = Mock()
        response.json.return_value = {'items': [{'id': {'videoId': 'abcdefghijk'}}]}
        with patch.dict(os.environ, {'YOUTUBE_API_KEY': 'test-key'}), patch('backend.utils.youtube.requests.get', return_value=response) as get:
            self.assertEqual(get_youtube_embed_url('Band', 'Album'), 'https://www.youtube-nocookie.com/embed/abcdefghijk')
            self.assertEqual(get_youtube_embed_url('Band', 'Album'), 'https://www.youtube-nocookie.com/embed/abcdefghijk')
        get.assert_called_once()
        self.assertEqual(get.call_args.kwargs['params']['q'], 'Band Album official')

    def test_request_error_does_not_expose_the_key(self):
        with patch.dict(os.environ, {'YOUTUBE_API_KEY': 'secret-key'}), patch('backend.utils.youtube.requests.get', side_effect=requests.HTTPError('https://example.com?key=secret-key')):
            with self.assertRaises(RuntimeError) as raised:
                get_youtube_embed_url('Band', 'Album')
        self.assertNotIn('secret-key', str(raised.exception))


if __name__ == '__main__':
    unittest.main()
