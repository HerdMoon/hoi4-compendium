import datetime
import json
import pathlib
import random
import re
import struct
import sys

STEAM_DIR = pathlib.Path(r"g:\program files (x86)\steam\appcache\stats")
SCHEMA_FILE = STEAM_DIR / "UserGameStatsSchema_394360.bin"
USER_FILE = STEAM_DIR / "UserGameStats_141803467_394360.bin"
HOI_DIR = pathlib.Path(r"F:\SteamLibrary\steamapps\common\Hearts of Iron IV")
PROJ_DATA = pathlib.Path(r"C:\Users\seepath\.gemini\antigravity\scratch\hoi4-compendium\data")


def read_cstr(data: bytes, pos: int):
    end = data.index(0, pos)
    return data[pos:end].decode("utf-8", errors="replace"), end + 1


def parse_bvdf(data: bytes, pos: int = 0):
    obj = {}
    n = len(data)
    while pos < n:
        t = data[pos]
        pos += 1
        if t == 8:
            return obj, pos
        key, pos = read_cstr(data, pos)
        if t == 0:
            val, pos = parse_bvdf(data, pos)
        elif t == 1:
            val, pos = read_cstr(data, pos)
        elif t == 2:
            val = struct.unpack_from("<i", data, pos)[0]
            pos += 4
        elif t == 3:
            val = struct.unpack_from("<f", data, pos)[0]
            pos += 4
        elif t in (4, 6):
            val = struct.unpack_from("<I", data, pos)[0]
            pos += 4
        elif t == 7:
            val = struct.unpack_from("<Q", data, pos)[0]
            pos += 8
        else:
            raise ValueError(f"Unknown BVDF type {t} at {pos-1} key={key}")
        obj[key] = val
    return obj, pos


def load_zh_ach_loc():
    loc = {}
    p = HOI_DIR / "localisation" / "simp_chinese" / "achievements_l_simp_chinese.yml"
    if p.exists():
        for line in p.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
            m = re.match(r'^\s*([A-Za-z0-9_]+):\d*\s*"((?:[^"\\]|\\.)*)"', line)
            if m:
                loc[m.group(1)] = re.sub(r"§[A-Za-z!]", "", m.group(2)).strip()
    return loc


def parse_steam_achievements():
    schema, _ = parse_bvdf(SCHEMA_FILE.read_bytes())
    user, _ = parse_bvdf(USER_FILE.read_bytes())

    app_schema = schema.get("394360", schema)
    stats_schema = app_schema.get("stats", {})

    user_root = user.get("cache") or user.get("UserGameStats") or user.get("394360") or user

    unlocked_map = {}
    for uk, uval in user_root.items():
        if isinstance(uval, dict) and "data" in uval:
            mask = uval["data"] & 0xFFFFFFFF
            at = uval.get("AchievementTimes") or {}
            for b in range(32):
                if mask & (1 << b):
                    ts = at.get(str(b), 0)
                    if isinstance(ts, dict):
                        ts = ts.get("time", 0)
                    unlocked_map[f"{uk}:{b}"] = int(ts or 0)

    zh_loc = load_zh_ach_loc()
    all_achs = []
    for sk, so in stats_schema.items():
        if isinstance(so, dict) and "bits" in so:
            for bk, bo in so["bits"].items():
                api = str(bo.get("name", ""))
                disp = bo.get("display") or {}
                en_name = str((disp.get("name") or {}).get("english", ""))
                zh_name = str((disp.get("name") or {}).get("schinese", "")) or zh_loc.get(f"{api}_NAME", "")
                en_desc = str((disp.get("desc") or {}).get("english", ""))
                zh_desc = str((disp.get("desc") or {}).get("schinese", "")) or zh_loc.get(f"{api}_DESC", "")

                mkey = f"{sk}:{bk}"
                is_un = mkey in unlocked_map
                u_time = None
                if is_un and unlocked_map[mkey] > 0:
                    u_time = datetime.datetime.fromtimestamp(
                        unlocked_map[mkey], tz=datetime.timezone.utc
                    ).strftime("%Y-%m-%d")

                all_achs.append({
                    "stat_id": int(sk),
                    "bit_id": int(bk),
                    "api_name": api,
                    "hoi_key": api,
                    "en_name": en_name,
                    "zh_name": zh_name,
                    "en_desc": en_desc,
                    "zh_desc": zh_desc,
                    "unlocked": is_un,
                    "unlock_time": u_time,
                })

    all_achs.sort(key=lambda x: (x["stat_id"], x["bit_id"]))
    unlocked = [a for a in all_achs if a["unlocked"]]
    locked = [a for a in all_achs if not a["unlocked"]]
    return all_achs, unlocked, locked


