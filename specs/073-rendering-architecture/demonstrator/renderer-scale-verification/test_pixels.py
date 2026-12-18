import tempfile
import unittest
from pathlib import Path

from PIL import Image

from pixels import bands_for, compare


class PixelTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.left, self.right, self.mask = [Path(temp.name) / (s + '.png') for s in ('a', 'b', 'mask')]
        self.image = Image.new('RGBA', (4, 5), 'white')
        self.image.save(self.left)

    def test_identical(self):
        self.assertTrue(compare(self.left, self.left, [], self.mask)['exact'])
        self.assertFalse(self.mask.exists())

    def test_rgb_and_alpha(self):
        self.image.putpixel((1, 2), (254, 255, 245, 255))
        self.image.putpixel((3, 4), (255, 255, 255, 254))
        self.image.save(self.right)
        row = compare(self.left, self.right, [(1, 3, 'native')], self.mask)
        self.assertFalse(row['exact'])
        self.assertEqual(row['pixels'], 2)
        self.assertEqual(row['peak'], [1, 0, 10, 1])
        self.assertEqual(row['changed'], [1, 0, 1, 1])
        self.assertEqual(row['blocks'][0]['box'], [1, 2, 2, 3])
        self.assertEqual(row['outside'], 1)
        with Image.open(self.mask) as mask:
            self.assertEqual(mask.getbbox(), (1, 2, 4, 5))

    def test_missing(self):
        with self.assertRaises(FileNotFoundError):
            compare(self.left, self.right, [], self.mask)

    def test_size(self):
        self.image.crop((0, 0, 2, 2)).save(self.right)
        with self.assertRaises(ValueError):
            compare(self.left, self.right, [], self.mask)

    def test_rule_does_not_consume_qt_text_geometry(self):
        geometry = [{'lines': [{'bottom': h}]} for h in (26, 32)]
        paths = ['native', 'rule', 'phase-raster-fallback']
        self.assertEqual(list(bands_for(geometry, paths, 2)),
                         [(48, 100, 'native'), (136, 160, 'rule'), (196, 260, paths[2])])
