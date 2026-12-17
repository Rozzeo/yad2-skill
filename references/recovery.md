# Errors and recovery

| What you see | Next step |
|---|---|
| Signed out / sign-in page | Stop site actions. Ask the owner to sign in themselves, then re-check. |
| CAPTCHA or "unusual activity" page | Stop. Tell the owner; they can solve it themselves. Don't retry in a loop. |
| Form looks different from these notes | Take a snapshot, adapt to the visible fields. If a required field needs a fact you don't have, ask. |
| Only paid publishing offered | Stop and tell the owner. Never pay. |
| `LISTING_INVALID` | Fix the listing with the owner's facts and run prepare again. |
| `DUPLICATE_ITEM` | Open "המודעות שלי". If the listing exists, record its URL on the existing operation (`op set --status published --url`). Don't change photos to get around the check. |
| `BAD_TRANSITION` | Read `op status`; follow the allowed next states. |
| `URL_REQUIRED` | Read the URL from the published listing page; never write a guessed URL. |

## Publish or send with an unknown result

1. Do not press publish or send again.
2. Mark it: `CLI op set --id OP --status unknown` (if it was `submitting`).
3. Check "המודעות שלי" (for a listing) or the chat (for a message).
4. Found → `op set --status published --url ...`. Clearly not there after a reload →
   `op set --status failed`, tell the owner, and prepare again only with their yes.

`prepared` = ready, `submitting` = the button was pressed, `unknown` = not yet
confirmed, `published` = seen on the site at that time, `withdrawn` = removed by the
owner's choice. An old `published` record does not prove the listing is still active:
check the site.
