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

    def send_request(self, request, wait_for_response):
        self.last_request = request
        request._parse_response(self._reply_bytes)

    def send_and_recv(self, request=None):
        pass


class RandrSetPanningTest(unittest.TestCase):
    def test_set_panning_packs_border_right_and_bottom(self):
        reply_bytes = (
            struct.pack('=BBHL', 1, 0, 1, 0) + struct.pack('=L', 12345) + b'\x00' * 20
        )
        disp = DummyDisplay(reply_bytes)

        res = randr.set_panning(
            disp,
            crtc=10,
            left=1,
            top=2,
            width=1920,
            height=1080,
            track_left=3,
            track_top=4,
            track_width=1920,
            track_height=1080,
            border_left=5,
            border_top=6,
            border_right=7,
            border_bottom=-8,
            timestamp=99,
        )

        self.assertEqual(res.status, 0)
        self.assertEqual(res.new_timestamp, 12345)
        parsed, rem = randr.SetPanning._request.parse_binary(
            disp.last_request._binary, disp
        )
        self.assertEqual(rem, b'')
        self.assertEqual(parsed.crtc, 10)
        self.assertEqual(parsed.timestamp, 99)
        self.assertEqual(parsed.left, 1)
        self.assertEqual(parsed.top, 2)
        self.assertEqual(parsed.width, 1920)
        self.assertEqual(parsed.height, 1080)
        self.assertEqual(parsed.track_left, 3)
        self.assertEqual(parsed.track_top, 4)
        self.assertEqual(parsed.track_width, 1920)
        self.assertEqual(parsed.track_height, 1080)
        self.assertEqual(parsed.border_left, 5)
        self.assertEqual(parsed.border_top, 6)
        self.assertEqual(parsed.border_right, 7)
        self.assertEqual(parsed.border_bottom, -8)

    def test_set_panning_positional_args(self):
        reply_bytes = (
            struct.pack('=BBHL', 1, 0, 1, 0) + struct.pack('=L', 0) + b'\x00' * 20
        )
        disp = DummyDisplay(reply_bytes)

        res = randr.set_panning(
            disp, 10, 1, 2, 800, 600, 0, 0, 800, 600, 11, 12, 13, 14
        )

        self.assertEqual(res.status, 0)
        parsed, rem = randr.SetPanning._request.parse_binary(
            disp.last_request._binary, disp
        )
        self.assertEqual(rem, b'')
        self.assertEqual(parsed.border_right, 13)
        self.assertEqual(parsed.border_bottom, 14)


if __name__ == '__main__':
    unittest.main()
