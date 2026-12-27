import unittest

from app.port_input import parse_ports


class ParsePortsTest(unittest.TestCase):
    def test_port_and_range(self):
        self.assertEqual(parse_ports(' 80 ', 'tcp', []), [('tcp', 80)])
        self.assertEqual(parse_ports('80 - 82', 'udp', [('udp', 81), ('tcp', 80)]), [('udp', 80), ('udp', 82)])
        self.assertEqual(len(parse_ports('1-128', 'tcp', [])), 128)

    def test_rejected_input(self):
        for text in ('', 'abc', '0', '65536', '-5', '80-', '90-80', '1-2-3', '1.5'):
            with self.subTest(text), self.assertRaisesRegex(ValueError, 'Enter a port'):
                parse_ports(text, 'tcp', [])
        with self.assertRaisesRegex(ValueError, 'Already'):
            parse_ports('80', 'tcp', [('tcp', 80)])
        with self.assertRaisesRegex(ValueError, '128'):
            parse_ports('1-128', 'tcp', [('udp', 1)])
