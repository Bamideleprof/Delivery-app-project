"""
Quick WebSocket test client.

Usage:
    python test_ws.py <ORDER_ID> <TOKEN> <MESSAGE>
"""

import asyncio
import sys

import websockets


async def main() -> None:
    order_id, token, message = sys.argv[1], sys.argv[2], sys.argv[3]
    uri = f"ws://127.0.0.1:8000/ws/orders/{order_id}?token={token}"

    async with websockets.connect(uri) as ws:
        # Receive history (up to 50 frames) — print first two.
        for _ in range(2):
            try:
                frame = await asyncio.wait_for(ws.recv(), timeout=1.0)
                print("HISTORY:", frame)
            except asyncio.TimeoutError:
                break

        # Send a message.
        await ws.send(
            f'{{"content": "{message}", "message_type": "text"}}'
        )
        response = await asyncio.wait_for(ws.recv(), timeout=5.0)
        print("ECHO:", response)


if __name__ == "__main__":
    asyncio.run(main())