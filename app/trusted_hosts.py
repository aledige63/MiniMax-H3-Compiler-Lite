"""Accept a LAN IP only when it is the socket's actual local destination."""
import ipaddress
import re

from starlette.datastructures import Headers
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import PlainTextResponse


class LanTrustedHostMiddleware(TrustedHostMiddleware):
    def __init__(self, app, *, lan=False, **kwargs):
        super().__init__(app, **kwargs)
        self.lan = lan

    async def __call__(self, scope, receive, send):
        if self.lan and scope['type'] in {'http', 'websocket'}:
            host = Headers(scope=scope).get('host', '')
            # The launchers bind IPv4. Never trust forwarded headers or arbitrary
            # private IPs: the ASGI server supplies the accepted socket address.
            try:
                address = ipaddress.IPv4Address(host.split(':', 1)[0])
            except ValueError:
                pass  # Names still use the explicit allow-list below.
            else:
                match = re.fullmatch(r'([0-9.]+)(?::([0-9]{1,5}))?', host)
                try:
                    destination = ipaddress.IPv4Address(scope['server'][0])
                except (ValueError, KeyError, TypeError, IndexError):
                    destination = None
                if (match and (not match[2] or 1 <= int(match[2]) <= 65535) and
                        address == destination and not address.is_unspecified):
                    await self.app(scope, receive, send)
                    return
                # Do not keep trusting an old numeric startup address after
                # DHCP changes it; names still use the explicit allow-list.
                await PlainTextResponse('Invalid host header', status_code=400)(scope, receive, send)
                return
        await super().__call__(scope, receive, send)
