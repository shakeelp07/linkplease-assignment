import asyncio
import httpx
import time
import random
import uuid
import datetime
import hmac
import hashlib
from config import settings

async def main():
    async with httpx.AsyncClient() as client:
        print("1. Creating a rule...")
        rule_data = {"keyword": "PRICE", "dm_message": "Here is the price list: $99"}
        resp = await client.post("http://127.0.0.1:8000/rules", json=rule_data)
        if resp.status_code != 201:
            print("Failed to create rule:", resp.status_code, resp.text)
            return
        print("Rule created:", resp.json())
        
        print("\n2. Sending 100 simulated webhook events concurrently...")
        start_time = time.time()
        
        tasks = []
        for i in range(100):
            event_id = f"evt_{uuid.uuid4().hex[:10]}"
            # 10% chance to duplicate an event
            if i > 0 and random.random() < 0.1:
                event_id = f"evt_DUPLICATE_{i}"
                
            payload = {
                "event_id": event_id,
                "event_type": "comment.created",
                "sent_at": datetime.datetime.utcnow().isoformat() + "Z",
                "data": {
                    "comment_id": f"cmt_{uuid.uuid4().hex[:6]}",
                    "post_id": "post_123",
                    "text": "Please send me the PRICE 🙏" if random.random() < 0.8 else "Nice pic!",
                    "created_at": datetime.datetime.utcnow().isoformat() + "Z",
                    "from": {
                        "user_id": f"usr_{random.randint(1, 50)}", # Limited users to trigger duplicate blocks
                        "username": f"user_{random.randint(1, 50)}"
                    }
                }
            }
            
            # Sign the payload
            body = httpx.Client().build_request("POST", "http://127.0.0.1:8000/webhook", json=payload).read()
            signature = hmac.new(settings.api_key.encode('utf-8'), body, hashlib.sha256).hexdigest()
            
            headers = {"X-PseudoGram-Signature": f"sha256={signature}"}
            
            tasks.append(client.post("http://127.0.0.1:8000/webhook", json=payload, headers=headers))
            
            # Sometimes send a duplicate right away
            if "DUPLICATE" in event_id:
                tasks.append(client.post("http://127.0.0.1:8000/webhook", json=payload, headers=headers))
                
        responses = await asyncio.gather(*tasks)
        print(f"Sent {len(tasks)} requests in {time.time() - start_time:.2f} seconds.")
        print(f"Success (200): {sum(1 for r in responses if r.status_code == 200)}")
        print(f"Server Errors (500): {sum(1 for r in responses if r.status_code == 500)}")
        
        print("\n3. Polling /stats to watch the background worker...")
        for _ in range(10):
            await asyncio.sleep(2)
            stats = await client.get("http://127.0.0.1:8000/stats")
            print("Stats:", stats.json())
            
if __name__ == "__main__":
    asyncio.run(main())
