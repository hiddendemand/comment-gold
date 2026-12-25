#!/usr/bin/env python3
"""Comment Gold: find what an audience is already asking to buy.

Reads public YouTube comments (no API key, no login), scores buying-intent
signals, clusters demand themes, proposes digital offers built with the
Hormozi frameworks, and writes a markdown audit.

Usage:
  python3 comment_gold.py <youtube_video_or_channel_url> [--max-comments 150]
                          [--subs 50000] [--videos 5] [--out report.md]
  python3 comment_gold.py --sync-links
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
LINKS_FILE = os.path.join(HERE, "links.json")

# Funnel links. The one place to change them is links.json (next to this file).
DEFAULT_LINKS = {
    "creator_directory_url": "https://hidden-demand.apps.grok.bot",
    "newsletter_url": "https://hidden-demand.apps.grok.bot",
    "booking_url": "https://calendar.google.com/calendar/appointments/schedules/AcZssZ3mmcp7YI59vn_I1IBI0-l8vGUAgz9ebQXNVAjOY_mG45VMoBcjxVHnzrbHvWfW5m9gTG7wijfQ",
}


def load_links():
    links = dict(DEFAULT_LINKS)
    try:
        with open(LINKS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        for k in DEFAULT_LINKS:
            if data.get(k):
                links[k] = data[k]
    except (OSError, ValueError):
        pass
    return links


def sync_links():
    """Copy the URLs from links.json into README.md and SKILL.md."""
    links = load_links()
    changed = []
    for name in ("README.md", "SKILL.md"):
        path = os.path.join(HERE, name)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            text = f.read()
        new = re.sub(r"(<!--\s*DIRECTORY_URL\s*-->)[^<]*(<!--\s*/DIRECTORY_URL\s*-->)",
                     lambda m: m.group(1) + links["creator_directory_url"] + m.group(2), text)
        new = re.sub(r"(<!--\s*NEWSLETTER_URL\s*-->)[^<]*(<!--\s*/NEWSLETTER_URL\s*-->)",
                     lambda m: m.group(1) + links["newsletter_url"] + m.group(2), new)
        if new != text:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new)
            changed.append(name)
    print("Links synced into: " + (", ".join(changed) if changed else "nothing (already up to date)"))
    for k, v in links.items():
        print("  " + k + ": " + v)
    return 0


def find_ytdlp():
    for cand in (shutil.which("yt-dlp"), os.path.expanduser("~/.local/bin/yt-dlp")):
        if cand and os.path.exists(cand):
            return cand
    return None


def run_ytdlp(args, timeout=240):
    exe = find_ytdlp()
    if not exe:
        raise RuntimeError("yt-dlp is not installed. Install it with: pip install yt-dlp")
    proc = subprocess.run([exe] + args, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0 and not proc.stdout.strip():
        err = proc.stderr.strip().splitlines()
        raise RuntimeError("yt-dlp failed: " + (err[-1] if err else "unknown error"))
    return proc.stdout


VIDEO_RE = re.compile(r"(?:v=|youtu\.be/|/shorts/|/live/|/embed/)([A-Za-z0-9_-]{11})")


def is_video_url(url):
    return bool(VIDEO_RE.search(url)) or bool(re.fullmatch(r"[A-Za-z0-9_-]{11}", url.strip()))


def fetch_video(url, max_comments):
    out = run_ytdlp([
        "--skip-download", "--write-comments", "--dump-single-json", "--no-warnings",
        "--extractor-args", "youtube:max_comments=%d,all,0;comment_sort=top" % max_comments,
        url,
    ])
    if not out.strip():
        raise RuntimeError("could not read that video. Check the URL and make sure the video is public.")
    data = json.loads(out)
    if not isinstance(data, dict):
        raise RuntimeError("could not read that video. Check the URL and make sure the video is public.")
    return data


def list_channel_videos(url, n):
    base = url.rstrip("/")
    if not re.search(r"/(videos|streams|shorts)$", base):
        base = base + "/videos"
    out = run_ytdlp(["--flat-playlist", "--playlist-end", str(n), "--dump-single-json",
                     "--no-warnings", base])
    data = json.loads(out)
    vids = []
    for e in data.get("entries") or []:
        if e.get("id"):
            vids.append((e["id"], e.get("title") or e["id"]))
    return data.get("channel") or data.get("title") or "", vids


# Buying-intent scoring: (regex, weight, label)
INTENT_PATTERNS = [
    (r"\b(i would|i'?d|i will|i'll|we would|we'?d)\s+(gladly\s+|totally\s+|definitely\s+)?(pay|buy|purchase)\b", 4, "would pay or buy"),
    (r"\btake my money\b|\bshut up and take\b", 4, "take my money"),
    (r"\bwhere (can|do|could) (i|we)\s+(buy|get|find|order|purchase)\b", 4, "where to buy"),
    (r"\b(is|are) (it|they|this|that|these) (for sale|available)\b|\bdo you sell\b|\bcan i (buy|order|purchase)\b", 4, "asks to buy"),
    (r"\bpre[- ]?order", 3, "pre-order"),
    (r"\bwhen (does|will|is|are)\b.{0,60}\b(come out|coming out|release|available|out)\b", 3, "waiting for release"),
    (r"\b(anxiously|eagerly)\s+(waiting|awaiting)\b|\b(can'?t|cannot) wait\b.{0,40}\b(for|book|cookbook|course|release|next|new)\b|\bwaiting for\s+(the\s+|your\s+|a\s+)?(new\s+|next\s+)?(book|cookbook|course|release|part|video series|launch)\b", 3, "waiting for release"),
    (r"\bplease (make|do|share|post|show|teach|film|record|consider)\b", 3, "please make"),
    (r"\b(can|could|would|will) you (please )?(make|do|share|post|show|teach|film|record|put|consider)\b", 3, "request"),
    (r"\b(i|we) would (love|like) (to see|to have|to learn|you to|if you)\b|\b(i'?d|i would) love (to see|to have|to learn)\b|\b(i|we) would (love|like) (a|an)\s+(\w+\s+){0,2}(video|recipe|tutorial|class|course|book|guide|pattern|template|haul|q&a|series)\b", 3, "would love"),
    (r"\b(recipe|template|tutorial|guide|course|class|workshop|ebook|e-book|cookbook|planner|printable|pdf|download|meal plan|checklist)\b", 2, "asks for a product type"),
    (r"\bstep[- ]by[- ]step\b", 2, "step by step"),
    (r"\bhow (do|can|would|should) (i|we|you)\b|\bhow to\b", 2, "how do I"),
    (r"\b(can'?t|cannot|couldn'?t|could not) find\b|\b(i|i've|i have) (looked|searched)\b", 3, "could not find it"),
    (r"\b(post|share|send|give) (me |us )?(the )?link\b|\blink\s*\?|\blink please\b|\bthe link\b", 3, "asks for link"),
    (r"\bis (it|that|this) (in|on) (one of )?your\b", 2, "where is it"),
    (r"\bdo you have (a|an|any)\b|\bis there (a|an)\b", 2, "do you have"),
    (r"\bwhat (do|did) you use\b|\bwhich (one|brand)\b|\bwhat brand\b|\bwhere (did|do) you get\b", 2, "what do you use"),
    (r"\b(struggl|confus|frustrat|overwhelm|hard time|having trouble|can'?t seem)\w*", 2, "pain point"),
    (r"\bany (tips|advice|suggestions)\b|\bhelp me\b", 2, "asks for help"),
    (r"\bfor beginners?\b|\bas a beginner\b", 1, "beginner"),
]
INTENT_PATTERNS = [(re.compile(p, re.I), w, l) for p, w, l in INTENT_PATTERNS]

SPAM_PATTERNS = re.compile(
    r"(subscribe to my|check out my channel|visit my channel|whatsapp|telegram|"
    r"earn money|make money online|crypto|bitcoin|forex|investment opportunity|"
    r"i can help you (get|grow)|dm me on|inbox me)", re.I)


def clean(text):
    return re.sub(r"\s+", " ", (text or "").replace("\u2014", ", ").replace("\u2013", "-")).strip()


REQUEST_CUES = re.compile(
    r"\?|\bplease\b|\b(can|could|would|will) you\b|\bwhere (can|do|could|is|are)\b|"
    r"\bis (it|that|this|there)\b|\bdo you\b|\bi would (love|like) (to see|you to)\b|\blink\b|"
    r"\b(can'?t|cannot|couldn'?t) find\b|\blooking for\b", re.I)
WEAK_LABELS = {"asks for a product type", "how do I", "beginner", "pain point", "step by step"}


def score_comment(text):
    t = clean(text)
    if not t or len(t) < 4:
        return 0, []
    if SPAM_PATTERNS.search(t):
        return 0, []
    labels, score = [], 0
    for rx, w, label in INTENT_PATTERNS:
        if rx.search(t):
            score += w
            if label not in labels:
                labels.append(label)
    # Weak phrases (a bare "recipe", "how do I", "beginner") only count when the comment
    # is actually asking for something: a question or a request cue.
    if labels and all(l in WEAK_LABELS for l in labels) and not REQUEST_CUES.search(t):
        return 0, []
    if "?" in t and score > 0:
        score += 1
    return score, labels


THEMES = [
    {
        "key": "recipes_resources",
        "name": "Recipes, resources and 'where is it' requests",
        "match": re.compile(r"\b(recipe|recipes|cookbook|pattern|printable|pdf|link|download|find|ingredient|ingredients)\b", re.I),
        "attraction": "Free Quick-Win Starter Pack: the 3 most-requested items from the comments, one printable page each",
        "core_name": "The Complete Requested Collection",
        "core_format": "Downloadable PDF bundle (recipes, patterns or resources) organized by the exact requests in the comments",
        "core_price": 27,
    },
    {
        "key": "live_learning",
        "name": "Live sessions, classes and Q&A requests",
        "match": re.compile(r"\b(class|classes|workshop|live|q ?& ?a|q/a|course|lesson|lessons|webinar|zoom)\b", re.I),
        "attraction": "Free live Q&A or mini class answering the top 5 audience questions, with the replay sent to everyone who signs up",
        "core_name": "Live Learn-It-With-Me Series",
        "core_format": "Small-group live class series (3 to 4 sessions) with replays and a resource pack",
        "core_price": 67,
    },
    {
        "key": "upcoming_release",
        "name": "Waiting for the next release",
        "match": re.compile(r"\b(when (does|will|is)|come out|coming out|release|next book|new book|pre[- ]?order|waiting|part 2|next one)\b", re.I),
        "attraction": "Free first-look preview of the upcoming release for newsletter subscribers",
        "core_name": "Founding Pre-Order",
        "core_format": "Pre-order of the next release with a founding-buyer bonus, opened only once a date is set",
        "core_price": 35,
    },
    {
        "key": "tools_products",
        "name": "Tools, gear and product questions",
        "match": re.compile(r"\b(what (do|did) you use|which (one|brand)|brand|where (did|do) you get|buy|purchase|equipment|tools?|camera|machine|supplies)\b", re.I),
        "attraction": "Free 'Exactly What I Use' gear and supplies list",
        "core_name": "The Setup and Supplies Guide",
        "core_format": "Buyer guide plus templates or presets, with honest affiliate links where relevant",
        "core_price": 19,
    },
    {
        "key": "pain_points",
        "name": "Struggles and pain points",
        "match": re.compile(r"\b(struggl\w*|confus\w*|frustrat\w*|overwhelm\w*|hard time|trouble|problem|issue|fail\w*|mistake)\b", re.I),
        "attraction": "Free 'Fix It Fast' troubleshooting guide for the most common struggle in the comments",
        "core_name": "The Problem-Solver Playbook",
        "core_format": "Short guide or mini course that fixes the top recurring struggle, with examples",
        "core_price": 37,
    },
    {
        "key": "how_to",
        "name": "How-to and step-by-step questions",
        "match": re.compile(r"\b(how (do|can|to|would|should)|step[- ]by[- ]step|tutorial|learn|beginner|tips|explain|show us|teach)\b", re.I),
        "attraction": "Free Step-by-Step Checklist that answers the single most common how-to question in the comments",
        "core_name": "The Step-by-Step Method",
        "core_format": "Short video course or workshop replay plus a printable workbook, one lesson per recurring question",
        "core_price": 47,
    },
]


def assign_themes(signals):
    buckets = defaultdict(list)
    for s in signals:
        placed = False
        for th in THEMES:
            if th["match"].search(s["text"]):
                buckets[th["key"]].append(s)
                placed = True
                break
        if not placed:
            buckets["other"].append(s)
    return sorted(buckets.items(), key=lambda kv: (sum(x["score"] for x in kv[1]), len(kv[1])), reverse=True)


STOP = set("""a an the and or but if of to in on at for with from by is are was were be been being it its it's this that these those
i me my we our you your he she they them their his her as so just do does did have has had not no yes can could would should will
what when where which who why how all any some more most very really also too than then there here about into up out over again
like love loved thank thanks new because christmas family hi hello hey soon channel would would you please also btw
jennifer jen guys thing things something anything way ways time times years year day days
use used using know going go want wants need needs see saw look looked looking find found post posted share shared im i'm ive i've dont don't cant can't get got make made one video videos your you're""".split())


