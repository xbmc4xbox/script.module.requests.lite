class RequestException(IOError):
    pass


class HTTPError(RequestException):
    pass
