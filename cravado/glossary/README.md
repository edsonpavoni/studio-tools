# EN to PT-BR technical glossary (studio)

**What it is.** `glossary.csv` holds 599 English terms with the Brazilian Portuguese a machinist, tool shop or electrician actually says. It covers mechanical design, fasteners, bearings, motors, electrical, electronics, PCB, 3D printing, laser, CNC, drawing and materials. Columns are `en,pt_br,domain,note,source`, in UTF-8 CSV.

**How good.** 508 rows are attested in a cited source. 18 of them were seen only as verbatim search snippets (`ws-*` IDs). 91 rows carry the token `check`: the PT-BR is unverified, and 58 of those are `unsourced`. The 42 rows marked `cravado-core` cover every word the cravado UI uses today.

**Note tokens.** Split `note` on `; ` and match whole tokens: `cravado-core`, `check`, `formal`, `chão de fábrica`, `PT-PT: X`, `evitar: X`. An `evitar` token names a wrong translation seen in a source; never show it.

**Top 3 sources.**
- Telecurso 2000 *Elementos de Máquinas* (SENAI-SP).
- WEG's motor specification guide.
- NSK's PT-BR "Rolamentos ABC".

For software words, use the OrcaSlicer and KiCad pt_BR `.po` files. `SOURCES.md` lists every source with its verdict.

**Loading it in a tool.**
1. Read the CSV once.
2. Index each alias: split `en` on ` / `, drop a trailing `(…)`, then lowercase.
3. For each alias, the first row wins. Shop-floor rows come before formal ones.
4. Look up the exact term, then its longest known sub-phrase, before any machine translation.
5. Mark any row that has the `check` token. Use `domain` to break ties.

**Collisions to know.**
- "torre" is also a slicer's prime tower.
- "filete" means both a thread ridge and a CAD fillet.
- "diâmetro primitivo" is the pitch diameter of a gear. Do not use it for a bolt circle.
- "gravar" also means flashing firmware.