def top_terms(signals, n=8):
    c = Counter()
    for s in signals:
        for w in re.findall(r"[a-zA-Z][a-zA-Z'\-]{2,}", s["text"].lower()):
            if w not in STOP:
                c[w] += 1
    return [w for w, _ in c.most_common(n)]


SCENARIOS = [
    ("conservative", 0.005, "0.5% of subscribers buy. Assumes a quiet launch to a list that is still small."),
    ("base", 0.01, "1% of subscribers buy. Assumes a warm launch announced in videos, email and pinned comments."),
    ("upside", 0.02, "2% of subscribers buy. Assumes strong comment demand, a pre-launch waitlist and a deadline."),
]


def launch_math(subs, price):
    rows = []
    for name, rate, why in SCENARIOS:
        buyers = int(math.floor(subs * rate))
        rows.append({"scenario": name, "rate": rate, "buyers": buyers, "gross": buyers * price, "why": why})
    return rows


def md_quote(text, limit=240):
    t = clean(text)
    if len(t) > limit:
        t = t[:limit].rsplit(" ", 1)[0] + "..."
    return t.replace("|", "/")


def cta_block(links):
    return "\n".join([
        "---",
        "",
        "### Want the full launch plan?",
        "",
        "- Browse niche teardowns in the Creator Monetization and Launch Teardown Directory: " + links["creator_directory_url"],
        "- Get the weekly Hidden Demand Brief newsletter: " + links["newsletter_url"],
        "- Book a free 15-minute launch breakdown: " + links["booking_url"],
        "",
    ])


