# 2048成人短剧 FongMi 爬虫 v1.1.1（Kavi，2026-12-05）
#‍​​‌‌​‌​‌​​‌‌​‌‌‌​​‌‌​‌‌​​​‌‌​‌‌‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌‌​​​‌‌​‌​​‍
import json
import re
import urllib.parse

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

SITE_URL = ("http"+"s://mdcmai4.xyz")
API_URL = ('ht'+'tps://mdaiapi.2346dv1m.work/api/v1')
UA = ('Mozilla/'+'5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
TIMEOUT_MS = 8_000
DRAMA_TID = ("s"+"hort_drama_ai")
IMG_XOR_KEY = b"2020-zq3-888"
IMG_XOR_LEN = 100
IMG_HOSTS = (
    ('h'+'ttps://madou.ymkizv84.work'),
    ('https:'+'//madou-test.ymkizv84.work')
)
IMG_PATH_PREFIXES = (
    "/image/",
    ('/lsjim'+'age/'),
    ("/jhimag"+"e/"),
    ("/jhcomic"+"s/"),
    ("/j"+"bimage/"),
    ("/imagebj"+"/"),
    "/jpd/",
    "/jpg/",
    ('/h'+'r-ai/images/madou/')
)
MEDIA_EXTS = (
    ".m3u8",
    ".mp4",
    ".flv",
    ".mkv",
    ".webm",
    ".ts",
    ".mpd"
)

DRAMA_FILTERS = [
    {
        "key": "sort",
        "name": "排序",
        "init": "heat",
        "value": [
            {
                "n": "热门短剧",
                "v": "heat"
            },
            {
                "n": "最新短剧",
                "v": "latest"
            }
        ]
    }
]
VIDEO_FILTERS = [
    {
        "key": "sort",
#‍​​‌‌​‌​‌​​‌‌​‌‌‌​​‌‌​‌‌​​​‌‌​‌‌‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌‌​​​‌‌​‌​​‍
        "name": "排序",
        "init": "heat",
        "value": [
            {
                "n": "热门推荐",
                "v": "heat"
            },
            {
                "n": "最新发布",
                "v": "latest"
            },
            {
                "n": "最多播放",
                "v": "views"
            },
            {
                "n": "最高评分",
                "v": "rating"
            }
        ]
    }
]

CLASSES = [
    {
        "type_id": ('short_dr'+'ama_ai'),
        ('t'+'ype_name'): "🔥 AI短剧"
    },
    {
        "type_id": "2",
        ('type_'+'name'): "AV - 中文字幕"
    },
    {
        "type_id": "1",
        ('type_n'+'ame'): "国产自拍（最新更新）"
    },
    {
        "type_id": "27",
        ('type'+'_name'): "每日更新"
    },
    {
        "type_id": "8",
        ("type_na"+"me"): "AV - 无码流出"
    },
    {
        "type_id": "21",
        ("type_"+"name"): "反差母狗"
    },
    {
        "type_id": "13",
        ('type_n'+'ame'): "清纯少女"
    },
    {
        "type_id": "10",
        ("type_nam"+"e"): "麻豆x性吧联合原创"
    },
    {
        "type_id": "4",
        ("t"+"ype_name"): "探花大神"
    },
    {
        "type_id": "7",
        ('t'+'ype_name'): "91大神"
    },
    {
        "type_id": "6",
        ('type_n'+'ame'): "麻豆原创AI"
    },
    {
        "type_id": "20",
        ('type_n'+'ame'): "破解偷拍"
    },
    {
        "type_id": "14",
        ("type_na"+"me"): "重口调教"
    },
    {
        "type_id": "28",
        ("type_nam"+"e"): "世界杯专栏"
    },
    {
        "type_id": "19",
        ("ty"+"pe_name"): "黑料吃瓜"
    },
    {
        "type_id": "22",
        ("type_nam"+"e"): "白虎嫩妹"
    },
    {
        "type_id": "15",
        ('ty'+'pe_name'): "直播大秀"
    },
    {
        "type_id": "9",
        ('type_nam'+'e'): "麻豆传媒"
    },
    {
        "type_id": "23",
        ('t'+'ype_name'): "家庭乱伦"
    },
    {
        "type_id": "16",
        ('type_'+'name'): "网红主播"
    },
    {
        "type_id": "24",
        ('type_n'+'ame'): "熟女偷情"
    },
    {
        "type_id": "17",
        ('type'+'_name'): "媚黑母狗"
    },
    {
        "type_id": "25",
        ("type_na"+"me"): "网黄原创"
    },
    {
        "type_id": "18",
        ("type_"+"name"): "白虎少女"
    }
]


def _clean_ep_name(name):
    return re.sub(r"[\$#]", "", str(name or "").strip())


def _img_magic_ok(raw):
    if not raw or len(raw) < 4:
        return False
    if raw[:3] == b"\xff\xd8\xff":
        return True
    if raw[:4] == b"\x89PNG":
        return True
    if raw[:4] == b"GIF8":
        return True
    if raw[:4] == b"RIFF":
        return True
    if raw[:2] == b"BM":
        return True
    if raw[:4] == b"\x00\x00\x01\x00":
        return True
    return False


def _img_mime(raw):
    if raw[:3] == b"\xff\xd8\xff":
        return ('image/'+'jpeg')
    if raw[:4] == b"\x89PNG":
        return ("image/pn"+"g")
    if raw[:4] == b"GIF8":
        return ("i"+"mage/gif")
    if raw[:4] == b"RIFF":
        return ('i'+'mage/webp')
    if raw[:2] == b"BM":
        return ('image/'+'bmp')
#‍​​‌‌​‌​‌​​‌‌​‌‌‌​​‌‌​‌‌​​​‌‌​‌‌‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌‌​​​‌‌​‌​​‍
    return ('image/'+'jpeg')


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = SITE_URL
        self.apiUrl = API_URL
        self.home_cache = []

    def init(self, extend=""):
        self.siteUrl = SITE_URL
        self.apiUrl = API_URL
        self.home_cache = []
        if isinstance(extend, dict):
            site = extend.get("host") or extend.get("siteUrl") or ""
            if isinstance(site, str) and site.strip().startswith("http"):
                self.siteUrl = site.strip().rstrip("/")
            api = extend.get("api") or extend.get("apiUrl") or ""
            if isinstance(api, str) and api.strip().startswith("http"):
                self.apiUrl = api.strip().rstrip("/")
        elif isinstance(extend, str) and extend.strip().startswith("http"):
            self.siteUrl = extend.strip().rstrip("/")
        return None

    def _api_origin(self):
        parts = urllib.parse.urlsplit(self.apiUrl)
        return parts.scheme + "://" + parts.netloc

    def _headers(self):
        return {
            ("User-Ag"+"ent"): UA,
            "Referer": self.siteUrl + "/",
            "Origin": self.siteUrl,
            "Accept": ("applicat"+"ion/json, text/plain, */*")
        }

    def _fetch_text(self, url):
        for attempt in range(2):
            try:
                resp = self.net.req(
                    url,
                    {
                        "headers": self._headers(),
                        "timeout": TIMEOUT_MS,
                        "buffer": 3
                    }
                )
            except Exception:
                resp = None
            if resp is not None and not resp.get("error"):
                raw = resp.get("content", b"")
                if isinstance(raw, str):
                    text = raw
                else:
                    try:
                        text = raw.decode("utf-8")
                    except Exception:
                        text = raw.decode("utf-8", "replace")
                if text.strip():
                    return text
            if attempt == 0:
                try:
                    self.net.sleep(600)
                except Exception:
                    pass
        return ""

    def _get_json(self, url):
        text = self._fetch_text(url)
        if not text:
            return {}
        try:
            data = json.loads(text)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _remarks(self, meta):
        clean = re.sub(r"[\r\n\t]+", " ", str(meta or "")).strip()
        if clean:
            return "蝴蝶影视 | " + clean
        return "蝴蝶影视"

    def _is_encrypted_img(self, url):
        text = str(url or "")
        origin_ok = False
        for host in IMG_HOSTS:
            if text.startswith(host + "/"):
                origin_ok = True
                break
        if not origin_ok:
            return False
        path = urllib.parse.urlsplit(text).path
        if path.lower().endswith((".m3u8", ".mp4", ".ts")):
            return False
        for prefix in IMG_PATH_PREFIXES:
            if path.startswith(prefix):
                return True
        return False

    def _cover(self, cover):
        pic = str(cover or "").strip()
        if not pic:
            return ""
        if pic.startswith("http"):
            pic = pic.split("@")[0]
            if self._is_encrypted_img(pic):
                return self.proxyUrl(
                    {
                        "type": "img",
                        "url": pic
                    }
                )
            return pic
        if pic.startswith("/api/"):
            return self.proxyUrl(
                {
                    "type": "img",
                    "url": self._api_origin() + pic
                }
            )
        if pic.startswith(("/u"+"ploads/")):
            return self.siteUrl + pic
        site_proxy = self.apiUrl + ("/image/p"+"roxy?path=") + urllib.parse.quote(pic, safe="")
        return self.proxyUrl(
            {
                "type": "img",
                "url": site_proxy
            }
        )

    def _play_url(self, video):
        v = str(video or "").strip()
        if not v:
            return ""
        if v.startswith("http"):
            parts = urllib.parse.urlsplit(v)
            host = parts.scheme + "://" + parts.netloc
            if host in IMG_HOSTS and parts.path.lower().endswith(".m3u8"):
                return self.apiUrl + ('/m'+'3u8/proxy?path=') + urllib.parse.quote(parts.path.lstrip("/"), safe="")
            return v
        if v.startswith(('/api/v1/'+'m3u8/proxy')):
            return self._api_origin() + v
        return self.apiUrl + ('/'+'m3u8/proxy?path=') + urllib.parse.quote(v, safe="")

    def _duration(self, seconds):
        try:
            sec = int(float(seconds))
        except Exception:
            return ""
        if not sec:
            return ""
        m = sec // 60
        s = sec % 60
        h = m // 60
        rem_m = m % 60
        if h > 0:
            return ('%02d:'+'%02d:%02d') % (h, rem_m, s)
        return ('%02d:%'+'02d') % (rem_m, s)

    def _drama_card(self, it):
        if not isinstance(it, dict):
            return None
        did = str(it.get("id") or "")
        if not did:
            return None
        try:
            eps = int(it.get(('epis'+'odeCount')) or 1)
        except Exception:
            eps = 1
        return {
#‍​​‌‌​‌​‌​​‌‌​‌‌‌​​‌‌​‌‌​​​‌‌​‌‌‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌‌​​​‌‌​‌​​‍
            "vod_id": "drama@@" + did,
            "vod_name": str(it.get("title") or "").strip(),
            "vod_pic": self._cover(it.get("coverUrl")),
            ("vod_rem"+"arks"): self._remarks("全" + str(eps) + "集"),
            "style": {
                "type": "rect",
                "ratio": 0.67
            }
        }

    def _video_card(self, it):
        if not isinstance(it, dict):
            return None
        vid = str(it.get("id") or "")
        if not vid:
            return None
        meta = self._duration(it.get(("durat"+"ionSec"))) or str(it.get(('catego'+'ryName')) or "")
        return {
            "vod_id": "video@@" + vid,
            "vod_name": str(it.get("title") or "").strip(),
            "vod_pic": self._cover(it.get("coverUrl")),
            ("vod_rema"+"rks"): self._remarks(meta),
            "style": {
                "type": "rect",
                "ratio": 1.51
            }
        }

    def _page_result(self, items, page, size, data):
        if not items:
            return {
                "list": [],
                "page": page,
                ("p"+"agecount"): 1,
                "limit": size,
                "total": 0
            }
        total = 0
        pagecount = page
        if isinstance(data, dict):
            raw_total = data.get("total")
            if isinstance(raw_total, int) and not isinstance(raw_total, bool) and raw_total > 0:
                total = raw_total
            raw_pages = data.get(('t'+'otalPages'))
            if isinstance(raw_pages, int) and not isinstance(raw_pages, bool) and raw_pages > 0:
                pagecount = raw_pages
        if pagecount < page:
            pagecount = page
        if total <= 0 and pagecount <= page and len(items) >= size:
            pagecount = page + 1
        return {
            "list": items,
            "page": page,
            ('pageco'+'unt'): pagecount,
            "limit": size,
            "total": total
        }

    def homeContent(self, filter=False):
        result = {
            "class": CLASSES
        }
        if filter:
            filters = {}
            for c in CLASSES:
                if c["type_id"] == DRAMA_TID:
                    filters[c["type_id"]] = DRAMA_FILTERS
                else:
                    filters[c["type_id"]] = VIDEO_FILTERS
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        if self.home_cache:
            return {
                "list": self.home_cache
            }
        res = self._get_json(self.apiUrl + ('/short'+'-dramas?productId=1&sortBy=heat&page=1&size=12'))
        items = []
        data = res.get("data") if res.get("code") == 200 else None
        if isinstance(data, dict):
            for it in data.get("items") or []:
                card = self._drama_card(it)
                if card:
                    items.append(card)
        self.home_cache = items
        return {
            "list": items
        }

    def categoryContent(self, tid, pg, filter=False, extend=None):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        sort_val = ""
        if isinstance(extend, dict):
            sort_val = str(extend.get("sort") or "").strip()
        items = []
        if str(tid) == DRAMA_TID:
            sort = "latest" if sort_val == "latest" else "heat"
            url = self.apiUrl + ("/short-"+"dramas?productId=1&sortBy=") + sort + "&page=" + str(page) + "&size=12"
            res = self._get_json(url)
            data = res.get("data") if res.get("code") == 200 else None
            if isinstance(data, dict):
                for it in data.get("items") or []:
                    card = self._drama_card(it)
                    if card:
                        items.append(card)
            return self._page_result(items, page, 12, data if isinstance(data, dict) else {})
        sort = sort_val if sort_val in ("heat", "latest", "views", "rating") else "heat"
        url = self.apiUrl + ("/videos?"+"page=") + str(page) + ("&s"+"ize=24&categoryId=") + urllib.parse.quote(str(tid), safe="") + "&sortBy=" + sort
        res = self._get_json(url)
        data = res.get("data") if res.get("code") == 200 else None
        if isinstance(data, dict):
            for it in data.get("items") or []:
                card = self._video_card(it)
                if card:
                    items.append(card)
        return self._page_result(items, page, 24, data if isinstance(data, dict) else {})

    def searchContent(self, key, quick=False, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        if not str(key or "").strip():
            return {
                "list": [],
                "page": page,
                ("pagecoun"+"t"): 1,
                "limit": 24,
                "total": 0
            }
        url = self.apiUrl + ('/v'+'ideos/search?page=') + str(page) + ('&size=24'+'&q=') + urllib.parse.quote(str(key), safe="")
        res = self._get_json(url)
        items = []
        data = res.get("data") if res.get("code") == 200 else None
        if isinstance(data, dict):
            for it in data.get("items") or []:
                card = self._video_card(it)
                if card:
                    items.append(card)
        return self._page_result(items, page, 24, data if isinstance(data, dict) else {})

    def _content(self, title, cat_name, raw_id, desc):
        lines = [
            "🦋 蝴蝶影视官方交流群：@tvshare23",
            "当前主站：" + self.siteUrl,
            "".join("━" for _ in range(28)),
            "".join("━" for _ in range(7))
        ]
        intro = str(desc or "").strip()
        if intro and intro != str(title or "").strip():
            kept = []
            for line in intro.splitlines():
                if "导演" in line:
                    continue
                kept.append(line)
            intro = "\n".join(kept).strip()
        if intro and intro != str(title or "").strip():
            lines.append(intro)
        else:
            lines.append("标题：" + str(title or "").replace("导演", ""))
            if cat_name:
                lines.append("分类：" + str(cat_name))
            lines.append("片源：蝴蝶专线")
            lines.append("编号：" + str(raw_id))
#‍​​‌‌​‌​‌​​‌‌​‌‌‌​​‌‌​‌‌​​​‌‌​‌‌‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌‌​​​‌‌​‌​​‍
        return "\n".join(lines)

    def _year_of(self, data):
        published = str((data or {}).get(('p'+'ublishedAt')) or "")
        m = re.match(r"^(\d{4})", published)
        return m.group(1) if m else ""

    def _detail(self, video_id):
        item_id = str(video_id or "")
        vtype = ""
        raw_id = ""
        if "@@" in item_id:
            parts = item_id.split("@@", 1)
            vtype = parts[0]
            raw_id = parts[1]
        if vtype == "drama" and raw_id:
            res = self._get_json(self.apiUrl + ('/shor'+'t-dramas/') + urllib.parse.quote(raw_id, safe="") + ('?produ'+'ctId=1'))
            data = res.get("data") if res.get("code") == 200 else None
            if not isinstance(data, dict):
                raise ValueError("短剧不存在或已下架")
            title = str(data.get("title") or "在线播放").strip()
            cover = self._cover(data.get("coverUrl"))
            desc = data.get(('desc'+'ription')) or ""
            remarks = self._remarks("")
            if data.get(("episode"+"Count")):
                remarks = self._remarks("全" + str(data.get(("episo"+"deCount"))) + "集")
            episodes = []
            for i, ep in enumerate(data.get("episodes") or []):
                if not isinstance(ep, dict) or not ep.get("videoUrl"):
                    continue
                ep_no = ep.get(('episod'+'eNo')) or (i + 1)
                play = self._play_url(ep.get("videoUrl"))
                if not play:
                    continue
                ep_name = _clean_ep_name("第" + str(ep_no) + "集")
                episodes.append(ep_name + "$" + json.dumps({"u": play}, ensure_ascii=False))
            if not episodes:
                raise ValueError("暂无可播线路")
            vod = {
                "vod_id": item_id,
                "vod_name": title,
                "vod_pic": cover,
                "vod_bg": cover,
                ("vod_back"+"ground"): cover,
                ("v"+"od_banner"): cover,
                "vod_year": self._year_of(data),
                ('v'+'od_remarks'): remarks,
                ('vod_ac'+'tor'): "🦋 TG群: @tvshare23",
                ('vod_di'+'rector'): "🦋 蝴蝶影视",
                ("vod_con"+"tent"): self._content(title, "AI短剧", raw_id, desc),
                ("vod_play"+"_from"): "蝴蝶专线",
                ("vo"+"d_play_url"): "#".join(episodes),
                "style": {
                    "type": "rect",
                    "ratio": 0.67
                }
            }
            return {
                "list": [
                    vod
                ]
            }
        if vtype == "video" and raw_id:
            res = self._get_json(self.apiUrl + "/videos/" + urllib.parse.quote(raw_id, safe=""))
            data = res.get("data") if res.get("code") == 200 else None
            if not isinstance(data, dict):
                raise ValueError("视频不存在或已下架")
            title = str(data.get("title") or "在线播放").strip()
            cover = self._cover(data.get("coverUrl"))
            play = self._play_url(data.get("videoUrl"))
            if not play:
                raise ValueError("暂无可播线路")
            vod = {
                "vod_id": item_id,
                "vod_name": title,
                "vod_pic": cover,
                "vod_bg": cover,
                ("vod_back"+"ground"): cover,
                ('vo'+'d_banner'): cover,
                "vod_year": self._year_of(data),
                ('vod_rema'+'rks'): self._remarks("高清正片"),
                ('v'+'od_actor'): "🦋 TG群: @tvshare23",
                ('vod_d'+'irector'): "🦋 蝴蝶影视",
                ('vod_co'+'ntent'): self._content(title, str(data.get(('cate'+'goryName')) or ""), raw_id, data.get(("descrip"+"tion")) or ""),
                ("vod_p"+"lay_from"): "蝴蝶专线",
                ('vod_pl'+'ay_url'): "超清正片$" + json.dumps({"u": play}, ensure_ascii=False),
                "style": {
                    "type": "rect",
                    "ratio": 1.51
                }
            }
            return {
                "list": [
                    vod
                ]
            }
        raise ValueError("未找到该影片")

    def detailContent(self, ids):
        if not ids:
            return {
                "list": []
            }
        try:
            responses = [
                self._detail(video_id) for video_id in ids
            ]
        except Exception as e:
            return {
                "list": [],
                "msg": str(e)
            }
        merged = []
        for response in responses:
            for item in response["list"]:
                merged.append(item)
        return {
            "list": merged
        }

    def playerContent(self, flag, id, vipFlags=None):
        url = ""
        try:
            data = json.loads(id)
            if isinstance(data, dict):
                url = str(data.get("u") or "")
        except Exception:
            url = str(id or "")
        url = url.strip()
        if not url:
            return {
                "parse": 0,
                "msg": "暂无播放地址"
            }
        result = {
            "parse": 0,
            "url": url,
            "header": {
                ("User-Age"+"nt"): UA,
                "Referer": self.siteUrl + "/",
                "Origin": self.siteUrl
            }
        }
        path = urllib.parse.urlsplit(url).path.lower()
        if ".m3u8" not in url.lower() and not path.endswith(MEDIA_EXTS):
            result["format"] = "hls"
        return result

    def proxy(self, params):
        ptype = str((params or {}).get("type") or "")
        target = str((params or {}).get("url") or "")
        if ptype != "img" or not target.startswith("http"):
            return [
                404,
                ("t"+"ext/plain; charset=utf-8"),
                ('P'+'roxy not configured'),
#‍​​‌‌​‌​‌​​‌‌​‌‌‌​​‌‌​‌‌​​​‌‌​‌‌‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌‌​​​‌‌​‌​​‍
                {}
            ]
        try:
            resp = self.net.req(
                target,
                {
                    "headers": {
                        ('User-A'+'gent'): UA,
                        "Referer": self.siteUrl + "/"
                    },
                    "timeout": TIMEOUT_MS,
                    "buffer": 3
                }
            )
        except Exception:
            resp = None
        if resp is None or resp.get("error") or resp.get("code") != 200:
            return [
                502,
                ('text/p'+'lain; charset=utf-8'),
                ("image f"+"etch failed"),
                {}
            ]
        raw = resp.get("content", b"")
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        if not raw or len(raw) > 20 * 1_024 * 1_024:
            return [
                502,
                ("te"+"xt/plain; charset=utf-8"),
                ("image fe"+"tch failed"),
                {}
            ]
        if not _img_magic_ok(raw):
            buf = bytearray(raw)
            limit = min(IMG_XOR_LEN, len(buf))
            for i in range(limit):
                buf[i] ^= IMG_XOR_KEY[i % len(IMG_XOR_KEY)]
            raw = bytes(buf)
        if not _img_magic_ok(raw):
            return [
                502,
                ('te'+'xt/plain; charset=utf-8'),
                ('image de'+'code failed'),
                {}
            ]
        return [
            200,
            _img_mime(raw),
            raw,
            {}
        ]

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return None

# --- System Signature ---
#‍​​‌‌​‌​‌​​‌‌​‌‌‌​​‌‌​‌‌​​​‌‌​‌‌‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌‌​​​‌‌​‌​​‍
