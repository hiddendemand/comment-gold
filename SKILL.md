---
name: comment-gold
description: Audit public YouTube comments on a video or channel to find buying-intent signals, cluster demand themes, and build a Hormozi-grade offer breakdown (Value Equation, Grand Slam Offer stack, Money Model ladder, hooks, lead nurture, illustrative launch math). Use when a creator or growth operator asks what their audience wants to buy, wants product ideas from comments, or wants a creator monetization audit. Read-only. Never posts, comments or messages anyone.
---

# Comment Gold skill

Find what an audience is already asking to buy, then turn it into an honest offer breakdown.

## Rules

- Read only. Never post comments, send messages, or contact the creator.
- Never invent comments, quotes, subscriber counts, results or testimonials. Only quote what the script actually pulled.
- Present all revenue math as illustrative example math, never as a promise.
- No em dashes in anything you write. Use commas, periods or parentheses.
- If comments are disabled, private or unavailable, say so plainly and suggest another public video from the same channel.

## Steps

1. **Install the one dependency** (skip if `yt-dlp` already runs):
   ```bash
   pip install -r requirements.txt
   ```
2. **Run the audit** on the video or channel URL the user gave you:
   ```bash
   python3 comment_gold.py "<youtube_video_or_channel_url>" --max-comments 150 --out report.md
   ```
   - Channel URLs scan the latest videos (`--videos 5` by default).
   - Add `--subs <number>` only if the user gives a subscriber count or YouTube does not show one.
   - Add `--json data.json` if you want the scored comments as data.
3. **Check the output.** Confirm the command exited with code 0 and `report.md` exists. Read the snapshot: comments scanned and buying-intent signals found.
4. **Review the signals by hand.** Read every quoted comment in section 2. Mark any quote that is really praise, a story or off-topic. Mention in your summary how many quotes you kept.
5. **Interpret the demand clusters** (section 3):
   - Name the top theme in the audience's own words.
   - Note how many comments support it. A theme with 1 comment is a hint, not proof. Say so.
   - If there are fewer than 3 signals, recommend scanning more videos (`--videos 8 --max-comments 300`) before drawing conclusions.
6. **Shape the offer with the Hormozi frameworks** (sections 5 to 9). Keep or improve the script's draft, but stay honest:
   - **Value Equation** ($100M Offers, Ch. 6): raise the Dream Outcome and Perceived Likelihood, shrink Time Delay and Effort and Sacrifice. Tie each driver to something the comments actually asked for.
   - **Grand Slam Offer stack** ($100M Offers, Ch. 10 Trim and Stack; Ch. 14 Bonuses): one core deliverable plus 2 to 3 bonuses that are valuable to the buyer and cheap to make. Give each bonus a benefit-driven name. Add bonuses instead of discounting.
   - **Guarantee** ($100M Offers, Ch. 15): use an honest guarantee the creator can keep, such as a 30-day refund if the buyer does not find it useful. Never guarantee income or results.
   - **Money Model ladder** ($100M Money Models, Sections I, II and V): attraction offer (free lead magnet that solves one narrow problem), core offer, continuity upsell (monthly membership or community). Add a downsell only if it fits.
   - **Top 3 hooks** ($100M Hooks Playbook, pp. 6 and 24): each hook needs a call out and an implication of value. Prefer label, question and conditional formats. Use the audience's own words where possible.
   - **Lead nurture and Fast Cash** ($100M Leads, Lead Magnets; $100M Lead Nurture Playbook, pp. 19, 25, 33; $100M Fast Cash Playbook, pp. 6 to 9): lead magnet first, fast replies, personalized follow-up, more than one follow-up, and a limited higher-touch offer to warm buyers only if the creator can deliver it.
7. **Check the launch math** (section 10):
   - Conservative 0.5%, base 1%, upside 2% of subscribers, times the suggested test price.
   - Keep the disclaimer: "Illustrative example math before platform fees and expenses, not a promise of results."
   - If the subscriber count is unknown, say so instead of guessing.
8. **Format the markdown report** in this order: Snapshot, Buying-intent signals, Demand themes, Offer concepts, Value Equation, Grand Slam Offer stack, Money Model ladder, Top 3 hooks, Lead nurture and Fast Cash angle, Illustrative launch math, First 7-day validation play, footer links.
9. **Summarize for the user** in 3 to 5 plain sentences: how many comments were scanned, how many real signals were found, the top demand theme, the top offer idea, and the one validation step to run first. Link the saved report.

## Links

The report footer and README point to:

- Creator Monetization and Launch Teardown Directory: <!-- DIRECTORY_URL -->https://hidden-demand.apps.grok.bot<!-- /DIRECTORY_URL -->
- Hidden Demand Brief newsletter: <!-- NEWSLETTER_URL -->https://hidden-demand.apps.grok.bot<!-- /NEWSLETTER_URL -->
- Free 15-minute launch breakdown: https://calendar.google.com/calendar/appointments/schedules/AcZssZ3mmcp7YI59vn_I1IBI0-l8vGUAgz9ebQXNVAjOY_mG45VMoBcjxVHnzrbHvWfW5m9gTG7wijfQ

To change the first two links, edit `links.json` and run `python3 comment_gold.py --sync-links`.
