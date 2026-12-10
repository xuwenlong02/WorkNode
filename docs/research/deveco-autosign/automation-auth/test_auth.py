"""Offline protocol tests; never contact Huawei or access real credentials."""
from pathlib import Path
import json
from http.client import HTTPConnection
import os
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "externals/lessons/_tools"))
import deveco_auth as auth


ROUTES = {"spaceintroduce": "https://devecostudio.huawei.com",
          "agcsign": "https://sign.huawei.com", "agcups": "https://ups.huawei.com"}


class AuthTests(unittest.TestCase):
    def setUp(self):
        preserved = {key: value for key, value in os.environ.items() if not key.startswith("DEVECO_")}
        self.env = patch.dict(os.environ, preserved, clear=True)
        self.env.start()
        self.region = patch.object(auth, "_region_from_ide", return_value="CN")
        self.region.start()
        self.cache = patch.object(auth, "_route_cache", return_value=None)
        self.cache.start()
        self.addCleanup(patch.stopall)

    def test_explicit_ci_credentials_and_safe_repr(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "auth.json"
            path.write_text(json.dumps({"uid": "private-user", "token": "PRIVATE-TOKEN",
                                       "country": "CN", "cloud_base": ROUTES["agcsign"],
                                       "ups_base": ROUTES["agcups"]}))
            http = Mock()
            context = auth.load_auth_context(auth_file=path, http=http)
            self.assertEqual(context.token, "PRIVATE-TOKEN")
            self.assertEqual(context.cloud_base, ROUTES["agcsign"])
            self.assertNotIn("PRIVATE-TOKEN", repr(context))
            self.assertNotIn("private-user", repr(context))
            http.assert_not_called()
            with self.assertRaises(auth.AuthError):
                context.refresh()

    def test_env_ci_credentials(self):
        os.environ.update(DEVECO_UID="u", DEVECO_ACCESS_TOKEN="secret", DEVECO_COUNTRY="DE",
                          DEVECO_CLOUD_BASE=ROUTES["agcsign"], DEVECO_UPS_BASE=ROUTES["agcups"])
        self.assertEqual(auth.load_auth_context(http=Mock()).country, "DE")

    def test_grs_protocol_and_correct_sign_route(self):
        http = Mock(return_value={"resultCode": "0", "services": {
            auth._SERVICE: {**ROUTES, "unrelated-documentation": "https://example.org/?q=help"}}})
        routes = auth.resolve_routes("CN", http=http)
        self.assertEqual(routes["agcsign"], ROUTES["agcsign"])
        args, kwargs = http.call_args
        self.assertEqual(args[0], "POST")
        self.assertEqual(parse_qs(urlsplit(args[1]).query),
                         {"issue_country": ["CN"], "app_name": ["devecostudio"]})
        self.assertEqual(kwargs["body"], b"")

    def test_grs_rejects_credential_exfiltration_route(self):
        bad = {**ROUTES, "agcsign": "https://huawei.com.evil.example"}
        http = Mock(return_value={"resultCode": 0, "services": {auth._SERVICE: bad}})
        with self.assertRaises(auth.AuthError):
            auth.resolve_routes("CN", http=http)

    def test_jwt_validation_uses_access_token_and_actual_country(self):
        http = Mock(return_value={"status": True, "userInfo": {
            "userId": "u", "accessToken": "ACCESS-SECRET", "nationalCode": "DE"}})
        german = {**ROUTES, "agcsign": "https://de-sign.huawei.com"}
        with patch.object(auth, "resolve_routes", return_value=german):
            context = auth._from_jwt("JWT.SECRET.signature", "CN", source="test", http=http, routes=ROUTES)
        self.assertEqual(context.token, "ACCESS-SECRET")
        self.assertEqual(context.country, "DE")
        self.assertEqual(context.cloud_base, german["agcsign"])
        self.assertEqual(http.call_args.kwargs["headers"],
                         {"jwtToken": "JWT.SECRET.signature", "refresh": "false"})
        self.assertNotIn("SECRET", repr(context))

    def test_refresh_can_return_only_access_token(self):
        http = Mock(return_value={"status": True, "userInfo": {"accessToken": "new"}})
        context = auth.AuthContext("u", "old", "CN", ROUTES["agcsign"], ROUTES["agcups"],
                                   _jwt="jwt", _auth_base=ROUTES["spaceintroduce"], _http=http)
        self.assertIs(context.refresh(), context)
        self.assertEqual(context.token, "new")
        self.assertEqual(http.call_args.kwargs["headers"]["refresh"], "true")

    def test_refresh_rejects_changed_account(self):
        http = Mock(return_value={"status": True, "userInfo": {"userId": "other", "accessToken": "new"}})
        context = auth.AuthContext("u", "old", "CN", ROUTES["agcsign"], ROUTES["agcups"],
                                   _jwt="jwt", _auth_base=ROUTES["spaceintroduce"], _http=http)
        with self.assertRaises(auth.AuthError):
            context.refresh()
        self.assertEqual(context.token, "old")

    def test_state_bound_browser_callback(self):
        def browser(url):
            parts = parse_qs(urlsplit(url).query)
            self.assertEqual(parts["appid"], ["1007"])
            bad = urlencode({"code": "wrong", "tempToken": "temp", "siteId": "1"}).encode()
            connection = HTTPConnection("127.0.0.1", int(parts["port"][0]), timeout=2)
            connection.request("POST", "/callback", body=bad)
            response = connection.getresponse()
            self.assertEqual(response.status, 403)
            response.read()
            connection.close()
            good = urlencode({"code": parts["code"][0], "tempToken": "temp", "siteId": "1"}).encode()
            # Do not follow the success redirect onto the internet.
            connection = HTTPConnection("127.0.0.1", int(parts["port"][0]), timeout=2)
            connection.request("POST", "/callback", body=good)
            response = connection.getresponse()
            self.assertEqual(response.status, 302)
            response.read()
            connection.close()
            return True
        self.assertEqual(auth._browser_temp_token(ROUTES["spaceintroduce"], timeout=2,
                                                  open_browser=browser), ("temp", "1"))

    def test_browser_timeout_does_not_report_success(self):
        with self.assertRaisesRegex(auth.AuthError, "超时"):
            auth._browser_temp_token(ROUTES["spaceintroduce"], timeout=0.01,
                                     open_browser=lambda _: True)

    def test_browser_login_exchanges_temp_token_and_stores_only_jwt_securely(self):
        http = Mock(side_effect=[b"aaa.bbb.ccc", {"status": True, "userInfo": {
            "userId": "u", "accessToken": "at", "nationalCode": "CN"}}])
        with patch.object(auth, "resolve_routes", return_value=ROUTES), \
                patch.object(auth, "_browser_temp_token", return_value=("temporary", "1")), \
                patch.object(auth, "_credential_write") as save:
            context = auth._browser_login("CN", deveco_home=None, timeout=1, http=http)
        self.assertEqual(context.token, "at")
        self.assertEqual(parse_qs(urlsplit(http.call_args_list[0].args[1]).query)["tempToken"], ["temporary"])
        save.assert_called_once_with("aaa.bbb.ccc", "CN")

    def test_no_session_noninteractive_is_an_error(self):
        with patch.object(auth, "_read_legacy_session", return_value=None), \
                patch.object(auth, "_credential_read", return_value=None):
            with self.assertRaises(auth.AuthError):
                auth.load_auth_context(http=Mock())

    def test_newline_in_ci_token_is_rejected_without_echo(self):
        os.environ.update(DEVECO_UID="u", DEVECO_ACCESS_TOKEN="SUPERSECRET\nheader")
        with self.assertRaises(auth.AuthError) as error:
            auth.load_auth_context(http=Mock())
        self.assertNotIn("SUPERSECRET", str(error.exception))

    def test_legacy_reader_only_reads_specific_login_info(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "options/login.properties"
            path.parent.mkdir()
            content = 'loginInfo={"token":"aaa.bbb.ccc","countryCode":"CN"}\n'
            path.write_text(content)
            with patch.object(auth, "_config_roots", return_value=[Path(folder)]):
                data = auth._read_legacy_session()
            self.assertEqual(data["jwtToken"], "aaa.bbb.ccc")
            self.assertEqual(path.read_text(), content)


if __name__ == "__main__":
    unittest.main()
