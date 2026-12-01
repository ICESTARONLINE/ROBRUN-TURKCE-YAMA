"""Verify the rebuilt TR bundle against the new EN bundle."""
from __future__ import annotations

import re
from pathlib import Path

import UnityPy

ROOT = Path(r"D:\robrun")
NEW_EN = ROOT / "localization-string-tables-english(unitedstates)(en-us)_assets_all.bundle"
TR = ROOT / "localization-string-tables-turkish(turkey-republic)(tr)_assets_all_turkish_.bundle"
PREFIXES = ("StaticStrings", "RealmNames", "TimeFormatterAbbreviations")
UPDATED = [
    "550504384522354688", "552267429530558464", "552662647077593088",
    "552662647077593089", "3405849249016007812", "5672085605032644662",
    "5306678208134505585", "2174599547026731789", "4925265929344916789",
    "553385143288455168", "553385143410089984", "553385143414284288",
    "553385143414284289", "553385143414284290", "553385143418478592",
    "553385143418478593", "553385143418478594", "553385143418478596",
    "553385143418478597", "553385143418478598", "553385143418478599",
    "553385143418478600", "553385143418478601", "553385143418478602",
    "553385143418478603", "553385143418478604", "553412004366245888",
    "553412004366245889", "554853977954443264", "554853977954443265",
    "554853977954443266", "554853977954443267", "554853977954443268",
    "554853977954443269", "5535000000000000001", "5535000000000000002",
    "5535000000000000003", "5535000000000000004", "5535000000000000005",
    "5535000000000000006", "5535000000000000007", "5535000000000000008",
    "5535000000000000009", "5535000000000000010", "550944969241649154",
]


def load(path: Path) -> dict[str, str]:
    env = UnityPy.load(str(path))
    out: dict[str, str] = {}
    for obj in env.objects:
        if obj.type.name != "MonoBehaviour":
            continue
        tree = obj.read_typetree()
        name = tree.get("m_Name") or ""
        if not any(name.startswith(p) for p in PREFIXES):
            continue
        for entry in tree.get("m_TableData") or []:
            out[str(entry.get("m_Id"))] = entry.get("m_Localized") or ""
    return out


def placeholders(text: str) -> set[str]:
    return set(re.findall(r"\{[^{}]*\}", text))


def main() -> None:
    en = load(NEW_EN)
    tr = load(TR)
    missing = [i for i in en if i not in tr]
    print(f"en={len(en)} tr={len(tr)} missing={len(missing)}")
    bad_tags = []
    for eid in UPDATED:
        e, t = en[eid], tr[eid]
        if e == t:
            bad_tags.append((eid, "same-as-en"))
        if e.count("\n") != t.count("\n"):
            bad_tags.append((eid, f"newlines en={e.count(chr(10))} tr={t.count(chr(10))}"))
        if placeholders(e) != placeholders(t):
            bad_tags.append((eid, f"placeholders {placeholders(e)} vs {placeholders(t)}"))
        if e.count("<color=") != t.count("<color="):
            bad_tags.append((eid, "color tag count"))
    print(f"updated_checked={len(UPDATED)} issues={len(bad_tags)}")
    for row in bad_tags:
        print("  ISSUE", row)
    for eid in UPDATED[:6]:
        print(f"  {eid}: {tr[eid][:70]}")


if __name__ == "__main__":
    main()
