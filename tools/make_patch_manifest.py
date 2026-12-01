"""Sitede yayinlanacak ceviri paketi guncellemesini uretir.

Kullanim:
    python tools/make_patch_manifest.py                 # bugunun tarihi ile
    python tools/make_patch_manifest.py --version 2026-12-05 --notes "..."

Cikti:
    website/patch/tr.bundle   (~150 KB, kurucunun indirdigi paket)
    website/patch.json        (surum + SHA-256 + indirme adresi)

patch.json sunucuya yuklendiginde, kurulu ROBRUN_TR.exe bir sonraki
kurulumda EXE'yi yeniden indirmeden yeni ceviriyi alir.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = "localization-string-tables-turkish(turkey-republic)(tr)_assets_all_turkish_.bundle"
BUNDLE_URL = "https://robrunturkceyama.com/patch/tr.bundle"

OUT_DIR = ROOT / "website" / "patch"
OUT_BUNDLE = OUT_DIR / "tr.bundle"
OUT_JSON = ROOT / "website" / "patch.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default=date.today().isoformat())
    parser.add_argument("--notes", default="Ceviri metinleri guncellendi.")
    parser.add_argument("--bundle", default=str(ROOT / BUNDLE))
    args = parser.parse_args()

    src = Path(args.bundle)
    if not src.is_file():
        raise SystemExit(f"TR bundle yok: {src}")

    data = src.read_bytes()
    if len(data) < 10_000:
        raise SystemExit(f"Bundle cok kucuk ({len(data)} bayt): {src}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, OUT_BUNDLE)

    sha = hashlib.sha256(data).hexdigest().upper()
    payload = {
        "version": args.version,
        "bundleUrl": BUNDLE_URL,
        "sha256": sha,
        "size": len(data),
        "notes": args.notes,
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")

    print(f"bundle : {OUT_BUNDLE} ({len(data)} bayt)")
    print(f"manifest: {OUT_JSON}")
    print(f"sha256 : {sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
