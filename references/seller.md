# Selling an item

## 1. Facts and photos

Collect from the owner: what it is (brand, model), age, condition, defects, what is
included, does it fully work (or "not checked"), city and neighborhood, pickup or
delivery, price wishes. Read any spec label in the photos for the model.

Photos: 3–6 real photos of this item – front (cover photo), detail or open view,
side, the spec label, and each defect. You may crop, rotate and brighten. If photos
are missing or poor, ask the owner to take them and say which angles. Do not use
manufacturer images or generated images in place of the item.

## 2. Price

Collect comparables and run `CLI price` (see buyer.md). Offer the owner the suggested
and quick-sale prices with the confidence level, and let them choose.

## 3. Write listing.json

Use `assets/listing.example.json`. Title: brand + model + key feature, ≤ 60 characters.
Description in Hebrew, short lines:

```text
[מה זה] [מותג] דגם [דגם], בן/בת [גיל].
[מידות / מפרט עיקרי].
מצב: [מצב]. פגמים: [פגמים, או "אין פגמים ידועים"].
כולל: [מה כלול].
[איסוף עצמי מ… / משלוח בתיאום].
```

Every defect from `facts.defects` must appear in the text. Unknown facts go to the
owner as questions, or into the text as "לא נבדק".

```text
CLI listing validate --file sale/<item>/listing.json
CLI op prepare --listing sale/<item>/listing.json --intent "<short request ref>"
```

`op prepare` refuses with `DUPLICATE_ITEM` if the same photos were already prepared,
submitted or published. Then check "המודעות שלי" instead of creating a second listing.

## 4. Preview and approval

Show the `preview` from `op prepare`: title, price, condition, location, number of
photos, delivery, full description, and "no paid options". Publish only after the
owner says yes (or within a plan they already approved).

## 5. Fill the form

1. Open the publish flow (פרסום מודעה → יד שנייה). If Yad2 asks for a category first,
   choose the most specific one that matches the item; ask if two fit.
2. Fill title, description, price, condition, location (city/neighborhood), and the
   contact preferences the owner chose. Keep the owner's phone hidden or shown as they decide.
3. Photos: if the browser tool can upload the files, upload them in order (cover first).
   Otherwise give the owner the file paths and ask them to add the photos, then wait.
4. On any page offering paid upgrades, choose the free option. If none is free, stop.
5. Before the final button, take a screenshot and compare it with the preview.
6. Run `CLI op set --id OP --status submitting`, then press the final publish button once.

## 6. Verify

Open "המודעות שלי" and find the new listing. Read back its URL, title and price.

```text
CLI op set --id OP --status published --url https://www.yad2.co.il/...
```

If you can't confirm it, use `--status unknown` and follow recovery.md. Never press
publish again for the same operation.

## Edit, price drop, remove

- Edit or lower the price only on the owner's request; show old → new first.
- When sold or withdrawn: remove or mark it on Yad2 as the owner chooses, then
  `CLI op set --id OP --status withdrawn`. Removing is not deleting the owner's records.
- A suggested price drop after ~2 weeks without serious inquiries is fine as advice;
  the owner decides.