# Master catalog of clean, non-extreme achievement runs
BASE_CAMPAIGNS = [
    {"id": "BEL_DEM", "tag": "BEL", "country": "比利时", "route": "民主斯巴克·特殊项目种田线", "diff": 1, "dlc_id": "", "achs": ["spaak_of_genius"]},
    {"id": "CZE_FAS", "tag": "CZE", "country": "捷克斯洛伐克", "route": "法西斯“重返民主”速通线", "diff": 1, "dlc_id": "", "achs": ["aint_like_that_now"]},
    {"id": "CHL_HIS", "tag": "CHL", "country": "智利", "route": "法西斯西班牙语大联盟线", "diff": 1, "dlc_id": "", "achs": ["hispanics_of_the_world_unite"]},
    {"id": "PER_POL", "tag": "PER", "country": "伊朗", "route": "和平保障波兰线（建议非史实）", "diff": 1, "dlc_id": "", "achs": ["from_tehran_with_love"]},

    {"id": "PRC_INF", "tag": "PRC", "country": "中共", "route": "延安潜伏渗透快档", "diff": 2, "dlc_id": "", "achs": ["master_infiltrator"]},
    {"id": "ENG_HIS", "tag": "ENG", "country": "英国", "route": "历史民主·市场花园+导弹+通用 5 合 1", "diff": 2, "dlc_id": "", "achs": ["backfire", "a_bridge_too_far", "im_playing_both_sides_so_i_always_come_out_on_top", "doctrine_of_choice", "manifesting_a_better_tomorrow", "from_rags_to_admiral_stripes", "hunt_for_the_desert_fox"]},
    {"id": "SOV_TSR", "tag": "SOV", "country": "苏联", "route": "沙皇罗曼诺夫·热核弹线", "diff": 2, "dlc_id": "", "achs": ["tsar_bomba"]},
    {"id": "JAP_DEM", "tag": "JAP", "country": "日本", "route": "民主外汇·入盟破德线", "diff": 2, "dlc_id": "", "achs": ["an_equivalent_exchange"]},
    {"id": "JAP_BUD", "tag": "JAP", "country": "日本", "route": "净土佛教国线", "diff": 2, "dlc_id": "", "achs": ["paradisus_paradoxum"]},
    {"id": "PHI_MIL", "tag": "PHI", "country": "菲律宾", "route": "民主军事紧急状态·核潜艇线", "diff": 2, "dlc_id": "", "achs": ["declare_military_emergency", "cobalt_sea"]},
    {"id": "AST_ANZ", "tag": "AST", "country": "澳大利亚", "route": "民主同盟·澳新军团死守希腊线", "diff": 2, "dlc_id": "", "achs": ["anzac"]},
    {"id": "ROM_DEM", "tag": "ROM", "country": "罗马尼亚", "route": "民主马纽·4国低伤亡干预线", "diff": 2, "dlc_id": "dlc054_to_the_bitter_end", "achs": ["what_would_maniu_think"]},

    {"id": "GER_STE", "tag": "GER", "country": "德国", "route": "施泰纳反攻·解救布良斯克二合一", "diff": 3, "dlc_id": "", "achs": ["steiner", "saving_private_bryansk", "et_tu_paulus"]},
    {"id": "HUN_LEN", "tag": "HUN", "country": "匈牙利", "route": "共产列宁男孩·远征列宁格勒线", "diff": 3, "dlc_id": "", "achs": ["the_lenin_boys_are_back_in_town"]},
    {"id": "BEL_REX", "tag": "BEL", "country": "比利时", "route": "法西斯雷克斯501军团线", "diff": 3, "dlc_id": "", "achs": ["the_501st_legion"]},
    {"id": "COG_BEL", "tag": "COG", "country": "刚果", "route": "独立反推比利时本土线", "diff": 3, "dlc_id": "", "achs": ["congolese_belgium"]},
    {"id": "CZE_MON", "tag": "CZE", "country": "捷克斯洛伐克", "route": "君主波希米亚·普热米斯尔复兴线", "diff": 3, "dlc_id": "", "achs": ["premyslids_dream", "kutaci"]},
    {"id": "CZE_COM", "tag": "CZE", "country": "捷克斯洛伐克", "route": "共产奥匈大联盟·西伯利亚铁路线", "diff": 3, "dlc_id": "", "achs": ["czechoslovaustrohungarian_union", "first_train_home"]},
    {"id": "IRQ_ALL", "tag": "IRQ", "country": "伊拉克", "route": "基建500油·雪耻巴格达三合一", "diff": 3, "dlc_id": "", "achs": ["cradle_of_civilization", "oil_sheiks", "avenging_the_sack_of_baghdad"]},
    {"id": "RAJ_MUG", "tag": "RAJ", "country": "英属印度", "route": "莫卧儿帝国·大象进罗马+8特工", "diff": 3, "dlc_id": "", "achs": ["media_mughal", "i_shall_either_find_a_way_or_make_one"]},
    {"id": "CHI_FAS", "tag": "CHI", "country": "国民政府", "route": "法西斯抗日·护沿海+300钢钨铬三合一", "diff": 3, "dlc_id": "", "achs": ["its_all_coming_together", "the_coast_is_clear", "a_fullmetal_brotherhood"]},
    {"id": "JAP_ETE", "tag": "JAP", "country": "日本", "route": "永恒帝国全核心线", "diff": 3, "dlc_id": "", "achs": ["the_sun_will_never_set"]},
    {"id": "SIA_ALL", "tag": "SIA", "country": "暹罗", "route": "阿南塔15岁前大泰+四连斩+10王牌三合一", "diff": 3, "dlc_id": "", "achs": ["hail_to_the_king", "grand_siam", "thaifighters"]},
    {"id": "CHL_KIN", "tag": "CHL", "country": "智利", "route": "君主安托万国王·进军巴黎线", "diff": 3, "dlc_id": "", "achs": ["king_of_what"]},

    {"id": "LUX_MAR", "tag": "LUX", "country": "卢森堡", "route": "共产查尔斯·马克思·布鲁塞尔与特里尔", "diff": 4, "dlc_id": "", "achs": ["the_true_successor"]},
    {"id": "CZE_DEM", "tag": "CZE", "country": "捷克斯洛伐克", "route": "民主第二共和国·割地反杀德国线", "diff": 4, "dlc_id": "", "achs": ["i_didnt_hear_no_bell"]},
    {"id": "PER_EMP", "tag": "PER", "country": "伊朗", "route": "阿契美尼德+中东+希腊+帝国坟场四合一", "diff": 4, "dlc_id": "", "achs": ["pesky_greeks", "the_sands_of_time", "the_legacy_of_cyrus_the_great", "graveyard_of_empires"]},
    {"id": "RAJ_EIC", "tag": "RAJ", "country": "英属印度", "route": "东印度公司·双运河+傀儡丘吉尔+七大洲三合一", "diff": 4, "dlc_id": "", "achs": ["its_just_good_business", "oh_how_the_turntables", "im_just_passing_by"]},
    {"id": "KHL_SIK", "tag": "KHL", "country": "卡利斯坦", "route": "锡克独立·全控印度初始领土线", "diff": 4, "dlc_id": "", "achs": ["thats_sikh"]},
    {"id": "XIC_BEI", "tag": "XIC", "country": "张学良(西北军)", "route": "替父报仇→中华帝国→全控蒙古三合一", "diff": 4, "dlc_id": "", "achs": ["i_have_avenged_you_father", "the_neverending_story", "genghis_khant"]},
    {"id": "PHI_SPA", "tag": "PHI", "country": "菲律宾", "route": "西班牙复辟·全核心伊比利亚线", "diff": 4, "dlc_id": "", "achs": ["the_juannines"]},
    {"id": "INS_ALL", "tag": "INS", "country": "印度尼西亚", "route": "马菲印度+爪哇脚本+百商船+伊尔根驻瑞典+击沉暹罗五合一", "diff": 4, "dlc_id": "", "achs": ["no_one_will_notice_the_difference", "java_script", "the_man_of_medan", "maphilindia", "thaitanic"]},
    {"id": "AST_EXP", "tag": "AST", "country": "澳大利亚", "route": "独立扩张·25重坦+新西兰+扬马延+中国省四合一", "diff": 4, "dlc_id": "", "achs": ["walzing_matilda", "the_7th_state", "right_side_up", "a_succulent_chinese_meal"]},
    {"id": "NZL_OLD", "tag": "NZL", "country": "新西兰", "route": "跨洋远征·回归旧西兰线", "diff": 4, "dlc_id": "", "achs": ["old_zealand"]},
    {"id": "ROM_COM", "tag": "ROM", "country": "罗马尼亚", "route": "共产人民革命(无监狱派)·傀儡苏联线", "diff": 4, "dlc_id": "dlc054_to_the_bitter_end", "achs": ["before_1947"]},
    {"id": "ROM_DAC", "tag": "ROM", "country": "罗马尼亚", "route": "达契亚王国+巴尔干统一+三都罗马尼亚三合一", "diff": 4, "dlc_id": "dlc054_to_the_bitter_end", "achs": ["dacii", "rome_mania", "balkan_domination"]},

    {"id": "AFG_ALL", "tag": "AFG", "country": "阿富汗", "route": "喜马拉雅+圣地+击溃苏联三合一", "diff": 5, "dlc_id": "", "achs": ["this_achievement_is_dedicated_to_the_brave_soldiers_of", "i_have_the_high_ground", "savior_of_the_holy_lands"]},
    {"id": "PRC_BRY", "tag": "PRC", "country": "中共", "route": "大逃杀90天双线破国日+全中国核心", "diff": 5, "dlc_id": "", "achs": ["battle_royale", "the_winner_takes_it_all"]},
    {"id": "CHL_COM", "tag": "CHL", "country": "智利", "route": "共产加州+环太平洋智利大帝国双合一", "diff": 5, "dlc_id": "", "achs": ["red_hot_chile_peppers", "chilean_empire"]},
    {"id": "CHL_MAP", "tag": "CHL", "country": "智利", "route": "马普切原住民·彻底去殖民化美洲线", "diff": 5, "dlc_id": "", "achs": ["america_decolonized"]},
]


