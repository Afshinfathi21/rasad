from django.test import TestCase
from unittest.mock import patch, MagicMock
from listings.embedder import download_and_embed_image, compute_similarities
import numpy as np

class EmbedderTestCase(TestCase):
    @patch('listings.embedder.requests.get')
    @patch('listings.embedder.get_image_embedding')
    def test_download_and_embed_image(self, mock_embed, mock_get):
        mock_get.return_value.raise_for_status = MagicMock()
        mock_get.return_value.content = b'fakeimg'
        mock_embed.return_value = [0.1]*512
        emb = download_and_embed_image('http://test.com/img.jpg')
        self.assertIsNotNone(emb)
        self.assertEqual(len(emb), 512)

    def test_compute_similarities(self):
        query = [1.0, 0.0, 0.0]
        ads = [
            ("id1", [1.0, 0.0, 0.0]),   # perfect match
            ("id2", [0.0, 1.0, 0.0]),
            ("id3", [0.5, 0.5, 0.0]),
        ]
        result = compute_similarities(query, ads)
        self.assertEqual(result[0][0], "id1")   # highest similarity
        self.assertAlmostEqual(result[0][1], 1.0)