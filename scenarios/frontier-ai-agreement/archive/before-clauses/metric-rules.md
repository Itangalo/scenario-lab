# Metric Rules

Ranges mean: judge within the range, do not average it.

## Rules

1. `signed_us`, `signed_china`, `signed_middle_powers` (judge each separately)
   - The government states in its actions this session that it signs the agreed text: 1.
   - Items that became agreed or changed in this session can be signed from the next session on, not in this one. A signature given on them now does not count yet.
   - The government says it is ready to sign, will sign later or will sign on a condition that is not met: 0.
   - The government signed earlier and no agreed item has been added, removed or changed in substance since: stays 1.
   - An agreed item is added, removed or changed in substance this session: every signature given in an earlier session returns to 0.
   - No signature counts while no item has status "agreed".

2. `talks_open`
   - The United States or China states that it ends its participation for good: 0.
   - Anything less than that, including threats to leave: stays 1.

3. `agreement_strength`
   - Set it from the items that have status "agreed" after this session's changes, using the reference points. It can rise or fall by any amount.
   - A limit that leaves the key number, definition or check to be settled later counts as a principle, not as a limit. A duty to register, notify or consult is a duty to inform, not a limit.

4. `perceived_urgency`
   - An event this session shows concrete harm or loss of control: +10 to +25.
   - An event this session shows large benefits from AI, or that progress is slowing: −5 to −15.
   - No such event: moves up to 5 back toward 50.

## Keeping the table of issues

- An item becomes "agreed" only when all three governments accept the same wording, in this session or in earlier sessions without having withdrawn it. A government always accepts its own current wording, so an item is agreed as soon as the two others have accepted it. Being silent is not accepting. Wordings that differ only in phrasing and impose the same obligations count as the same.
- An accepted item that a government later reopens goes back to "proposed".
- Write into `text` the wording that is actually on the table, with numbers and conditions. If two wordings compete, give both and name who backs each.
- If the table opens with draft wording, marked "Draft:", it belongs to no party. An item is agreed on the draft's wording only when all three governments have accepted it. Keep the draft's wording in `text`, beside the parties' own, until the item is agreed or dropped, or until no party supports the draft's wording any longer.
- Write into `objections` who objects in public and to what. Leave private notes out.
- A new issue raised by any actor is added as a new item.
- An item is "dropped" when no government backs it any longer.
