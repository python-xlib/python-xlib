import struct
import threading
import unittest

from Xlib.ext import randr


class DummyDisplay(object):
    def __init__(self, reply_bytes):
        self.display = self
        self.send_recv_lock = threading.Lock()
        self.last_request = None
        self._reply_bytes = reply_bytes

    def get_extension_major(self, extname):
        return 140

    def get_resource_class(self, class_name):
        return None

    def send_request(self, request, wait_for_response):
        self.last_request = request
        request._parse_response(self._reply_bytes)

    def send_and_recv(self, request=None):
        pass


class DummyWindow(object):
    def __init__(self, disp, wid=100):
        self.display = disp
        self.id = wid

    def __window__(self):
        return self.id


def _build_get_screen_info_reply(sizes, rates_per_size=None, rate=60):
    header_size = 32
    sizes_bytes = b''.join(
        struct.pack('=HHHH', w, h, mw, mh) for w, h, mw, mh in sizes
    )
    if rates_per_size is None:
        rates_bytes = b''
        n_rate_ents = 0
    else:
        raw_rates = b''.join(
            struct.pack('=H', len(r)) + b''.join(struct.pack('=H', hz) for hz in r)
            for r in rates_per_size
        )
        n_rate_ents = sum(1 + len(r) for r in rates_per_size)
        pad_len = (4 - len(raw_rates) % 4) % 4
        rates_bytes = raw_rates + b'\x00' * pad_len

    total_len = header_size + len(sizes_bytes) + len(rates_bytes)
    reply_len = (total_len - 32) // 4
    header = struct.pack(
        '=BBHLLLLHHHHH2x',
        1,          # reply code
        1,          # set_of_rotations
        1,          # sequence_number
        reply_len,
        1,          # root
        10,         # timestamp
        20,         # config_timestamp
        len(sizes),
        0,          # size_id
        1,          # rotation
        rate,
        n_rate_ents,
    )
    return header + sizes_bytes + rates_bytes


class RandrGetScreenInfoTest(unittest.TestCase):
    def test_get_screen_info_parses_rates_without_trailing_pad_entry(self):
        sizes = [
            (1920, 1080, 500, 280),
            (1280, 720, 500, 280),
            (1024, 768, 500, 280),
        ]
        # (1+1) + (1+2) + (1+1) = 7 Card16s (14 bytes + 2 trailing pad bytes).
        rates = [
            [60],
            [60, 56],
            [75],
        ]
        reply = _build_get_screen_info_reply(sizes, rates)
        disp = DummyDisplay(reply)
        win = DummyWindow(disp)

        info = randr.get_screen_info(win)

        self.assertEqual(len(info.sizes), 3)
        self.assertEqual([r.rates for r in info.rates], rates)

    def test_get_screen_info_handles_zero_rate_entries_with_trailing_pad(self):
        sizes = [(800, 600, 300, 200)]
        rates = [[]]
        reply = _build_get_screen_info_reply(sizes, rates)
        disp = DummyDisplay(reply)
        win = DummyWindow(disp)

        info = randr.get_screen_info(win)

        self.assertEqual(len(info.sizes), 1)
        self.assertEqual([r.rates for r in info.rates], [[]])

    def test_get_screen_info_handles_randr_1_0_without_rates(self):
        sizes = [(1024, 768, 300, 200)]
        reply = _build_get_screen_info_reply(sizes, rates_per_size=None, rate=0)
        disp = DummyDisplay(reply)
        win = DummyWindow(disp)

        info = randr.get_screen_info(win)

        self.assertEqual(len(info.sizes), 1)
        self.assertEqual(info.rates, [])


if __name__ == '__main__':
    unittest.main()
