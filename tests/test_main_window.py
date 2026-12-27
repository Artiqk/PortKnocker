import os
import unittest
from unittest import mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6 import QtTest, QtWidgets

from app import main_window
from app.port_checker import CheckError

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


class MainWindowTest(unittest.TestCase):
    def setUp(self):
        patch = mock.patch.object(main_window, 'get_local_ips', return_value=['192.168.1.20'])
        patch.start()
        self.addCleanup(patch.stop)
        self.window = main_window.MainWindow()

    def add(self, text):
        self.window.port_input.setText(text)
        self.window.add_ports()

    def run_test(self, **check):
        with mock.patch.object(main_window, 'check_ports', **check):
            self.window.start()
            self.assertTrue(self.window.busy)
            for _ in range(500):
                if not self.window.busy:
                    return
                QtTest.QTest.qWait(10)
            self.fail('The check did not finish.')

    def test_results_then_edits(self):
        self.add('80-82')
        self.run_test(return_value=('203.0.113.42', {('tcp', 80): 'open', ('tcp', 81): 'refused', ('tcp', 82): 'in_use'}))
        self.assertEqual(self.window.message.text(), '1 open, 1 closed, 1 not tested. Public IP: 203.0.113.42')

        self.window.remove_port(('tcp', 81))
        self.assertEqual(self.window.message.text(), '1 open, 0 closed, 1 not tested. Public IP: 203.0.113.42')

        self.add('90')
        self.assertEqual((self.window.statuses, self.window.table.rowCount()), ({}, 3))

        self.window.clear()
        self.assertEqual(self.window.table.rowCount(), 0)

    def test_failure_leaves_ports_not_tested(self):
        self.add('80')
        self.run_test(side_effect=CheckError('Test server unreachable.'))
        self.assertEqual(self.window.message.text(), 'Test server unreachable.')
        self.assertEqual(self.window.statuses, {('tcp', 80): 'error'})

    def test_invalid_input_and_empty_list(self):
        self.window.start()
        self.assertIn('at least one', self.window.message.text())
        self.add('nope')
        self.assertIn('Enter a port', self.window.message.text())
        self.assertEqual(self.window.port_input.text(), 'nope')
