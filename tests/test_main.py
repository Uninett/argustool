import unittest
from io import StringIO
from unittest.mock import MagicMock, patch

from pyargus.client import Client

from argustool.__main__ import (
    check_requisites,
    check_server_requisites,
    create_argparser,
    find_server_version,
    handle_auth,
    handle_global_args,
    handle_heartbeat,
    handle_token,
    main,
    PARSER_MAP,
    ServerError,
    ShellExitCode,
)


class Dummy:
    pass


class TestMain(unittest.TestCase):
    def test_when_no_args_it_should_return_error_and_print_info(self):
        with patch('sys.stdout', new = StringIO()) as printed:
            self.assertEqual(main(), ShellExitCode.Error)
            self.assertTrue(printed.getvalue())

    def test_when_at_least_one_arg_handle_the_arg(self):
        with patch('sys.stdout', new = StringIO()) as printed:
            # it needs to be one of our own arguments..
            self.assertEqual(main(["--verbose"]), ShellExitCode.NoError)
            self.assertTrue(printed.getvalue())


class TestHandleGlobalArgsVerifyArgusServer(unittest.TestCase):
    def setUp(self):
        self.parser = create_argparser()

    def test_it_should_return_error_on_failed_requisites(self):
        args = self.parser.parse_args(["--verify-argus-server"])
        with patch('argustool.__main__.check_server_requisites', return_value=ShellExitCode.Error) as called:
            result = handle_global_args(args)
            self.assertEqual(result, ShellExitCode.Error)
            called.assert_called_once()

    def test_given_requisites_it_should_call_do(self):
        args = self.parser.parse_args(
            [
                "--verify-argus-server",
                "--argus-api-url=blapp/v2",
            ],
        )
        with patch('argustool.__main__.do_verify_argus_server') as called:
            handle_global_args(args)
            called.assert_called_once()


class TestHandleAuth(unittest.TestCase):
    def setUp(self):
        self.parser = create_argparser()

    def test_it_should_return_error_on_failed_requisites(self):
        args = self.parser.parse_args(
            ["auth",
                "foo",
                "bar",]
        )
        with patch('argustool.__main__.check_server_requisites', return_value=ShellExitCode.Error) as called:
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
        with patch('argustool.__main__.do_auth') as called:
            handle_auth(args)
            called.assert_called_once()


class TestHandleHeartbeat(unittest.TestCase):
    def setUp(self):
        self.parser = create_argparser()

    def test_it_should_return_error_on_failed_requisites(self):
        args = self.parser.parse_args(
            ["heartbeat",]
        )
        with patch('argustool.__main__.check_requisites', return_value=ShellExitCode.Error) as called:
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
        with patch('sys.stdout', new = StringIO()) as printed:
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
        with patch('argustool.__main__.do_heartbeat_supported') as called:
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
        with patch('argustool.__main__.do_heartbeat_send') as called:
            handle_heartbeat(args)
            called.assert_called_once()


class TestHandleToken(unittest.TestCase):
    def setUp(self):
        self.parser = create_argparser()

    def test_it_should_return_error_on_failed_requisites(self):
        args = self.parser.parse_args(
            ["token",]
        )
        with patch('argustool.__main__.check_requisites', return_value=ShellExitCode.Error) as called:
            result = handle_token(args)
            self.assertEqual(result, ShellExitCode.Error)
            called.assert_called_once()

    def test_given_no_args_it_should_return_noerror_and_print_something(self):
        args = self.parser.parse_args(
            [
                "--argus-api-url=blapp/v2",
                "--token=foo",
                "token",
            ]
        )
        with patch('sys.stdout', new = StringIO()) as printed:
            result = handle_token(args)
            self.assertEqual(result, ShellExitCode.NoError)
            self.assertTrue(printed.getvalue())

    def test_given_arg_refresh_it_should_call_do(self):
        args = self.parser.parse_args(
            [
                "--argus-api-url=blapp/v2",
                "--token=foo",
                "token",
                "--refresh",
            ],
        )
        with patch('argustool.__main__.do_token_refresh') as called:
            handle_token(args)
            called.assert_called_once()


class TestCheckRequisites(unittest.TestCase):
    # golden path
    def test_when_all_args_it_should_return_no_error_and_print_nothing(self):
        with patch('sys.stderr', new = StringIO()) as printed:
            result = check_requisites("a/v1", "blbl")
            self.assertEqual(result, ShellExitCode.NoError)
            self.assertFalse(printed.getvalue())

    def test_when_no_token_it_should_return_error_and_print_info(self):
        with patch('sys.stderr', new = StringIO()) as printed:
            # server url is not checked if token is not given
            result = check_requisites("", "")
            self.assertEqual(result, ShellExitCode.Error)
            self.assertTrue(printed.getvalue())

    def test_when_no_server_url_should_return_error_and_print_info(self):
        with patch('sys.stderr', new = StringIO()) as printed:
            # server url is only checked if there is a token
            result = check_requisites("", "blbl")
            self.assertEqual(result, ShellExitCode.Error)
            self.assertTrue(printed.getvalue())


class TestCheckServerRequisites(unittest.TestCase):
    def test_when_correct_url_it_should_returns_noerror(self):
        for url in ("ba/v1/", "ba/v1"):
            result = check_server_requisites(url)
            self.assertEqual(result, ShellExitCode.NoError)

    def test_when_malformed_error_it_should_returns_error(self):
        with patch('sys.stderr', new = StringIO()) as printed:
            for url in ("ba/v/", "ba/v", "ba", "", "/"):
                result = check_server_requisites(url)
                self.assertEqual(result, ShellExitCode.Error)
            self.assertTrue(printed.getvalue())


class TestFindServerVersion(unittest.TestCase):
    # golden path
    def test_when_called_successfully_it_should_return_a_two_tuple(self):
        metadata = Dummy()
        metadata.available_api_versions = ("v2", "v3")
        metadata.server_version = 4
        with patch("argustool.__main__.Client.get_server_metadata", return_value=metadata):
            result = find_server_version("blbl/v3")
            self.assertEqual(result, (4, "v3"))

    def test_when_network_problem_it_should_raise_exception(self):
        metadata = Dummy()
        with patch("argustool.__main__.Client.get_server_metadata", side_effect=Exception):
            self.assertRaises(ServerError)

    def test_when_bad_url_problem_it_should_raise_exception(self):
        metadata = Dummy()
        metadata.available_api_versions = ("v2", "v3")
        metadata.server_version = 4
        with patch("argustool.__main__.Client.get_server_metadata", return_value=metadata):
            self.assertRaises(ServerError)
