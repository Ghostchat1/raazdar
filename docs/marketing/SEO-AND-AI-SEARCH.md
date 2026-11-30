# Getting Raazdar to the top of Google and of AI answers

Where we stand (30 Nov 2026): raazdar.app is already **result #1** for "raazdar" and "raazdar.app", with
sitelinks (Download, About, FAQ, Pricing, For business). What is weak is the **AI Overview**: Google's AI
(and ChatGPT/Perplexity) doesn't yet know "Raazdar" as an *app*, so it describes the word, a 2026 film
and a novel. AI answers come from **entity knowledge** (what the web says about Raazdar elsewhere) and
from **fresh, well-structured pages**. The website side is done (below); the rest needs mentions on
other trusted sites, which only you can create.

## Done in the code (v7.9.2)
- Every page now tells search engines "Raazdar = a messaging app" (structured data on all pages, with
  alternative names "Raazdar app", "Raazdar Messenger", "राज़दार" and a line saying it is not the film
  or the novel).
- Home title is now "Raazdar App: Private Messenger…" (people search "raazdar app").
- New "Raazdar at a glance" fact box on /about#facts, and a FAQ answer "Is Raazdar the film or the
  novel?" (AI assistants quote fact boxes and FAQs).
- llms.txt updated (current version, disambiguation) and new /llms-full.txt with the text of the main
  pages, for AI crawlers. robots.txt already welcomes GPTBot, ClaudeBot, PerplexityBot, Google-Extended.
- IndexNow: every `ghostchat-update` now tells Bing (which feeds ChatGPT search and Copilot), Yandex,
  Seznam and Naver that pages changed, so they re-read them within hours.
- Changelog description shows the latest version (Google was showing an old "GhostChat… 6.3" snippet).

## Do this week (free, about 2 hours in total)
1. **Google Search Console** → URL inspection → paste `https://raazdar.app/` → *Request indexing*.
   Repeat for `/about`, `/faq`, `/changelog`. Then Sitemaps → resubmit `sitemap.xml`.
2. **Bing Webmaster Tools** (bing.com/webmasters) → *Import from Google Search Console* (one click).
   ChatGPT search and Microsoft Copilot use Bing's index.
3. **Wikidata** (wikidata.org, free account) → *Create a new Item*:
   - Label: `Raazdar` · Description: `private messaging app from India`
   - Also known as: `Raazdar app`, `Raazdar Messenger`
   - instance of (P31): `instant messaging client` · `mobile app`
   - developer (P178): Hyperviz Labs · country of origin (P495): India
   - official website (P856): https://raazdar.app · source code repository (P1324): https://github.com/raazdarapp/raazdar
   - inception (P571): 2026 · operating system (P306): Android, iOS, Windows, macOS, Linux
   Google's Knowledge Graph and most AI models read Wikidata. This is the single biggest fix for the AI Overview.
4. **GitHub**: repo description → "Raazdar: private messenger without a phone number · raazdar.app",
   website field → https://raazdar.app, topics: `messenger`, `encryption`, `privacy`, `india`, `post-quantum`.
5. **Social profiles with the same name and link** (Instagram @raazdarapp, X/Twitter, LinkedIn company
   page "Raazdar", YouTube): bio "Raazdar, the private messenger without a phone number · raazdar.app".
   Tell me the links and I'll add them to the site's structured data (sameAs).

## Do this month (mentions on trusted sites)
6. **AlternativeTo.net**: add Raazdar as an alternative to WhatsApp, Signal and Telegram.
7. **Product Hunt** launch (Tuesday–Thursday, 12:31 pm IST = midnight US Pacific).
8. **Indian tech media** (one short email each, with the press kit at /press): YourStory, Inc42,
   MediaNama, Entrackr, The Ken, Analytics India Magazine. Angle: "Ludhiana startup builds a messenger
   that needs no phone number, with post-quantum encryption and a scam checker".
9. **Reddit / Quora**: honest answers in r/privacy, r/india, r/IndiaTech and Quora questions like
   "messaging app without phone number". Say you're the maker. No spam: one good answer beats ten links.
10. **YouTube**: a 60-second demo ("Raazdar app: chat without a phone number") — videos often appear in
   AI Overviews.
11. **Google Play listing** (when the developer account is ready): title "Raazdar – Private Messenger",
   so the Play result for "raazdar" becomes ours instead of the novel's.
12. **Directories**: Crunchbase (company), G2/Capterra (Raazdar Work), privacy tool lists
   (privacytools.io style lists accept apps after an independent audit).

## What to expect
- Search Console + Bing + IndexNow: new titles/snippets in days.
- Wikidata + a few press mentions: AI Overviews and ChatGPT usually start describing "Raazdar the app"
  within 4–12 weeks. AI answers can't be forced; they follow what many independent sites say.
