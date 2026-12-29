# coding=utf-8
# dj51 v2:51短剧整站重做后重写。旧版空白根因:发布页线路生成方式变了(旧逻辑跟第一个链接跟到APP下载页)、旧路由/explore-drama等全部404、数据不再是__NUXT_DATA__。新站SSR直出HTML:分类/ai-duanju/等拼音路径、详情即播放页/video/{id}/、选集/video/{id}/ep-{n}/、搜索/search/video/{kw}/、排行/ranks/hot/。封面与播放流在浏览器里是blob注入,原始字段未证实:封面多路抓取+localProxy带Referer并尝试旧AES媒体解密,播放多路抓m3u8/mp4,抓不到回parse=1交壳子嗅探,不虚标直链。文件头不再硬导入Crypto/base.spider,缺库不整站空白。
import sys, re, json, base64, random
sys.path.append("..")
try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider:
        def getProxyUrl(self): return "http://127.0.0.1:9978/proxy?do=py"
        def fetch(self, url, headers=None, timeout=10): raise RuntimeError("no fetch")

class Spider(BaseSpider):
    HOSTS = ["https://dq8n1stgzdrm7.cloudfront.net", "https://aa.kdmfsywgq.cc", "https://271.kdmfsywgq.cc"]
    CATS = [("ai-duanju", "AI短剧"), ("51-yuanchuang", "51原创"), ("ai-manju", "AI漫剧"),
            ("ai-huanlian", "AI换脸"), ("ai-mogai", "AI魔改"), ("ranks/hot", "热播榜"),
            ("ranks/recommended", "推荐榜"), ("ranks/potential", "潜力榜"),
            ("newest", "最近上新"), ("recommend", "热门推荐")]
    UA = "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36"
    MEDIA_KEY = b"f5d965df75336270"; MEDIA_IV = b"97b60394abc2fbe1"
    _session = None; _good_host = None; _cache = {}

    def getName(self): return "51短剧"
    def init(self, extend=""): pass
    def getDependence(self): return []
    def isVideoFormat(self, url): return bool(re.search(r"\.(m3u8|mp4|m4v)(\?|$)", str(url), re.I))
    def manualVideoCheck(self): return False
    def destroy(self): pass

    def _hosts(self):
        hosts = list(self.HOSTS)
        if Spider._good_host and Spider._good_host in hosts:
            hosts.remove(Spider._good_host); hosts.insert(0, Spider._good_host)
        hosts.append("https://" + "".join(random.choice("0123456789abcdef") for _ in range(6)) + ".kdmfsywgq.cc")
        return hosts

    def _headers(self, host):
        return {"User-Agent": self.UA, "Referer": host + "/", "Accept-Language": "zh-CN,zh;q=0.9"}

    def _fetch(self, path):
        import time
        hit = Spider._cache.get(path)
        if hit and time.time() - hit[0] < 300: return hit[1], hit[2]
        for host in self._hosts():
            url = host + path
            text = ""
            try:
                import requests
                if Spider._session is None: Spider._session = requests.Session()
                r = Spider._session.get(url, headers=self._headers(host), timeout=12)
                if r.status_code == 200: text = r.text
            except Exception:
                try:
                    import urllib.request
                    req = urllib.request.Request(url, headers=self._headers(host))
                    with urllib.request.urlopen(req, timeout=12) as resp:
                        if resp.status == 200: text = resp.read().decode("utf-8", "ignore")
                except Exception: text = ""
            if text and "/video/" in text:
                Spider._good_host = host
                Spider._cache[path] = (time.time(), text, host)
                return text, host
        return "", self.HOSTS[0]

    def _clean(self, s):
        s = re.sub(r"<[^>]+>", "", str(s or ""))
        for a, b in (("&amp;", "&"), ("&quot;", '"'), ("&#39;", "'"), ("&nbsp;", " ")):
            s = s.replace(a, b)
        return re.sub(r"\s+", " ", s).strip()

    def _cover(self, chunk, host):
        for pat in (r'property=["\']og:image["\'][^>]+content=["\']([^"\']+)',
                    r'data-(?:src|original|lazy|cover|img)=["\']([^"\']+)',
                    r'"(?:cover|coverUrl|cover_img|poster|pic|thumb|image)"\s*:\s*"([^"]+)"',
                    r'<img[^>]+src=["\']([^"\']+)'):
            m = re.search(pat, chunk, re.I)
            if m:
                u = m.group(1).replace("\\/", "/").replace("&amp;", "&")
                if u.startswith(("data:", "blob:")): continue
                if u.startswith("//"): u = "https:" + u
                elif u.startswith("/"): u = host + u
                if u.startswith("http"):
                    try: return self.getProxyUrl() + "&type=img&url=" + base64.urlsafe_b64encode(u.encode()).decode()
                    except Exception: return u
        return ""

    def _cards(self, html, host):
        out, seen = [], set()
        anchors = [(m.start(), m.group(1), m.group(2)) for m in re.finditer(r'href=["\'](/video/(\d+)/)["\']', html)]
        for idx, (pos, href, vid) in enumerate(anchors):
            if vid in seen: continue
            end = pos + 1500
            # 同一卡片有封面+标题两个同址锚点,片段要跨过同址锚点、止于下一个不同id
            for pos2, href2, vid2 in anchors[idx + 1:]:
                if vid2 != vid:
                    end = pos2; break
            chunk = html[pos:end]
            title = ""
            tm = re.search(r"<h3[^>]*>\s*<a[^>]*>(.*?)</a>", chunk, re.S | re.I) or re.search(r'alt=["\']([^"\']+)', chunk)
            if tm:
                title = self._clean(tm.group(1))
                title = re.sub(r"\s*全集在线观看\s*$", "", title)
                title = re.split(r"\s*《", title)[0].strip()
            if not title: continue
            seen.add(vid)
            rm = re.search(r"(全\d+集|更新至\d+集|更新中|已完结)", chunk)
            out.append({"vod_id": href, "vod_name": title,
                        "vod_pic": self._cover(chunk, host),
                        "vod_remarks": rm.group(1) if rm else ""})
        return out

    def homeContent(self, filter=False):
        html, host = self._fetch("/")
        return {"class": [{"type_id": t, "type_name": n} for t, n in self.CATS],
                "list": self._cards(html, host)[:24]}

    def homeVideoContent(self):
        html, host = self._fetch("/ranks/hot/")
        return {"list": self._cards(html, host)[:24]}

    def categoryContent(self, tid, pg, filter=False, extend=None):
        pg = max(1, int(pg) if str(pg).isdigit() else 1)
        tid = str(tid).strip("/")
        path = "/" + tid + "/" if pg == 1 else "/" + tid + "/" + str(pg) + "/"
        html, host = self._fetch(path)
        vods = self._cards(html, host)
        pages = [int(x) for x in re.findall(r'href=["\']/' + re.escape(tid) + r'/(\d+)/["\']', html)]
        pagecount = max(pages) if pages else (pg + 1 if len(vods) >= 20 else pg)
        return {"list": vods, "page": pg, "pagecount": pagecount, "limit": 24, "total": pagecount * 24}

    def detailContent(self, ids):
        path = str(ids[0])
        if not path.startswith("/"): path = "/video/" + path.strip("/") + "/"
        html, host = self._fetch(path)
        if not html: return {"list": []}
        tm = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S | re.I) or re.search(r"<title>(.*?)</title>", html, re.S | re.I)
        title = self._clean(tm.group(1)) if tm else path
        title = re.split(r"\s*[-_|]\s*", title)[0].strip()
        eps = sorted({int(x) for x in re.findall(re.escape(path.rstrip("/")) + r"/ep-(\d+)/", html)})
        total_m = re.search(r"全(\d+)集", html)
        total = int(total_m.group(1)) if total_m else (max(eps) if eps else 1)
        urls = []
        for n in range(1, total + 1):
            u = path if n == 1 else path.rstrip("/") + "/ep-%d/" % n
            urls.append("第%d集$%s" % (n, u))
        dm = re.search(r"剧情介绍.{0,80}?<p[^>]*>(.*?)</p>", html, re.S | re.I)
        return {"list": [{"vod_id": path, "vod_name": title, "vod_pic": self._cover(html, host),
                          "vod_remarks": "全%d集" % total, "vod_content": self._clean(dm.group(1)) if dm else "",
                          "vod_play_from": "51短剧", "vod_play_url": "#".join(urls)}]}

    def searchContent(self, key, quick=False, pg="1"):
        import urllib.parse
        pg = max(1, int(pg) if str(pg).isdigit() else 1)
        path = "/search/video/" + urllib.parse.quote(str(key)) + "/"
        if pg > 1: path += str(pg) + "/"
        html, host = self._fetch(path)
        vods = self._cards(html, host)
        return {"list": vods, "page": pg, "pagecount": pg + 1 if len(vods) >= 20 else pg,
                "limit": 24, "total": len(vods)}

    def _stream(self, html):
        text = html.replace("\\/", "/").replace("&amp;", "&")
        for pat in (r'"(?:videoUrl|playUrl|m3u8|hls|source|file|url|src)"\s*:\s*"([^"]+\.(?:m3u8|mp4)[^"]*)"',
                    r'<(?:video|source)[^>]+src=["\']([^"\']+)',
                    r'(https?://[^"\'<>\s]+\.(?:m3u8|mp4)[^"\'<>\s]*)'):
            for m in re.finditer(pat, text, re.I):
                u = m.group(1)
                if u.startswith("//"): u = "https:" + u
                if self.isVideoFormat(u): return u
        return ""

    def playerContent(self, flag, id, vipFlags=None):
        path = str(id)
        html, host = self._fetch(path if path.startswith("/") else "/" + path)
        stream = self._stream(html) if html else ""
        if stream:
            return {"parse": 0, "url": stream,
                    "header": json.dumps(self._headers(host), ensure_ascii=False)}
        return {"parse": 1, "url": host + path,
                "header": json.dumps(self._headers(host), ensure_ascii=False)}

    def localProxy(self, param):
        if param.get("type") != "img": return [404, "text/plain", "", {}]
        try:
            url = base64.urlsafe_b64decode(str(param.get("url", "")).encode()).decode()
            import requests
            if Spider._session is None: Spider._session = requests.Session()
            host = Spider._good_host or self.HOSTS[0]
            r = Spider._session.get(url, headers=self._headers(host), timeout=12)
            content = r.content
            if not content[:3] in (b"\xff\xd8\xff", b"\x89PN", b"GIF", b"RIF"):
                try:
                    from Crypto.Cipher import AES
                    from Crypto.Util.Padding import unpad
                    content = unpad(AES.new(self.MEDIA_KEY, AES.MODE_CBC, self.MEDIA_IV).decrypt(content), 16)
                except Exception: pass
            ctype = "image/png" if content.startswith(b"\x89PNG") else "image/jpeg"
            return [r.status_code, ctype, content, {}]
        except Exception:
            return [404, "text/plain", "", {}]
