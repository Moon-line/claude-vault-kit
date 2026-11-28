---
name: last30days
description: >
  Research what people are actually saying about a topic in the last 30 days —
  recent discussion, sentiment, and notable takes pulled from web search across
  news, forums, and commentary. Use when the user asks for recent reactions,
  buzz, sentiment, "what people think of X lately", or invokes /last30days.
---

# Last 30 Days

Give a grounded snapshot of recent public discussion on a topic, sourced entirely through `web_search` / `web_fetch` — no external APIs, no stored credentials, no scripts.

## Workflow

1. **Clarify the topic** if the request is ambiguous (a product, company, event, person, trend). Assume the most likely interpretation and proceed rather than blocking on a question.

2. **Search in waves, not one query.** Run several targeted searches to cover different angles:
   - `<topic> reaction` / `<topic> reddit` / `<topic> review` — general sentiment
   - `<topic> news` — factual/news coverage
   - `<topic> criticism` or `<topic> complaints` — negative signal
   - `<topic> hacker news` or `<topic> forum` — technical/enthusiast commentary
   Adjust angles to fit the topic (e.g. "earnings reaction" for a stock, "patch notes reaction" for a game update).

3. **Filter for recency.** Prefer results from the last 30 days. Use published dates in search results/snippets to judge this — don't assume an article is recent just because it appeared in results.

4. **Synthesize, don't dump.** Organize findings into:
   - **Overall sentiment** — one or two sentences on the general tone (positive/mixed/negative/polarized)
   - **What people are saying** — the 3-6 most common or notable points, each attributed to its source type (e.g. "commenters on X", "a TechCrunch report") without fabricating specific usernames or quotes
   - **Notable outliers** — any contrarian or unusually strong reactions worth flagging
   - **Sources** — list the pages actually used

5. **Respect copyright.** Paraphrase everything. No quote over 15 words, one quote maximum per source. Never reproduce full posts, articles, or threads.

6. **Be honest about coverage gaps.** If search results are thin, contradictory, or mostly outside the 30-day window, say so plainly rather than padding the summary.

## Output format

Keep it conversational and scannable — short prose or light bullet points, not a formal report with headers, unless the user asked for a document. Lead with the overall sentiment, then the supporting detail.

## Scope notes

- This skill covers general web-indexed discussion (news, blogs, public forum threads, commentary that shows up in search). It does not pull live API data from Reddit, X/Twitter, TikTok, YouTube, or similar platforms — searches may surface content from those platforms only insofar as it's indexed and findable via web search.
- If the user needs guaranteed comprehensive coverage of a specific platform (e.g. "every reply to this tweet"), say that this skill can't do that and suggest checking the platform directly.
