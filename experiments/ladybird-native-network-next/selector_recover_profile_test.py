import unittest

from selector_recover_profile import adapt


class SelectorRecoverProfileTests(unittest.TestCase):
    def test_unsupported_pseudo_class_fails_closed_without_guest_abort(self):
        source = 'bool matches(){switch(type){default:printf("LIBWEB|DENY|CSS-pseudo-class-unprovided\\n");VERIFY_NOT_REACHED();}}'
        result = adapt(source)
        self.assertIn('default:return false;', result)
        self.assertNotIn('VERIFY_NOT_REACHED', result)
        self.assertNotIn('LIBWEB|DENY|', result)

    def test_requires_the_known_upstream_denial_site(self):
        with self.assertRaises(ValueError):
            adapt('bool matches(){return true;}')


if __name__ == '__main__':
    unittest.main()
