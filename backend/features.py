"""Turns a URL into numbers. The page is never opened."""
import ipaddress
import math
from collections import Counter
from urllib.parse import urlparse

WORDS = ("login", "verify", "secure", "account", "update", "bank", "confirm", "password", "free", "signin")
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly"}


def normalize(url: str) -> str:
    url = url.strip()
    return url if "://" in url else "http://" + url


def is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def extract(url: str) -> dict:
    url = normalize(url)
    parsed = urlparse(url)
    host = parsed.hostname or ""
    counts = Counter(url)
    entropy = -sum(c / len(url) * math.log2(c / len(url)) for c in counts.values())
    return {
        "length": len(url),
        "host_length": len(host),
        "dots": host.count("."),
        "hyphens": host.count("-"),
        "digits": sum(ch.isdigit() for ch in url),
        "has_at": int("@" in parsed.netloc),
        "is_ip": int(is_ip(host)),
        "no_https": int(parsed.scheme != "https"),
        "suspicious_words": sum(w in url.lower() for w in WORDS),
        "shortener": int(host in SHORTENERS),
        "punycode": int("xn--" in host),
        "entropy": entropy,
    }


def reasons(f: dict) -> list:
    checks = [
        (f["is_ip"], "Uses an IP address instead of a domain name"),
        (f["has_at"], "Has '@', which can hide the real destination"),
        (f["no_https"], "Does not use HTTPS"),
        (f["suspicious_words"], "Contains words often used in phishing (login, verify...)"),
        (f["hyphens"] >= 2, "Domain has many hyphens"),
        (f["dots"] >= 3, "Has many subdomains"),
        (f["length"] > 75, "URL is unusually long"),
        (f["shortener"], "Shortened link hides the destination"),
        (f["punycode"], "Domain may use look-alike characters"),
    ]
    return [text for hit, text in checks if hit]