import json
import os
from datetime import datetime, timedelta, timezone
import feedparser
import requests
from google import genai
from google.genai import types

DATA_FILE = "data.json"
TAVILY_API_KEY = os.environ["TAVILY_API_KEY"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

SEARCH_QUERIES = [
    "quantum computer RSA-2048 Q-Day breakthrough",
    "fault-tolerant logical qubits error correction milestone",
    "Shor algorithm quantum cryptography record"
]

ARXIV_RSS = "http://export.arxiv.org/rss/quant-ph"


def fetch_tavily_news():
    articles = []
    for query in SEARCH_QUERIES:
        try:
            resp = requests.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": TAVILY_API_KEY,
                    "query": query,
                    "topic": "news",
                    "days": 1,
                    "max_results": 4
                },
                timeout=20
            )
            resp.raise_for_status()
            for r in resp.json().get("results", []):
                articles.append({
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "snippet": r.get("content", "")[:500]
                })
        except Exception as e:
            print(f"Tavily chyba pro '{query}': {e}")
    return articles


def fetch_arxiv_papers():
    papers = []
    try:
        feed = feedparser.parse(ARXIV_RSS)
        keywords = ("error correction", "logical qubit", "rsa", "shor", "fault-tolerant", "cryptograph")
        for entry in feed.entries[:40]:
            text = (entry.title + " " + entry.summary).lower()
            if any(k in text for k in keywords):
                papers.append({
                    "title": f"[arXiv] {entry.title}",
                    "url": entry.link,
                    "snippet": entry.summary[:400]
                })
    except Exception as e:
        print(f"arXiv chyba: {e}")
    return papers[:5]


def analyze_with_gemini(current_data, news_items):
    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = f"""
Jsi skeptický analytik kvantových technologií a kryptografie.
Tvým úkolem je vyhodnotit dnešní zprávy a rozhodnout, zda se přiblížil nebo oddálil tzv. Q-Day
(den, kdy kvantový počítač s korekcí chyb prakticky prolomí šifrování RSA-2048).

Aktuální odhad Q-Day: {current_data['target_date']}

Pravidla hodnocení:
1. Ignoruj PR hype, obecné články, investiční novinky bez technického průlomu a teoretické spekulace.
2. Pokud zprávy nepřinášejí zásadní ověřený pokrok ani překážku, nastav shift_days = 0.
3. Záporné číslo (např. -14) znamená PŘIBLÍŽENÍ Q-Day (průlom v logických qubitech, korekci chyb, Shorově algoritmu).
4. Kladné číslo (např. +14) znamená ODDÁLENÍ Q-Day (zásadní fyzikální překážka, stažení studie, zpoždění roadmapy).
5. Rozsah posunu: běžný potvrzený milník ±1 až ±15 dní, zásadní recenzovaný průlom max ±90 dní.
6. Piš stručně a věcně v češtině.

Dnešní nalezené zprávy:
{json.dumps(news_items, ensure_ascii=False, indent=2)}

Vrať POUZE validní JSON v tomto formátu:
{{
  "shift_days": 0,
  "summary": "Stručné shrnutí (1-2 věty), proč se odpočet posunul nebo zůstal beze změny.",
  "relevant_sources": [
    {{"title": "Název článku", "url": "https://..."}}
  ]
}}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2
        )
    )
    return json.loads(response.text)


def main():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    news = fetch_tavily_news() + fetch_arxiv_papers()
    now = datetime.now(timezone.utc)

    if not news:
        data["last_checked"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print("Žádné nové zprávy nenalezeny.")
        return

    result = analyze_with_gemini(data, news)

    # Bezpečnostní pojistka proti extrémním skokům
    shift = max(-90, min(90, int(result.get("shift_days", 0))))
    current_target = datetime.fromisoformat(data["target_date"].replace("Z", "+00:00"))
    new_target = current_target + timedelta(days=shift)

    data["last_checked"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    data["target_date"] = new_target.strftime("%Y-%m-%dT%H:%M:%SZ")
    data["last_shift_days"] = shift
    data["summary"] = result.get("summary", "Bez významných událostí.")
    data["sources"] = result.get("relevant_sources", [])[:5]

    # Zápis do historie (ukládá všechny posuny + nejnovější kontrolu)
    entry = {
        "date": now.strftime("%Y-%m-%d"),
        "shift_days": shift,
        "target_date": new_target.strftime("%Y-%m-%d"),
        "reason": data["summary"]
    }
    data.setdefault("history", []).insert(0, entry)
    data["history"] = data["history"][:30]

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Hotovo. Posun: {shift} dní. Nový cíl: {data['target_date']}")


if __name__ == "__main__":
    main()
