"""Shared client for tests that talk to one of the app's own web servers.

Not named test_*.py on purpose: unittest discovery would import it as a
test module.
"""
import http.client

# Only ends a test whose server never answers. On a full Windows machine the
# system itself can hold loopback data back for 10 s per connection (seen with
# a bare socket server too, 2026-12-23), so the old limit of 5 s failed
# healthy runs.
HANG_GUARD_S = 60


class LocalConnection(http.client.HTTPConnection):
    """A connection to the server on 127.0.0.1:`port`."""

    def __init__(self, port: int):
        super().__init__("127.0.0.1", port, timeout=HANG_GUARD_S)

    def getresponse(self):
        try:
            return super().getresponse()
        except TimeoutError as e:
            raise AssertionError(
                f"the server on port {self.port} sent no answer in {HANG_GUARD_S} s") from e
