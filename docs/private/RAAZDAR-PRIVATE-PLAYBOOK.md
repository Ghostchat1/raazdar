# Raazdar Private: playbook for families and family offices

Everything needed to sell, set up, look after and hand over a private Raazdar server.
Public page: https://raazdar.app/private

---

## 1. Before the first meeting

- Find them through people they already trust: their CA, family-office head, private banker or senior lawyer. Not ads.
- Bring nothing printed with their name on it. Discretion is part of the product.
- Questions to ask:
  1. Who needs to talk to whom? (family, directors, CFO, lawyers, house staff)
  2. How many people, and how many phones and computers?
  3. iPhone or Android? (iPhone uses the web app in Safari until the iPhone app is out)
  4. Where should the server live: a data centre in India in their company's name, or their office?
  5. Has anything already gone wrong? (leaked chat, SIM swap, a departing employee)
  6. Who in their team handles IT? They become the "backup person" for alerts.

## 2. The proposal (one page)

1. **What they get:** their own invite-only server, setup in person, a phone safety check for every person, training, the Guardian, the handover pack, the care plan.
2. **Server:** where it lives and in whose name (always theirs).
3. **People and devices:** a number.
4. **Tier** (pick one):

| Tier | Server | Phone safety checks | Response | Setup | Yearly |
|---|---|---|---|---|---|
| **Signature** | Own server in India | Every 6 months | Next working day | ₹8–12 lakh | ₹12–20 lakh |
| **Sovereign** | Switzerland or EU, plus a standby server | Every 3 months | 4 hours | ₹15–25 lakh | ₹25–40 lakh |
| **Dynasty** | Several countries, pre-hardened phones | Every 3 months + yearly in-person review | 1 hour, any time | ₹30 lakh+ | ₹50 lakh+ |

5. **Price:** these are starting estimates, not market data; adjust after the first two deals. Buyers at this level judge quality by price: don't discount the first quote, and offer a lower price only to the first one or two families in return for a reference. Limit the number of families you take each year (for example 12), and say so.
6. **Continuity:** they own everything; the Guardian, backup person, handover pack and sealed passwords (section 5).
7. **Honest limits:** iPhone currently uses the web app; the independent audit status; Raazdar can't protect a phone that is already compromised, which is why the phone safety check matters.

### Where to put the server

Messages are encrypted on the phones, so **no server location can read them**. Location decides:
- whose laws apply to the server, and who could order it switched off or handed over,
- where the record of *when* phones connect sits,
- how fast it feels (India is fastest; Europe adds roughly a tenth of a second, which nobody notices in chat and is fine for calls).

| Option | Good for | Watch out for |
|---|---|---|
| India | Speed, simplest compliance | Indian orders apply to the server |
| Switzerland | Strong privacy reputation, outside Indian and EU jurisdiction | Switzerland has its own surveillance law; costs more |
| EU (e.g. Germany, Finland) | Strong data-protection law (GDPR), many providers | EU orders apply |
| Two countries | Keeps working if one server is blocked or seized | Twice the servers to look after (the Guardian runs on both) |

Indian law: the DPDP Act allows personal data to go to any country unless the government restricts it, and no country had been restricted as of late 2025; the cross-border rules apply from May 2027. Ask the family's lawyer to confirm, including whether CERT-In's log rules apply to their setup. Always rent the server in the family's company name, never yours.

## 3. Setup day

**Server (before the visit)**
- [ ] Server in the client's name (their card, their account). Ubuntu, at least 2 GB RAM.
- [ ] Domain in the client's name, e.g. `chat.theirfamily.in`. Never a domain that names the family.
- [ ] Install Raazdar, run `bash deploy/harden.sh`, the domain setup and the call setup (`setup-calls.sh`).
- [ ] `ghostchat-update` once: the Guardian is switched on automatically.
- [ ] Owner panel: change the admin key, turn on two-step sign-in, turn on phone alerts.
- [ ] Private & continuity: turn on **invite-only**, name it (e.g. "K Family"), add the **backup person**.
- [ ] Add the family head (and one deputy) as **family admins**: owner panel → Members & continuity → Family admins. They then run the family from their phone (Menu → family name).
- [ ] With the family head: sign the **family directory** (names and roles), set the **payment rule**, and post a welcome notice. Do this from their phone, together.
- [ ] Sovereign and Dynasty: set up the **standby server** (`deploy/standby.sh`, about 10 minutes) and check the owner panel's Guardian shows "Standby server: copied …".
- [ ] Make one invite per person, labelled with their first name and role. Drivers, house and office staff get **Staff** invites.

**With each person (in person, phone in their hand)**
- [ ] Phone safety check (section 4).
- [ ] Install the Android app (or add the web app to the iPhone home screen).
- [ ] Open their invite link and create their ID. Help them choose a strong passcode of four random words, and never write it down for them.
- [ ] Android: turn on fingerprint unlock (Menu → Unlock & auto-lock).
- [ ] Set a **duress passcode** and explain it.
- [ ] Explain panic wipe and disappearing messages; set the family default.
- [ ] Add them to the right groups.
- [ ] Make an encrypted backup and keep it where they choose.

