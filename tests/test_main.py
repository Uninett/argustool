import unittest
from io import StringIO
from unittest.mock import patch

from argustool.__main__ import (
    ServerError,
    ShellExitCode,
    check_requisites,
    check_server_requisites,
    create_argparser,
    do_verify_argus_server,
    find_server_version,
    handle_global_args,
    main,
)

# Notes on when we test what:
#
# the actual shape of printed output
#    Only when the point of the action is to print something, never error
#    messages or verbose messages when nothing is printed if verbose is off.


class Dummy:
    pass


class ClientTestCase(unittest.TestCase):
    """Replaces argustool's Client class for the duration of each test

    self.client is the instance the code under test gets from Client(...).
    Tests configure its methods' return_value or side_effect.
    """

    def setUp(self):
        patcher = patch("argustool.__main__.Client", autospec=True, spec_set=True)
        self.client_class = patcher.start()
        self.addCleanup(patcher.stop)
        self.client = self.client_class.return_value


class TestMain(unittest.TestCase):
    @patch("sys.stdout", new_callable=StringIO)
    def test_when_no_args_it_should_return_outor_and_print_info(self, stdout):
        self.assertEqual(main([]), ShellExitCode.Error)
        self.assertTrue(stdout.getvalue())

    @patch("sys.stdout", new_callable=StringIO)
    def test_when_at_least_one_arg_handle_the_arg(self, stdout):
        # it needs to be one of our own arguments..
        self.assertEqual(main(["--verbose"]), ShellExitCode.NoError)
        self.assertTrue(stdout.getvalue())


class TestHandleGlobalArgsVerifyArgusServer(unittest.TestCase):
    def setUp(self):
        self.parser = create_argparser()

    def test_it_should_return_error_on_failed_requisites(self):
        args = self.parser.parse_args(["--verify-argus-server"])
        with patch(
            "argustool.__main__.check_server_requisites",
            return_value=ShellExitCode.Error,
        ) as called:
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
        with patch("argustool.__main__.do_verify_argus_server") as called:
            handle_global_args(args)
            called.assert_called_once()


class TestDoVerifyArgusServer(unittest.TestCase):
    # golden path
    @patch("sys.stdout", new_callable=StringIO)
    def test_when_not_verbose_it_should_return_noerror_on_success(self, stdout):
        with patch("argustool.__main__.find_server_version", return_value=(1, 2)):
            result = do_verify_argus_server("blbl")
            self.assertEqual(result, ShellExitCode.NoError)
            self.assertFalse(stdout.getvalue())

    @patch("sys.stdout", new_callable=StringIO)
    def test_when_verbose_it_should_return_noerror_on_success_and_print_something(
        self, stdout
    ):
        with patch("argustool.__main__.find_server_version", return_value=(1, 2)):
            result = do_verify_argus_server("blbl", verbose=True)
            self.assertEqual(result, ShellExitCode.NoError)
            self.assertTrue(stdout.getvalue())

    @patch("sys.stderr", new_callable=StringIO)
    def test_when_failing_it_should_return_error_and_print_something_on_stderr(
        self, stderr
    ):
        with patch("argustool.__main__.find_server_version", side_effect=ServerError):
            result = do_verify_argus_server("blbl")
            self.assertEqual(result, ShellExitCode.NetworkError)
            self.assertTrue(stderr.getvalue())


class TestCheckRequisites(unittest.TestCase):
    # golden path
    @patch("sys.stderr", new_callable=StringIO)
    def test_when_all_args_it_should_return_no_error_and_print_nothing(self, stderr):
        result = check_requisites("a/v1", "blbl")
        self.assertEqual(result, ShellExitCode.NoError)
        self.assertFalse(stderr.getvalue())

    @patch("sys.stderr", new_callable=StringIO)
    def test_when_no_token_it_should_return_error_and_print_info(self, stderr):
        # server url is not checked if token is not given
        result = check_requisites("", "")
        self.assertEqual(result, ShellExitCode.Error)
        self.assertTrue(stderr.getvalue())

    @patch("sys.stderr", new_callable=StringIO)
    def test_when_no_server_url_should_return_error_and_print_info(self, stderr):
        # server url is only checked if there is a token
        result = check_requisites("", "blbl")
        self.assertEqual(result, ShellExitCode.Error)
        self.assertTrue(stderr.getvalue())


class TestCheckServerRequisites(unittest.TestCase):
    def test_when_correct_url_it_should_return_noerror(self):
        for url in ("ba/v1/", "ba/v1"):
            result = check_server_requisites(url)
            self.assertEqual(result, ShellExitCode.NoError)

    @patch("sys.stderr", new_callable=StringIO)
    def test_when_malformed_error_it_should_return_error(self, stderr):
        for url in ("ba/v/", "ba/v", "ba", "", "/"):
            result = check_server_requisites(url)
            self.assertEqual(result, ShellExitCode.Error)
        self.assertTrue(stderr.getvalue())


class TestFindServerVersion(ClientTestCase):
    # golden path
    def test_when_called_successfully_it_should_return_a_two_tuple(self):
        metadata = Dummy()
        metadata.available_api_versions = ("v2", "v3")
        metadata.server_version = 4
        self.client.get_server_metadata.return_value = metadata
        result = find_server_version("blbl/v3")
        self.assertEqual(result, (4, "v3"))

    def test_when_network_problem_it_should_raise_exception(self):
        self.client.get_server_metadata.side_effect = Exception
        with self.assertRaises(ServerError):
            find_server_version("https://argus.example.org/api/v2/")

    def test_when_server_does_not_support_requested_api_version_it_should_raise_exception(
        self,
    ):
        metadata = Dummy()
        metadata.available_api_versions = ("v2", "v3")
        metadata.server_version = 4
        self.client.get_server_metadata.return_value = metadata
        with self.assertRaises(ServerError):
            find_server_version("https://argus.example.org/api/v1/")
