import unittest
from datetime import datetime
from io import StringIO
from unittest.mock import patch

from pyargus.models import ExpiringToken
from simple_rest_client.exceptions import AuthError, ClientConnectionError

from argustool.__main__ import (
    ShellExitCode,
    _do_token,
    create_argparser,
    do_token_refresh,
    handle_token,
)

from . import ClientTestCase

test_datetime = datetime.now()
expiring_token = ExpiringToken(token="blbl", expiry=test_datetime)
eternal_token = ExpiringToken(token="blbl", expiry=None)


class TestHandleToken(unittest.TestCase):
    def setUp(self):
        self.parser = create_argparser()

    def test_it_should_return_error_on_failed_requisites(self):
        args = self.parser.parse_args(
            [
                "token",
            ]
        )
        with patch(
            "argustool.__main__.check_requisites", return_value=ShellExitCode.Error
        ) as called:
            result = handle_token(args)
            self.assertEqual(result, ShellExitCode.Error)
            called.assert_called_once()

    @patch("sys.stdout", new_callable=StringIO)
    def test_given_no_args_it_should_return_noerror_and_print_something(self, stdout):
        args = self.parser.parse_args(
            [
                "--argus-api-url=blapp/v2",
                "--token=foo",
                "token",
            ]
        )
        result = handle_token(args)
        self.assertEqual(result, ShellExitCode.NoError)
        self.assertTrue(stdout.getvalue())

    def test_given_arg_refresh_it_should_call_do(self):
        args = self.parser.parse_args(
            [
                "--argus-api-url=blapp/v2",
                "--token=foo",
                "token",
                "--refresh",
            ],
        )
        with patch("argustool.__main__.do_token_refresh") as called:
            handle_token(args)
            called.assert_called_once()


class TestDoTokenRefresh(ClientTestCase):
    def test_it_should_delegate_to_do_token(self):
        with patch("argustool.__main__._do_token") as mock:
            do_token_refresh("", "")
            mock.assert_called_once()


class TestDoTokenHelper(unittest.TestCase):
    @staticmethod
    def return_obj(_, obj=None, verbose=False):
        return obj

    # golden path
    @patch("sys.stdout", new_callable=StringIO)
    def test_when_not_verbose_it_should_return_noerror_on_success_and_print_token(
        self, stdout
    ):
        result = _do_token(self.return_obj, "blblurl", obj=expiring_token)
        self.assertEqual(result, ShellExitCode.NoError)
        self.assertEqual(expiring_token.token, stdout.getvalue().strip())

    @patch("sys.stdout", new_callable=StringIO)
    def test_when_verbose_it_should_return_noerror_on_success_and_print_more(
        self, stdout
    ):
        result = _do_token(self.return_obj, "blblurl", verbose=True, obj=expiring_token)
        self.assertEqual(result, ShellExitCode.NoError)
        self.assertIn(expiring_token.token, stdout.getvalue().strip())
        self.assertIn(test_datetime.isoformat(), stdout.getvalue().strip())

    @patch("sys.stdout", new_callable=StringIO)
    def test_when_verbose_and_no_expiry_it_should_return_noerror_on_success_and_print_never(
        self, stdout
    ):
        result = _do_token(self.return_obj, "blblurl", verbose=True, obj=eternal_token)
        self.assertEqual(result, ShellExitCode.NoError)
        self.assertIn(eternal_token.token, stdout.getvalue().strip())
        self.assertIn("Never", stdout.getvalue().strip())

    @patch("sys.stderr", new_callable=StringIO)
    def test_when_failing_due_to_auth_trouble_it_should_return_error_and_print_something(self, stderr):
        def raise_autherror(*args):
            raise AuthError("ghgh", ":fgfgf")

        result = _do_token(raise_autherror, "blblurl")
        self.assertEqual(result, ShellExitCode.AuthError)
        self.assertTrue(stderr.getvalue())

    @patch("sys.stderr", new_callable=StringIO)
    def test_when_failing_for_network_reasons_it_should_return_error_and_print_something(self, stderr):
        def raise_networkerror(*args):
            raise ClientConnectionError("ghgh", ":fgfgf")

        result = _do_token(raise_autherror, "blblurl")
        self.assertEqual(result, ShellExitCode.NetworkError)
        self.assertTrue(stderr.getvalue())

    @patch("sys.stderr", new_callable=StringIO)
    def test_when_failing_for_unknown_reasons_it_should_return_error_and_print_something(self, stderr):
        def raise_autherror(*args):
            raise AuthError("ghgh", ":fgfgf")

        result = _do_token(raise_autherror, "blblurl")
        self.assertEqual(result, ShellExitCode.Error)
        self.assertTrue(stderr.getvalue())
