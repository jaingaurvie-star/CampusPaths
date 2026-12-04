import tkinter as tk
import unittest

from app import CampusPaths
from routing import load_campus


class DesktopTest(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f'Tk display unavailable: {error}')
        self.addCleanup(self.root.destroy)
        self.ui = CampusPaths(self.root, load_campus())
        self.root.withdraw()
        self.root.update_idletasks()

    def test_settings_and_directions(self):
        self.assertEqual(self.ui.route.metres, 431)
        self.assertEqual(len(self.ui.segments.get_children()), 5)
        self.ui.mode_box.current(1)
        self.assertIsNone(self.ui.route)
        self.ui.find_button.invoke()
        self.assertEqual(self.ui.route.metres, 296)
        self.assertEqual(len(self.ui.segments.get_children()), 3)
        self.ui.mode_box.current(0)
        self.ui.closure_box.current(1)
        self.ui.find_button.invoke()
        self.assertEqual(self.ui.route.metres, 456)
        self.ui.algorithm_box.current(1)
        self.ui.find_button.invoke()
        self.assertEqual((self.ui.route.metres, len(self.ui.route.visited)), (456, 13))

    def test_destination_swap_reset_and_empty_states(self):
        self.ui.choose('roof')
        self.assertIn('No route', self.ui.summary['text'])
        self.assertEqual(len(self.ui.segments.get_children()), 0)
        self.ui.choose('gate')
        self.assertEqual(self.ui.route.metres, 0)
        self.ui.reset()
        self.ui.swap()
        self.assertEqual((self.ui.start.get(), self.ui.finish.get(), self.ui.route.metres), ('Library', 'Main Gate', 431))
        self.ui.reset()
        self.assertEqual((self.ui.start.get(), self.ui.finish.get(), self.ui.closure.get()), ('Main Gate', 'Library', 'None'))


if __name__ == '__main__':
    unittest.main()
