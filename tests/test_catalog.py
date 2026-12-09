from garmin_codemode_mcp import catalog
from garmin_codemode_mcp.catalog import Access, access_of, garmin_methods_by_name, sends_write_request


def test_get_method_is_read():
    assert access_of("get_hrv_data") is Access.READ


def test_delete_method_is_write():
    assert access_of("delete_activity") is Access.WRITE


def test_download_method_is_blocked():
    assert access_of("download_activity") is Access.BLOCKED


def test_raw_request_and_session_methods_are_blocked():
    assert {access_of(name) for name in ("connectapi", "query_garmin_graphql", "login", "resume_login")} == {
        Access.BLOCKED
    }


def test_unknown_verb_is_write():
    assert access_of("today") is Access.WRITE


def test_read_verb_that_posts_is_write():
    assert sends_write_request("search_training_plans")
    assert access_of("search_training_plans") is Access.WRITE


def test_read_method_sends_no_write_request():
    assert not sends_write_request("get_activities_by_date")


def test_every_public_method_is_listed_with_a_summary():
    methods = garmin_methods_by_name()
    assert len(methods) > 400
    assert all(method.summary for method in methods.values())
    assert not any(name.startswith("_") for name in methods)


class FakeSession:
    def post(self, url):
        return url


def _send_report(session):
    return session.post("/report")


def _read_report(session):
    return session.get("/report")


def get_report(self):
    return _send_report(self.session)


def get_report_read_only(self):
    return _read_report(self.session)


def test_write_request_in_a_module_helper_is_found(monkeypatch):
    monkeypatch.setattr(catalog, "GARMINCONNECT_MODULE_PREFIX", __name__)
    monkeypatch.setattr(catalog, "_garmin_functions", lambda: {"get_report": get_report})
    assert catalog.sends_write_request("get_report")


def test_read_only_module_helper_is_not_a_write(monkeypatch):
    monkeypatch.setattr(catalog, "GARMINCONNECT_MODULE_PREFIX", __name__)
    monkeypatch.setattr(catalog, "_garmin_functions", lambda: {"get_report_read_only": get_report_read_only})
    assert not catalog.sends_write_request("get_report_read_only")


def get_profile_with_unknown_client_call(self):
    return self.client._http_post("/profile")


def get_profile_with_connectapi(self):
    return self.client.connectapi("/profile")


def test_client_call_other_than_connectapi_is_a_write(monkeypatch):
    monkeypatch.setattr(catalog, "_garmin_functions", lambda: {"get_profile": get_profile_with_unknown_client_call})
    assert catalog.sends_write_request("get_profile")


def test_client_connectapi_call_is_a_read(monkeypatch):
    monkeypatch.setattr(catalog, "_garmin_functions", lambda: {"get_profile": get_profile_with_connectapi})
    assert not catalog.sends_write_request("get_profile")


def _with_retry(send, url):
    return send(url)


def get_profile_with_put_reference(self):
    return _with_retry(self.client.put, "/profile")


def test_write_function_passed_by_reference_is_a_write(monkeypatch):
    monkeypatch.setattr(catalog, "_garmin_functions", lambda: {"get_profile": get_profile_with_put_reference})
    assert catalog.sends_write_request("get_profile")
