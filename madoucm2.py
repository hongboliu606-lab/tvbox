# -*- coding: utf-8 -*-
# madoucm v3:还读不出来再修:接口返回容错(code 0/200/success都认,data列表/字典、items/list/records、字段别名都认),路径变体/media/api与productId有无都试,请求头加X-Requested-With;包内改名madoucm2防壳子缓存旧源。
# madoucm v2:修麻豆传媒。2026-12-28实测:mdcmai4.xyz可开跳/media/,站内公告新址2048ai3.com/备用2048dj01.com同站同数据,故三域名顺序兜底;服务端按Accept分流(text/html给SPA404,application/json给API),请求头保持json切勿改浏览器式。原版毛病:无homeVideoContent壳子首页空、封面data:内嵌图被套图片代理打坏、单域名挂全站空、抓接口不重试、搜索不给页数、vod_id里标题/封面含@@会串字段。修:补homeVideoContent/getDependence、data:封面直通、三域名+重试、搜索补pagecount、vod_id字段base64编码、选集按集号排序。接口路径/字段照原版:/api/v1/categories|videos|short-dramas|videos/search,code==200,data.items/totalPages/total。
import base64
import html as html_lib
import json
import re
import sys
import time
import urllib.parse
sys.path.append("..")
try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        def log(self, *a):
            print(*a)
