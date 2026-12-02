import os
import struct
import tempfile
import unittest

try:
    from unittest.mock import MagicMock, patch
except ImportError:
    from mock import MagicMock, patch

from Xlib import xauth
from Xlib.support import unix_connect


def _pack_xauth_entry(family, addr, dispno, name, data):
    parts = []
    parts.append(struct.pack('>H', family))
    for field in (addr, dispno, name, data):
        parts.append(struct.pack('>H', len(field)))
        parts.append(field)
    return b''.join(parts)


class TestUnixConnectAuth(unittest.TestCase):
    def _write_xauth(self, entries):
        fd, path = tempfile.mkstemp()
        self.addCleanup(os.unlink, path)
        with os.fdopen(fd, 'wb') as fp:
            for entry in entries:
                fp.write(_pack_xauth_entry(*entry))
        return path

    def test_implicit_tcp_display_uses_family_internet(self):
        cookie = b'\x01' * 16
        xauth_path = self._write_xauth([
            (
                xauth.FamilyInternet,
                b'\xac\x11\x00\x03',
                b'10',
                b'MIT-MAGIC-COOKIE-1',
                cookie,
            ),
        ])
        sock = MagicMock()
        sock.getpeername.return_value = ('172.17.0.3', 6010)
        dname, protocol, host, dno, _ = unix_connect.get_display('55b16812bc6a:10.0')

        with patch.dict(os.environ, {'XAUTHORITY': xauth_path}), \
                patch('socket.gethostname', return_value='55b16812bc6a'):
            auth_name, auth_data = unix_connect.new_get_auth(
                sock, dname, protocol, host, dno
            )

        self.assertEqual(auth_name, b'MIT-MAGIC-COOKIE-1')
        self.assertEqual(auth_data, cookie)
        sock.getpeername.assert_called_once_with()

    def test_implicit_localhost_tcp_falls_back_to_family_local(self):
        cookie = b'\x02' * 16
        xauth_path = self._write_xauth([
            (xauth.FamilyLocal, b'myhost', b'10', b'MIT-MAGIC-COOKIE-1', cookie),
        ])
        sock = MagicMock()
        sock.getpeername.return_value = ('127.0.0.1', 6010)
        dname, protocol, host, dno, _ = unix_connect.get_display('localhost:10.0')

        with patch.dict(os.environ, {'XAUTHORITY': xauth_path}), \
                patch('socket.gethostname', return_value='myhost'):
            auth_name, auth_data = unix_connect.new_get_auth(
                sock, dname, protocol, host, dno
            )

        self.assertEqual(auth_name, b'MIT-MAGIC-COOKIE-1')
        self.assertEqual(auth_data, cookie)
        sock.getpeername.assert_called_once_with()

    def test_unix_and_local_displays_use_family_local(self):
        cookie = b'\x03' * 16
        xauth_path = self._write_xauth([
            (xauth.FamilyLocal, b'myhost', b'0', b'MIT-MAGIC-COOKIE-1', cookie),
        ])
        for display in (':0', 'unix:0', 'unix/:0'):
            sock = MagicMock()
            sock.getpeername.side_effect = AssertionError('should not query peername')
            dname, protocol, host, dno, _ = unix_connect.get_display(display)

            with patch.dict(os.environ, {'XAUTHORITY': xauth_path}), \
                    patch('socket.gethostname', return_value='myhost'):
                auth_name, auth_data = unix_connect.new_get_auth(
                    sock, dname, protocol, host, dno
                )

            self.assertEqual(auth_name, b'MIT-MAGIC-COOKIE-1')
            self.assertEqual(auth_data, cookie)


if __name__ == '__main__':
    unittest.main()
