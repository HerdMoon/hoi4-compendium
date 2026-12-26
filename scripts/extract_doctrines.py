import json
import pathlib
import re

GAME_DIR = pathlib.Path(r"F:\SteamLibrary\steamapps\common\Hearts of Iron IV")
OUT_DIR = pathlib.Path(r"C:\Users\seepath\.gemini\antigravity\scratch\hoi4-compendium\data")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_loc():
    loc = {}
    loc_dir = GAME_DIR / "localisation" / "simp_chinese"
    for name in [
        "doctrines_l_simp_chinese.yml",
        "research_l_simp_chinese.yml",
        "unit_l_simp_chinese.yml",
        "special_projects_l_simp_chinese.yml",
    ]:
        p = loc_dir / name
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
            m = re.match(r'^\s*([A-Za-z0-9_]+):\d*\s*"((?:[^"\\]|\\.)*)"', line)
            if m:
                loc[m.group(1)] = m.group(2)
    # Resolve simple $ref$ substitutions
    for _ in range(3):
        for k, v in list(loc.items()):
            if "$" in v:
                loc[k] = re.sub(
                    r"\$([A-Za-z0-9_]+)\$",
                    lambda mm: loc.get(mm.group(1), mm.group(0)),
                    v,
                )
    return loc


def strip_comments(text):
    return re.sub(r"#[^\r\n]*", "", text)


def parse_top_blocks(text):
    clean = strip_comments(text)
    blocks = []
    i = 0
    n = len(clean)
    while i < n:
        m = re.search(r"([A-Za-z0-9_]+)\s*=\s*\{", clean[i:])
        if not m:
            break
        key = m.group(1)
        start = i + m.end() - 1
        depth = 0
        j = start
        while j < n:
            if clean[j] == "{":
                depth += 1
            elif clean[j] == "}":
                depth -= 1
                if depth == 0:
                    blocks.append((key, clean[start + 1 : j]))
                    i = j + 1
                    break
            j += 1
        else:
            break
    return blocks


def extract_named_block(text, key):
    m = re.search(rf"(?:^|\s){re.escape(key)}\s*=\s*\{{", text)
    if not m:
        return None
    start = m.end() - 1
    depth = 0
    for j in range(start, len(text)):
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1 : j].strip()
    return None


def parse_list_block(text, key):
    b = extract_named_block(text, key)
    if not b:
        return []
    return re.findall(r"[A-Za-z0-9_:]+", b)


CAT_ZH = {
    "category_all_infantry": "所有步兵类（步/摩/机/特）",
    "category_cavalry": "骑兵类",
    "category_line_artillery": "线炮营",
    "category_artillery": "炮兵类",
    "category_support_battalions": "支援连",
    "category_tanks": "坦克类",
    "category_all_armor": "全装甲类",
    "armored_car": "装甲车营",
    "category_army": "全陆军部队",
    "category_special_forces": "特种部队",
    "category_mountaineers": "山地步兵",
    "category_marines_and_amphibious": "海军陆战队与两栖部队",
    "category_paratroopers": "伞兵",
    "category_rangers": "游骑兵",
    "capital_ship": "主力舰（BB/BC/CA）",
    "carrier": "航空母舰",
    "destroyer": "驱逐舰",
    "screen_ship": "屏卫舰（CL/DD）",
    "submarine": "潜艇",
    "fighter": "战斗机",
    "interceptor": "截击机",
    "cas": "近距支援机（CAS）",
    "naval_bomber": "海军轰炸机",
    "suicide": "神风特攻机",
    "tactical_bomber": "战术轰炸机",
    "heavy_fighter": "重型战斗机",
    "scout_plane": "侦察机",
    "strategic_bomber": "战略轰炸机",
    "maritime_patrol_plane": "海上巡逻机",
}


