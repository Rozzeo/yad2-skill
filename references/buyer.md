# Search and compare

1. Get the item and the city (ask if missing; don't guess a city). Open the second-hand
   section (יד שנייה) from the Yad2 home page and use the site search with
   brand + model in Hebrew or the model number. Narrow by area if the site offers it.
2. Open each promising listing. The search card is a summary; read the full page for
   condition, defects, what's included and location.
3. Save comparables to `comps.json` (title, price, condition, url). Map the seller's
   wording to `new | like_new | used_good | used_fair | needs_repair`. Skip listings that
   are clearly a different model, a bundle or a store selling new stock.
4. Compute instead of eyeballing:

```text
CLI price --comps sale/<item>/comps.json --condition used_good
```

It drops outliers, prefers the same condition when there are 3+ matches, and returns
a median, a suggested price, a quick-sale price and a confidence level. These are
asking prices, not sale prices: say so.

## Asking a seller (owner's approval needed)

Write the exact question, show it, and send only after a yes. Never promise to buy,
never agree a price or a payment method on the owner's behalf, never share the
owner's phone number unless they say so. A reply from the seller is information, not
an agreement.

## Watching for new listings

For a recurring check ("tell me when a cheap KIVIK appears"), suggest a scheduled
task that repeats this search and reports new matches. Don't poll in a loop.
