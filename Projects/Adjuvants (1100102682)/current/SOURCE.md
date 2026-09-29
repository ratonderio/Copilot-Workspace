# Current PLC Source

## Authority

The files in this directory are the authoritative repository representation of **current implemented PLC behavior**.

They are not automatically authoritative for intended behavior. Intended behavior is defined by the current project decision and sequence documentation.

## Promoted source

Current working export: `Adjuvants_current.L5X`, exported 2026-09-29 12:12:17 by Studio 5000 revision 37.00. Its extracted companions are:

- `Adjuvants_current_logic.md`
- `Adjuvants_current_index.md`
- `Adjuvants_current_datatypes.md`
- `Adjuvants_current_tags.csv`

The 2026-09-28 source is retained under `../history/` and is historical. The current filenames are intentionally stable so Git can track successive promoted revisions.

## Promotion workflow

When a new controller export becomes the working authority:

1. Preserve the dated source/export under `../history/<dated snapshot>/`.
2. Scrub/extract it using the established process.
3. Replace the corresponding stable files in this directory.
4. Update this file with the promoted source date/name.
5. Review `git diff`.
6. Update project documentation if architecture or accepted decisions changed.
7. Commit the promoted source as one coherent revision.

Do not copy several competing dated exports into `current/`.