def build_offers(ranked):
    theme_by_key = {t["key"]: t for t in THEMES}
    chosen = []
    for key, items in ranked:
        if key == "other" or not items:
            continue
        chosen.append((theme_by_key[key], items))
        if len(chosen) == 3:
            break
    if not chosen:
        chosen = [(theme_by_key["how_to"], [])]
    return chosen


def plural(n):
    return "" if n == 1 else "s"


def report(meta, comments, signals, ranked, subs, subs_source, links, source_url):
    L = []
    channel = clean(meta.get("channel") or meta.get("uploader") or "Unknown channel")
    n_total = len(comments)
    n_sig = len(signals)
    pct = (100.0 * n_sig / n_total) if n_total else 0.0
    terms = top_terms(signals)

    L += ["# Comment Gold Audit: " + channel, ""]
    L += ["Source: " + source_url + "  ",
          "Generated: " + datetime.now().strftime("%Y-%m-%d %H:%M") + " (local time)  ",
          "Method: public YouTube comments pulled with yt-dlp. No API key, no login.", ""]
    if meta.get("videos"):
        L += ["Videos scanned:"] + ["- " + clean(v) for v in meta["videos"]] + [""]
    elif meta.get("title"):
        L += ["Video: " + clean(meta["title"]), ""]

    L += ["## 1. Snapshot", "",
          "| Metric | Value |", "| --- | --- |",
          "| Channel | " + channel + " |",
          ("| Subscribers | {:,} ({}) |".format(subs, subs_source) if subs else "| Subscribers | unknown (pass --subs) |"),
          "| Comments scanned | %d |" % n_total,
          "| Buying-intent signals | %d (%d%% of scanned comments) |" % (n_sig, round(pct)),
          "| Most repeated words in signals | " + (", ".join(terms) if terms else "none") + " |", ""]

    L += ["## 2. Buying-intent signals (real comments, quoted)", ""]
    if signals:
        L += ["| # | Likes | Signal type | Comment |", "| --- | --- | --- | --- |"]
        for i, s in enumerate(signals[:20], 1):
            L.append("| %d | %d | %s | \"%s\" |" % (i, s["likes"], ", ".join(s["labels"]), md_quote(s["text"])))
        L.append("")
    else:
        L += ["No clear buying-intent comments were found in this sample. Try a video with more comments, "
              "raise --max-comments, or scan the channel instead of one video.", ""]

    L += ["## 3. Demand themes", ""]
    theme_by_key = {t["key"]: t for t in THEMES}
    any_theme = False
    for key, items in ranked:
        if not items:
            continue
        any_theme = True
        name = theme_by_key[key]["name"] if key in theme_by_key else "Other questions and requests"
        L.append("### %s (%d comment%s)" % (name, len(items), plural(len(items))))
        for s in items[:4]:
            L.append("- \"" + md_quote(s["text"], 200) + "\"")
        L.append("")
    if not any_theme:
        L += ["No themes to cluster yet.", ""]

    chosen = build_offers(ranked)
    top_theme, top_items = chosen[0]
    price = top_theme["core_price"]
    theme_terms = top_terms(top_items, 3) if top_items else terms[:3]
    subject = ", ".join(theme_terms) if theme_terms else "the most requested topic"

    L += ["## 4. Offer concepts matched to the comments", ""]
    for i, (th, items) in enumerate(chosen, 1):
        L += ["### Concept %d: %s" % (i, th["core_name"]),
              "- Matched demand theme: %s (%d signal%s)" % (th["name"], len(items), plural(len(items))),
              "- Format: " + th["core_format"],
              "- Suggested test price: $%d (a starting point to test, not a rule)" % th["core_price"],
              "- Free attraction offer (lead magnet): " + th["attraction"]]
        if items:
            L.append("- Evidence: \"" + md_quote(items[0]["text"], 200) + "\"")
        L.append("")

    L += ["## 5. Value Equation check (top concept)", "",
          "Value = (Dream Outcome x Perceived Likelihood) / (Time Delay x Effort and Sacrifice). "
          "Raise the top, shrink the bottom. ($100M Offers, Ch. 6 The Value Equation)", "",
          "| Driver | How to raise or shrink it for this audience |", "| --- | --- |",
          "| Dream Outcome (increase) | Name the result in the audience's own words, starting from what they asked about: " + subject + ". |",
          "| Perceived Likelihood (increase) | Show the creator doing it on camera, turn the real audience questions into the table of contents, and add an honest guarantee. |",
          "| Time Delay (decrease) | Deliver a first win in the free starter resource right away, and give a clear 'start here' order. |",
          "| Effort and Sacrifice (decrease) | Templates, checklists, printables and short lessons so buyers do less guessing. |", ""]

    L += ["## 6. Grand Slam Offer stack (top concept)", "",
          "**Core deliverable:** " + top_theme["core_name"] + ". " + top_theme["core_format"] + ".", "",
          "**Bonuses (high value to the buyer, low cost to make):**",
          "1. Quick-Start Checklist: a one-page 'do this first' sheet built from the top questions.",
          "2. Answers to the Top Audience Questions: short written or video answers to the exact comments above.",
          "3. Printable or Template Pack: ready-to-use versions so buyers skip setup.", "",
          "Give bonuses a benefit-driven name and say how each one relates to the buyer's problem. "
          "Add bonuses instead of discounting the core offer. ($100M Offers, Ch. 14 Bonuses)", "",
          "**Guarantee (honest and realistic):** \"Love-It-Or-Refund Guarantee: if you go through it and do not find it useful, "
          "email within 30 days for a full refund.\" This is an unconditional satisfaction guarantee. It promises a fair refund, "
          "not a result. ($100M Offers, Ch. 15 Guarantees)", ""]

    L += ["## 7. Three-step Money Model ladder", "",
          "| Step | Offer | Job |", "| --- | --- | --- |",
          "| 1. Attraction offer | " + top_theme["attraction"] + " | Turns viewers into email subscribers and buyers. ($100M Money Models, Section II Attraction Offers) |",
          "| 2. Core offer | " + top_theme["core_name"] + " at about $%d | The main product built from the top demand theme. |" % price,
          "| 3. Continuity upsell | Monthly membership or community (for example $9 to $19 per month) with new resources, live Q&A and member-only bonuses | Keeps buyers paying and builds recurring revenue. ($100M Money Models, Section V Continuity Offers, Continuity Bonus Offers) |", "",
          "A Money Model is a sequence of offers: attraction offers turn strangers into customers, upsells get people to spend more, "
          "and continuity offers keep people buying. ($100M Money Models, Section I, The Four Types of Offers That Make Money Models)", ""]

    first_term = theme_terms[0] if theme_terms else "it"
    L += ["## 8. Top 3 hooks to test", "",
          "Good hooks contain a call out and an implication of value. ($100M Hooks Playbook, Hook Checklist, PDF p. 24)", "",
          "1. Label hook: \"%s viewers, I have something for you: the %s answers you keep asking for.\" (Labels, $100M Hooks Playbook, PDF p. 6)" % (channel, subject),
          "2. Question hook: \"Ever looked for %s and could not find it? Here is the simple version.\" (Questions, $100M Hooks Playbook, PDF p. 6)" % first_term,
          "3. Conditional hook: \"If you have ever wanted %s, this shows you the step-by-step way to get it.\" (Conditionals, $100M Hooks Playbook, PDF p. 6)" % subject, ""]
    if signals:
        L += ["Tip: the strongest hook often uses the audience's own words. One real comment here: \"" + md_quote(signals[0]["text"], 140) + "\"", ""]

    L += ["## 9. Lead nurture and Fast Cash angle", "",
          "- Lead magnet first: a lead magnet is a complete solution to a narrow problem, and once solved it reveals the next problem the core offer solves. Use: " + top_theme["attraction"] + ". ($100M Leads, Engage Your Leads: Offers and Lead Magnets)",
          "- Speed: reply fast to every buyer or subscriber question, because leads cool off when they wait. ($100M Lead Nurture Playbook, Pillar II: Speed, PDF p. 19)",
          "- Personalization: reference the person's own question or comment when you follow up. ($100M Lead Nurture Playbook, Pillar III: Personalization, PDF p. 25)",
          "- Volume: follow up more than once across the launch window instead of sending one announcement. ($100M Lead Nurture Playbook, Pillar IV: Volume, PDF p. 33)",
          "- Fast Cash: once there are buyers, a limited, higher-touch offer (for example a small-group live session or personal review) can go to the warmest buyers and engaged subscribers for 7 days or less, only if the creator can truly deliver it. ($100M Fast Cash Playbook, Fast Cash Plays and The Fast Cash Playbook, PDF pp. 6 to 9)", ""]

    L += ["## 10. Illustrative launch math", ""]
    if subs:
        L += ["Assumed audience: {:,} subscribers ({}). Price used: ${} (suggested test price for the top concept).".format(subs, subs_source, price), "",
              "| Scenario | Conversion assumption | Buyers | Gross revenue | Why this number |", "| --- | --- | --- | --- | --- |"]
        for r in launch_math(subs, price):
            L.append("| %s | %.1f%% | %s | $%s | %s |" % (r["scenario"].capitalize(), r["rate"] * 100,
                                                        format(r["buyers"], ","), format(r["gross"], ","), r["why"]))
        L.append("")
    else:
        L += ["Subscriber count unknown. Re-run with --subs to see the math.", ""]
    L += ["Disclaimer: Illustrative example math before platform fees and expenses, not a promise of results. "
          "Conversion rates are planning assumptions, not measured benchmarks for this channel.", ""]

    L += ["## 11. First 7-day validation play", "",
          "1. Day 1: Pin a comment or post asking the audience which of the top themes they want solved first.",
          "2. Day 2: Offer the free attraction resource to anyone who replies or joins the email list.",
          "3. Day 3 to 5: Share one helpful answer from the audit in a video, post or email, and link the free resource.",
          "4. Day 6: Open a waitlist or pre-order for the core offer with a clear deadline.",
          "5. Day 7: Count sign-ups, replies and pre-orders. Build the full product only if real people raise their hands.", ""]

    L += [cta_block(links)]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="Find buying-intent signals in public YouTube comments.")
    ap.add_argument("url", nargs="?", help="YouTube video or channel URL")
    ap.add_argument("--max-comments", type=int, default=150, help="Max comments to scan (default 150)")
    ap.add_argument("--subs", type=int, default=None, help="Subscriber count for the launch math")
    ap.add_argument("--videos", type=int, default=5, help="For channel URLs, how many recent videos to scan (default 5)")
    ap.add_argument("--out", default=None, help="Write the markdown report to this file")
    ap.add_argument("--json", dest="json_out", default=None, help="Also write raw scored data to this JSON file")
    ap.add_argument("--sync-links", action="store_true", help="Copy URLs from links.json into README.md and SKILL.md")
    args = ap.parse_args()

    if args.sync_links:
        return sync_links()
    if not args.url:
        ap.print_help()
        return 2

    links = load_links()
    comments = []
    meta = {"videos": []}
    subs = args.subs
    subs_source = "given with --subs" if args.subs else ""
    try:
        if is_video_url(args.url):
            data = fetch_video(args.url, args.max_comments)
            meta.update(title=data.get("title"), channel=data.get("channel") or data.get("uploader"))
            if subs is None and data.get("channel_follower_count"):
                subs, subs_source = int(data["channel_follower_count"]), "from YouTube"
            comments = data.get("comments") or []
        else:
            channel, vids = list_channel_videos(args.url, args.videos)
            meta["channel"] = channel
            if not vids:
                print("No public videos found for that channel URL.", file=sys.stderr)
                return 1
            per = max(20, math.ceil(args.max_comments / len(vids)))
            for vid, vtitle in vids:
                try:
                    data = fetch_video("https://www.youtube.com/watch?v=" + vid, per)
                except Exception as e:
                    print("Skipped %s: %s" % (vid, e), file=sys.stderr)
                    continue
                meta["videos"].append(vtitle)
                if subs is None and data.get("channel_follower_count"):
                    subs, subs_source = int(data["channel_follower_count"]), "from YouTube"
                if not meta.get("channel"):
                    meta["channel"] = data.get("channel")
                for c in data.get("comments") or []:
                    c["_video"] = vtitle
                comments.extend(data.get("comments") or [])
            comments = comments[: args.max_comments]
    except Exception as e:
        print("Error: %s" % e, file=sys.stderr)
        return 1

    seen, uniq = set(), []
    for c in comments:
        key = c.get("id") or (c.get("text"), c.get("author"))
        if key in seen:
            continue
        seen.add(key)
        uniq.append(c)
    comments = uniq

    signals = []
    for c in comments:
        text = clean(c.get("text"))
        score, labels = score_comment(text)
        if score >= 2:
            signals.append({"text": text, "score": score, "labels": labels,
                            "likes": int(c.get("like_count") or 0), "video": c.get("_video", "")})
    signals.sort(key=lambda s: (s["score"], s["likes"]), reverse=True)
    ranked = assign_themes(signals)

    md = report(meta, comments, signals, ranked, subs, subs_source, links, args.url)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(md)
        print("Report saved: " + args.out)
    else:
        print(md)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump({"comments_scanned": len(comments), "signals": signals,
                       "themes": {k: len(v) for k, v in ranked}}, f, indent=2, ensure_ascii=False)

    print("Comments scanned: %d | Buying-intent signals: %d" % (len(comments), len(signals)), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
