import json
import socket
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

from app import port_checker
from app.port_checker import CheckError, check_ports

HOST = '127.0.0.1'


def free_port(kind):
    with socket.socket(socket.AF_INET, kind) as s:
        s.bind((HOST, 0))
        return s.getsockname()[1]


class FakeApi(BaseHTTPRequestHandler):
    """Knocks on the ports for real, or returns the forced answer."""
    forced = None

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        status, answer = self.forced or (200, {'ip': '203.0.113.42', 'results': [
            {'protocol': protocol, 'port': port, 'status': self.knock(protocol, port)}
            for protocol in ('tcp', 'udp') for port in body[protocol]
        ]})
        self.send_response(status)
        self.end_headers()
        self.wfile.write(json.dumps(answer).encode())

    def knock(self, protocol, port):
        try:
            if protocol == 'tcp':
                socket.create_connection((HOST, port), timeout=1).close()
                return 'open'
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.settimeout(1)
                s.sendto(b'PING', (HOST, port))
                return 'open' if s.recv(16) == b'PONG' else 'no_response'
        except OSError:
            return 'no_response'

    def log_message(self, *args):
        pass


class CheckPortsTest(unittest.TestCase):
    def setUp(self):
        FakeApi.forced = None
        self.api = HTTPServer((HOST, 0), FakeApi)
        threading.Thread(target=self.api.serve_forever, daemon=True).start()
        self.addCleanup(self.api.server_close)
        self.addCleanup(self.api.shutdown)
        patch = mock.patch.object(port_checker, 'API_URL', f'http://{HOST}:{self.api.server_port}')
        patch.start()
        self.addCleanup(patch.stop)

    def test_listens_during_the_check_and_can_run_twice(self):
        ports = [('tcp', free_port(socket.SOCK_STREAM)), ('udp', free_port(socket.SOCK_DGRAM))]
        for _ in range(2):
            self.assertEqual(check_ports(HOST, ports), ('203.0.113.42', dict.fromkeys(ports, 'open')))

    def test_busy_tcp_port_is_tested_but_busy_udp_port_is_not(self):
        with socket.create_server((HOST, 0)) as tcp, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
            udp.bind((HOST, 0))
            tcp_port, udp_port = ('tcp', tcp.getsockname()[1]), ('udp', udp.getsockname()[1])
            self.assertEqual(check_ports(HOST, [tcp_port, udp_port])[1], {tcp_port: 'open', udp_port: 'in_use'})
            self.assertEqual(check_ports(HOST, [udp_port]), (None, {udp_port: 'in_use'}))

    def test_denied_port_is_not_tested(self):
        with mock.patch.object(port_checker, 'listen', side_effect=PermissionError(13, 'denied')):
            self.assertEqual(check_ports(HOST, [('tcp', 80)]), (None, {('tcp', 80): 'denied'}))

    def test_api_failures_never_report_a_closed_port(self):
        port = ('tcp', free_port(socket.SOCK_STREAM))
        for forced, message in (((429, {}), 'Too many'), ((500, {}), 'server error'), ((404, {}), 'server error'),
                                ((200, {}), 'server error'), ((200, []), 'server error')):
            FakeApi.forced = forced
            with self.subTest(forced), self.assertRaisesRegex(CheckError, message):
                check_ports(HOST, [port])
        with mock.patch.object(port_checker, 'API_URL', f'http://{HOST}:{port[1]}/'), \
                mock.patch.object(port_checker, 'open_listeners', return_value=([], {})), \
                self.assertRaisesRegex(CheckError, 'unreachable'):
            check_ports(HOST, [port])
