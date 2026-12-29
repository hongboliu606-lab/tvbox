# -*- coding: utf-8 -*-
# crdj91 v2:本地包解析不出来修:抓页改照tv158用requests Session直抓(不用self.fetch,各壳子fetch签名不一传timeout易整站空),本地包改标准结构config.json+py/crdj91.py、api写./py/crdj91.py;分类/详情/搜索/播放逻辑不动。
# crdj91 v1:视频水印提取91成人短剧91CRDJAI.COM,2026-12-28实测:91crdj.com跳转91crdjai.com,/dizhi/备用518c.edopvggn.cc/91crdj.com/91crdjai.pages.dev;四栏目/duanju/1726部79页、/manju/197部9页、/zhenrenju/901部41页、/shipin/1686部77页,22条/页,分页/{cat}/page/{n}/,详情/{cat}/{id}-{slug}/(以id为准slug错自动跳canonical),选集详情URL+{集号}/,搜索/search/{kw}/与/search/{kw}/page/{n}/(?type=栏目),卡片整卡<a>包img alt/h3标题+更新中·N集/完结·N集,首位广告卡靠href正则剔除。未证实:封面渲染后变blob:、播放流不在渲染文本里,故封面多路抓data-src/data-original/JSON cover字段,播放多路抓m3u8/mp4直链与videoUrl类JSON字段,抓不到回parse=1交壳子嗅探不冒充直链;海报走localProxy带Referer。写法照tv158:单文件/中文版本注释/局部import/类级缓存/单站失败不拖垮。
import base64
import html as html_lib
import json
import re
import sys
import time
from urllib.parse import quote, urljoin
sys.path.append("..")
try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        def fetch(self, url, headers=None, **kw):
            import urllib.request
            req = urllib.request.Request(url, headers=headers or {})
            with urllib.request.urlopen(req, timeout=8) as r:
                class R(object):
                    pass
                o = R()
                o.text = r.read().decode("utf-8", "ignore")
                o.content = o.text.encode()
                o.url = r.geturl()
                o.status_code = 200
                return o
        def log(self, *a):
            print(*a)
