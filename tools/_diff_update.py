"""Diff the newly dropped EN bundle against the previous patch baseline."""
from __future__ import annotations

import json
from pathlib import Path

import UnityPy

ROOT = Path(r"D:\robrun")
NEW = ROOT / "localization-string-tables-english(unitedstates)(en-us)_assets_all.bundle"
OLD = ROOT / "extracted" / "en_2026-11-20_4947.bundle"
DATA = ROOT / "tools" / "tr_worker" / "data"
PREFIXES = ("StaticStrings", "RealmNames", "TimeFormatterAbbreviations")


def load(path: Path) -> dict[str, dict[str, str]]:
    env = UnityPy.load(str(path))
    tables: dict[str, dict[str, str]] = {}
    for obj in env.objects:
        if obj.type.name != "MonoBehaviour":
            continue
        tree = obj.read_typetree()
        name = tree.get("m_Name") or ""
        prefix = next((p for p in PREFIXES if name.startswith(p)), None)
        if not prefix:
            continue
        rows = tables.setdefault(prefix, {})
        for entry in tree.get("m_TableData") or []:
            rows[str(entry.get("m_Id"))] = entry.get("m_Localized") or ""
    return tables


def main() -> None:
    new = load(NEW)
    old = load(OLD)
    shared = json.loads((DATA / "shared_keys.json").read_text(encoding="utf-8"))
    tr = json.loads((DATA / "robrun_tr.json").read_text(encoding="utf-8"))

    added = changed = removed = same = 0
    untranslated = 0
    lines: list[str] = []
    for prefix in PREFIXES:
        nmap = new.get(prefix, {})
        omap = old.get(prefix, {})
        id_to_key = shared.get(prefix, {})
        lines.append(f"== {prefix} new={len(nmap)} old={len(omap)}")
        for eid, text in nmap.items():
            key = id_to_key.get(eid)
            lkey = f"{prefix}::{key}" if key else f"{prefix}::#{eid}"
            prev = omap.get(eid)
            if prev is None:
                added += 1
                has = lkey in tr
                if not has:
                    untranslated += 1
                lines.append(
                    f"NEW\t{'TR-VAR' if has else 'TR-YOK'}\t{lkey}\t"
                    f"{text.replace(chr(10), ' / ')}"
                )
            elif prev != text:
                changed += 1
                has = lkey in tr
                if not has:
                    untranslated += 1
                lines.append(
                    f"CHG\t{'TR-VAR' if has else 'TR-YOK'}\t{lkey}\t"
                    f"OLD: {prev.replace(chr(10), ' / ')}\t"
                    f"NEW: {text.replace(chr(10), ' / ')}"
                )
            else:
                same += 1
        for eid in omap:
            if eid not in nmap:
                removed += 1
                key = id_to_key.get(eid)
                lkey = f"{prefix}::{key}" if key else f"{prefix}::#{eid}"
                lines.append(f"DEL\t-\t{lkey}\t{omap[eid].replace(chr(10), ' / ')}")

    out = ROOT / "tools" / "_update_diff.txt"
    header = (
        f"added={added} changed={changed} removed={removed} same={same} "
        f"new_without_tr={untranslated}"
    )
    out.write_text(header + "\n" + "\n".join(lines), encoding="utf-8")
    print(header)
    print("wrote", out)


if __name__ == "__main__":
    main()
