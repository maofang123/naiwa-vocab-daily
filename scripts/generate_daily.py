#!/usr/bin/env python3
"""Fetch daily English news RSS headlines and generate a fact-checked TOEFL/IELTS digest JSON via Gemini API."""

import datetime
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

RSS_FEEDS = [
    ("BBC News", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("NPR News", "https://feeds.npr.org/1001/rss.xml"),
]
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
WORDS_PER_DAY = int(os.getenv("WORDS_PER_DAY", "12"))
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DAILY_DIR = DATA_DIR / "daily"


def fetch_rss_items(limit: int = 8) -> list[dict]:
    items: list[dict] = []
    per_feed = max(2, limit // len(RSS_FEEDS))
    for source_name, url in RSS_FEEDS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "NaiwaVocabDaily/1.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                xml_bytes = resp.read()
            tree = ET.fromstring(xml_bytes)
            for item in tree.findall(".//item")[:per_feed]:
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                desc = re.sub(r"<[^>]+>", "", (item.findtext("description") or "").strip())
                if title and link.startswith("http"):
                    items.append({
                        "name": source_name,
                        "title": title,
                        "url": link,
                        "summary": desc[:220],
                    })
        except Exception as exc:
            print(f"Warning: failed to fetch {source_name}: {exc}")
    return items


def build_prompt(rss_items: list[dict], today: str, extra_warning: str = "") -> str:
    source_block = "\n".join(
        f"- [{it['name']}] {it['title']} | {it['summary']}" for it in rss_items
    ) or "(No RSS items fetched; write a general analytical essay on technology, environment, or society without citing specific events or statistics.)"

    return f"""你是專業的托福 (TOEFL) 與雅思 (IELTS) 閱讀與寫作日報編輯。
今天是 {today}。請參考以下今日新聞標題與摘要：
{source_block}

{extra_warning}

【事實查核硬性規定】
1. 只能寫一般性分析或摘要中明確出現的事實；**嚴禁自行發明統計數字、年份、百分比、金額、民調或人物引述**。
2. 不要在 JSON 輸出任何網址（程式會自動帶入真實 RSS 連結）。

【內容規格】
1. 撰寫一篇約 **350–420 字** 的原創英文閱讀文章（4 個段落，托福／雅思學術社論風格），附逐段繁中（台灣用語）翻譯，與 **2 題閱讀理解選擇題**。
2. 挑出 **{WORDS_PER_DAY} 個高密度 B2–C1 托福／雅思核心單字或高分搭配詞**（建議包含 2–3 個實用的 2–3 字搭配詞），並確保這 {WORDS_PER_DAY} 個詞**全都原字精準出現在你的英文文章中**。
3. 產出 `writingWorkshop` 寫作工坊：
   - `patterns`：2 個直接取自文章的高分句型模板
   - `upgrades`：3 組「平庸詞 → 學術升級」對照
   - `miniPrompt`：1 題一句話微寫作任務（含 3 個目標字詞與示範句）

請嚴格只輸出合法 JSON（不要 markdown code fence）：
{{
  "date": "{today}",
  "title": "簡短吸引人的日報主題（繁中）",
  "source": "主題改寫練習文（非原始新聞報導）",
  "article": {{
    "headline": "English Article Headline",
    "headlineZh": "繁中文章標題",
    "estimatedMinutes": 4,
    "paragraphs": [
      {{"en": "Paragraph 1...", "zh": "第一段繁中翻譯..."}},
      {{"en": "Paragraph 2...", "zh": "第二段繁中翻譯..."}},
      {{"en": "Paragraph 3...", "zh": "第三段繁中翻譯..."}},
      {{"en": "Paragraph 4...", "zh": "第四段繁中翻譯..."}}
    ],
    "questions": [
      {{"id": "rc-1", "type": "主旨題 · Main Idea", "question": "...", "options": ["A", "B", "C", "D"], "answer": 1, "explanation": "繁中詳解"}},
      {{"id": "rc-2", "type": "細節題 · Detail", "question": "...", "options": ["A", "B", "C", "D"], "answer": 2, "explanation": "繁中詳解"}}
    ]
  }},
  "writingWorkshop": {{
    "patterns": [
      {{"name": "句型名稱", "template": "模板公式", "fromArticle": "文章原句", "example": "替換例句", "tip": "繁中使用時機說明"}}
    ],
    "upgrades": [
      {{"basic": "平庸詞", "advanced": "學術升級詞", "note": "繁中說明"}}
    ],
    "miniPrompt": {{
      "prompt": "繁中微寫作題目",
      "targetWords": ["word1", "word2", "word3"],
      "sampleAnswer": "English sample answer using all 3 target words."
    }}
  }},
  "words": [
    {{
      "id": "d{today.replace('-', '')}-1",
      "en": "單字或搭配詞",
      "phonetic": "/IPA音標/",
      "pos": "adj./vt./phr.等",
      "zh": "繁體中文釋義",
      "exam": ["TOEFL", "IELTS"],
      "level": "C1",
      "breakdown": [{{"part": "字首/字根/字尾", "role": "字首|字根|字尾|核心字", "meaning": "簡短含意"}}],
      "memory": "一句有趣的聯想記憶法",
      "synonyms": ["syn1", "syn2"],
      "example": "新聞脈絡例句",
      "exampleZh": "例句繁中翻譯"
    }}
  ]
}}"""


def call_gemini(prompt: str) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY environment variable.")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.55},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        raw = json.loads(resp.read().decode("utf-8"))
    text = raw["candidates"][0]["content"]["parts"][0]["text"].strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.S)
    return json.loads(text)


def verify_daily_payload(data: dict, rss_items: list[dict]) -> dict:
    """Verify word coverage in the article and flag any numbers not present in RSS input."""
    paragraphs = data.get("article", {}).get("paragraphs", [])
    full_en = " ".join(p.get("en", "") for p in paragraphs)
    words = data.get("words", [])
    missing = [
        w.get("en", "")
        for w in words
        if w.get("en") and not re.search(r"\b" + re.escape(w["en"]) + r"\b", full_en, re.I)
    ]

    rss_corpus = " ".join(f"{it.get('title', '')} {it.get('summary', '')}" for it in rss_items)
    allowed_nums = set(re.findall(r"(?<!\w)\d+(?:[.,]\d+)?%?", rss_corpus))
    article_nums = set(re.findall(r"(?<!\w)\d+(?:[.,]\d+)?%?", full_en))
    ungrounded = sorted(article_nums - allowed_nums)

    return {
        "disclaimer": "本文為托福／雅思閱讀與寫作練習改寫（非原始新聞報導），請點擊下方原始新聞連結查證時事細節。",
        "targetWordsMatched": len(words) - len(missing),
        "targetWordsTotal": len(words),
        "missingWords": missing,
        "ungroundedNumbersFound": ungrounded,
    }


def update_archive(daily: dict) -> None:
    archive_path = DATA_DIR / "archive.json"
    archive = json.loads(archive_path.read_text(encoding="utf-8")) if archive_path.exists() else {"updatedAt": daily["date"], "entries": []}
    exams = sorted({tag for w in daily["words"] for tag in w.get("exam", [])})
    entry = {"date": daily["date"], "title": daily.get("title", "今日單字日報"), "count": len(daily["words"]), "exams": exams}
    entries = [e for e in archive.get("entries", []) if e.get("date") != daily["date"]]
    entries.insert(0, entry)
    archive["updatedAt"] = daily["date"]
    archive["entries"] = entries[:90]
    archive_path.write_text(json.dumps(archive, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


AUDIO_DIR = DATA_DIR / "audio"
TTS_VOICE = os.getenv("TTS_VOICE", "en-US-AndrewMultilingualNeural")
TTS_RATE = os.getenv("TTS_RATE", "-4%")


def generate_podcast_audio(data: dict, today: str) -> str:
    """Generate studio-quality neural MP3 for the daily article using free edge-tts."""
    paragraphs = data.get("article", {}).get("paragraphs", [])
    if not paragraphs:
        return ""
    title = (data.get("article", {}).get("title") or data.get("title") or "").strip()
    parts = [title] if title else []
    for p in paragraphs:
        en = (p.get("en") or "").strip()
        if en:
            parts.append(en)
    script_text = "\n\n".join(parts)
    if not script_text:
        return ""

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    dated_mp3 = AUDIO_DIR / f"{today}.mp3"
    latest_mp3 = AUDIO_DIR / "latest.mp3"

    try:
        import asyncio
        import edge_tts

        async def _synth():
            communicate = edge_tts.Communicate(script_text, TTS_VOICE, rate=TTS_RATE)
            await communicate.save(str(dated_mp3))

        asyncio.run(_synth())
        latest_mp3.write_bytes(dated_mp3.read_bytes())
        print(f"Generated podcast audio: {dated_mp3} ({dated_mp3.stat().st_size} bytes, voice={TTS_VOICE})")
        return f"data/audio/{today}.mp3"
    except Exception as e:
        print(f"WARN: edge-tts audio generation skipped: {e}")
        return ""


def main() -> None:
    tz = datetime.timezone(datetime.timedelta(hours=8))
    today = datetime.datetime.now(tz).strftime("%Y-%m-%d")
    DAILY_DIR.mkdir(parents=True, exist_ok=True)

    rss_items = fetch_rss_items()
    data = call_gemini(build_prompt(rss_items, today))
    report = verify_daily_payload(data, rss_items)

    # Retry once if ungrounded numbers appeared or too many words missed
    if report["ungroundedNumbersFound"] or len(report["missingWords"]) > 2:
        warn = (
            f"前一次草稿未通過自動查核：漏掉的單字 {report['missingWords']}，"
            f"出現無來源數字 {report['ungroundedNumbersFound']}。請修正並嚴格遵守規定。"
        )
        print("Retrying generation:", warn)
        data = call_gemini(build_prompt(rss_items, today, extra_warning=warn))
        report = verify_daily_payload(data, rss_items)

    # Always inject verified RSS source links directly from fetched feed
    data["date"] = today
    data["source"] = "主題改寫練習文（非原始新聞報導）"
    data["sources"] = [{"name": it["name"], "title": it["title"], "url": it["url"]} for it in rss_items[:4]]
    data["factCheck"] = report
    data["article"]["wordCount"] = len(" ".join(p.get("en", "") for p in data["article"]["paragraphs"]).split())

    audio_rel_url = generate_podcast_audio(data, today)
    if audio_rel_url:
        data["article"]["audioUrl"] = audio_rel_url

    daily_path = DAILY_DIR / f"{today}.json"
    daily_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (DATA_DIR / "latest.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    update_archive(data)
    print(f"Generated {daily_path} | words: {report['targetWordsMatched']}/{report['targetWordsTotal']} | ungrounded nums: {report['ungroundedNumbersFound']}")


if __name__ == "__main__":
    main()
