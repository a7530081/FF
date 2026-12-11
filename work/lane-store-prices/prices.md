# Store price evidence and conversion proposal (2026-12-08)

Scope: the 616 on-sale catalogue items (work/lane-store-impl/drop/data/original-client/store/catalogue.json, onSale=true). Machine-readable result: prices.json (same folder).

## Evidence and tiers

- T2 official store (store.finalfantasyxiv.com/ffxivstore): NOT obtainable. Every URL and language variant returned HTTP 503 "maintenance" on 2026-12-08. No official page was read directly.
- T3 consolegameswiki.com (MediaWiki API dump of the 1,691 pages that embed Template:Onlinestore). The template carries the store's price tier in USD/GBP/EUR/JPY, transcribed from the store. Each item page carries id-gt (item id), so matching is by item id (+ English name from the public Item.csv, xivapi/ffxiv-datamining). Used for all prices.
- T3 ffxivcollect.com /p2w pages (33 mounts, 19 minions, USD) used as an independent cross-check: 0 conflicts on every item both sources cover.
- T3/T5 ffxivcollect.com API `sources` field (Premium / "Online Store" / CE / pre-order / campaign / code / in-game) used to classify store vs promo vs in-game reward.
- Gamer Escape: blocked by Cloudflare (not bypassed). Taiwan/China store: no public price list found (search only reached news). All prices are US-store USD.

## Coverage

- Priced from real store data: 444 / 616 = 72.1% (438 plain store, 3 store + seasonal event, 3 promo/event items that also have a store price: Ceremony of Eternal Bonding minion/minion/mount).
- Not store items (no store price exists): 172 (see below). 0 items remain "unknown".

| category | catalogue | priced | not store |
|---|---|---|---|
| outfit piece | 386 | 360 | 26 |
| mount | 70 | 34 | 36 |
| minion | 111 | 19 | 92 |
| emote | 42 | 31 | 11 |
| facewear | 7 | 0 | 7 |

Facewear: none of the 7 is a store product (Voyages / Cosmic Exploration / gil / MGP sources). No store facewear price exists to anchor on.

## Real price tiers (USD, store list price)

- Mounts (account-wide, wiki marks 30 of 34 explicitly): $24 standard single-seat (23 items) is the dominant tier; $12 older/legacy (Sunspun Cumulus, Red Baron, White Devil); $29.99 (SDS Fenrir, Cruise Chaser, Indigo Whale, Fat Moogle, 2-seat tier); $35.99 Chocobo Carriage; $37 Garlond GL-IS (ffxivcollect p2w and wiki agree; the catalogue flags it sell-gift but it is a real store item); $42 Lunar Whale (8 seats); $10 Ceremony of Eternal Bonding mount (promo).
- Minions: $5.00 (8) and $6.99 (9) are the two store tiers (older wind-up Scions $5; Final Fantasy collab dolls $6.99); Ceremony of Eternal Bonding minions $10 / $20 (promo, not normal store tiers).
- Emotes (single "Ballroom Etiquette" item, scope not marked account-wide): $7 standard (26), $12 premium (2: Calamitous Endings, Joyous Leaping), $2 single Cheer emote (3; also sold in $5 Cheer sets of 3, and in the Adventurer's Supply Kit).
- Outfits: sold as sets, usually dyeable 5-piece. Set tiers: $8 (Scion attire sets, 31 pieces), $12 (70), $15 (13; 1-piece "set of ... attire" items and minor sets), $18 (205 pieces, the current standard tier), $22 (9, Leisurewear). Single pieces sold alone: $3-$6 (hats, small items). Belt-leather Attire is the odd case: $18 core + $6 for beret/fingerstalls = $24 full set (the catalogue's 8 pieces are listed with their own component price). Per piece after dividing by set size: mean about $4.2.
- Per-character vs account-wide: only mounts are explicitly marked account-wide on the wiki (30). Everything else is not marked, and the store default is per-character (forum/guide evidence only, T5, medium-low confidence). No official FAQ text could be read (store down).
- Single piece vs full set: every priced outfit piece except the single-item attire records carries is_set + pieces (set size from the wiki's Outfit infobox) in prices.json; per_piece_usd is price / pieces.

## Not store items (172): gift / promo / event / in-game reward

By ffxivcollect `sources` (category, kind, count):
- Mounts (36): 7 collector's edition, 10 campaign/promo (Twitch, Recruit-a-Friend, in-game item campaign, Lawson/Butterfinger/Mountain Dew etc.), 13 PvP (The Feast) rewards, 5 in-game (Skybuilders, achievement, Cosmic), 1 unknown.
- Minions (92): 25 merch-code (soundtrack/artbook/figure/plush bundles), 7 collector's edition, 6 pre-order, 16 collaboration event (Yo-kai Watch), 37 in-game (ventures, voyages, gardening, fishing, Cosmic, Occult Crescent), 1 unknown.
- Emotes (11): 4 merch-code (Meister Quality Figures), 3 in-game, 2 promo (KFC/Jollibee, Recruit-a-Friend), 2 unknown.
- Outfit pieces (26): 15 in-game/campaign item-code sets (housemaid/butler, Far Eastern journey), 11 with no record (Onion set, Hermes' shoes, moogle cap, replica earrings, Cait Sith ears etc.).
- Facewear (7): in-game rewards.
One further oddity: "The Eggcellent Host" emote page prices it $7 in plain text; it is priced $7 in prices.json.

## Proposed conversion to 戰利水晶

Rule: crystals = round(USD x 41.67 / 10) x 10, minimum 10. Anchor: the standard $24 single-seat mount = 1000 crystals (this keeps the current mount flat price of 1000, so mount relative balance does not move). Applied per catalogue item:
- Product-sold categories (mount, minion, emote): crystals = product price x 41.67.
- Outfit pieces: crystals = per_piece_usd x 41.67 where per_piece_usd = set price / pieces. A whole $18 five-piece set is therefore about 750 crystals (150 per piece); the current flat scheme charges 80 per piece (about 400 for 5).
- Resulting tiers: minion $5 = 210, $6.99 = 290; emote $2 = 80, $7 = 290, $12 = 500; mount $12 = 500, $24 = 1000, $29.99 = 1250, $35.99 = 1500, $37 = 1540, $42 = 1750; outfit piece typically 100-250 (5-piece set 750; 1-piece attire 620-750).
- Gift/promo/in-game-reward items (owner rule): the mean of their category's store-matched products: mount about 1040 (mean $24.94), minion 250 ($6.05), emote 290 ($6.84), outfit piece about 180 ($4.23 per piece), facewear 180 (no store facewear exists, so the outfit per-piece mean is the fallback; an alternative is to keep the current flat 100). These are written per item in prices.json as proposed_crystals / proposal_basis.
- Whole catalogue once each: 181,560 crystals under this rule versus 152,220 now (set-level costs rise because pieces were under-priced vs real sets).

Caveats: the wiki price is the list price at its last edit; sale prices are not used. Conflicts: 0 against ffxivcollect p2w. Per-character status for non-mount items is not confirmed by any official text.
