"""Read-only credential and asset checks for the NewestPicks Meta integration."""
import json
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

FACEBOOK = "https://graph.facebook.com/v26.0"
THREADS = "https://graph.threads.net/v1.0"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def get(base, path, token, **params):
    url = f"{base}/{path}?{urlencode(params)}"
    request = Request(url, headers={"Authorization": f"Bearer {token}"}, method="GET")
    try:
        with build_opener(NoRedirect()).open(request, timeout=20) as response:
            return json.load(response)
    except HTTPError as exc:
        raise RuntimeError(f"Meta returned HTTP {exc.code} for {path}") from None
    except (URLError, TimeoutError, ValueError):
        raise RuntimeError(f"Could not read the response for {path}") from None


def setting(name, numeric=False):
    value = os.getenv(name, "").strip()
    if not value or (numeric and not re.fullmatch(r"[0-9]+", value)):
        raise RuntimeError(f"Missing or invalid setting: {name}")
    return value


def verify_quota(result):
    rows = result.get("data") or []
    if not rows or not isinstance(rows[0].get("quota_usage"), int):
        raise RuntimeError("Meta did not return publishing quota usage")


def check_facebook():
    user_token = setting("META_USER_TOKEN")
    page_id = setting("META_PAGE_ID", numeric=True)
    scopes = get(FACEBOOK, "me/permissions", user_token)
    granted = {p["permission"] for p in scopes["data"] if p["status"] == "granted"}
    required = {"pages_show_list", "pages_read_engagement", "pages_manage_posts"}
    missing = required - granted
    if missing:
        raise RuntimeError("Missing Facebook permissions: " + ", ".join(sorted(missing)))
    page = get(FACEBOOK, page_id, user_token, fields="id,access_token")
    if page.get("id") != page_id or not page.get("access_token"):
        raise RuntimeError("The token does not manage the configured Page")
    identity = get(FACEBOOK, "me", page["access_token"], fields="id")
    if identity.get("id") != page_id:
        raise RuntimeError("Unexpected Facebook Page identity")


def check_instagram():
    user_token = setting("META_USER_TOKEN")
    page_id = setting("META_PAGE_ID", numeric=True)
    instagram_id = setting("META_INSTAGRAM_ID", numeric=True)
    page = get(FACEBOOK, page_id, user_token, fields="instagram_business_account")
    if (page.get("instagram_business_account") or {}).get("id") != instagram_id:
        raise RuntimeError("The configured Instagram account is not linked to this Page")
    scopes = get(FACEBOOK, "me/permissions", user_token)
    granted = {p["permission"] for p in scopes["data"] if p["status"] == "granted"}
    if not {"instagram_basic", "instagram_content_publish"} <= granted:
        raise RuntimeError("Missing Instagram content permissions")
    verify_quota(get(FACEBOOK, f"{instagram_id}/content_publishing_limit", user_token,
                     fields="quota_usage"))


def check_threads():
    token = setting("THREADS_USER_TOKEN")
    expected_id = setting("THREADS_USER_ID", numeric=True)
    if get(THREADS, "me", token, fields="id").get("id") != expected_id:
        raise RuntimeError("Unexpected Threads profile identity")
    verify_quota(get(THREADS, "me/threads_publishing_limit", token, fields="quota_usage"))


def main():
    failed = False
    for name, check in (("Facebook", check_facebook), ("Instagram", check_instagram),
                        ("Threads", check_threads)):
        try:
            check()
        except RuntimeError as exc:
            print(f"{name}: {exc}", file=sys.stderr)
            failed = True
        except (KeyError, TypeError, AttributeError, IndexError):
            print(f"{name}: unexpected Meta response", file=sys.stderr)
            failed = True
        else:
            print(f"{name}: read-only check passed")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
