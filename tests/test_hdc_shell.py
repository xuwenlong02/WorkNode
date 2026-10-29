"""Real local sockets exercise HDC framing, UTF-8 and owned disconnects."""
import socket
import struct
import unittest
from unittest.mock import Mock, patch

from core.devices import DeviceRef
from core.devices.hdc_shell import HdcShell


def frame(data):
    return struct.pack('!I',len(data))+data


def packet(sock):
    def exact(size):
        data = b''
        while len(data)<size:
            more = sock.recv(size-len(data))
            if not more:
                raise EOFError()
            data += more
        return data
    return exact(struct.unpack('!I',exact(4))[0])


class HdcShellTests(unittest.TestCase):
    def open(self,version=False):
        client,server = socket.socketpair()
        self.addCleanup(server.close)
        self.addCleanup(client.close)
        handshake = b'OHOS HDC\0\0\0H'+bytes(32)+(b'Version'.ljust(64,b'\0') if version else b'')
        server.sendall(frame(handshake))
        service = Mock()
        service.run.return_value = 'other\nSERIAL'
        with patch('core.devices.hdc_shell.socket.create_connection',return_value=client), \
                patch('core.devices.hdc_shell.system_environment',return_value={}):
            pty = HdcShell(service,DeviceRef('harmony','SERIAL'))
        self.addCleanup(pty.close)
        expected = handshake[:12]+b'SERIAL'.ljust(32,b'\0')+handshake[44:]
        self.assertEqual(packet(server),expected)
        self.assertEqual(packet(server),b'shell\0')
        return pty,server

    def test_handshake_versions_raw_control_input_and_owned_disconnect(self):
        for version in (False,True):
            pty,server = self.open(version)
            text = '中文🙂\r\x03\t\x1b[A'
            self.assertEqual(pty.write(text),len(text.encode('utf-8')))
            self.assertEqual(packet(server),text.encode('utf-8'))
            pty.close()
            self.assertFalse(pty.isalive())
            self.assertEqual(server.recv(1),b'')

    def test_fragmented_packet_header_idle_read_and_split_utf8(self):
        pty,server = self.open()
        pty._socket.settimeout(.01)
        data = '中文🙂'.encode('utf-8')
        first = frame(data[:2])
        server.sendall(first[:2])
        self.assertEqual(pty.read(),'')
        server.sendall(first[2:]+frame(data[2:]))
        self.assertEqual(pty.read(),'')
        self.assertEqual(pty.read(),'中文🙂')

    def test_oversized_packet_closes_only_client(self):
        pty,server = self.open()
        server.sendall(struct.pack('!I',HdcShell.MAX_PACKET+1))
        with self.assertRaisesRegex(OSError,'长度'):
            pty.read()
        self.assertFalse(pty.isalive())

    def test_invalid_handshake_disconnects_and_invalid_environment_is_rejected(self):
        service = Mock()
        service.run.return_value = 'SERIAL'
        client,server = socket.socketpair()
        self.addCleanup(server.close)
        server.sendall(frame(b'bad protocol'))
        with patch('core.devices.hdc_shell.socket.create_connection',return_value=client), \
                patch('core.devices.hdc_shell.system_environment',return_value={}):
            with self.assertRaisesRegex(RuntimeError,'握手'):
                HdcShell(service,DeviceRef('harmony','SERIAL'))
        self.assertEqual(server.recv(1),b'')
        with patch('core.devices.hdc_shell.system_environment',return_value={'OHOS_HDC_SERVER_PORT':'bad'}):
            with self.assertRaises(ValueError):
                HdcShell(service,DeviceRef('harmony','SERIAL'))


if __name__ == '__main__':
    unittest.main()
