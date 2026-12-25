![Comment Gold cover](assets/cover.svg)

# Comment Gold

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/hiddendemand/comment-gold/blob/main/comment_gold.ipynb)

No terminal or local Python install needed. Paste a YouTube channel URL and press Play.

**Find what your audience is already asking to buy, straight from public YouTube comments.**

> Want the full launch plan for your niche? Browse the [Creator Monetization and Launch Teardown Directory](<!-- DIRECTORY_URL -->https://hidden-demand.apps.grok.bot<!-- /DIRECTORY_URL -->), get the weekly [Hidden Demand Brief newsletter](<!-- NEWSLETTER_URL -->https://hidden-demand.apps.grok.bot<!-- /NEWSLETTER_URL -->), or [book a free 15-minute launch breakdown](https://calendar.google.com/calendar/appointments/schedules/AcZssZ3mmcp7YI59vn_I1IBI0-l8vGUAgz9ebQXNVAjOY_mG45VMoBcjxVHnzrbHvWfW5m9gTG7wijfQ).

## What it does (in 60 seconds)

Your comment section is a list of people telling you what they want. Comment Gold reads the public comments on a YouTube video, or on the latest videos of a channel, and:

1. Pulls out **buying-intent signals**: recipe, template, guide, course or book requests, "where can I find", "please make a", "when does it come out", "link?", step-by-step questions and recurring struggles. Generic praise and spam are filtered out.
2. Groups those comments into **demand themes**.
3. Proposes **2 to 3 digital product ideas** matched to the exact comments, with the comment quoted as evidence.
4. Builds the offer the way Alex Hormozi teaches it: a **Value Equation** check, a **Grand Slam Offer stack** with bonuses and an honest guarantee, a **3-step Money Model ladder** (free attraction offer, core offer, monthly continuity), **3 hooks** to test, and a **lead nurture and Fast Cash** angle.
5. Shows **conservative, base and upside launch math**, clearly labeled as illustrative example math, not a promise.
6. Saves everything as a clean markdown report you can read, share or hand to an AI assistant.

## Is it safe and free? (trust checklist)

| Question | Answer |
| --- | --- |
| Does it need API keys? | No. It reads public comments with the free, open-source yt-dlp tool. |
| Does it need passwords or logins? | No. It never asks for a YouTube, Google or any other login. |
| Does it cost money? | No. It is free and open source under the MIT License. There is no paywall and no upsell inside the tool. |
| Does it post, comment or message anyone? | No. It only reads public comments and writes a report file on your computer. |
| What does it install? | Python 3 (already on most Macs) and yt-dlp. You can read every line of `comment_gold.py`. |

## Quick start (3 steps)

### Option A: let your AI assistant run it (Claude Code, Grok Bot, Cursor, Codex)

1. Download this repo (green **Code** button, then **Download ZIP**) and unzip it.
2. Tell your assistant: *"Read SKILL.md in the comment-gold-skill folder and run a Comment Gold audit on this YouTube link: <paste link>"*.
3. Read the report it saves, and check the quoted comments yourself before acting on them.

### Option B: one terminal command

1. Install the one dependency:
   ```bash
   pip install -r requirements.txt
   ```
2. Run it on a video or channel:
   ```bash
   python3 comment_gold.py "https://www.youtube.com/watch?v=VIDEO_ID" --max-comments 150 --out report.md
   ```
   For a channel, paste the channel link and it scans the latest videos:
   ```bash
   python3 comment_gold.py "https://www.youtube.com/@CHANNEL" --videos 5 --max-comments 150 --out report.md
   ```
3. Open `report.md`.

Optional: add `--subs 50000` if you want the launch math based on a specific subscriber count. Without it, the tool uses the public subscriber count from YouTube when available.

## Example output (from a real smoke test)

Tested on the public video "Country Kitchen Use It Up Part 2" from the channel A Country Life (55,200 subscribers). 45 comments scanned, 4 buying-intent signals found, exit code 0. Full report: [examples/sample-report.md](examples/sample-report.md).

```text
| Comments scanned | 45 |
| Buying-intent signals | 4 (9% of scanned comments) |

| # | Likes | Signal type | Comment |
| 1 | 0 | request, asks for a product type, could not find it, asks for link | "Jennifer if you can find the recipe for the chicken broth would you post the link…I looked and cannot find it" |
| 2 | 0 | asks for a product type, could not find it | "Yumm nachos! It reminds me of the queso fundido you use to make a couple years ago. I have searched your channel and can't find the recipe. ..." |
| 3 | 0 | asks for a product type, where is it | "Hiii Jennifer … I would like to make your salsa recipe… is it in one of your videos ❓" |
| 4 | 1 | request | "Jennifer will you do a ceranberry q/A soon and a once a month grocery haul or do you do the end of each month" |

### Concept 1: The Complete Requested Collection
- Matched demand theme: Recipes, resources and 'where is it' requests (3 signals)
- Suggested test price: $27 (a starting point to test, not a rule)

| Scenario | Conversion assumption | Buyers | Gross revenue |
| Conservative | 0.5% | 276 | $7,452 |
| Base | 1.0% | 552 | $14,904 |
| Upside | 2.0% | 1,104 | $29,808 |
Disclaimer: Illustrative example math before platform fees and expenses, not a promise of results.
```

## How to read the report honestly

- The quoted comments are real public comments. Everything else (offer ideas, prices, hooks, math) is a suggestion to test.
- Keyword scoring is a helpful first pass, not perfect. Skim the quotes and ignore any that do not really show buying intent.
- Launch math uses planning assumptions (0.5%, 1% and 2% of subscribers buy). They are not measured benchmarks for any channel.
- No results are promised. Validate with a free resource or waitlist before building a full product.

## Files in this repo

| File | What it is |
| --- | --- |
| `comment_gold.py` | The tool itself |
| `comment_gold.ipynb` | The same tool as a 1-click Google Colab notebook |
| `SKILL.md` | Instructions for AI assistants |
| `links.json` | The three links used in the report footer |
| `requirements.txt` | The one dependency (yt-dlp) |
| `examples/sample-report.md` | A real sample report |
| `LICENSE` | MIT License |

## For maintainers: updating the links

Edit `links.json`, then run `python3 comment_gold.py --sync-links`. That updates the directory and newsletter links in this README and in SKILL.md, and every future report uses the new links.

## License

MIT License. Copyright (c) 2026 Richard Albury. See [LICENSE](LICENSE).

---

**Next step:** See how other niches turn comment demand into launches in the [Creator Monetization and Launch Teardown Directory](<!-- DIRECTORY_URL -->https://hidden-demand.apps.grok.bot<!-- /DIRECTORY_URL -->), follow along with the weekly [Hidden Demand Brief newsletter](<!-- NEWSLETTER_URL -->https://hidden-demand.apps.grok.bot<!-- /NEWSLETTER_URL -->), or [book a free 15-minute launch breakdown](https://calendar.google.com/calendar/appointments/schedules/AcZssZ3mmcp7YI59vn_I1IBI0-l8vGUAgz9ebQXNVAjOY_mG45VMoBcjxVHnzrbHvWfW5m9gTG7wijfQ).
