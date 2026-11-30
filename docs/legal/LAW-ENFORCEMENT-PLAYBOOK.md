# When police or a government agency asks for data: step by step

Written for Raazdar's owner, who handles requests personally. This is practical guidance, not legal
advice. The public version is at raazdar.app/law-enforcement.

## The golden rules
1. **Never ignore a request.** Always reply in writing within 72 hours (IT Rules 2021, rule 3(1)(j)).
2. **Never lie, never guess, never create records.** Give only what exists for the ID named.
3. **Never delete or change anything after a request arrives.** Routine clean-up after a notice can look
   like destroying evidence. Raazdar's automatic 7-day expiry of undelivered messages is fine (it's how
   the system always works), but don't run manual clean-ups or ban/unban that ID unless asked.
4. **Never build a backdoor or weaken the app for everyone.** If an order demands that, reply in writing
   that you will comply with the lawful parts, and ask for time to seek legal help (see "If it's serious").
5. **Be polite and co-operative on the phone, but commit to nothing on the phone.** Everything in writing.

## Step 1: receive (day 0)
- Requests come to privacy@raazdar.app or by post/hand at the office.
- Note it in `REQUEST-LOG.csv` straight away: date and time received, who from, reference number.

## Step 2: check it's genuine (day 0)
Fake police notices are a common scam, and some are sent to trick companies into revealing data.
- Look up the issuing office's official phone number yourself (state police website, not the notice).
- Call and confirm the notice number, officer's name and that it was really issued.
- Note in the log: who you spoke to, when.
- If it's fake: reply nothing to the sender, report it at cybercrime.gov.in, note it in the log.

## Step 3: check it's valid (day 0–1)
A valid request has all of these. If something is missing, write back politely asking for it.
- [ ] On letterhead, signed and stamped by an officer (rank and name)
- [ ] The law it is issued under (e.g. IT Act s.69, IT Rules r.3(1)(j), BNSS s.94, CrPC s.91 for old cases)
- [ ] The specific Raazdar ID(s), in full (16 characters)
- [ ] What information is asked for
- [ ] For s.69 interception/decryption orders: approval by the competent authority (Union/State Home Secretary)

## Step 4: collect what exists (day 1)
For each ID, check in the owner panel / server. What can exist (nothing else does):

| Item | Where | How to check |
|---|---|---|
| ID registered? Public keys | Server memory | Owner panel or ask Claude for a lookup command |
| Consent record (notice version + date) | Server memory | Same |
| Online right now? | Server memory | Same (live only) |
| Waiting messages / files (unreadable) | Server memory, max 7 days | Count only; contents are encrypted |
| Plus payment | Razorpay | Exists by payment reference, but **cannot** be linked to any ID (blind codes) |
| Work plan | Invoice + redemption | Firm name, invoice, admin ID that redeemed the code |
| Removed (banned)? | plans.json | Owner panel |
| Security logs | Owner panel → Security logs | Server logins, blocked attacks, owner-panel actions only |

## Step 5: reply in writing (within 72 hours of a valid order)
Use the template in `RESPONSE-TEMPLATES.md`. Attach the data and a one-page technical note
(template included) explaining why messages, contacts and sender information don't exist.
Keep a copy of everything you send.

## Step 6: preservation requests
If asked to "preserve" data for an ID: note what exists today (Step 4 table), save a copy in your
records, and confirm in writing what you preserved. You cannot preserve messages you never had.

## Step 7: record it
- Fill in the rest of the log row (what was provided, date sent).
- Update the transparency report counts (ask Claude to update the website) unless the order says
  it must stay confidential. Interception orders under s.69 must always stay confidential.
- Tell the user only if the order does not forbid it. When in doubt, don't tell.

## If it's serious (an order to decrypt, intercept, change the app, or a summons to appear)
- You cannot decrypt: say so in writing with the technical note; this is the truthful answer.
- For orders to change the app, intercept future traffic, or appear in person: reply that you will
  co-operate and ask for 7 days to obtain legal advice. Then contact, the same day:
  - SFLC.in (Software Freedom Law Center, India): mail@sflc.in, +91-11-43587126. They give free
    legal help on digital-rights matters and helped challenge the blocking of the Briar messenger.
  - Internet Freedom Foundation (internetfreedom.in), which takes up digital-rights cases.
  - Your local District Legal Services Authority for free legal aid if you qualify.
- Never refuse outright and never go silent. Section 69(4) makes failing to assist punishable with up
  to 7 years. "I'm co-operating and seeking legal advice on the lawful scope" is the safe position.

## Blocking orders (s.69A)
If MeitY orders Raazdar (or raazdar.app) blocked in India: comply, note it, and contact SFLC.in. Such
orders are usually confidential. Do not publish the order itself.
