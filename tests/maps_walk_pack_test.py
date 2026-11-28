#!/usr/bin/env python3
"""Keep map-update generations independent of the walking graph format version."""
import hashlib
import importlib.util
import struct
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('paged_pack', ROOT/'experiments/comaps-native/paged_pack.py')
pack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pack)


class WalkingPackages(unittest.TestCase):
    def test_update_generations_with_version_one_graph(self):
        self.check_generations(1)

    def test_update_generations_with_named_graph(self):
        self.check_generations(2)

    def check_generations(self, graph_version):
        build = ROOT/'build'
        build.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='maps-walk-pack-', dir=build) as tmp:
            root = Path(tmp)
            page = b'public map page!'
            search = root/'search'
            search.write_bytes(page)
            spatial = root/'spatial'
            spatial.write_bytes(page*65)
            graph = root/'graph.nxwalk'
            header = bytearray(128)
            struct.pack_into('<8s6I', header, 0, b'NXWALK01', graph_version, 2, 1, 16, 8, 128)
            suffix=b''
            if graph_version==2:
                struct.pack_into('<II',header,32,1,64)
                suffix=struct.pack('<I',0)+b'Public path'.ljust(64,b'\0')
            graph.write_bytes(header + struct.pack('<ffIIffIIII', 0., 0., 0, 1, .001, 0., 1, 0, 1, 100)+suffix)
            entry = dict(bytes=len(page), sha256=hashlib.sha256(page).hexdigest(), bounds=[0., 0., 1., 1.])
            profile = dict(origin=[0., 0.], bounds=[0., 0., 1., 1.],
                           pages=[dict(entry, offset=i*len(page)) for i in range(65)],
                           search=dict(entry, header_sha256=hashlib.sha256(page).hexdigest()))
            directories = []
            for generation in (7, 8):
                output = root/f'update-{generation}.nxregion'
                pack.package(spatial, search, profile, 'Local Test', 3, generation, output, routing=graph)
                raw = output.read_bytes()
                directory = raw[4096:4096+pack.DIRECTORY]
                self.assertEqual(struct.unpack_from('<Q', raw, 16)[0], generation)
                self.assertEqual(struct.unpack_from('<Q', directory, 88)[0], generation)
                self.assertEqual(struct.unpack_from('<I', directory, 8)[0], 3)
                self.assertEqual(raw[112:144], hashlib.sha256(directory).digest())
                self.assertEqual(raw[256:288], hashlib.sha256(raw[:256]).digest())
                offset, length, digest, *_ = pack.SEGMENT.unpack_from(directory, 256+66*80)
                self.assertEqual(raw[4096+offset:4096+offset+length], graph.read_bytes())
                self.assertEqual(digest, hashlib.sha256(graph.read_bytes()).digest())
                directories.append(directory)
            self.assertNotEqual(directories[0], directories[1])


if __name__ == '__main__':
    unittest.main()