class Spider(BaseSpider):
    HOST = "https://91crdjai.com"
    MIRRORS = ["https://91crdjai.com", "https://91crdj.com",
               "https://518c.edopvggn.cc", "https://91crdjai.pages.dev"]
    UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
          "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
    CATS = [
        ('duanju', '成人短剧'),
        ('manju', '成人漫剧'),
        ('zhenrenju', '真人剧'),
        ('shipin', '成人视频'),
        ('paihang', '热播榜'),
    ]
    CARD_RE = re.compile(
        r'<a[^>]+href=["\'](/(?:duanju|manju|zhenrenju|shipin)/\d+-[a-z0-9]+/)["\'][^>]*>(.*?)</a>',
        re.I | re.S)
    _cache = {}
    def getName(self):
        return "91成人短剧"
    def init(self, extend=""):
        pass
    def getDependence(self):
        return []
    def isVideoFormat(self, url):
        return bool(re.search(r"\.(mp4|m3u8)(\?|$)", url or "", re.I))
    def manualVideoCheck(self):
        return False
    def destroy(self):
        pass
    def _headers(self, referer=None):
        return {"User-Agent": self.UA, "Referer": referer or (self.HOST + "/")}
    def _cached(self, key, ttl, fn):
        hit = Spider._cache.get(key)
        if hit and time.time() - hit[0] < ttl:
            return hit[1]
        val = fn()
        if val:
            Spider._cache[key] = (time.time(), val)
            if len(Spider._cache) > 300:
                for k in list(Spider._cache)[:80]:
                    Spider._cache.pop(k, None)
        return val
    _sess = None
    def _session(self):
        import requests
        if Spider._sess is None:
            sess = requests.Session()
            try:
                from requests.adapters import HTTPAdapter
                sess.mount("https://", HTTPAdapter(pool_connections=16, pool_maxsize=16, max_retries=0))
                sess.mount("http://", HTTPAdapter(pool_connections=16, pool_maxsize=16, max_retries=0))
            except Exception:
                pass
            Spider._sess = sess
        return Spider._sess
    def _fetch(self, path, referer=None):
        # path可为站内路径或完整URL;主站失败顺序换镜像,单域名挂不拖垮整体
        # 照tv158用requests直抓,不用self.fetch(各壳子签名不一)
        urls = [path] if path.startswith("http") else [h + path for h in self.MIRRORS]
        for url in urls:
            for _try in range(2):
                try:
                    r = self._session().get(url, headers=self._headers(referer), timeout=(2, 8))
                    text = r.text or ""
                    if text and len(text) > 500:
                        return text
                except Exception:
                    pass
                try:
                    import urllib.request
                    req = urllib.request.Request(url, headers=self._headers(referer))
                    with urllib.request.urlopen(req, timeout=8) as resp:
                        text = resp.read().decode("utf-8", "ignore")
                    if text and len(text) > 500:
                        return text
                except Exception:
                    pass
            # 完整URL只试它本身,不换镜像串站
            if path.startswith("http"):
                break
        return ""
    def _clean(self, s):
        s = re.sub(r"<[^>]+>", " ", s or "")
        return re.sub(r"\s+", " ", html_lib.unescape(s)).strip()
    def _pic_of(self, block, base):
        # 封面渲染后是blob:,原始HTML多路抓:data-src/data-original/data-lazy/srcset/JSON字段
        for pat in (r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
                    r'data-(?:src|original|lazy|cover)=["\']([^"\']+)["\']',
                    r'"(?:cover|poster|pic|thumb|image)"\s*:\s*"([^"]+)"',
                    r'<img[^>]+src=["\']([^"\']+)["\']'):
            for m in re.finditer(pat, block or "", re.I):
                u = html_lib.unescape(m.group(1)).replace("\\/", "/").strip()
                if u and not u.startswith(("data:", "blob:")):
                    return urljoin(base, u)
        return ""
    def _proxy_pic(self, url):
        if not url:
            return ""
        try:
            proxy = ""
            if hasattr(self, "getProxyUrl"):
                proxy = self.getProxyUrl() or ""
            if not proxy:
                proxy = "http://127.0.0.1:9978/proxy?do=py"
            sep = "&" if "?" in proxy else "?"
            return "%s%surl=%s&type=pic" % (
                proxy, sep, quote(base64.b64encode(url.encode()).decode()))
        except Exception:
            return url
    def _parse_list(self, text, base=None):
        base = base or self.HOST
        vids, seen = [], set()
        for m in self.CARD_RE.finditer(text or ""):
            href, block = m.group(1), m.group(2)
            if href in seen:
                continue
            seen.add(href)
            title = ""
            tm = re.search(r"<h3[^>]*>(.*?)</h3>", block, re.I | re.S) or \
                re.search(r'<img[^>]+alt=["\']([^"\']+)["\']', block, re.I)
            if tm:
                title = self._clean(tm.group(1))
            if not title or "推广" in title:
                continue
            plain = self._clean(block)
            rm = re.search(r"(更新中|完结)\s*·\s*(\d+)\s*集", plain)
            remarks = ("%s·%s集" % (rm.group(1), rm.group(2))) if rm else ""
            if not remarks:
                bm = re.search(r"(免费看|热播|新剧|原创)", plain)
                remarks = bm.group(1) if bm else ""
            vids.append({
                "vod_id": urljoin(base, href),
                "vod_name": title,
                "vod_pic": self._proxy_pic(self._pic_of(block, base)),
                "vod_remarks": remarks,
            })
        return vids
    def homeContent(self, filter):
        classes = [{"type_id": t, "type_name": n} for t, n in self.CATS]
        return {"class": classes, "filters": {}, "list": self.homeVideoContent().get("list") or []}
    def homeVideoContent(self):
        def _load():
            vids = self._parse_list(self._fetch("/"))
            return vids or self._parse_list(self._fetch("/duanju/"))
        return {"list": self._cached("home", 600, _load) or []}
    def categoryContent(self, tid, pg, filter, extend):
        tid = (tid or "duanju").strip("/")
        try:
            page = max(1, int(pg))
        except Exception:
            page = 1
        path = "/%s/" % tid if page == 1 else "/%s/page/%d/" % (tid, page)
        def _load():
            text = self._fetch(path)
            vids = self._parse_list(text)
            pm = re.search(r"共\s*(\d+)\s*页", text or "")
            tm = re.search(r"共\s*(\d+)\s*部", text or "")
            return {"list": vids, "page": page,
                    "pagecount": int(pm.group(1)) if pm else (page + 1 if vids else page),
                    "limit": 22, "total": int(tm.group(1)) if tm else len(vids)}
        return self._cached("cat|%s|%d" % (tid, page), 600, _load) or \
            {"list": [], "page": page, "pagecount": page, "limit": 22, "total": 0}
    def detailContent(self, ids):
        page = ids[0] if ids else self.HOST + "/duanju/"
        def _load():
            text = self._fetch(page)
            if not text:
                return {"list": []}
            title = ""
            tm = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.I | re.S) or \
                re.search(r"<title>(.*?)[-<]", text, re.I | re.S)
            if tm:
                title = self._clean(tm.group(1))
            desc = ""
            dm = re.search(r"作品简介.*?<p[^>]*>(.*?)</p>", text, re.I | re.S) or \
                re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)["\']', text, re.I)
            if dm:
                desc = self._clean(dm.group(1))
            tags = []
            for t in re.finditer(r'href=["\']/tag/[^"\']+["\'][^>]*>([^<]+)</a>', text, re.I):
                name = self._clean(t.group(1))
                if name and name not in tags:
                    tags.append(name)
            # 选集:详情URL+集号/,以页面真实链接为准;没有再按共N集构造
            eps = {}
            base = page if page.endswith("/") else page + "/"
            for em in re.finditer(r'href=["\']([^"\']*?/(\d+)/)["\']', text):
                href, num = urljoin(self.HOST, em.group(1)), int(em.group(2))
                if href.startswith(base) and 1 <= num <= 2000:
                    eps[num] = href
            if not eps:
                cm = re.search(r"共\s*(\d+)\s*集", self._clean(text))
                if cm:
                    eps = {i: "%s%d/" % (base, i) for i in range(1, int(cm.group(1)) + 1)}
            play = "#".join("第%d集$%s" % (n, eps[n]) for n in sorted(eps))
            status = "完结" if "完结" in self._clean(text) else "更新中"
            return {"list": [{
                "vod_id": page, "vod_name": title,
                "vod_pic": self._proxy_pic(self._pic_of(text, self.HOST)),
                "vod_remarks": "%s·共%d集" % (status, len(eps)) if eps else status,
                "vod_content": desc, "vod_tag": ",".join(tags[:12]),
                "vod_play_from": "91短剧", "vod_play_url": play,
            }]}
        return self._cached("detail|" + str(page), 1200, _load) or {"list": []}
    def searchContent(self, key, quick, pg="1"):
        try:
            page = max(1, int(pg or 1))
        except Exception:
            page = 1
        kw = quote((key or "").strip())
        path = "/search/%s/" % kw if page == 1 else "/search/%s/page/%d/" % (kw, page)
        text = self._fetch(path)
        vids = self._parse_list(text)
        pm = re.search(r"共\s*(\d+)\s*页", text or "")
        return {"list": vids, "page": page,
                "pagecount": int(pm.group(1)) if pm else (page + 1 if vids else page),
                "limit": 22, "total": len(vids)}
    def _stream_of(self, text, page):
        # 多路抓直链:m3u8优先于mp4;JSON字段/source标签/裸URL都认,解\/与&amp;转义
        raw = (text or "").replace("\\/", "/").replace("&amp;", "&")
        raw = re.sub(r"\\u0026", "&", raw, flags=re.I)
        cands = []
        for pat in (r'"(?:videoUrl|playUrl|m3u8|hls|source|file|url|src)"\s*:\s*"([^"]+)"',
                    r'<(?:video|source)[^>]+src=["\']([^"\']+)["\']',
                    r'(https?://[^\s"\'<>]+\.(?:m3u8|mp4)(?:\?[^\s"\'<>]*)?)'):
            for m in re.finditer(pat, raw, re.I):
                u = html_lib.unescape(m.group(1)).strip()
                if re.search(r"\.(m3u8|mp4)(\?|$)", u, re.I) and u not in cands:
                    cands.append(urljoin(page, u))
        for u in cands:
            if ".m3u8" in u.lower():
                return u
        return cands[0] if cands else ""
    def playerContent(self, flag, id, vipFlags):
        page = id or self.HOST + "/duanju/"
        def _load():
            stream = self._stream_of(self._fetch(page, referer=self.HOST + "/"), page)
            if stream:
                return {"parse": 0, "playUrl": "", "url": stream,
                        "header": {"User-Agent": self.UA, "Referer": self.HOST + "/"}}
            # 抓不到直链如实交壳子嗅探播放页,不冒充
            return {"parse": 1, "playUrl": "", "url": page,
                    "header": {"User-Agent": self.UA, "Referer": self.HOST + "/"}}
        return self._cached("play|" + str(page), 420, _load) or \
            {"parse": 1, "playUrl": "", "url": page}
    def localProxy(self, param):
        try:
            if isinstance(param, str):
                from urllib.parse import parse_qs
                param = {k: v[0] for k, v in parse_qs(param).items()}
            param = param or {}
            if param.get("type") != "pic":
                return [502, "text/plain", "bad param"]
            url = base64.b64decode(param.get("url") or "").decode()
            import urllib.request
            req = urllib.request.Request(url, headers=self._headers())
            with urllib.request.urlopen(req, timeout=8) as r:
                data = r.read()
                ctype = r.headers.get_content_type() or "image/jpeg"
            return [200, ctype, data]
        except Exception:
            return [502, "text/plain", "proxy error"]
