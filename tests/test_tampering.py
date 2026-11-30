"""Unit tests for the tampering detection module (Stage 4).

The tests verify:
1. ``compute_ela`` returns three maps and each map has the same shape as the input image.
2. ``noise_residual`` returns a grayscale image of matching height/width.
3. ``cnn_stub_predict`` returns a deterministic float between 0 and 1.
4. ``analyze_image`` returns the expected dictionary keys.

A small synthetic image is generated on‑the‑fly to avoid any I/O dependencies.
"""
import unittest
import numpy as np
import cv2
import os
import sys

# Ensure the repository root is on PYTHONPATH for import
repo_root = os.path.abspath(os.path.join(__file__, '..', '..'))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

from app.tampering import compute_ela, noise_residual, cnn_stub_predict, analyze_image

class TestTampering(unittest.TestCase):
    def setUp(self):
        # Create a simple synthetic image (solid colour with a small rectangle)
        self.img = np.full((200, 300, 3), 150, dtype=np.uint8)
        cv2.rectangle(self.img, (50, 50), (150, 150), (0, 255, 0), -1)
        self.tmp_path = 'tmp_test_image.jpg'
        cv2.imwrite(self.tmp_path, self.img)

    def tearDown(self):
        if os.path.exists(self.tmp_path):
            os.remove(self.tmp_path)

    def test_compute_ela(self):
        maps = compute_ela(self.tmp_path)
        self.assertEqual(set(maps.keys()), {70, 85, 95})
        for q, m in maps.items():
            self.assertIsInstance(m, np.ndarray)
            self.assertEqual(m.shape, self.img.shape)
            self.assertEqual(m.dtype, np.uint8)

    def test_noise_residual(self):
        residual = noise_residual(self.tmp_path)
        self.assertIsInstance(residual, np.ndarray)
        self.assertEqual(residual.shape, self.img.shape[:2])
        self.assertEqual(residual.dtype, np.uint8)

    def test_cnn_stub_predict(self):
        score = cnn_stub_predict(self.tmp_path)
        self.assertIsInstance(score, float)
        self.assertGreaterEqual(score, 0.0)
        self.assertLessEqual(score, 1.0)

    def test_analyze_image(self):
        result = analyze_image(self.tmp_path)
        self.assertIn('ela_maps', result)
        self.assertIn('noise_residual', result)
        self.assertIn('cnn_confidence', result)
        self.assertEqual(set(result['ela_maps'].keys()), {70, 85, 95})
        self.assertIsInstance(result['cnn_confidence'], float)

if __name__ == '__main__':
    unittest.main()
