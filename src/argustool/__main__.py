import os
import sys
from argparse import ArgumentParser, Namespace
from enum import IntEnum
from typing import Any

import httpx
from simple_rest_client.exceptions import AuthError

from pyargus.client import Client, login

from .utils import get_api_version_from_url, validate_server_url

ENVPREFIX = "ARGUS"

ENVVAR_MAP = {
    "username": f"{ENVPREFIX}_USERNAME",
    "password": f"{ENVPREFIX}_PASSWORD",
    "token": f"{ENVPREFIX}_TOKEN",
    "server_url": f"{ENVPREFIX}_URL",
}

# Map up the subparsers so it is easy to get their help texts
PARSER_MAP = {}


# Explicit is better than implicit, especially in opposite land
class ShellExitCode(IntEnum):
    NoError = 0  # None is also treated as NoError
    Error = 1
    NetworkError = 2


class ServerError(Exception):
    pass


def main(args: list[str] | None = None) -> ShellExitCode:
    parser = create_argparser()
    namespace = parser.parse_args(args=args)
    # server_url can be set via envvar
    if not (args or namespace.server_url):
        parser.print_usage()
        return ShellExitCode.Error
    return namespace.func(namespace)


def create_argparser() -> ArgumentParser:
    global PARSER_MAP

    parser = ArgumentParser(
        description="Command line argus glue service",
    )
    parser.add_argument(
        "-u",
        "--argus-api-url",
        dest="server_url",
        default=os.getenv(ENVVAR_MAP["server_url"], None),
        # For later: Unset when/if we have support for a config file
        help=f'Connect to the Argus at the given url. If not given, will look for the environment variable {ENVVAR_MAP["server_url"]}',
    )
    parser.add_argument(
        "-t",
        "--token",
        # Cannot be required as we can verify argus without it
        default=os.getenv(ENVVAR_MAP["token"], None),
        help=f'Use the given token to authenticate with the argus server. If not given, will look for the environment variable {ENVVAR_MAP["token"]}',
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Verbosity",
    )
    parser.add_argument(
        "--verify-argus-server",
        action="store_true",
        help="Verify that the URL is correct by accessing it",
    )
    parser.set_defaults(func=handle_global_args)
    PARSER_MAP["global"] = parser

    subparsers = parser.add_subparsers(
        dest="command",
        help="subcommand help",
    )

    # auth
    auth_parser = subparsers.add_parser(
        "auth",
        help="Send a auth",
    )
    auth_parser.set_defaults(func=handle_auth)

    auth_parser.add_argument(
        "username",
        default=os.getenv(ENVVAR_MAP["username"], None),
        help=f'Username to get a token for. If not given, will look for the environment variable {ENVVAR_MAP["username"]}',
    )
    auth_parser.add_argument(
        "password",
        default=os.getenv(ENVVAR_MAP["password"], None),
        help=f'Password to get a token for. If not given, will look for the environment variable {ENVVAR_MAP["password"]}',
    )
    PARSER_MAP["auth"] = auth_parser

    # heartbeat
    heartbeat_parser = subparsers.add_parser(
        "heartbeat",
        help="Send a heartbeat",
    )
    heartbeat_parser.set_defaults(func=handle_heartbeat)
    heartbeat_parser.add_argument(
        "--send",
        action="store_true",
        help="Send explicit heartbeat",
    )
    heartbeat_parser.add_argument(
        "--is-supported",
        action="store_true",
        help="Check if the Argus server supports heartbeats",
    )
    PARSER_MAP["heartbeat"] = heartbeat_parser

    # token
    token_parser = subparsers.add_parser(
        "token",
        help="Token manipulation",
    )
    token_parser.set_defaults(func=handle_token)

    token_parser.add_argument(
        "-r",
        "--refresh",
        action="store_true",
        help="Use existing token to get a new token",
    )
    # For later: we need a suitable endpoint for the check first
    # token_parser.add_argument(
    #     "-c",
    #     "--check",
    #     action="store_true",
    #     help="Check if token is valid",
    # )
    PARSER_MAP["token"] = heartbeat_parser

    return parser


def handle_global_args(args: Namespace) -> ShellExitCode:
    if args.verbose and not args.command:
        PARSER_MAP["global"].print_usage()
        return ShellExitCode.NoError
    if args.verify_argus_server:
        error = check_server_requisites(args.server_url)
        if error:
            return error
        else:
            # separate line for the sake of coverage
            return do_verify_argus_server(args.server_url, args.verbose)


def do_verify_argus_server(url: str, verbose: bool = False) -> ShellExitCode:
    try:
        server_version, api_version = find_server_version(url)
        if verbose:
            print("Server version:", server_version)
            print("API Version:", api_version)
        return ShellExitCode.NoError
    except ServerError as e:
        msg = f"({e})" if str(e) else ""
        print(f"No Argus server at {url}", msg, file=sys.stderr)
        return ShellExitCode.NetworkError

    return ShellExitCode.NoError


