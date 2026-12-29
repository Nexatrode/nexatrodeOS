import unittest

from gc_heap_profile import adapt_platform, adapt_system


PLATFORM = '''extern "C" void ak_verification_failed(char const* s){printf("LADYBIRD|FAIL|VERIFY|%s\\n",s);abort();}
VERIFY(chunk_bytes<=native_gc_pool_size && chunk<=native_gc_pool_size-chunk_bytes);
extern "C" void dump_backtrace(unsigned,unsigned){printf("LADYBIRD|DIAGNOSTIC|backtrace-unavailable\\n");}'''
SYSTEM = ('<memory_region name="gc_pool" size="0x2000000" page_size="0x200000" />'
          '<map mr="gc_pool" setvar_vaddr="native_gc_pool" />')


class GCHeapProfileTests(unittest.TestCase):
    def test_default_32_mib_profile_keeps_bound(self):
        self.assertIn("chunk<=native_gc_pool_size-chunk_bytes", adapt_platform(PLATFORM, 32))
        self.assertIn('size="0x2000000"', adapt_system(SYSTEM, 32))

    def test_disposable_64_mib_profile_updates_heap_and_region(self):
        platform = adapt_platform(PLATFORM, 64)
        self.assertIn("chunk<=native_gc_pool_size-chunk_bytes", platform)
        self.assertIn("LADYBIRD|TRACE|frame=", platform)
        self.assertIn("dump_backtrace(0,32)", platform)
        self.assertIn('size="0x4000000"', adapt_system(SYSTEM, 64))
        self.assertIn('setvar_size="native_gc_pool_size"', adapt_system(SYSTEM, 64))

    def test_rejects_unreviewed_sizes(self):
        with self.assertRaises(ValueError):
            adapt_platform(PLATFORM, 128)
        with self.assertRaises(ValueError):
            adapt_system(SYSTEM.replace("size=\"0x2000000\"", "size=\"0x1000000\""), 64)


if __name__ == "__main__":
    unittest.main()
