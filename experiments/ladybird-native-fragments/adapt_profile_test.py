import importlib.util
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

class ProfileExtractorTest(unittest.TestCase):
    def test_history_and_location_profiles_import_and_extract_methods(self):
        import history_profile
        import location_profile
        source = '''void Example::method() const\n{\n    auto value = R"tag({ text })tag";\n    /* } */\n    if (value.empty()) { return; }\n}\n'''
        from adapt import function
        body = function(source, 'void Example::method() const')
        self.assertIn('R"tag({ text })tag"', body)
        self.assertTrue(body.rstrip().endswith('}'))
        self.assertTrue(callable(history_profile.emit))
        self.assertTrue(callable(location_profile.emit))

if __name__ == '__main__':
    unittest.main()
