from datetime import datetime
import unittest
from io import StringIO
from unittest.mock import MagicMock, patch, Mock

from pyargus.client import Client

from argustool.__main__ import (
    check_requisites,
    check_server_requisites,
    create_argparser,
    do_auth,
    do_heartbeat_send,
    do_heartbeat_supported,
    do_token_refresh,
    do_verify_argus_server,
    find_server_version,
    handle_auth,
    handle_global_args,
    handle_heartbeat,
    handle_token,
    main,
    PARSER_MAP,
    ServerError,
    AuthError,
    ShellExitCode,
)


# Notes on when we test what:
#
# the actual shape of printed output
#    Only when the point of the action is to print something, never error
#    messages or verbose messages when nothing is printed if verbose is off.


class Dummy:
    pass

test_datetime = datetime.now()


class TestMain(unittest.TestCase):
    @patch('sys.stdout', new_callable=StringIO)
    def test_when_no_args_it_should_return_outor_and_print_info(self, stdout):
        self.assertEqual(main([]), ShellExitCode.Error)
        self.assertTrue(stdout.getvalue())

    @patch('sys.stdout', new_callable=StringIO)
    def test_when_at_least_one_arg_handle_the_arg(self, stdout):
        # it needs to be one of our own arguments..
        self.assertEqual(main(["--verbose"]), ShellExitCode.NoError)
        self.assertTrue(stdout.getvalue())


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

    @patch('sys.stdout', new_callable=StringIO)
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
        with patch('argustool.__main__.do_token_refresh') as called:
            handle_token(args)
            called.assert_called_once()


class TestDoVerifyArgusServer(unittest.TestCase):
    # golden path
    @patch('sys.stdout', new_callable=StringIO)
    def test_when_not_verbose_it_should_return_noerror_on_success(self, stdout):
        with patch('argustool.__main__.find_server_version', return_value=(1,2)):
            result = do_verify_argus_server("blbl")
            self.assertEqual(result, ShellExitCode.NoError)
            self.assertFalse(stdout.getvalue())

    @patch('sys.stdout', new_callable=StringIO)
    def test_when_verbose_it_should_return_noerror_on_success_and_print_something(self, stdout):
        with patch('argustool.__main__.find_server_version', return_value=(1,2)):
            result = do_verify_argus_server("blbl", verbose=True)
            self.assertEqual(result, ShellExitCode.NoError)
            self.assertTrue(stdout.getvalue())

    @patch('sys.stderr', new_callable=StringIO)
    def test_when_failing_it_should_return_error_and_print_something_on_stderr(self, stderr):
        with patch('argustool.__main__.find_server_version', side_effect=ServerError):
            result = do_verify_argus_server("blbl")
            self.assertEqual(result, ShellExitCode.NetworkError)
            self.assertTrue(stderr.getvalue())


class TestDoAuth(unittest.TestCase):
    # golden path
    @patch('sys.stdout', new_callable=StringIO)
    def test_when_not_verbose_it_should_return_noerror_on_success_and_print_something_important(self, stdout):
        dummy = Dummy()
        dummy.token = "blbl"
        with patch('argustool.__main__.login', return_value=dummy):
            result = do_auth("", "", "")
            self.assertEqual(result, ShellExitCode.NoError)
            self.assertEqual(dummy.token, stdout.getvalue().strip())

    @patch('sys.stdout', new_callable=StringIO)
    def test_when_verbose_it_should_return_noerror_on_success_and_print_more(self, stdout):
        dummy = Dummy()
        dummy.token = "blbl"
        dummy.expiry = test_datetime
        with patch('argustool.__main__.login', return_value=dummy):
            result = do_auth("", "", "", verbose=True)
            self.assertEqual(result, ShellExitCode.NoError)
            self.assertIn(dummy.token, stdout.getvalue())
            self.assertIn(dummy.expiry.isoformat(), stdout.getvalue())

    @patch('sys.stdout', new_callable=StringIO)
    def test_when_verbose_and_no_expiry_it_should_return_noerror_on_success_and_print_never(self, stdout):
        dummy = Dummy()
        dummy.token = "blbl"
        dummy.expiry = None
        with patch('argustool.__main__.login', return_value=dummy):
            result = do_auth("", "", "", verbose=True)
            self.assertEqual(result, ShellExitCode.NoError)
            self.assertIn(dummy.token, stdout.getvalue())
            self.assertIn("Never", stdout.getvalue())

    @patch('sys.stderr', new_callable=StringIO)
    def test_when_failing_it_should_return_error_and_print_something_on_stderr(self, stderr):
        with patch('argustool.__main__.login', side_effect=Exception):
            result = do_auth("", "", "")
            self.assertEqual(result, ShellExitCode.NetworkError)
            self.assertTrue(stderr.getvalue())