class Spider(BaseSpider):
    HOSTS = ["https://mdcmai4.xyz", "https://2048ai3.com", "https://2048dj01.com"]
    siteUrl = HOSTS[0]
    SHORT_DRAMA_TID = "short_drama_ai"
    UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
    _cache = {}
    _sess = None
    _good_host = None
    def getName(self):
        return "麻豆传媒"
    def init(self, extend=""):
        pass
    def getDependence(self):
        return []
    def isVideoFormat(self, url):
        return ".m3u8" in (url or "") or ".mp4" in (url or "")
    def manualVideoCheck(self):
        return False
    def destroy(self):
        pass
    def _headers(self, host):
        return {"User-Agent": self.UA, "Referer": host + "/", "Origin": host,
                "Accept": "application/json, text/plain, */*", "X-Requested-With": "XMLHttpRequest"}
    def _session(self):
        import requests
        if Spider._sess is None:
            sess = requests.Session()
            try:
                from requests.adapters import HTTPAdapter
                sess.mount("https://", HTTPAdapter(pool_connections=16, pool_maxsize=16, max_retries=0))
            except Exception:
                pass
            Spider._sess = sess
        return Spider._sess
    def _fetch_json(self, path):
        for alt in self._path_variants(path):
            data = self._fetch_json_once(alt)
            if data:
                return data
        return {}
    def _path_variants(self, path):
        out = [path]
        if path.startswith('/api/'):
            out.append('/media' + path)
        if 'productId=1' in path:
            out.append(path.replace('productId=1&', '').replace('?productId=1', '').replace('&productId=1', ''))
        return out
    def _fetch_json_once(self, path):
        hit = Spider._cache.get(path)
        if hit and time.time() - hit[0] < 300:
            return hit[1]
        hosts = list(self.HOSTS)
        if Spider._good_host in hosts:
            hosts.remove(Spider._good_host)
            hosts.insert(0, Spider._good_host)
        for host in hosts:
            for _try in range(2):
                try:
                    r = self._session().get(host + path, headers=self._headers(host), timeout=(2, 8))
                    if r.status_code == 200:
                        data = r.json()
                        if isinstance(data, dict) and data.get("code") in (200, 0, "200", "0", None) and ("data" in data or "items" in data or "list" in data):
                            Spider._good_host = host
                            Spider._cache[path] = (time.time(), data)
                            if len(Spider._cache) > 200:
                                for k in list(Spider._cache)[:60]:
                                    Spider._cache.pop(k, None)
                            return data
                except Exception:
                    pass
                try:
                    import urllib.request
                    req = urllib.request.Request(host + path, headers=self._headers(host))
                    with urllib.request.urlopen(req, timeout=8) as resp:
                        data = json.loads(resp.read().decode("utf-8", "ignore"))
                    if isinstance(data, dict) and data.get("code") in (200, 0, "200", "0", None) and ("data" in data or "items" in data or "list" in data):
                        Spider._good_host = host
                        Spider._cache[path] = (time.time(), data)
                        return data
                except Exception:
                    pass
        return {}
    def _cur_host(self):
        return Spider._good_host or self.HOSTS[0]
    def _format_cover(self, cover):
        cover = (cover or "").strip()
        if not cover or cover.startswith(("data:", "http")):
            return cover
        if cover.startswith(("/uploads/", "/api/")):
            return self._cur_host() + cover
        return "%s/api/v1/image/proxy?path=%s" % (self._cur_host(), urllib.parse.quote(cover, safe=""))
    def _format_play_url(self, path):
        path = (path or "").strip()
        if not path or path.startswith("http"):
            return path
        if path.startswith("/api/v1/m3u8/proxy"):
            return self._cur_host() + path
        return "%s/api/v1/m3u8/proxy?path=%s" % (self._cur_host(), urllib.parse.quote(path, safe=""))
    def _duration(self, seconds):
        try:
            seconds = int(seconds or 0)
        except Exception:
            return ""
        if not seconds:
            return ""
        m, s = divmod(seconds, 60)
        h, m = divmod(m, 60)
        return "%02d:%02d:%02d" % (h, m, s) if h else "%02d:%02d" % (m, s)
    def _enc(self, s):
        return base64.urlsafe_b64encode(str(s or "").encode()).decode()
    def _dec(self, s):
        try:
            return base64.urlsafe_b64decode(str(s or "").encode()).decode()
        except Exception:
            return ""
    def _video_item(self, item):
        return {
            "vod_id": "video@@%s@@%s@@%s@@%s" % (item.get("id"), self._enc(self._field(item, "videoUrl", "url", "playUrl", "m3u8")), self._enc(self._field(item, "title", "name")), self._enc(self._field(item, "coverUrl", "cover", "pic", "poster"))),
            "vod_name": html_lib.unescape(str(self._field(item, "title", "name") or "")),
            "vod_pic": self._format_cover(self._field(item, "coverUrl", "cover", "pic", "poster")),
            "vod_remarks": self._duration(item.get("durationSec", 0)) or str(item.get("categoryName", "") or ""),
        }
    def _payload(self, res):
        data = (res or {}).get("data", res) if isinstance(res, dict) else []
        if isinstance(data, list):
            return data, 1, len(data)
        if isinstance(data, dict):
            items = data.get("items") or data.get("list") or data.get("records") or data.get("rows") or []
            return items, data.get("totalPages") or data.get("pages") or 1, data.get("total") or data.get("count") or len(items)
        return [], 1, 0
    def _field(self, item, *names):
        for n in names:
            if isinstance(item, dict) and item.get(n) not in (None, ""):
                return item.get(n)
        return ""
    def homeContent(self, filter=False):
        classes = [{"type_id": self.SHORT_DRAMA_TID, "type_name": "🔥 AI短剧"}]
        res = self._fetch_json("/api/v1/categories?type=video")
        cats, _p, _t = self._payload(res)
        if True:
            for cat in cats:
                if cat.get("enabled", True) and cat.get("id") is not None:
                    classes.append({"type_id": str(cat.get("id")), "type_name": str(cat.get("name", "未知分类") or "未知分类")})
        return {"class": classes, "filters": {}, "list": self.homeVideoContent().get("list") or []}
    def homeVideoContent(self):
        return {"list": self.categoryContent(self.SHORT_DRAMA_TID, "1", False, {}).get("list") or []}
    def categoryContent(self, tid, pg, filter=False, extend=None):
        try:
            page = max(1, int(pg or 1))
        except Exception:
            page = 1
        videos, pagecount, total = [], page, 0
        if str(tid) == self.SHORT_DRAMA_TID:
            res = self._fetch_json("/api/v1/short-dramas?productId=1&sortBy=heat&page=%d&size=12" % page)
            items, pagecount, total = self._payload(res)
            if True:
                for item in items:
                    videos.append({
                        "vod_id": "drama@@%s@@%s@@%s" % (item.get("id"), self._enc(self._field(item, "title", "name")), self._enc(self._field(item, "coverUrl", "cover", "pic", "poster"))),
                        "vod_name": html_lib.unescape(str(self._field(item, "title", "name") or "")),
                        "vod_pic": self._format_cover(self._field(item, "coverUrl", "cover", "pic", "poster")),
                        "vod_remarks": "评分:%s | 共%s集" % (item.get("rating", 0.0), item.get("episodeCount", 1)),
                    })
            limit = 12
        else:
            res = self._fetch_json("/api/v1/videos?page=%d&size=24&categoryId=%s" % (page, tid))
            items, pagecount, total = self._payload(res)
            videos = [self._video_item(i) for i in items]
            limit = 24
        return {"list": videos, "page": page, "pagecount": pagecount, "limit": limit, "total": total}
    def detailContent(self, ids):
        vod_id = ids[0] if ids else ""
        title, cover, play, from_name = "在线播放", "", "", "专线播放"
        parts = str(vod_id).split("@@")
        if len(parts) > 1 and parts[0] == "drama":
            title = self._dec(parts[2]) if len(parts) > 2 else "短剧详情"
            cover = self._dec(parts[3]) if len(parts) > 3 else ""
            res = self._fetch_json("/api/v1/short-dramas/%s?productId=1" % parts[1])
            data = res.get("data") or {}
            eps = []
            if isinstance(data, dict):
                title = html_lib.unescape(str(data.get("title", title) or title))
                cover = data.get("coverUrl", cover) or cover
                for ep in data.get("episodes", []) or []:
                    raw = ep.get("videoUrl", "")
                    if raw:
                        try:
                            no = int(ep.get("episodeNo", 0) or 0)
                        except Exception:
                            no = 0
                        eps.append((no, "第%d集$%s" % (no or len(eps) + 1, self._format_play_url(raw))))
            eps.sort(key=lambda x: x[0])
            play = "#".join(e for _n, e in eps)
            from_name = "AI短剧专线"
        elif len(parts) > 1:
            raw = self._dec(parts[2]) if len(parts) > 2 else ""
            if raw and not re.search(r"[./]", raw):
                raw = parts[2]
            title = self._dec(parts[3]) if len(parts) > 3 else "视频详情"
            cover = self._dec(parts[4]) if len(parts) > 4 else ""
            stream = self._format_play_url(raw)
            play = "正片$" + stream if stream else ""
        if not play:
            play = "暂无播放地址$error"
        return {"list": [{"vod_id": vod_id, "vod_name": title, "vod_pic": self._format_cover(cover), "vod_play_from": from_name, "vod_play_url": play}]}
    def searchContent(self, key, quick=False, pg="1"):
        try:
            page = max(1, int(pg or 1))
        except Exception:
            page = 1
        res = self._fetch_json("/api/v1/videos/search?page=%d&size=24&q=%s" % (page, urllib.parse.quote(str(key or ""))))
        items, pagecount, total = self._payload(res)
        videos = [self._video_item(i) for i in items]
        return {"list": videos, "page": page, "pagecount": pagecount, "limit": 24, "total": total}
    def playerContent(self, flag, id, vipFlags=None):
        host = self._cur_host()
        return {"parse": 0, "playUrl": "", "url": id, "header": {"User-Agent": self.UA, "Referer": host + "/", "Origin": host}}
    def localProxy(self, param):
        return [404, "text/plain", ""]
