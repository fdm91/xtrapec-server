"""Transport security for private API responses, including errors and streams."""
from starlette.datastructures import MutableHeaders


class PrivateAPIHeaders:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        path = scope.get('path', '')
        if scope['type'] != 'http' or not (path == '/api' or path.startswith('/api/') or path == '/.well-known/assetlinks.json'):
            await self.app(scope, receive, send)
            return

        async def secure_send(message):
            if message['type'] == 'http.response.start':
                headers = MutableHeaders(scope=message)
                headers['cache-control'] = 'no-store'
                headers['x-content-type-options'] = 'nosniff'
            await send(message)

        await self.app(scope, receive, secure_send)