def handle_auth(args) -> ShellExitCode:
    error = check_server_requisites(args.server_url)
    if error:
        return ShellExitCode.Error

    return do_auth(args.server_url, args.username, args.password)


def do_auth(url: str, username: str, password: str, verbose=False) -> ShellExitCode:
    return _do_token(login, url, username, password)
#     try:
#         #tokenobj = login(url, username, password)
#     except Exception as e:
#         msg = f"({e})" if str(e) else ""
#         print(f"Could not log in at {url}", msg, file=sys.stderr)
#         return ShellExitCode.NetworkError
#     if verbose:
#         print("Token:", tokenobj.token)
#         print("Expiry:", tokenobj.expiry.isoformat() if tokenobj.expiry else "Never")
#     else:
#         print(tokenobj.token)
#     return ShellExitCode.NoError


def handle_heartbeat(args: Namespace) -> ShellExitCode:
    error = check_requisites(args.server_url, args.token)
    if error:
        return ShellExitCode.Error

    if args.is_supported:
        return do_heartbeat_supported(args.server_url, args.token)

    if args.send:
        return do_heartbeat_send(args.server_url, args.token)

    PARSER_MAP[args.command].print_help()
    return ShellExitCode.NoError


def do_heartbeat_supported(url: str, token: str, verbose: bool = False) -> ShellExitCode:
    client = Client(url, token)
    try:
        result = client.supports_heartbeat()
    except AuthError as e:
        print(f"Token: FAILED ({e})", file=sys.stderr)
        return ShellExitCode.Error
    except Exception as e:
        print(f"Argus: FAILED ({e})", file=sys.stderr)
        return ShellExitCode.Error
    if verbose:
        pretty_supported = "on" if result else "off"
        print(f"Heartbeat support for Argus at {url}:", pretty_supported)
    return ShellExitCode.NoError


def do_heartbeat_send(url: str, token: str) -> ShellExitCode:
    client = Client(url, token)
    try:
        client.send_heartbeat()
    except Exception as e:
        result = do_heartbeat_supported(url, token)
        if result:
            print(f"Heartbeat: FAILED ({e})", file=sys.stderr)
        else:
            print(f"Heartbeat not supported for Argus at {url}", file=sys.stderr)
        return ShellExitCode.Error
    return ShellExitCode.NoError


def handle_token(args: Namespace) -> ShellExitCode:
    error = check_requisites(args.server_url, args.token)
    if error:
        return ShellExitCode.Error

    if args.refresh:
        return do_token_refresh(args.server_url, args.token, args.verbose)

    PARSER_MAP[args.command].print_help()
    return ShellExitCode.NoError


def do_token_refresh(url: str, token: str, verbose: bool = False) -> ShellExitCode:
    client = Client(url, token)
    return _do_token(client.refresh_token(), url, verbose=verbose)
#     try:
#         tokenobj = client.refresh_token()
#     except AuthError as e:
#         msg = f"({e})" if verbose else ""
#         print("Token refresh FAILED", msg, file=sys.stderr)
#         return ShellExitCode.Error
# 
#     if verbose:
#         print("Token:", tokenobj.token)
#         print("Expiry:", tokenobj.expiry.isoformat() if tokenobj.expiry else "Never")
#     else:
#         print(tokenobj.token)
#     return ShellExitCode.NoError


# helpers


def check_requisites(url: str, token: str) -> ShellExitCode:
    """Check if url and token are set and usable

    Does not return early so that all errores can be found in one go.
    """
    errors = False
    if not token:
        errors = True
        print("Token has not been given", file=sys.stderr)
    if check_server_requisites(url) != ShellExitCode.NoError:
        errors = True

    # not oneliner, for coverage
    if errors:
        return ShellExitCode.Error
    return ShellExitCode.NoError


def check_server_requisites(url: str) -> ShellExitCode:
    if not validate_server_url(url):
        print(
            f'Url "{url}" is of the wrong format, maybe missing version?',
            file=sys.stderr,
        )
        return ShellExitCode.Error
    return ShellExitCode.NoError


def find_server_version(url) -> tuple[Any, str]:
    """Fetch server version from the Argus metadata endpoint.

    This endpoint is not versioned.

    If not found, raises ServerError
    """
    try:
        client = Client(url)
        metadata = client.get_server_metadata()
    except Exception as e:
        raise ServerError from e
    api_version = get_api_version_from_url(url)
    if api_version in metadata.available_api_versions:
        return metadata.server_version, api_version

    raise ServerError(f"Api version {api_version} not found")


def _do_token(func, url: str, verbose=False, *args, **kwargs):
    try:
        tokenobj = func(url, verbose=verbose, *args, **kwargs)
    except Exception as e:
        msg = f"({e})" if str(e) else ""
        print(f"Could not log in at {url}", msg, file=sys.stderr)
        return ShellExitCode.NetworkError
    if verbose:
        print("Token:", tokenobj.token)
        print("Expiry:", tokenobj.expiry.isoformat() if tokenobj.expiry else "Never")
    else:
        print(tokenobj.token)
    return ShellExitCode.NoError


if __name__ == "__main__":
    sys.exit(main())
