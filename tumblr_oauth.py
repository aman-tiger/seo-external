#!/usr/bin/env python3
"""Tumblr OAuth 1.0a — two-step token flow."""
import base64
import hashlib
import hmac
import json
import os
import random
import string
import sys
import time
import urllib.parse
import requests

CONSUMER_KEY = "0xwbYiGbovyOugyhYr9n4FPy4SS7GCNnbn5jSZZcXG8mOepTlU"
CONSUMER_SECRET = "JmJlI44OBfKIaNE8rklBA6jHJLaNRA52QlRDJyMtJ6TQ4KvtkR"
CALLBACK_URL = "https://www.tumblr.com/"
TEMP_FILE = "/tmp/tumblr_step1.json"


def _nonce():
    return "".join(random.choices(string.ascii_letters + string.digits, k=32))


def _pct(s):
    return urllib.parse.quote(str(s), safe="")


def _sign(method, url, params, token_secret=""):
    sorted_params = sorted(params.items())
    param_str = "&".join(f"{_pct(k)}={_pct(v)}" for k, v in sorted_params)
    base = f"{method}&{_pct(url)}&{_pct(param_str)}"
    key = f"{_pct(CONSUMER_SECRET)}&{_pct(token_secret)}"
    digest = hmac.new(key.encode(), base.encode(), hashlib.sha1).digest()
    return base64.b64encode(digest).decode()


def _auth_header(params):
    parts = [f'{k}="{_pct(v)}"' for k, v in sorted(params.items()) if k.startswith("oauth_")]
    return "OAuth " + ", ".join(parts)


def step1():
    url = "https://www.tumblr.com/oauth/request_token"
    p = {
        "oauth_callback": CALLBACK_URL,
        "oauth_consumer_key": CONSUMER_KEY,
        "oauth_nonce": _nonce(),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": str(int(time.time())),
        "oauth_version": "1.0",
    }
    p["oauth_signature"] = _sign("POST", url, p)
    r = requests.post(url, headers={"Authorization": _auth_header(p)})
    if r.status_code != 200:
        print(f"Error {r.status_code}: {r.text}")
        sys.exit(1)

    parsed = urllib.parse.parse_qs(r.text)
    req_token = parsed["oauth_token"][0]
    req_secret = parsed["oauth_token_secret"][0]

    with open(TEMP_FILE, "w") as f:
        json.dump({"token": req_token, "secret": req_secret}, f)

    auth_url = f"https://www.tumblr.com/oauth/authorize?oauth_token={req_token}"
    print("\n=== ШАГ 1 ГОТОВ ===")
    print(f"\nОткрой в браузере:\n\n  {auth_url}\n")
    print("После авторизации тебя перенаправит на tumblr.com")
    print("Скопируй значение oauth_verifier из адресной строки:")
    print("  https://www.tumblr.com/?oauth_token=XXX&oauth_verifier=СКОПИРУЙ_ЭТО\n")
    print("Затем запусти:")
    print("  python3 tumblr_oauth.py XXXXXX_VERIFIER_CODE\n")


def step2(verifier):
    if not os.path.exists(TEMP_FILE):
        print("Сначала запусти без аргументов (шаг 1)")
        sys.exit(1)
    with open(TEMP_FILE) as f:
        data = json.load(f)
    req_token = data["token"]
    req_secret = data["secret"]

    url = "https://www.tumblr.com/oauth/access_token"
    p = {
        "oauth_consumer_key": CONSUMER_KEY,
        "oauth_nonce": _nonce(),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": str(int(time.time())),
        "oauth_token": req_token,
        "oauth_verifier": verifier,
        "oauth_version": "1.0",
    }
    p["oauth_signature"] = _sign("POST", url, p, req_secret)
    r = requests.post(url, headers={"Authorization": _auth_header(p)})
    if r.status_code != 200:
        print(f"Error {r.status_code}: {r.text}")
        sys.exit(1)

    parsed = urllib.parse.parse_qs(r.text)
    oauth_token = parsed["oauth_token"][0]
    oauth_secret = parsed["oauth_token_secret"][0]

    os.remove(TEMP_FILE)
    print("\n=== ТОКЕНЫ ПОЛУЧЕНЫ ===")
    print(f"TUMBLR_OAUTH_TOKEN={oauth_token}")
    print(f"TUMBLR_OAUTH_SECRET={oauth_secret}")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        step1()
    else:
        step2(sys.argv[1])
