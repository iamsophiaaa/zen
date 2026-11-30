import ipaddress
import uuid
from urllib.parse import urlparse

from django.conf import settings
from rest_framework.permissions import BasePermission

from core.models import APIKey


def get_client_ip(request):
    """
    Set API_KEY_TRUST_X_FORWARDED_FOR = True in settings ONLY if you are behind
    a trusted reverse proxy that overwrites X-Forwarded-For.
    """
    if getattr(settings, "API_KEY_TRUST_X_FORWARDED_FOR", False):
        xff = request.META.get("HTTP_X_FORWARDED_FOR")
        if xff:
            return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def get_request_domain(request):
    """Hostname taken from the Origin header, falling back to Referer."""
    source = request.META.get("HTTP_ORIGIN") or request.META.get("HTTP_REFERER")
    if not source:
        return None
    return (urlparse(source).hostname or "").lower() or None


def ip_allowed(client_ip, allowed_ips):
    try:
        ip = ipaddress.ip_address(client_ip)
    except (ValueError, TypeError):
        return False
    for entry in allowed_ips:
        try:
            if ip in ipaddress.ip_network(entry, strict=False):
                return True
        except ValueError:
            continue
    return False


def domain_allowed(domain, allowed_domains):
    if not domain:
        return False
    for pattern in allowed_domains:
        if pattern.startswith("*."):
            suffix = pattern[1:]  # ".example.com"
            if domain.endswith(suffix) and domain != suffix[1:]:
                return True
        elif domain == pattern:
            return True
    return False


class HasValidAPIKey(BasePermission):
    """
    Client sends the key in either header:
        X-API-Key: <uuid>
        Authorization: Api-Key <uuid>
    """

    message = "Invalid or missing API key."

    def _extract_key(self, request):
        key = request.META.get("HTTP_X_API_KEY")
        if key:
            return key.strip()
        auth = request.META.get("HTTP_AUTHORIZATION", "")
        if auth.lower().startswith("api-key "):
            return auth[8:].strip()
        return None

    def has_permission(self, request, view):
        raw_key = self._extract_key(request)
        if not raw_key:
            return False

        try:
            key_id = uuid.UUID(raw_key)
        except ValueError:
            return False

        try:
            api_key = APIKey.objects.get(pk=key_id, is_active=True)
        except APIKey.DoesNotExist:
            return False

        if api_key.is_expired:
            self.message = "API key has expired."
            return False

        allowed_ips = api_key.get_allowed_ips()
        if allowed_ips and not ip_allowed(get_client_ip(request), allowed_ips):
            self.message = "Request IP is not allowed for this API key."
            return False

        allowed_domains = api_key.get_allowed_domains()
        if allowed_domains and not domain_allowed(get_request_domain(request), allowed_domains):
            self.message = "Request domain is not allowed for this API key."
            return False

        # Make the key available to the view
        request.api_key = api_key
        return True