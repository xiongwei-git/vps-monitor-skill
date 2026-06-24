from __future__ import annotations

import unittest
from unittest import mock

from hermes_monitor.checks import check_http, check_ssl, check_tcp


class CheckTests(unittest.TestCase):
    def test_tcp_check_ok(self) -> None:
        connection = mock.Mock()
        connection.__enter__ = mock.Mock(return_value=connection)
        connection.__exit__ = mock.Mock(return_value=False)
        with mock.patch("hermes_monitor.monitor.checks.socket.create_connection", return_value=connection):
            event = check_tcp({"name": "tcp", "group": "Proxy", "type": "tcp", "host": "127.0.0.1", "port": 22})

        self.assertEqual(event["service"], "tcp")
        self.assertEqual(event["type"], "tcp")
        self.assertEqual(event["status"], "up")
        self.assertEqual(event["meta"]["group"], "Proxy")
        self.assertFalse(event["is_alert"])

    def test_http_check_ok(self) -> None:
        response = mock.Mock()
        response.status = 204
        response.__enter__ = mock.Mock(return_value=response)
        response.__exit__ = mock.Mock(return_value=False)
        with mock.patch("hermes_monitor.monitor.checks.request.urlopen", return_value=response):
            event = check_http(
                {
                    "name": "http",
                    "type": "http",
                    "url": "http://127.0.0.1:8000/",
                    "expected_status": 204,
                }
            )

        self.assertEqual(event["status"], "up")
        self.assertEqual(event["meta"]["status_code"], 204)

    def test_ssl_check_ok(self) -> None:
        connection = mock.Mock()
        connection.__enter__ = mock.Mock(return_value=connection)
        connection.__exit__ = mock.Mock(return_value=False)

        tls = mock.Mock()
        tls.__enter__ = mock.Mock(return_value=tls)
        tls.__exit__ = mock.Mock(return_value=False)
        tls.getpeercert.return_value = {"notAfter": "Jun 22 00:00:00 2099 GMT"}

        context = mock.Mock()
        context.wrap_socket.return_value = tls

        with (
            mock.patch("hermes_monitor.monitor.checks.socket.create_connection", return_value=connection),
            mock.patch("hermes_monitor.monitor.checks.ssl.create_default_context", return_value=context),
        ):
            event = check_ssl({"name": "cert", "type": "ssl", "host": "example.com", "warn_days": 30})

        self.assertEqual(event["status"], "up")
        self.assertEqual(event["meta"]["host"], "example.com")


if __name__ == "__main__":
    unittest.main()
