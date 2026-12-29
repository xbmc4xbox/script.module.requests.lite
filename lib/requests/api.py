import json as real_json
from urllib.parse import quote, urlencode

import xbmcvfs

from .exceptions import HTTPError


class Response:
    def __init__(self):
        self.headers = {}
        self.code = -1
        self.text = ""
        self.status_code = -1

    def read(self):
        return self.text

    def json(self):
        return real_json.loads(self.text)

    def raise_for_status(self):
        if self.status_code == -1:
            raise HTTPError("HTTP request failed")


def _request(
    method,
    url,
    params=None,
    data=None,
    headers=None,
    cookies=None,
    files=None,
    auth=None,
    timeout=None,
    allow_redirects=False,
    proxies=None,
    hooks=None,
    stream=None,
    verify=False,
    cert=None,
    json=None,
):
    if not url.lower().startswith(("http://", "https://")):
        raise ValueError("Only HTTP and HTTPS URLs are supported")

    if verify and url.lower().startswith("https://"):
        raise NotImplementedError("Xodi VFS does not support certificate verification")

    url = quote(url.partition("#")[0], safe="%/:=&?~+!$,;'@()*[]")
    if params:
        url += ("&" if "?" in url else "?") + urlencode(params, doseq=True)

    options = {"seekable": "0"}
    if not allow_redirects:
        options["redirect-limit"] = 0
    if timeout is not None:
        options["connection-timeout"] = timeout

    # The ! prefix distinguishes HTTP headers from VFS options.
    for name, value in (headers or {}).items():
        options["!" + name] = value

    if data is None and json is not None:
        data = real_json.dumps(json)
        if not any(name.lower() == "content-type" for name in headers or {}):
            options["!Content-Type"] = "application/json"
    elif isinstance(data, (dict, list, tuple)):
        data = urlencode(data, doseq=True)

    if data is not None or method in ("POST", "PUT"):
        from binascii import b2a_base64

        if isinstance(data, str):
            data = data.encode("utf-8")
        options["postdata"] = b2a_base64(data or b"", newline=False)
    default_method = "POST" if "postdata" in options else "GET"
    if method != default_method:
        options["customrequest"] = method

    url += "|" + urlencode(options)
    result = Response()
    if method == "HEAD":
        success = xbmcvfs.exists(url)
    else:
        # copy() reads to EOF even when the server omits Content-Length.
        path = f"special://temp/requests-{id(result)}.tmp"
        try:
            success = xbmcvfs.copy(url, path)
            if success and not stream:
                with xbmcvfs.File(path) as response:
                    result.text = response.read()
        finally:
            xbmcvfs.delete(path)

    if success:
        result.status_code = result.code = 200
    return result


def get(url, **kwargs):
    kwargs.setdefault("allow_redirects", True)
    return _request("GET", url, **kwargs)


def post(url, data=None, json=None, **kwargs):
    kwargs.setdefault("allow_redirects", True)
    return _request("POST", url, data=data, json=json, **kwargs)


def put(url, data=None, json=None, **kwargs):
    return _request("PUT", url, data=data, json=json, **kwargs)


def delete(url, **kwargs):
    return _request("DELETE", url, **kwargs)


def head(url, **kwargs):
    return _request("HEAD", url, **kwargs)
