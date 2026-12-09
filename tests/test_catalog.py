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
