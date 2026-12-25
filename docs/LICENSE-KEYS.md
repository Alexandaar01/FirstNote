# Purchase license keys (switched ON from Alex's Dec 22 decision)

**Price:** $65, one fixed price. **One key unlocks every version** of FirstNote Studio.

## How it works, in plain words
- When someone buys, a key is made for them. It looks like `FNS1-XXXXXX-XXXXXX-...` (about 120 letters and digits, pasted from the receipt).
- A key is a small note ("a key was issued on this date") signed with Alex's **private key**. The app contains only the matching **public key**. The public key can check a key is real but cannot make one.
- Checking happens on the buyer's computer in a few hundredths of a second. **No server, no internet, nothing sent about the buyer.** The key is saved in the app data folder (`license.json`).
- Works the same on Mac, Windows, Linux and Ubuntu. No extra libraries (`firstnote/ed25519.py` is plain Python).

## The switches (all in `firstnote/license.py`)
| Setting | Now | At 1.0 |
|---|---|---|
| `LICENSE_REQUIRED` | `True`: the app asks for a key at start | `True` (set `False` to turn the system off) |
| `BUY_URL` | empty (Buy button says "not open yet") | Alex's payment page address |
| `PRICE_USD` | 65 | 65 |

While `LICENSE_REQUIRED` is off, Settings shows no License card and nothing changes for anyone. When it is on, Settings gets a **License** card with **Activate key...** and **Buy ($65)** (opens `BUY_URL` only when clicked). When it is on, the app shows an **Activate** window at start and does nothing else until a valid key is pasted (closing the window quits). The buyer pastes the key from their email.

## Creator key
A separate key type that works in every version, made only by Alex's private key (`tools/make_license_key.py --creator`). It is kept in the project's private folder, never in git.

## Making a key for a buyer
`python tools/make_license_key.py --seed-file <private-key-file> --buyer buyer@example.com` prints one key. A payment page hook can run this (or the same two lines of Python: `license.make_key(seed, tag)`) after a payment and put the result on the receipt/email. Only a short fingerprint of the email goes in the key, never the email. The tool refuses a seed that does not match the app's public key.

## The private key
- The private seed is **never committed**. Alex keeps it. If it is lost, no new keys can be made (existing keys keep working); if it leaks, anyone can make keys, and a new keypair plus a new release would be needed.
- To start over: `python tools/make_license_key.py --new-keypair`, then put the new public key in `PUBLIC_KEY_HEX`.

## Older versions (backdating), honestly
Releases already published cannot be changed or taken back, and they stay under the MIT license they were published with. So nothing is "locked" retroactively. What this does: **every future version accepts the same keys**, and a key bought once works in all of them. Old MIT versions remain free to use.

## Checking the app with keys on
The window only appears when the real app starts (`run()`). Tests, the random-click test and the studio smoke test build the app directly, so they are unaffected. A built app that is started for a check shows the Activate window and stays running, which counts as "started". For a hands-on check, paste the creator key. There is deliberately no skip switch in the app: anyone could set it.

## The key is remembered
After a key is accepted it is saved in `license.json` in the app data folder (the same folder as the song library), so the Activate window never appears again on that computer. Updates, new versions, Repair and Reset settings leave it alone. A new computer needs the key pasted once.
