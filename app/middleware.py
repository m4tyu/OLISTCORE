from starlette.responses import JSONResponse

class BodySizeLimit:
    """Bound buffered request bodies before JSON parsing, including chunked requests."""
    def __init__(self, app, max_bytes=1048576):
        self.app,self.max_bytes=app,max_bytes

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope,receive,send)
        chunks=[]; size=0
        while True:
            message=await receive()
            if message['type']=='http.disconnect': return
            chunk=message.get('body',b''); size+=len(chunk)
            if size>self.max_bytes:
                return await JSONResponse({'detail':'Request body exceeds 1 MiB'},status_code=413)(scope,receive,send)
            chunks.append(chunk)
            if not message.get('more_body',False): break
        replayed=False
        async def replay():
            nonlocal replayed
            if not replayed:
                replayed=True
                return {'type':'http.request','body':b''.join(chunks),'more_body':False}
            return await receive()
        await self.app(scope,replay,send)