def humanize_avail(raw, loc):
    if not raw:
        return "无特殊前置（默认可选）", False
    norm = re.sub(r"\s+", " ", raw).strip()
    if norm in ("", "always = yes"):
        return "无特殊前置（默认可选）", False
    parts = []
    if "sp_air_helicopter" in norm:
        parts.append("需完成特殊项目：直升机")
    if "sp_land_super_heavy_howitzer" in norm:
        parts.append("需完成特殊项目：超重型榴弹炮")
    if "sp_naval_escort_carrier" in norm and "sp_naval_support_ships" in norm:
        parts.append("需完成特殊项目：护航航母 或 海军支援舰")
    elif "sp_naval_escort_carrier" in norm:
        parts.append("需完成特殊项目：护航航母")
    elif "sp_naval_support_ships" in norm:
        parts.append("需完成特殊项目：海军支援舰")
    if "sp_naval_midget_submarine" in norm:
        parts.append("需完成特殊项目：袖珍潜艇")
    if "has_government = communism" in norm:
        parts.append("需共产主义政体（印尼另可通过国策「地下革命」解锁）")
    if "has_defensive_war = yes" in norm:
        parts.append("需处于防御战争中，或（投降进度 > 10% 且战支 > 50%）")
    if "has_tech = tech_mountaineers" in norm:
        parts.append("需已研发科技：山地步兵")
    if "has_tech = marines" in norm:
        parts.append("需已研发科技：海军陆战队")
    if "has_tech = paratroopers" in norm:
        parts.append("需已研发科技：伞兵")
    if "has_tech = rangers_tech" in norm:
        parts.append("需已研发科技：游骑兵")
    if parts:
        return "；".join(parts), True
    return norm, True


def humanize_mastery(m_block):
    if not m_block:
        return None
    mult_m = re.search(r"multiplier\s*=\s*([0-9.]+)", m_block)
    mult = float(mult_m.group(1)) if mult_m else 1.0
    units = []
    for k in ("categories", "sub_units", "equipment"):
        for item in parse_list_block(m_block, k):
            units.append(CAT_ZH.get(item, item))
    return {
        "multiplier": mult,
        "units": units,
        "summary": f"{' + '.join(units)}（倍率 {mult:g}×）",
    }


