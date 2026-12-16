"""Run a bounded 50-concurrency health check without paid model calls."""
import argparse
import asyncio
import time
import httpx

async def worker(client: httpx.AsyncClient, path: str, duration: float) -> list[float]:
    latencies = []
    started = time.monotonic()
    while time.monotonic() - started < duration:
        request_started = time.monotonic()
        response = await client.get(path)
        response.raise_for_status()
        latencies.append(time.monotonic() - request_started)
    return latencies

async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8001")
    parser.add_argument("--path", default="/api/v1/health/live")
    parser.add_argument("--seconds", type=float, default=10)
    args = parser.parse_args()
    started = time.monotonic()
    async with httpx.AsyncClient(base_url=args.base_url, timeout=15, limits=httpx.Limits(max_connections=50, max_keepalive_connections=50)) as client:
        results = await asyncio.gather(*(worker(client, args.path, args.seconds) for _ in range(50)))
    latencies = [latency for group in results for latency in group]
    latencies.sort()
    p95 = latencies[min(len(latencies) - 1, round(len(latencies) * 0.95) - 1)]
    print(f"并发: 50；请求: {len(latencies)}；全部成功；P95={p95:.3f}s；总耗时={time.monotonic() - started:.1f}s")

if __name__ == "__main__":
    asyncio.run(main())
