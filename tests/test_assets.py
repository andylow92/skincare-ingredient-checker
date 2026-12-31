import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MASCOT = ROOT / 'assets' / 'mascot.svg'
SVG = '{http://www.w3.org/2000/svg}'


class MascotTests(unittest.TestCase):
    def test_mascot_is_an_accessible_animated_svg_without_scripts(self):
        root = ET.parse(MASCOT).getroot()
        self.assertEqual(root.tag, SVG + 'svg')
        self.assertEqual(root.get('viewBox'), '0 0 1250 1250')
        self.assertEqual(root.get('role'), 'img')
        title = root.find(SVG + 'title')
        self.assertIsNotNone(title)
        self.assertEqual(root.get('aria-labelledby'), title.get('id'))
        self.assertIn('eyes', title.text)

        # GitHub renders README images without scripts or external resources, so keep it static-safe.
        tags = {element.tag.split('}')[-1] for element in root.iter()}
        self.assertNotIn('script', tags)
        self.assertNotIn('foreignObject', tags)
        for element in root.iter():
            for name, value in element.attrib.items():
                self.assertFalse(name.lower().startswith('on'), name)
                if name.endswith('href'):
                    self.assertTrue(value.startswith('#'), value)

        style = root.find(SVG + 'style').text
        for keyframes in ('@keyframes look', '@keyframes blink', '@keyframes twinkle'):
            self.assertIn(keyframes, style)
        self.assertIn('prefers-reduced-motion: reduce', style)
        classes = {element.get('class') for element in root.iter() if element.get('class')}
        self.assertEqual(classes, {'eyes', 'eye', 'star'})
        self.assertEqual(sum(1 for e in root.iter(SVG + 'rect') if e.get('class') == 'eye'), 2)

    def test_readme_shows_the_mascot_and_the_installer_ships_it(self):
        self.assertIn('<img src="assets/mascot.svg"', (ROOT / 'README.md').read_text(encoding='utf-8'))
        self.assertIn("'assets/mascot.svg'", (ROOT / 'scripts' / 'install.py').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