def main():
    loc = load_loc()
    doc_dir = GAME_DIR / "common" / "doctrines"

    # 1. Tracks
    tracks = {}
    folder_map = {
        "land_doctrine_tracks.txt": "land",
        "air_doctrine_track.txt": "air",
        "sea_doctrine_tracks.txt": "naval",
        "special_forces_tracks.txt": "special_forces",
    }
    for fname, folder in folder_map.items():
        for tid, blk in parse_top_blocks((doc_dir / "tracks" / fname).read_text(encoding="utf-8-sig")):
            nkey = re.search(r"\bname\s*=\s*([A-Za-z0-9_]+)", blk)
            cname = loc.get(nkey.group(1), tid) if nkey else tid
            if tid == "special_forces_first":
                cname = "特种部队（第 1 轨道）"
            elif tid == "special_forces_second":
                cname = "特种部队（第 2 轨道）"
            m_info = humanize_mastery(extract_named_block(blk, "mastery"))
            active_blk = extract_named_block(blk, "active")
            active_note = "选定母学说即激活"
            if active_blk and "can_unlock_second_track_of_sf_doctrine" in active_blk:
                active_note = "需拥有第 2 个特种部队学说槽位（sf_trees > 1，来自国策）"
            tracks[tid] = {
                "id": tid,
                "folder": folder,
                "name": cname,
                "active_note": active_note,
                "mastery": m_info,
            }

    # 2. Subdoctrines
    subdoctrines = []
    seen_canonical = set()
    sub_root = doc_dir / "subdoctrines"
    for fpath in sorted(sub_root.rglob("*.txt")):
        folder = fpath.parent.name
        if folder == "sea":
            folder = "naval"
        text = fpath.read_text(encoding="utf-8-sig")
        for sid, blk in parse_top_blocks(text):
            if sid.endswith("_no_lar"):
                continue  # skip duplicate non-LaR fallback copy
            nkey_m = re.search(r"\bname\s*=\s*([A-Za-z0-9_]+)", blk)
            dkey_m = re.search(r"\bdescription\s*=\s*([A-Za-z0-9_]+)", blk)
            cname = loc.get(nkey_m.group(1), sid) if nkey_m else sid
            desc = loc.get(dkey_m.group(1), "") if dkey_m else ""
            desc = re.sub(r"§[A-Za-z!]", "", desc).replace("\\n", " ").strip()

            track_list = parse_list_block(blk, "track")
            if not track_list:
                tm = re.search(r"\btrack\s*=\s*([A-Za-z0-9_]+)", blk)
                if tm:
                    track_list = [tm.group(1)]
            xp_m = re.search(r"\bxp_cost\s*=\s*(\d+)", blk)
            xp_cost = int(xp_m.group(1)) if xp_m else 100

            avail_raw = extract_named_block(blk, "available")
            avail_text, has_special_avail = humanize_avail(avail_raw, loc)

            xor_list = parse_list_block(blk, "xor")
            m_override = humanize_mastery(extract_named_block(blk, "mastery"))

            # Rewards count & mastery per tier
            rew_blk = extract_named_block(blk, "rewards") or ""
            rew_blocks = parse_top_blocks(rew_blk)
            # Some files use unnamed { ... } blocks inside rewards
            if not rew_blocks and rew_blk:
                rew_count = 0
                rd = 0
                for ch in rew_blk:
                    if ch == "{":
                        if rd == 0:
                            rew_count += 1
                        rd += 1
                    elif ch == "}":
                        rd -= 1
                rew_names = []
            else:
                rew_count = len(rew_blocks)
                rew_names = [loc.get(f"{sid}_{rk}", loc.get(rk, rk)) for rk, _ in rew_blocks]

            m_costs = [int(x) for x in re.findall(r"\bmastery\s*=\s*(\d+)", rew_blk)]
            if m_costs and len(m_costs) == rew_count:
                total_mastery = sum(m_costs)
                tier_desc = f"{rew_count} 级 × {m_costs[0]}（共 {total_mastery}）" if len(set(m_costs)) == 1 else f"{rew_count} 级（共 {total_mastery}）"
            else:
                total_mastery = rew_count * 100
                tier_desc = f"{rew_count} 级 × 100（共 {total_mastery}）"

            vis_raw = extract_named_block(blk, "visible") or ""
            dlcs = re.findall(r'has_dlc\s*=\s*"([^"]+)"', vis_raw)

            primary_track = track_list[0] if track_list else ""
            eff_mastery = m_override if m_override else (tracks.get(primary_track, {}).get("mastery"))

            key_sig = (folder, primary_track, sid)
            if key_sig in seen_canonical:
                continue
            seen_canonical.add(key_sig)
            subdoctrines.append({
                "id": sid,
                "folder": folder,
                "tracks": track_list,
                "track_name": " / ".join(tracks.get(t, {}).get("name", t) for t in track_list),
                "name": cname,
                "desc": desc,
                "xp_cost": xp_cost,
                "rewards_count": rew_count,
                "reward_names": [re.sub(r"§[A-Za-z!]", "", r) for r in rew_names],
                "total_mastery": total_mastery,
                "tier_desc": tier_desc,
                "available_text": avail_text,
                "has_special_avail": has_special_avail,
                "has_mastery_override": m_override is not None,
                "mastery_summary": eff_mastery["summary"] if eff_mastery else "",
                "mastery_mult": eff_mastery["multiplier"] if eff_mastery else 1.0,
                "xor": xor_list,
                "dlcs": dlcs,
            })

    # Resolve XOR Chinese names
    id_to_name = {s["id"]: s["name"] for s in subdoctrines}
    for s in subdoctrines:
        s["xor_names"] = [id_to_name.get(x, x) for x in s["xor"]]

    payload = {
        "version": "1.20.2.0 (Operation Postern)",
        "defines": {
            "DEFAULT_REWARD_MASTERY": 100,
            "BASE_MASTERY_GAIN_TARGET_MANPOWER": 100000,
            "TRAINING_MASTERY_GAIN_FACTOR": 0.1,
            "MAX_MONTHLY_MASTERY_GAIN": 40,
            "MASTERY_BANK_CONVERSION_RATE": 0.25,
            "MASTERY_BANK_MAX": 200,
            "MILITARY_ATTACHE_MASTERY_TRANSFER_FACTOR": 0.1,
            "DOCTRINE_SHARING_BASE_MASTERY_GAIN_MONTHLY": 10,
            "DOCTRINE_SHARING_MONTHLY_MASTERY_GAIN_PER_COMMANDER": 2,
            "THEATER_COMMANDER_UNITS_MASTERY_GAIN_FACTOR_PER_SKILL": 0.01,
        },
        "tracks": list(tracks.values()),
        "subdoctrines": subdoctrines,
    }

    out_path = OUT_DIR / "doctrines.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(tracks)} tracks and {len(subdoctrines)} subdoctrines to {out_path}")
    for f in ("land", "air", "naval", "special_forces"):
        cnt = sum(1 for s in subdoctrines if s["folder"] == f)
        sp = sum(1 for s in subdoctrines if s["folder"] == f and (s["has_special_avail"] or s["has_mastery_override"]))
        print(f"  {f}: {cnt} subdoctrines ({sp} with special trigger or mastery override)")


if __name__ == "__main__":
    main()