class TestDoHeartbeatSupported(unittest.TestCase):
    # golden path
    @patch('sys.stdout', new_callable=StringIO)
    def test_when_not_verbose_it_should_return_noerror_on_success(self, stdout):
        with patch('argustool.__main__.Client', new_callable=Mock) as mock:
            mock.supports_heartbeat = lambda: True
            result = do_heartbeat_supported("", "")
            self.assertEqual(result, ShellExitCode.NoError)
            self.assertFalse(stdout.getvalue())

    @patch('sys.stdout', new_callable=StringIO)
    def test_when_verbose_it_should_return_noerror_on_success_and_print_something(self, stdout):
        with patch('argustool.__main__.Client', new_callable=Mock) as mock:
            mock.supports_heartbeat = lambda: True
            result = do_heartbeat_supported("", "", verbose=True)
            self.assertEqual(result, ShellExitCode.NoError)
            self.assertTrue(stdout.getvalue())

    @patch('sys.stderr', new_callable=StringIO)
    def test_when_failing_on_autherror_it_should_return_error_and_print_something(self, stderr):
        with patch('argustool.__main__.Client', new_callable=Mock) as mock:
            MockAuthError = Mock(spec=AuthError)
            mock.supports_heartbeat = Mock(side_effect=MockAuthError())
            result = do_heartbeat_supported("", "")
            self.assertEqual(result, ShellExitCode.Error)
            self.assertTrue(stderr.getvalue())

    @patch('sys.stderr', new_callable=StringIO)
    def test_when_failing_on_other_exception_it_should_return_error_and_print_something(self, stderr):
        #with patch('argustool.__main__.Client', new_callable=Mock) as mock:
        with patch('argustool.__main__.Client') as mock:
            mock.supports_heartbeat = Mock(side_effect=Exception())
            result = do_heartbeat_supported("", "")
            self.assertEqual(result, ShellExitCode.Error)
            self.assertTrue(stderr.getvalue())


class TestDoHeartbeatSend(unittest.TestCase):
    # golden path
    @patch('sys.stdout', new_callable=StringIO)
    def test_it_should_return_noerror_on_success(self, stdout):
        with patch('argustool.__main__.Client', new_callable=Mock) as mock:
            result = do_heartbeat_send("", "")
            self.assertEqual(result, ShellExitCode.NoError)
            self.assertFalse(stdout.getvalue())

    @patch('sys.stderr', new_callable=StringIO)
    def test_when_failing_it_should_return_error_and_print_something(self, stderr):
        with patch('argustool.__main__.Client', new_callable=Mock) as mock:
            MockAuthError = Mock(spec=AuthError)
            mock.send_hearbeat = Mock(side_effect=MockAuthError())
            result = do_heartbeat_send("", "")
            self.assertEqual(result, ShellExitCode.Error)
            self.assertTrue(stderr.getvalue())


class TestDoTokenRefresh(unittest.TestCase):
    # golden path
    @patch('sys.stdout', new_callable=StringIO)
    def test_when_not_verbose_it_should_return_noerror_on_success_and_print_token(self, stdout):
        dummy = Dummy()
        dummy.token = "blbl"
        dummy.expiry = test_datetime

        Client = Mock()
        Client.refresh_token.return_value = dummy
        with patch('argustool.__main__.Client', new_callable=Mock) as mock:
            mock.refresh_token = lambda: dummy
            result = do_token_refresh("", "")
            self.assertEqual(result, ShellExitCode.NoError)
        self.assertEqual(dummy.token, stdout.getvalue().strip())

    @patch('sys.stderr', new_callable=StringIO)
    def test_when_failing_it_should_return_error_and_print_something(self, stderr):
        def raise_autherror(*args):
            raise AuthError()
        Client = Mock()
        Client.refresh_token.side_effect = AuthError("", "")
        with patch('argustool.__main__.Client', new_callable=Client) as mock:
            mock.refresh_token = raise_autherror
            result = do_token_refresh("", "")
            self.assertEqual(result, ShellExitCode.Error)
        self.assertTrue(stderr.getvalue())


class TestCheckRequisites(unittest.TestCase):
    # golden path
    @patch('sys.stderr', new_callable=StringIO)
    def test_when_all_args_it_should_return_no_error_and_print_nothing(self, stderr):
        result = check_requisites("a/v1", "blbl")
        self.assertEqual(result, ShellExitCode.NoError)
        self.assertFalse(stderr.getvalue())

    @patch('sys.stderr', new_callable=StringIO)
    def test_when_no_token_it_should_return_error_and_print_info(self, stderr):
        # server url is not checked if token is not given
        result = check_requisites("", "")
        self.assertEqual(result, ShellExitCode.Error)
        self.assertTrue(stderr.getvalue())

    @patch('sys.stderr', new_callable=StringIO)
    def test_when_no_server_url_should_return_error_and_print_info(self, stderr):
        # server url is only checked if there is a token
        result = check_requisites("", "blbl")
        self.assertEqual(result, ShellExitCode.Error)
        self.assertTrue(stderr.getvalue())


class TestCheckServerRequisites(unittest.TestCase):
    def test_when_correct_url_it_should_returns_noerror(self):
        for url in ("ba/v1/", "ba/v1"):
            result = check_server_requisites(url)
            self.assertEqual(result, ShellExitCode.NoError)

    @patch('sys.stderr', new_callable=StringIO)
    def test_when_malformed_error_it_should_returns_error(self, stderr):
        for url in ("ba/v/", "ba/v", "ba", "", "/"):
            result = check_server_requisites(url)
            self.assertEqual(result, ShellExitCode.Error)
        self.assertTrue(stderr.getvalue())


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
