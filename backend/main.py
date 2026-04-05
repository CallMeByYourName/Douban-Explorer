import asyncio
import httpx
import random
import string
import os
import datetime
from fastapi import FastAPI, Query, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from typing import Optional, List, Dict

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_random_bid():
    return "".join(random.choices(string.ascii_letters + string.digits, k=11))

REXXAR_HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
    "Referer": "https://m.douban.com/movie/",
}

@app.get("/api/image")
async def proxy_image(url: str):
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://movie.douban.com/",
    }
    headers["Cookie"] = f"bid={get_random_bid()};"
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(url, headers=headers, timeout=10.0)
            if resp.status_code == 200:
                return Response(content=resp.content, media_type=resp.headers.get("Content-Type", "image/jpeg"))
            return Response(status_code=404)
        except Exception:
            return Response(status_code=404)

async def fetch_year_data(client: httpx.AsyncClient, subj_type: str, tag: str, year: int, sort: str, sem: asyncio.Semaphore) -> List[Dict]:
    results = []
    # 每年抓取 2 页共 200 条候选
    for page_idx in range(2):
        async with sem:
            start = page_idx * 100
            url = f"https://m.douban.com/rexxar/api/v2/{subj_type}/recommend"
            params = {
                "tags": f"{tag},{year}",
                "sort": sort,
                "start": start,
                "count": 100,
                "for_mobile": 1
            }
            headers = REXXAR_HEADERS.copy()
            headers["Cookie"] = f"bid={get_random_bid()};"
            try:
                await asyncio.sleep(random.uniform(0.05, 0.1))
                resp = await client.get(url, params=params, headers=headers, timeout=8.0)
                if resp.status_code == 200:
                    data = resp.json()
                    items = data.get("items", [])
                    if not items: break
                    for item in items:
                        r_obj = item.get("rating") or {}
                        results.append({
                            "id": item.get("id"),
                            "title": item.get("title"),
                            "cover": (item.get("pic") or {}).get("large") or item.get("cover_url"),
                            "rate": float(r_obj.get("value") or 0),
                            "rating_count": int(r_obj.get("count") or 0),
                            "url": f"https://movie.douban.com/subject/{item.get('id')}/"
                        })
                    if len(items) < 100: break
                else: break
            except: break
    return results

@app.get("/api/search")
async def search_douban(
    category: str = Query(..., description="movie, tv, anime"),
    year_start: Optional[int] = None,
    year_end: Optional[int] = None,
    rating_min: float = 7.0,
    rating_max: float = 10.0,
    min_rating_count: int = 5000,
    page: int = 1
):
    try:
        subj_type = "movie" if category == "movie" else "tv"
        tag = "电影"
        if category == "tv": tag = "电视剧"
        elif category == "anime": tag = "动漫"

        curr_yr = datetime.datetime.now().year
        y_s = year_start if year_start else (curr_yr - 1)
        y_e = year_end if year_end else curr_yr
        if y_e - y_s > 20: y_s = y_e - 20

        async with httpx.AsyncClient(follow_redirects=True) as client:
            sem = asyncio.Semaphore(5)
            tasks = []
            for yr in range(y_s, y_e + 1):
                tasks.append(fetch_year_data(client, subj_type, tag, yr, "T", sem))
                tasks.append(fetch_year_data(client, subj_type, tag, yr, "S", sem))
            
            all_year_results = await asyncio.gather(*tasks)
            
            full_pool = []
            seen = set()
            for yr_res in all_year_results:
                for item in yr_res:
                    if item["id"] not in seen:
                        full_pool.append(item)
                        seen.add(item["id"])
            
            filtered = [
                item for item in full_pool 
                if rating_min <= item["rate"] <= rating_max 
                and item["rating_count"] >= min_rating_count
            ]
            
            filtered.sort(key=lambda x: x["rating_count"], reverse=True)
            
            per_page = 40
            start_idx = (page - 1) * per_page
            end_idx = start_idx + per_page
            
            return {
                "status": "success",
                "data": filtered[start_idx:end_idx],
                "page": page,
                "has_more": end_idx < len(filtered),
                "total_found": len(filtered),
                "scanned_count": len(full_pool)
            }
    except Exception as e:
        return {"status": "error", "message": f"服务器内部错误: {str(e)}", "data": []}

dist_path = os.path.join(os.path.dirname(__file__), "../frontend/dist")
if os.path.exists(dist_path):
    app.mount("/", StaticFiles(directory=dist_path, html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)