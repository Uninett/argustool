import unittest
from io import StringIO
from unittest.mock import patch

from simple_rest_client.exceptions import AuthError

from argustool.__main__ import (
    ShellExitCode,
    create_argparser,
    do_heartbeat_send,
    do_heartbeat_supported,
    handle_heartbeat,
)

from . import ClientTestCase


class TestHandleHeartbeat(unittest.TestCase):
    def setUp(self):
        self.parser = create_argparser()

    def test_it_should_return_error_on_failed_requisites(self):
        args = self.parser.parse_args(
            [
                "heartbeat",
            ]
        )
        with patch(
            "argustool.__main__.check_requisites", return_value=ShellExitCode.Error
        ) as called:
            result = handle_heartbeat(args)
            self.assertEqual(result, ShellExitCode.Error)
            called.assert_called_once()

    def test_given_no_args_it_should_return_noerror_and_print_something(self):
        args = self.parser.parse_args(
            [
                "--argus-api-url=blapp/v2",
                "--token=foo",
                "heartbeat",
            ]
        )
        with patch("sys.stdout", new=StringIO()) as printed:
            result = handle_heartbeat(args)
            self.assertEqual(result, ShellExitCode.NoError)
            self.assertTrue(printed.getvalue())

    def test_given_arg_is_supported_it_should_call_do(self):
        args = self.parser.parse_args(
            [
                "--argus-api-url=blapp/v2",
                "--token=foo",
                "heartbeat",
                "--is-supported",
            ],
        )
        with patch("argustool.__main__.do_heartbeat_supported") as called:
            handle_heartbeat(args)
            called.assert_called_once()

    def test_given_arg_send_it_should_call_do(self):
        args = self.parser.parse_args(
            [
                "--argus-api-url=blapp/v2",
                "--token=foo",
                "heartbeat",
                "--send",
            ],
        )
        with patch("argustool.__main__.do_heartbeat_send") as called:
            handle_heartbeat(args)
            called.assert_called_once()


class TestDoHeartbeatSupported(ClientTestCase):
    # golden path
    @patch("sys.stdout", new_callable=StringIO)
    def test_when_not_verbose_it_should_return_noerror_on_success(self, stdout):
        self.client.supports_heartbeat.return_value = True
        result = do_heartbeat_supported("", "")
        self.assertEqual(result, ShellExitCode.NoError)
        self.assertFalse(stdout.getvalue())

    @patch("sys.stdout", new_callable=StringIO)
    def test_when_verbose_it_should_return_noerror_on_success_and_print_something(
        self, stdout
    ):
        self.client.supports_heartbeat.return_value = True
        result = do_heartbeat_supported("", "", verbose=True)
        self.assertEqual(result, ShellExitCode.NoError)
        self.assertTrue(stdout.getvalue())

    @patch("sys.stderr", new_callable=StringIO)
    def test_when_failing_on_autherror_it_should_return_error_and_print_something(
        self, stderr
    ):
        self.client.supports_heartbeat.side_effect = AuthError("blbl", None)
        result = do_heartbeat_supported("", "")
        self.assertEqual(result, ShellExitCode.AuthError)
        self.assertTrue(stderr.getvalue())

    @patch("sys.stderr", new_callable=StringIO)
    def test_when_failing_on_other_exception_it_should_return_error_and_print_something(
        self, stderr
    ):
        self.client.supports_heartbeat.side_effect = Exception()
        result = do_heartbeat_supported("", "")
        self.assertEqual(result, ShellExitCode.Error)
        self.assertTrue(stderr.getvalue())


class TestDoHeartbeatSend(ClientTestCase):
    # golden path
    @patch("sys.stdout", new_callable=StringIO)
    def test_it_should_return_noerror_on_success(self, stdout):
        result = do_heartbeat_send("", "")
        self.assertEqual(result, ShellExitCode.NoError)
        self.assertFalse(stdout.getvalue())

    @patch("sys.stderr", new_callable=StringIO)
    def test_when_failing_it_should_return_error_and_print_something(self, stderr):
        self.client.send_heartbeat.side_effect = AuthError("cvfgnd", None)
        result = do_heartbeat_send("", "")
        self.assertEqual(result, ShellExitCode.Error)
        self.assertTrue(stderr.getvalue())