**Training (30 minutes, family together)**
- [ ] How to verify a safety number in person.
- [ ] **Payment approvals:** agree a family rule (e.g. any payment over ₹5 lakh needs two approvals). Show how to send one (+ → Payment approval), how approvers must call the requester and compare the 4 check pictures, and the "Record" button for the accounts file. Raazdar never moves money; payments still go through the bank.
- [ ] **Legacy letters** (for the elders, privately, one at a time): Menu → Legacy letters. Explain that the letter is released only if they stop opening Raazdar for the period they choose, so they should choose a period longer than any holiday or illness (90 days or more).
- [ ] **Staff accounts:** show the family the blue "Staff" label, and tell them staff can't forward, save files or start new chats. These limits live in the app, so give staff only the access they need.
- [ ] What to do if a phone is lost: call the IT person, who removes the ID in the owner panel; then a new invite.
- [ ] Never share a passcode, never send an invite link in a group.

## 3b. What the new tools can and can't do (say this honestly)

- **Payment approvals** stop the most common fraud on wealthy families: a fake or altered payment request ("Sir here, send ₹40 lakh to this account urgently"). They can't stop a genuine approver who is fooled on the phone, so the call-back rule matters.
- **Legacy letters** are sealed to each heir's own key and signed by the writer. The server can't read them and doesn't know who wrote them. The release is triggered only by not opening Raazdar, so a very long absence can release a letter early; choose the period accordingly. Not a substitute for a registered will.
- **Staff accounts** are labelled by the server, so a staff member can't pretend to be family. Their limits are enforced by their app; a technically skilled person could get around app limits, so staff should only ever be given information they need.

## 4. Phone safety check (each person)

The phone is the real target, so do this with every person and repeat it on the care-plan schedule.

**Both platforms**
- [ ] The phone runs a supported OS version and has all updates installed.
- [ ] Screen lock: 6+ digit PIN or longer; fingerprint or face on; lock after 1 minute or less.
- [ ] Remove apps they don't recognise, and anything that can see the screen or control the phone (remote-access apps, unknown "accessibility" apps, unknown device-management profiles).
- [ ] Mobile operator: ask for a SIM-swap / port-out lock, and use a separate, private number for banking OTPs.
- [ ] Email and cloud accounts: two-step verification with an authenticator app or security key, not SMS. Check recovery phone and email.
- [ ] Turn off cloud backup of other chat apps if those chats are sensitive.

**Android**
- [ ] Play Protect on. No "unknown sources" left enabled.
- [ ] Settings → Security → Device admin apps: only expected entries.
- [ ] Settings → Accessibility: no unknown services switched on.
- [ ] Raazdar's own Scam-protection check (in the app) shows no remote-control or screen-reading apps.

**iPhone**
- [ ] Settings → General → VPN & Device Management: no unknown profiles.
- [ ] Consider **Lockdown Mode** (Settings → Privacy & Security) for people who are likely targets. It blocks most known spyware routes. Explain that some websites and attachments behave differently.
- [ ] Turn on Stolen Device Protection.

**Signs of spyware (escalate, don't diagnose alone)**
- Unexplained battery drain or heat, the camera or mic light coming on unexpectedly, unknown profiles or apps that come back after removal, messages from Apple about state-sponsored attacks.
- For a suspected targeted attack: isolate the phone (don't wipe it yet), give the person a clean phone, and get a forensic analysis using tools such as MVT (Mobile Verification Toolkit).

## 5. Continuity kit: "what if Mohit is unavailable"

Give this to the family on handover day:

1. **Owner panel → Private & continuity → Handover pack.** Fill in the contacts, then print two copies: one for the family, one for their lawyer.
2. **Sealed envelope**, signed across the seal, kept with their lawyer. It contains:
   - the hosting company login (in the family's name) and its two-step recovery codes,
   - the domain registrar login,
   - the server's root password or SSH key, on a USB drive,
   - the owner-panel admin key and two-step recovery method.
   Change everything in it whenever someone with access leaves, and reseal it.
3. **Backup person** set in the owner panel (their IT person), so alerts don't depend on you.
4. **Guardian** running (owner panel shows "All good").
5. **The code** is public at github.com/raazdarapp/raazdar (AGPL). Any competent engineer can update or rebuild the server from the handover pack.
6. **Optional escrow:** a dated copy of the release they run (the `ghostchat.zip` from the repo) on the same USB drive.

### If the main server is lost (Sovereign and Dynasty)
1. On the standby: `bash /root/ghostchat/deploy/standby.sh takeover` (it shows how old the latest copy is; type YES).
2. In the family's DNS, point the domain's A record to the standby's IP.
3. Within minutes everyone's app reconnects and registers again by itself: no new invites, staff keep their label, the directory, rules and legacy letters are all there. Messages that were in transit at that moment are lost; chats on phones are not.
4. Build a new standby, so there are two again.

## 6. Independent audit (to arrange)

Families and family offices will ask for a third-party report. Get one from a **CERT-In empanelled** information-security auditor (CERT-In publishes the list on its website). Scope:
- web app and API penetration test (OWASP ASVS),
- server hardening review,
- Android app test (OWASP MASVS),
- a cryptography design review of the encryption protocol (ideally by a separate specialist).

Publish a summary on the Security page and share the full report with clients under NDA.

## 7. Care plan routine

- **Weekly:** look at each client's Guardian status (owner panel) or their alerts.
- **On every Raazdar release:** update each client server (`ghostchat-update`) within the plan's window, and check the owner panel afterwards.
- **On the plan's schedule:** repeat the phone safety check.
- **Every year:** rotate the admin key, check the sealed envelope is up to date, and re-print the handover pack.
