# yad2-skill

An agent skill for buying and selling second-hand items on [Yad2](https://www.yad2.co.il) (יד2), Israel's classifieds site. It works in **your own signed-in browser** (for example Claude in Chrome). There is no API key, no scraper and no stored cookies.

## What it does

- **Price an item:** finds comparable listings and computes a suggested, quick-sale and minimum price, dropping outliers.
- **Sell:** writes an honest Hebrew listing from your real photos and facts, fills in the publish form, and publishes only after you approve.
- **Track listings:** a local operation log (`prepared → submitting → published / unknown / withdrawn`) blocks duplicate listings, even if the photos are reordered.
- **Buyer messages:** drafts replies for your approval and warns about common scams (SMS codes, payment links, fake couriers).
- **Declutter list:** keeps a list of things to sell. The companion family budget skill adds items to it.

## Rules it follows

- It never pays and never selects paid boosts (הקפצה).
- You sign in yourself. It never types passwords or SMS codes.
- Photos must be your own real photos of the item. It does not use manufacturer images or generated "condition" photos.
- Every defect must appear in the description. Unknown facts are asked about or written as "not checked".
- Locations are city and neighborhood only. No phone numbers or emails in the listing text.

## Install

**Claude Code:** copy the folder to `~/.claude/skills/yad2/`.
**Claude app:** download the release ZIP and add it under Settings → Capabilities → Skills (if your plan allows custom skills).

Requires Python 3.10+ (standard library only).

## Use

```text
"How much is a used IKEA KIVIK sofa worth in Be'er Sheva?"
"Sell my baby stroller on Yad2" (attach 3–6 photos)
"Who wrote to me on Yad2?"
```

Helper CLI (never contacts Yad2):

```bash
python scripts/yad2.py listing validate --file sale/sofa/listing.json
python scripts/yad2.py price --comps sale/sofa/comps.json --condition used_good
python scripts/yad2.py op prepare --listing sale/sofa/listing.json --intent "sell sofa"
python scripts/yad2.py op list
python scripts/yad2.py declutter list
```

## Tests

```bash
python tests/run_tests.py   # 22 checks, no network
```

## Status

Version 0.1.0. The browser steps follow Yad2's form as documented by other projects and have not yet been calibrated on a live listing. Issues and pull requests are welcome.

## Credits

The design (router SKILL.md, references, prepare → publish → verify, duplicate guard) is inspired by [maddness/avito-skill](https://github.com/maddness/avito-skill) (MIT). No code was copied: that skill calls Avito's private API, and this one drives the browser instead.

## License

MIT
