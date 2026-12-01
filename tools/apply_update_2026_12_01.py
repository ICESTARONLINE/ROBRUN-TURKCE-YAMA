"""Apply the 2026-12-01 ROB RUN string update (44 new + 9 changed) onto the TR bundle."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import UnityPy

ROOT = Path(r"D:\robrun")
NEW_EN = ROOT / "localization-string-tables-english(unitedstates)(en-us)_assets_all.bundle"
DATA = ROOT / "tools" / "tr_worker" / "data"
TR_NAME = "localization-string-tables-turkish(turkey-republic)(tr)_assets_all_turkish_.bundle"
OLD_TR = ROOT / "installer" / "PatchData" / TR_NAME
OUTS = [DATA / TR_NAME, ROOT / "installer" / "PatchData" / TR_NAME, ROOT / TR_NAME]
PREFIXES = ("StaticStrings", "RealmNames", "TimeFormatterAbbreviations")

# Existing keys whose English text changed in this update.
CHANGED_KEYS = {
    "skin_center_character_skin_masks_9_c3": "Dişler",
    "skin_center_character_skin_masks_6_c2": "Alev",
    "skin_center_character_skin_masks_15_c1": "Altın Kafatası",
    "skin_center_character_skin_masks_13_c1": "Altın Maske",
    "clan_battle_phase_completion": "Mülk paylaşımı bitti. Yakalanmadan bölgeden çık.",
    "skin_center_weapon_skin_pdw_90_s_2": "Zamanlayıcı Boyası",
    "skin_center_weapon_skin_tag_12k_s_6": "Hedef Boyası",
    "skin_center_weapon_skin_drm_14_s_6": "Yönlendirici Boyası",
}

# Newly added string IDs (no stable key yet) -> Turkish.
NEW_BY_ID = {
    "550504384522354688": (
        "Hizmetini sonlandırmak istediğine emin misin? Bu, partindeki tüm "
        "üyelerin hizmetini de sonlandırır."
    ),
    "552267429530558464": (
        "Parti üyeleri üsünden ve araç bagajlarından "
        "<color=#{:palette(Target)}>eşya alabilir</color>"
    ),
    "552662647077593088": (
        "Detaylı kurulum talimatlarının bulunduğu destek sayfasını açar"
    ),
    "552662647077593089": "Kurulum yardımı",
    "3405849249016007812": "Karışık Mod",
    "5672085605032644662": "Solo Mod",
    "5306678208134505585": "Solo - Parti",
    "2174599547026731789": "Solo - Solo",
    "4925265929344916789": (
        "<color=#{:palette(Attention)}>[Geçici Mod]</color>\n"
        "Herkes kendi başına: şehirde yalnızca solo oyuncular var; "
        "parti ve başlangıç bonusu yok."
    ),
    "553385143288455168": "Kiminle kaçacağını seç",
    "553385143410089984": "Sunucular: {0}",
    "553385143414284288": "Erişim koşulları:",
    "553385143414284289": "Koşul yok",
    "553385143414284290": "Mevcut",
    "553385143418478592": "Mevcut değil",
    "553385143418478593": "Seç",
    "553385143418478594": "Seç <color=#FF4848>(geliştirme aşamasında)</color>",
    "553385143418478596": "Yeni Başlayanlar",
    "553385143418478597": "Daha yeni başlayanlar için",
    "553385143418478598": "Kıdemliler",
    "553385143418478599": "Burada işlerin nasıl yürüdüğünü bilenler için",
    "553385143418478600": (
        "En az {0} {0:plural:yıl|yıl} hapis <color=#{:palette(Gray)}>VEYA</color> "
        "toplamda en az ${1:0.00} alışveriş"
    ),
    "553385143418478601": "Mükerrer Suçlular",
    "553385143418478602": "Sağlam bir itibara sahip gerçek mafya babaları için",
    "553385143418478603": "[Gizli koşul]",
    "553385143418478604": "[Gizli koşul]",
    "553412004366245888": (
        'Kıdemliler için yeni bir sunucu açıldı: '
        '<color=#{:palette(Target)}>"{0} {1}"</color>'
    ),
    "553412004366245889": "Giriş koşulları karşılanmadı",
    "554853977954443264": "TPM 2.0 etkin",
    "554853977954443265": "Secure Boot etkin",
    "554853977954443266": "Erişim Reddedildi",
    "554853977954443267": (
        "Giriş koşulları karşılanmadı. Bu sunucuya girmek için şu koşulları "
        "yerine getir:"
    ),
    "554853977954443268": "Tamamlandı",
    "554853977954443269": "Daha Fazla Bilgi",
    "5535000000000000001": "Dünya haritasını gizle",
    "5535000000000000002": (
        "Dünya haritası açıkken yayınındaki oyun görüntüsünü gizler."
    ),
    "5535000000000000003": "Konum haritasını gizle",
    "5535000000000000004": (
        "Mevcut konum haritası açıkken yayınındaki oyun görüntüsünü gizler."
    ),
    "5535000000000000005": "Klan aramasını gizle",
    "5535000000000000006": (
        "Klan arama penceresi açıkken yayınındaki oyun görüntüsünü gizler."
    ),
    "5535000000000000007": "Sunucu seçimini gizle",
    "5535000000000000008": (
        "Sunucu seçim penceresi açıkken yayınındaki oyun görüntüsünü gizler."
    ),
    "5535000000000000009": "Arsa sahipliğini gizle",
    "5535000000000000010": (
        "Arsa sahipliği penceresi açıkken yayınındaki oyun görüntüsünü gizler."
    ),
    "550944969241649154": "Bildirim sınırına ulaşıldı",
}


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
    shared = json.loads((DATA / "shared_keys.json").read_text(encoding="utf-8"))
    tr_path = DATA / "robrun_tr.json"
    tr = json.loads(tr_path.read_text(encoding="utf-8"))
    extra_path = DATA / "extra_tr.json"
    extra = json.loads(extra_path.read_text(encoding="utf-8"))

    old_tr = load(OLD_TR)
    en = load(NEW_EN)

    applied_new = applied_chg = kept = 0
    new_extra: dict[str, str] = {}
    missing_en: list[str] = []

    env = UnityPy.load(str(NEW_EN))
    for obj in env.objects:
        if obj.type.name != "MonoBehaviour":
            continue
        tree = obj.read_typetree()
        name = tree.get("m_Name") or ""
        prefix = next((p for p in PREFIXES if name.startswith(p)), None)
        if not prefix:
            continue
        id_to_key = shared.get(prefix, {})
        for entry in tree.get("m_TableData") or []:
            eid = str(entry.get("m_Id"))
            en_text = entry.get("m_Localized") or ""
            key = id_to_key.get(eid)
            text = None
            if eid in NEW_BY_ID:
                text = NEW_BY_ID[eid]
                applied_new += 1
                tr[f"{prefix}::id_{eid}"] = text
            elif key and key in CHANGED_KEYS:
                text = CHANGED_KEYS[key]
                applied_chg += 1
                tr[f"{prefix}::{key}"] = text
            elif eid in old_tr.get(prefix, {}):
                text = old_tr[prefix][eid]
                kept += 1
            elif key and f"{prefix}::{key}" in tr:
                text = tr[f"{prefix}::{key}"]
                kept += 1
            if text is None:
                missing_en.append(f"{prefix}::{key or '#' + eid}\t{en_text[:60]}")
                continue
            if entry.get("m_Localized") != text:
                entry["m_Localized"] = text
            if en_text and en_text != text:
                new_extra[en_text] = text
        obj.save_typetree(tree)

    raw = env.file.save(packer="lz4")
    for dest in OUTS:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)

    tr_path.write_text(
        json.dumps(tr, ensure_ascii=False, indent=0) + "\n", encoding="utf-8"
    )
    extra.update(new_extra)
    extra_text = json.dumps(extra, ensure_ascii=False, indent=2) + "\n"
    extra_path.write_text(extra_text, encoding="utf-8")
    (ROOT / "tools" / "tr_worker" / "extra_tr.json").write_text(
        extra_text, encoding="utf-8"
    )

    # refresh integrity.json hash for the TR bundle
    integrity_path = ROOT / "installer" / "PatchData" / "integrity.json"
    integrity = json.loads(integrity_path.read_text(encoding="utf-8"))
    sha = hashlib.sha256((ROOT / "installer" / "PatchData" / TR_NAME).read_bytes())
    integrity["files"][TR_NAME] = sha.hexdigest().upper()
    integrity_path.write_text(
        json.dumps(integrity, ensure_ascii=False, indent=4) + "\n", encoding="utf-8"
    )

    print(f"new_applied={applied_new} changed_applied={applied_chg} kept_old={kept}")
    print(f"untranslated_left={len(missing_en)} bundle_bytes={len(raw)}")
    print(f"tr_sha256={sha.hexdigest().upper()}")
    if missing_en:
        print("MISSING:")
        for row in missing_en[:20]:
            print(" ", row)


if __name__ == "__main__":
    main()
