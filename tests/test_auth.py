import unittest
from unittest.mock import patch

from argustool.__main__ import (
    ShellExitCode,
    create_argparser,
    do_auth,
    handle_auth,
)


class TestHandleAuth(unittest.TestCase):
    def setUp(self):
        self.parser = create_argparser()

    def test_it_should_return_error_on_failed_requisites(self):
        args = self.parser.parse_args(
            [
                "auth",
                "foo",
                "bar",
            ]
        )
        with patch(
            "argustool.__main__.check_server_requisites",
            return_value=ShellExitCode.Error,
        ) as called:
            result = handle_auth(args)
            self.assertEqual(result, ShellExitCode.Error)
            called.assert_called_once()

    def test_given_args_it_should_call_do(self):
        args = self.parser.parse_args(
            [
                "--argus-api-url=blapp/v2",
                "auth",
                "foo",
                "bar",
            ],
        )
        with patch("argustool.__main__.do_auth") as called:
            handle_auth(args)
            called.assert_called_once()


class TestDoAuth(unittest.TestCase):
    def test_it_should_delegate_to_do_token(self):
        with patch("argustool.__main__.login"):
            with patch("argustool.__main__._do_token") as mock:
                do_auth("", "", "")
                mock.assert_called_once()
