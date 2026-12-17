# Setup

## Browser

Use the browser that is signed in to the owner's Yad2 account, normally Claude in
Chrome (the owner's own Chrome). If only a browser without their sign-in is available,
searching and pricing still work; selling and messages need the owner to sign in there.

1. Open a new tab at `https://www.yad2.co.il/`. Accept only necessary cookies.
2. Check whether the owner is signed in (account menu / "התחברות" button).
3. If not signed in and the task needs it: open the sign-in page and ask the owner to
   sign in themselves (phone + SMS code). Wait, then re-check. Never type the code.

Yad2's interface changes often. Take a fresh snapshot before every interaction and
never reuse element references from an earlier page. Hebrew text is typed as is.

## Script

```text
python3 --version          # 3.10 or newer
CLI --help
```

State lives outside the skill: `--state-dir DIR`, else `$XDG_STATE_HOME/yad2`, else
`~/.local/state/yad2` (folders 0700, files 0600). It holds the operation log and the
declutter list, which can contain buyer conversations and addresses, so treat it as private.

Output is JSON: `{"ok":true,"command":...,"result":...}` or
`{"ok":false,"code":...,"details":...}` with exit code 1.

## Working folder for an item

```text
sale/<item-slug>/
  photos/            the owner's real photos
  listing.json       see assets/listing.example.json
  comps.json         comparables you collected (assets/comps.example.json)
```

Relative photo paths in listing.json are resolved from the listing's folder.
