import unittest

from font_fallback_profile import adapt


class FontFallbackProfileTests(unittest.TestCase):
    def test_default_font_is_also_installed_as_last_resort(self):
        source = '''auto list=Gfx::FontCascadeList::create();
list->add(*Platform::FontPlugin::the().default_font(font_size.to_float()*0.75f));
return list;'''

        result = adapt(source)

        self.assertIn('auto fallback_font=Platform::FontPlugin::the().default_font(font_size.to_float()*0.75f);', result)
        self.assertIn('list->add(*fallback_font);', result)
        self.assertIn('list->set_last_resort_font(*fallback_font);', result)

    def test_rejects_unexpected_font_computer_source(self):
        with self.assertRaises(ValueError):
            adapt('auto list=Gfx::FontCascadeList::create(); return list;')


if __name__ == '__main__':
    unittest.main()