def schedule_campaigns(campaigns, seed=20261231):
    rng = random.Random(seed)
    best_order = None
    best_pen = 10**9

    n = len(campaigns)
    for _ in range(800):
        scored = []
        for c in campaigns:
            noise = (rng.random() + rng.random() - 1.0) * 2.25
            scored.append((c["diff"] * 1.35 + noise, c))
        scored.sort(key=lambda x: x[0])
        arr = [c for _, c in scored]

        # Local swap optimization for tag spacing
        for _pass in range(25):
            for i in range(n - 1):
                t1 = arr[i]["tag"]
                conflict = any(i + d < n and arr[i + d]["tag"] == t1 for d in (1, 2))
                if conflict:
                    best_j = -1
                    best_local = 10**9
                    idx_a = i + 1
                    for j in range(max(1, i - 6), min(n, i + 7)):
                        if j == i:
                            continue
                        arr[idx_a], arr[j] = arr[j], arr[idx_a]
                        p = 0
                        for k in range(n):
                            for dd in (1, 2, 3):
                                if k + dd < n and arr[k]["tag"] == arr[k + dd]["tag"]:
                                    p += 10000 if dd == 1 else (150 if dd == 2 else 15)
                        if p < best_local:
                            best_local = p
                            best_j = j
                        arr[idx_a], arr[j] = arr[j], arr[idx_a]
                    if best_j >= 0:
                        arr[idx_a], arr[best_j] = arr[best_j], arr[idx_a]

        # Evaluate penalty
        pen = 0
        if arr[0]["diff"] > 2:
            pen += 600
        s1_end = max(1, n // 3)
        s2_end = max(s1_end + 1, (2 * n) // 3)
        early_hard = sum(1 for c in arr[:s1_end] if c["diff"] >= 4)
        early_easy = sum(1 for c in arr[:s1_end] if c["diff"] <= 2)
        mid_easy = sum(1 for c in arr[s1_end:s2_end] if c["diff"] <= 2)
        late_hard = sum(1 for c in arr[s2_end:] if c["diff"] >= 4)
        if early_hard < 1 or early_hard > 3:
            pen += 90
        if early_easy < max(3, s1_end // 2):
            pen += 90
        if mid_easy < 1 or mid_easy > 3:
            pen += 60
        if late_hard < max(5, (n - s2_end) // 2):
            pen += 90
        for k in range(n):
            for dd in (1, 2, 3):
                if k + dd < n and arr[k]["tag"] == arr[k + dd]["tag"]:
                    pen += 10000 if dd == 1 else (250 if dd == 2 else 25)
        if pen < best_pen:
            best_pen = pen
            best_order = list(arr)

    return best_order, best_pen


def main():
    old_ra = json.loads((PROJ_DATA / "remaining_achievements.json").read_text(encoding="utf-8-sig"))
    old_locked_apis = {a["api_name"] for a in old_ra.get("locked", [])}

    all_achs, unlocked, locked = parse_steam_achievements()
    locked_map = {a["api_name"]: a for a in locked}
    newly_unlocked = [a for a in unlocked if a["api_name"] in old_locked_apis]

    print(f"TOTAL STEAM ACHIEVEMENTS: {len(all_achs)}")
    print(f"UNLOCKED: {len(unlocked)} (was {old_ra.get('unlocked_count')})")
    print(f"LOCKED:   {len(locked)} (was {old_ra.get('locked_count')})")
    print(f"NEWLY UNLOCKED ({len(newly_unlocked)}):")
    for a in newly_unlocked:
        print(f"  + [{a['unlock_time']}] {a['api_name']} | {a['en_name']} ({a['zh_name']})")

    # Check installed DLCs
    installed_dlcs = {p.name for p in (HOI_DIR / "dlc").iterdir() if p.is_dir()}
    has_ttbe = "dlc054_to_the_bitter_end" in installed_dlcs
    print(f"Has To The Bitter End (dlc054): {has_ttbe}")

    # Filter BASE_CAMPAIGNS against currently locked achievements
    active_playable = []
    active_missing_dlc = []
    covered = set()

    for c in BASE_CAMPAIGNS:
        rem_achs = [aid for aid in c["achs"] if aid in locked_map]
        if not rem_achs:
            print(f"  [COMPLETED CAMPAIGN DROPPED] {c['id']} ({c['country']} - {c['route']})")
            continue
        for aid in rem_achs:
            covered.add(aid)
        entry = {
            "id": c["id"],
            "tag": c["tag"],
            "country": c["country"],
            "route": c["route"],
            "diff": c["diff"],
            "dlc": "" if (not c["dlc_id"] or c["dlc_id"] in installed_dlcs) else "To The Bitter End",
            "achs": rem_achs,
        }
        if entry["dlc"]:
            active_missing_dlc.append(entry)
        else:
            active_playable.append(entry)

    uncovered = [k for k in locked_map if k not in covered]
    if uncovered:
        print("ERROR: Uncovered locked achievements:", uncovered)
        sys.exit(1)

    order, pen = schedule_campaigns(active_playable, seed=20261231)
    print(f"\nNEW RANDOMIZED SCHEDULE: {len(order)} playable + {len(active_missing_dlc)} missing-DLC (penalty={pen})")
    for idx, c in enumerate(order, 1):
        stars = "★" * c["diff"] + "☆" * (5 - c["diff"])
        names = " | ".join(locked_map[a]["en_name"] for a in c["achs"])
        print(f"  {idx:2d}. [{c['tag']}] {c['country']} ({c['route']}) {stars} [{len(c['achs'])}个] -> {names}")

    # Save fresh JSONs
    ra_out = {
        "total": len(all_achs),
        "unlocked_count": len(unlocked),
        "locked_count": len(locked),
        "unlocked": unlocked,
        "locked": locked,
    }
    (PROJ_DATA / "remaining_achievements.json").write_text(
        json.dumps(ra_out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    cp_out = {
        "seed": 20261231,
        "updated_at": "2026-12-31",
        "has_ttbe": has_ttbe,
        "newly_unlocked": [a["api_name"] for a in newly_unlocked],
        "playable_order": order,
        "ttbe_order": active_missing_dlc,
    }
    (PROJ_DATA / "campaign_plan.json").write_text(
        json.dumps(cp_out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("\nSaved updated remaining_achievements.json and campaign_plan.json!")


if __name__ == "__main__":
    main()
