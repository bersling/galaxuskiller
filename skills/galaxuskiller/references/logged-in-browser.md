# Add-on: the user's own browser, logged in to Ricardo

Turn this on when **both** are true:

1. You drive the user's own browser, with their cookies and sessions (Claude with the
   Claude in Chrome extension, or a similar extension-based browser tool). A fresh
   headless browser doesn't count: it has no session and gets bot-checked more.
2. The user wants Ricardo in the search. For the account actions below they need to be
   logged in to ricardo.ch in that browser.

**Logged out is safer for read-only runs.** Reading needs no login. In a test on 11 Dec 2026,
agent browsing on a logged-in Ricardo session triggered an "ungewöhnliche Aktivität" check
that asked the user to verify their phone number by SMS. If you see that: don't request the
code, stop using Ricardo, and tell the user. Only the account actions below need a login.

Check the login: open `https://www.ricardo.ch/de/`. If the header shows "Anmelden", they
are logged out. Reading still works then (see below). For account actions, ask them to log
in themselves. Never type a password or a one-time code, and never ask for one in chat.

## Reading: works logged in or not

Tested 11 Dec 2026: Ricardo search and item pages load fine in the user's Chrome, logged in
or not. The captcha appeared only after several pages were opened in quick succession. So:

- Open the homepage first, then the search, then item pages **one at a time**, with a few
  seconds between them.
- If a bot check appears ("Just a moment", "Kurze Prüfung", a checkbox), stop. Ask the user to
  click through it in the open tab, then continue. Never solve or bypass it yourself.
- Read each page with one short script that returns only what you need (title, prices,
  delivery, seller, condition, description). Don't take screenshots of whole pages.

**Ricardo silently widens searches.** For "philips avent scd891" the page said
"0 Ergebnisse mit Standardsuche" and then listed 624 results for the looser "philips avent".
Always read that line first. If the exact search has 0 results, every listing below it is a
*maybe*: open it and confirm the model before it goes into `offers.json`.

Filters on the search page: Preis, Zustand, Angebotsart (auction / Sofort kaufen), Standort,
Lieferung (shipping vs pickup), Verkäufer.

What to pull from a Ricardo item page:

| Field | Where it shows | Why it matters |
|---|---|---|
| Startgebot / current bid, number of bids | top of the page | the current bid is not the final price |
| Sofort-Kaufpreis | next to "Sofort Kaufen" | the price you can actually lock in |
| End time | under the title | if it ends tonight, you have to decide now |
| Lieferung | "Lieferung & Bezahlung" | "Abholung durch Käufer in <PLZ>" means pickup only: a cheap item in Basel isn't cheap for someone in Chur |
| Zahlungsmethode | same block | cash on pickup is safe; prepayment to a stranger is the scam pattern |
| Seller rating, number of ratings, "Ausweis verifiziert" | seller box | 96% from 28 ratings and a verified ID is fine; 100% from 2 ratings isn't proof of anything |
| Zustand + description | details | the model number is often missing: then the listing is NOT a verified match |

Add pickup costs to the offer as `travel_chf` when the user would have to travel.

## Account actions: only with an explicit yes for each

Logged in, the agent can do things on the user's Ricardo account. Each one changes their
account or commits them to something, so ask first. Name the item(s) and the action, and
wait for a clear yes in chat. A yes for one action doesn't cover the next one.

| Action | What to ask | Why it's useful |
|---|---|---|
| Add finalists to **Favoriten** (watchlist) | "Add these 3 listings to your Ricardo favourites?" | Ricardo reminds them before auctions end |
| **Suche speichern** (search alert, button on the search page) | "Save the search 'philips avent scd891' with these filters as an alert?" | Ricardo emails new matching listings; the right move when nothing fits today |
| **Ask the seller a question** | show the exact message text first | get the model number, defects, or shipping instead of pickup before anyone bids |
| **Bid or Sofort kaufen** | item, amount, landed total, pickup/shipping, payment method | a bid on Ricardo is binding. Never on your own initiative; the user should normally place it themselves |

For auctions, recommend a **maximum bid** instead of bidding. Start from the best verified
new offer's landed price, subtract a fair used discount (condition, missing warranty,
pickup effort), and check it against comparable Sofort-kaufen prices. Tell the user the
number and why. Ricardo can bid automatically up to a maximum the user enters.

## The same add-on elsewhere

The same rules apply wherever the user is logged in:

- **tutti / anibis:** messaging sellers needs a login. Same rule: show the text and ask first.
- **Amazon.de:** set the delivery location to a Swiss postcode (no login needed). Product
  pages then show the shipping and import fees deposit for Switzerland. That is the
  `prepaid` total to use. Never go further than the basket.
- **Galaxus / Digitec:** no login needed to read prices. If the user has an account, they can
  compare against what they paid before, but don't open their order history unless they ask.
