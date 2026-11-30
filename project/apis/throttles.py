import uuid
from rest_framework.throttling import SimpleRateThrottle


class APIKeyRateThrottle(SimpleRateThrottle):
    scope = "api_key"
    rate = "2/1m"

    def parse_rate(self, rate):
        if rate is None:
            return (None, None)
        num, period = rate.split("/")
        multiplier = int(period[:-1] or 1)
        seconds = {"s": 1, "m": 60, "h": 3600, "d": 86400}[period[-1]] * multiplier
        return int(num), seconds

    def get_cache_key(self, request, view):
        api_key = request.headers.get("X-API-Key", "").strip()

        try:
            parsed = uuid.UUID(api_key)
            if parsed.version != 4:
                raise ValueError
            ident = f"key:{parsed}"
        except ValueError:
            ident = f"ip:{self.get_ident(request)}"  # missing/invalid key

        return self.cache_format % {"scope": self.scope, "ident": ident}