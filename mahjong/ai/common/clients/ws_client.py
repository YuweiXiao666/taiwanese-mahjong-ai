import asyncio
import websockets
from websockets.asyncio.client import connect


class WSClient:
    DEFAULT_URL = "ws://127.0.0.1:8000/ws"

    def __init__(
            self,
            url: str = None,
            queue: asyncio.Queue = None
    ):
        self.url = url or self.DEFAULT_URL
        self.queue = queue or asyncio.Queue()
        self.connection = None
        self.listen_task = None

    async def connect(self):
        self.connection = await websockets.connect(self.url)
        self.listen_task = asyncio.create_task(self.listen())

    async def listen(self):
        try:
            async for msg in self.connection:
                await self.queue.put(msg)
        except asyncio.CancelledError:
            pass
    
    async def close(self):
        if self.listen_task and not self.listen_task.done():
            self.listen_task.cancel()
            try:
                await self.listen_task
            except asyncio.CancelledError:
                pass

        if self.connection and not self.connection.close:
            await self.connection.close(code=1000, reason="Client closed connection")