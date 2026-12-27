import ast
from pathlib import Path
import unittest


class PrepareSyntaxTest(unittest.TestCase):
    def test_prepare_script_parses(self):
        source = Path(__file__).with_name("prepare.py").read_text()
        ast.parse(source)


if __name__ == "__main__":
    unittest.main()
