"""
Utilities

Never talks on the network, newer times out, cheap to import.
"""
import re
from urllib.parse import urljoin

from pyargus.api import server_root_url


API_VERSION_RE = re.compile(r"v\d\d?")


def get_api_version_from_url(url: str) -> str | None:
    if not url:
        return None
    root_url = server_root_url(url)
    should_be_version = url[len(root_url):].rstrip("/")
    matchobj = API_VERSION_RE.fullmatch(should_be_version)
    if not matchobj:
        return None
    return matchobj.group()


# validators, only returns True or False


def validate_server_url(url: str) -> bool:
    return bool(get_api_version_from_url(url))
