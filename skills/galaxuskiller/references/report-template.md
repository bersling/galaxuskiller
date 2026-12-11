# Report template

Save as `galaxuskiller-<slug>.md`. Keep it scannable. The table comes straight from
`gk.py compare --out`.

```markdown
# galaxuskiller: <product or category>

Searched <YYYY-MM-DD HH:MM>. Delivery: Switzerland<, Germany on>. New: on/off. Used: on/off.

## Verdict

**Buy: <title> at <shop> for CHF <landed>** (<condition>, <returns>), <link>.
That is CHF <X> (<Y>%) less than Galaxus/Digitec at CHF <benchmark>.

- Cheapest new with a real return policy: ...
- Cheapest overall (used/auction, if different): ... with the catch: ...
- Wait or buy now? <price history / upcoming sales, if known>

## Ranked offers

<paste the gk.py compare table>

## Shortlist (category mode only)

| Model | Why it's on the list | Test source |
|---|---|---|

## Assumptions and caveats

- Exchange rate, card fee assumption, carrier fee estimates (from the compare output)
- Offers not verified on the shop page
- Plug / variant / warranty issues for foreign offers
- Auctions: current bid vs estimated final price

## Sources checked

<one line per source: searched / no hits / blocked by bot check / skipped (why)>
```
