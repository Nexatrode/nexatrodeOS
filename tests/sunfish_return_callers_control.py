"""Strict acceptance of the intentional extra-I/O counterexample."""
import re

def extra_io_counterexample(returncode, output, golden):
    assert returncode == 0
    assert 'running 1 test' in output and '1 passed; 0 failed;' in output
    assert re.search(r'^test [^\n]*::ordinary_rx_complete_feature_transcripts \.\.\. ', output, re.M)
    def rows(text):
        result = {}
        for line in text.splitlines():
            if 'ORDINARY_RX_TRANSCRIPT ' not in line:
                continue
            line = line[line.index('ORDINARY_RX_TRANSCRIPT '):]
            m = re.fullmatch(r'ORDINARY_RX_TRANSCRIPT wrap=([0-9a-f]{4}) mode=(\d+) results=(.*?) wire=(.*?) io=(.*?) cursors=(.*?) quarantine=(true|false)', line)
            assert m is not None
            key = (int(m[1], 16), int(m[2]))
            assert key not in result
            result[key] = m[5]
        assert set(result) == {(w, m) for w in [0, 0x3ff8] for m in range(12)}
        return result
    candidate, baseline = rows(output), rows(golden)
    assert any(candidate[key] != baseline[key] for key in baseline)
