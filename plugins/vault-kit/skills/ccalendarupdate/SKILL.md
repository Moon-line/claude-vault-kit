---
name: ccalendarupdate
description: Turn event info into a Google Calendar event — parse date/time/subject/recurrence, categorize as Family/Work/Personal, tag the title, set the matching color, and create it on the primary calendar in the user's timezone. Use this skill whenever the user writes "/cCalendarUpdate" — everything after it, or in the next message, is event info to schedule, such as an invite, a forwarded confirmation, or a loose brain-dump like "dentist tues 4pm and mum's thing sat". Always use this skill on that command, even for a single simple-looking event.
---

# ccalendarupdate

Take messy event info and get it onto the calendar correctly, fast, with one short line back.

## Before you start

Read `~/.claude/vault-kit.json` for `timezone` (IANA name, e.g. `Europe/Dublin`) and `employer`. Missing file or key: ask the user for their timezone once, use it, and tell them `/kit-setup` stores it.

Needs the Google Calendar connector. Not connected: say so in one line and stop.

## Trigger

`/cCalendarUpdate`. The event info follows it in the same message, or arrives in the next one. A pasted invite, a forwarded confirmation, or a brain-dump all count.

One message may contain several events. Handle each one separately.

## Steps

### 1. Parse

Pull out for each event:

- **Subject** — short and recognizable. Strip email boilerplate ("Invitation:", "RE:", "You're confirmed for").
- **Date**
- **Start time and duration**
- **Location** — if only a venue name is given ("the clinic on Main St"), look it up and fill in the full address, plus the phone number in the description. That's the part worth having when you're driving there. If the lookup returns several plausible matches, put the venue name in as given rather than picking one, and say so in the report line. Never invent an address.
- **Notes** — dial-in links, confirmation numbers, or anything the user would want when the reminder fires. Put them in the description field, not the title.
- **Recurrence** — if the input implies repetition, make it a recurring event rather than a one-off. Catch this from natural phrasing, not just the word "recurring": "every Tuesday", "weekly", "each morning", "monthly on the 1st", "daily", "every other week", "first Monday of the month", "M/W/F". Recurring invites usually state it in the invite body — read it.

All times are in the user's `timezone` unless the input says otherwise. If the input carries a different timezone — a flight, a call with someone abroad, an invite generated elsewhere — convert and mention the conversion in the report line, since that's exactly the kind of silent error that makes someone miss a meeting.

Default duration is 1 hour when none is given.

### 2. Categorize

Sort into exactly one:

| Category | Covers |
|---|---|
| Family | Family members, kids, household, relatives, family social events |
| Work | Business, clients, suppliers, staff, meetings, work travel, anything for the user's `employer` |
| Personal | Health, fitness, friends, errands, self-directed appointments, admin |

### 3. Ask when genuinely unclear

Ask before creating, rather than guessing, when:

- The date or time is ambiguous — "Tuesday" with no date when two Tuesdays fit, "the 5th" with no month, "morning" with no hour, a time that could be AM or PM. For a bare hour at a venue, check its opening hours first — "at 6" for a place open 9–7 is 6pm, and that settles it without asking.
- The category could plausibly be two of the three — a dinner with someone who's both a friend and a supplier, an event that reads as either family or personal.
- A recurring event has no stated end and running forever seems wrong for it — a six-week course, a temporary standing call. Ask how long it runs. An open-ended routine ("gym every Monday") needs no end date; leave it running.

Ask in **one short question, once**. Batch everything unclear across every event in the message into that single question — don't come back with a second round. Don't ask about anything you can settle from the input itself.

Don't ask when the answer is obvious. "Dentist Thursday 3pm" needs no confirmation — parse it, file it as Personal, create it.

### 4. Create

Add to the **primary** Google Calendar with:

- **Title:** `[Category] Subject` · e.g. `[Work] Supplier call · Nadia`
- **Color:**

| Category | Color | Google color ID |
|---|---|---|
| Family | Basil | 10 |
| Work | Blueberry | 9 |
| Personal | Tangerine | 6 |

- **Timezone:** the user's `timezone`

Create it directly — no confirm-first step. The user asked for speed here; the report line is the check.

Before creating, if the event looks like it may already be on the calendar (same subject, same day), check the calendar for that day and say so rather than creating a duplicate.

### 5. Report

One line per event. Nothing else — no preamble, no "I've gone ahead and", no offer to help further.

Format: `✅ [Category] Subject — Day D Mon, HH:MM–HH:MM`

For a recurring event, append the pattern: `✅ [Personal] Gym · Mon 10 Aug, 07:00–08:00, weekly`

**Examples** (user timezone Europe/Berlin):

Input: `plz update calendar — dentist thursday 3pm`
Output: `✅ [Personal] Dentist · Thu 13 Aug, 15:00–16:00`

Input: a pasted Zoom invite for a supplier call, 09:00 London time, 45 min
Output: `✅ [Work] Supplier call · Nadia · Tue 11 Aug, 10:00–10:45 (converted from 09:00 London)`

When converting, use the offsets in force on the event's date for both zones, not the standard ones. Daylight saving starts and ends on different dates in different countries, so the gap between two cities can change for a few weeks each spring and autumn.

Input: `mum's birthday lunch sat 1pm, and gym induction sunday morning`
Output: one question — what time Sunday? — then, after the answer, two lines.

If a creation fails, say which event failed and why, in one line. Don't retry silently.

## Writing style

Keep every line the skill produces short and plain. No filler openers, no restating the user's input back at them, no closing offers. If the `stop-slop` skill is available, apply it to the wording of questions and reports.
