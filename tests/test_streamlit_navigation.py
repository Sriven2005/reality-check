from __future__ import annotations

import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class StreamlitNavigationTests(unittest.TestCase):
    def test_all_primary_sections_render(self):
        app_file = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_file), default_timeout=45).run()
        self.assertEqual(len(app.exception), 0, [str(exc.value) for exc in app.exception])
        for page in ("Record decision", "Reality check", "Decision history", "Record outcome", "Dashboard"):
            app.radio[0].set_value(page).run()
            self.assertEqual(len(app.exception), 0, [str(exc.value) for exc in app.exception])
        app.radio[0].set_value("Reality check").run()
        app.text_input[0].set_value("UI signature scenario: another onboarding feature")
        app.text_input[1].set_value("adoption")
        app.text_area[0].set_value("Launch another onboarding feature with a 25% adoption target.")
        app.text_area[1].set_value("Users will discover the feature during onboarding")
        app.number_input[0].set_value(25.0)
        app.button[0].click().run()
        self.assertEqual(len(app.exception), 0, [str(exc.value) for exc in app.exception])
        warnings = "\n".join(item.value for item in app.warning)
        self.assertIn("30%", warnings)
        self.assertIn("8%", warnings)
        self.assertIn("25% adoption", warnings)
        self.assertIn("visibility", warnings.lower())


if __name__ == "__main__":
    unittest.main()
