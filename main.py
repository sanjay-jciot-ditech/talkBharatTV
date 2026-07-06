
import os, sqlite3, hashlib, requests, feedparser
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

TOKEN=os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID=os.environ["TELEGRAM_CHAT_ID"]

FEEDS={
"Haryana":[
"https://hindi.news18.com/rss/haryana.xml",
"https://www.amarujala.com/haryana/rss.xml"],
"Punjab":[
"https://hindi.news18.com/rss/punjab.xml",
"https://www.jagran.com/punjab/rss.xml"],
"Himachal":[
"https://zeenews.india.com/rss/himachal-pradesh-news.xml",
"https://www.amarujala.com/himachal-pradesh/rss.xml"],
"Chandigarh":[
"https://hindi.news18.com/rss/chandigarh.xml",
"https://www.amarujala.com/chandigarh/rss.xml"]
}

session=requests.Session()
session.headers.update({"User-Agent":"TalkBharatTVBot/1.0"})
db=sqlite3.connect("news.db")
db.execute("""CREATE TABLE IF NOT EXISTS sent(
id TEXT PRIMARY KEY,
title TEXT,
link TEXT,
created TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")

def uid(t,l):
    return hashlib.sha256((t+l).encode()).hexdigest()

def already(h):
    return db.execute("SELECT 1 FROM sent WHERE id=?",(h,)).fetchone()

def mark(h,t,l):
    db.execute("INSERT OR IGNORE INTO sent(id,title,link) VALUES(?,?,?)",(h,t,l))
    db.commit()

def tg(region,title,link,source):
    emoji={"Haryana":"🟠","Punjab":"🟢","Himachal":"🔵","Chandigarh":"🟣"}
    txt=f"{emoji.get(region,'⚪')} *{region} NEWS*\n\n📰 {title}\n📡 {source}"
    requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        json={
            "chat_id":CHAT_ID,
            "text":txt,
            "parse_mode":"Markdown",
            "reply_markup":{
                "inline_keyboard":[[{"text":"Read Full News","url":link}]]
            }
        },
        timeout=20
    )

def fetch(region,urls):
    out=[]
    for u in urls:
        try:
            f=feedparser.parse(session.get(u,timeout=20).content)
            src=f.feed.get("title","RSS")
            for e in f.entries[:10]:
                h=uid(e.title,e.link)
                if already(h): continue
                out.append((region,e.title,e.link,src,h))
        except Exception:
            pass
    return out

def main():
    with ThreadPoolExecutor(max_workers=4) as ex:
        results=ex.map(lambda kv: fetch(*kv), FEEDS.items())
    for items in results:
        for region,title,link,src,h in items[:10]:
            tg(region,title,link,src)
            mark(h,title,link)
    print("Completed", datetime.now())

if __name__=="__main__":
    main()
