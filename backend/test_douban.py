import asyncio
import httpx

async def test():
    url = "https://movie.douban.com/j/new_search_subjects"
    params = {
        "sort": "T",
        "range": "8.0,10.0",
        "tags": "电影",
        "start": 0,
        "limit": 20
    }
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://movie.douban.com/",
    }
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params=params, headers=headers)
        print(resp.status_code)
        print(resp.text[:500])

asyncio.run(test())
