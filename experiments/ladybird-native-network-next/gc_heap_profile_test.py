import unittest

from gc_heap_profile import adapt_platform, adapt_system


PLATFORM = '''extern "C" void ak_verification_failed(char const* s){printf("LADYBIRD|FAIL|VERIFY|%s\\n",s);abort();}
constexpr size_t chunk=64*1024;VERIFY(chunk_bytes<=0x2000000-chunk);
extern "C" void dump_backtrace(unsigned,unsigned){printf("LADYBIRD|DIAGNOSTIC|backtrace-unavailable\\n");}'''
SYSTEM = '<memory_region name="gc_pool" size="0x2000000" page_size="0x200000" />'


class GCHeapProfileTests(unittest.TestCase):
    def test_default_32_mib_profile_keeps_bound(self):
        self.assertIn("VERIFY(chunk_bytes<=0x2000000-chunk)", adapt_platform(PLATFORM, 32))
        self.assertIn('size="0x2000000"', adapt_system(SYSTEM, 32))

    def test_disposable_64_mib_profile_updates_heap_and_region(self):
        platform = adapt_platform(PLATFORM, 64)
        self.assertIn("VERIFY(chunk_bytes<=0x4000000-chunk)", platform)
        self.assertIn("LADYBIRD|TRACE|frame=", platform)
        self.assertIn("dump_backtrace(0,32)", platform)
        self.assertIn('size="0x4000000"', adapt_system(SYSTEM, 64))

    def test_rejects_unreviewed_sizes(self):
        with self.assertRaises(ValueError):
            adapt_platform(PLATFORM, 128)
        with self.assertRaises(ValueError):
            adapt_system(SYSTEM.replace("size=\"0x2000000\"", "size=\"0x1000000\""), 64)


if __name__ == "__main__":
    unittest.main()
