import pathlib
import re

LOC_DIR = pathlib.Path(r"F:\SteamLibrary\steamapps\common\Hearts of Iron IV\localisation\simp_chinese")
CONTENT = pathlib.Path(r"C:\Users\seepath\.gemini\antigravity\scratch\hoi4-compendium\content")

# Hand-verified official Chinese names for tokens whose loc key differs or needs clean phrasing
MANUAL_ZH = {
    # Doctrines (Grand & Sub)
    "grand_battleplan": "决战计划",
    "superior_firepower": "优势火力",
    "new_mobile_warfare": "机动作战",
    "mass_assault": "人海突击",
    "new_battlefield_support": "战场支援",
    "new_operational_integrity": "连续作战",
    "new_strategic_destruction": "战略破坏",
    "new_base_strike": "基地打击",
    "new_fleet_in_being": "存在舰队",
    "new_convoy_raiding": "贸易封锁",
    "fire_concentration": "集中火力",
    "self_propelled_support": "自行式支援",
    "tank_destroyer_force": "自行反坦克炮部队",
    "large_unit_tactics": "大规模部队战术",
    "individual_excellence": "卓越单兵",
    "commandos": "卓越单兵",
    "field_engineering": "野战工程",
    "armored_infantry_support": "装甲步兵支援",
    "grand_assault": "大规模强袭",
    "assault_infantry": "突击步兵",
    "rapid_domination": "快速主导",
    "mobile_infantry": "机动步兵",
    "armored_spearhead": "装甲先锋",
    "mission_type_tactics": "任务型战术",
    "deep_battle": "纵深战斗",
    "peoples_militia": "人民民兵",
    "peoples_war": "人民民兵",
    "anti_tank_frontline": "反坦克前线",
    "guerilla_war": "游击战",
    "infiltration_tactics": "渗透战术",
    "floating_airfields": "海上机场",
    "escort_carrier_support": "护航航母支援",
    "torpedo_primacy": "鱼雷至上",
    "battlecruiser_supremacy": "快速战列舰",
    "capital_hunters": "主力舰猎手",
    "wolfpacks": "狼群战术",
    "support_integrated_operations": "联合作战",
    "massed_carrier_fleet": "航母舰队集群",
    "battleship_antiair_screen": "防空战列舰",
    "anti_aircraft_cruisers": "防空巡洋舰",
    "carrier_battlegroups": "航母战斗群",
    "line_of_battle": "战列线",
    "jeune_ecole": "新战术学派",
    "armored_raiders": "装甲袭击舰",
    "air_subdoctrine_tactical_flexibility": "空域主导权",
    "air_subdoctrine_dogfighting_mastery": "凌空骑士",
    "air_subdoctrine_escort_fighter": "中程护航",
    "air_subdoctrine_flying_artillery": "空中火炮",
    "air_subdoctrine_dive_bombers": "精确打击",
    "air_subdoctrine_carrier_strikes": "海对陆空中支援",
    "rangers_1": "猎兵传统",
    "rangers_2": "游骑兵丛林训练",
    "marines_1": "海军突击队",
    "marines_2": "远征单位",
    "mountaineers_1": "寒冷天气专家",
    "mountaineers_2": "重视山地步兵",
    # Units, Categories & Stats
    "amphibious_heavy_armor": "重型两栖坦克营",
    "category_marines_and_amphibious": "海军陆战队与两栖作战单位",
    "artillery_brigade": "线炮兵营",
    "rocket_artillery_brigade": "火箭炮营",
    "tank_destroyer_brigade": "自行反坦克炮营",
    "sp_artillery_brigade": "自行火炮营",
    "ranger_battalion": "游骑兵营",
    "medium_flame_tank": "中型喷火坦克连",
    "assault_engineer": "突击工兵连",
    "light_tank_recon": "装甲侦察连",
    "anti_air": "支援防空连",
    "land_cruiser": "陆地巡洋舰",
    "heavy_tank_destroyer_support": "重型坦歼支援连",
    "ai_equipment": "AI 蓝图库",
    "starting_SPR_european_core_states": "西班牙欧洲本土核心州",
    "ww_BEL_event_political": "比利时政治事件",
    "combat_width": "战斗宽度",
    "soft_attack": "软攻击",
    "hard_attack": "硬攻击",
    "max_strength": "最大兵力(HP)",
    "org_loss_when_moving": "移动组织度损失",
    "air_superiority_efficiency": "空优任务效率",
    "supply_flow_penalty_factor": "补给流衰减系数",
    "truck_attrition_factor": "卡车损耗系数",
    "additional_brigade_column_size": "额外编制列",
    "battalion_mult": "营级乘算加成",
    "defense_in_depth": "纵深防御",
    # Tank / LC / Plane / Ship modules & hulls
    "secondary_turret_hmg": "副炮塔·重机枪",
    "secondary_turret_small_cannon": "副炮塔·小型加农炮",
    "tank_auto_cannon_2": "改进型机关炮",
    "tank_close_support_gun": "近距支援炮",
    "tank_medium_cannon_2": "改进型中型加农炮",
    "tank_medium_howitzer": "中型榴弹炮",
    "tank_medium_howitzer_2": "改进型中型榴弹炮",
    "tank_heavy_howitzer": "重型榴弹炮",
    "tank_high_velocity_cannon_2": "改进型高速加农炮",
    "tank_high_velocity_cannon_3": "先进型高速加农炮",
    "tank_riveted_armor": "铆接装甲",
    "tank_welded_armor": "焊接装甲",
    "tank_cast_armor": "铸造装甲",
    "armor_skirts": "装甲裙板",
    "smoke_launchers": "烟雾发射器",
    "easy_maintenance": "易维护改装",
    "sloped_armor": "倾斜装甲",
    "petrol_electric": "油电混合动力",
    "squeezebore_adaptor": "锥膛炮转接器",
    "amphibious_drive": "两栖驱动",
    "lc_super_heavy_howitzer": "超重型榴弹炮",
    "lc_heavy_high_velocity_cannons": "重型高速火炮",
    "lc_command_center": "指挥中心",
    "lc_bunker_emplacement": "掩体安放装置",
    "lc_helipad": "直升机坪",
    "small_plane_airframe_2": "1940 改进型小型机身",
    "cv_small_plane_airframe_2": "1940 改进型舰载机机身",
    "airframe_1": "1936 基础机身",
    "airframe_2": "1940 改进机身",
    "airframe_3": "1944 先进机身",
    "airframe_4": "现代机身",
    "aircraft_cannon_2_2x": "双联 II 型机炮",
    "non_strategic_materials_small": "非战略资源材料",
    "heavy_bomb_locks": "重型炸弹挂架",
    "small_bomb_bay": "小型炸弹舱",
    "rocket_rails": "火箭发射轨",
    "dive_brakes_small": "俯冲减速板",
    "torpedo_mounting_2": "中型鱼雷挂架",
    "armor_piercing_bomb_locks": "穿甲炸弹挂架",
    "hull_3": "1940 型潜艇船体",
    "fleet_sub": "舰队潜艇",
    "cruiser_sub": "巡洋潜艇",
    "carrier_sub": "潜水航母",
    "bb_2": "1936 型主力舰船体",
    "ship_torpedo_sub_3": "四联装 533mm 潜艇鱼雷发射管",
    "ship_sub_snorkel_2": "改进型通气管",
    "ship_anechoic_tile": "消声瓦",
    "ship_light_battery_sub": "200mm 潜艇炮组",
    "convoy_raiding_coordination": "破交协同",
    "ship_submarine_deck_space": "潜水航母机库",
    "ship_sonar_3": "先进声呐",
    "ship_depth_charge": "深水炸弹",
    "dp_light_battery": "高平两用轻炮",
    "ship_torpedo_3": "三联装 533mm 鱼雷发射器",
    "ship_light_medium_battery_3": "155mm 轻巡主炮",
    "ship_radar_3": "厘米波火控雷达",
    "ship_armor_cruiser_1": "巡洋舰 1 级装甲",
    "ship_airplane_launcher_2": "改进型水上飞机弹射器",
    "ship_medium_battery": "中型主炮",
    "dp_ship_secondaries_3": "127mm 高平两用副炮",
    "ship_armor_bc_2": "战巡 2 级装甲",
    "ship_deck_space": "航母机库",
    "big_ship_deck_space": "浮动机场跑道",
    "ship_hull_escort_carrier": "护航航母船体",
    "ship_escort_deck_space": "护航航母机库",
    # HQ & Projects & Tech
    "hq_logistics": "联勤参谋小组",
    "hq_field_hospital": "医务参谋小组",
    "hq_air_liaison": "前线空地控制小组",
    "hq_signal": "情讯参谋小组",
    "hq_maintenance": "维修参谋小组",
    "hq_military_police": "宪兵参谋小组",
    "hq_naval_liaison": "海军联络小组",
    "hq_recon": "侦察参谋小组",
    "hq_specops": "特战协调小组",
    "hq_infantry": "步兵总部警卫",
    "hq_motorized": "摩托化总部警卫",
    "hq_medium_armor": "中型装甲总部警卫",
    "tech_engineers": "1 级工兵连",
    "sp_land_military_engineering_vehicles": "军用工程车辆",
    "armored_support_vehicle_1": "装甲支援车",
    "ballistic_missile_equipment_2": "中程弹道导弹",
    # Focuses / Characters / Flags / Decisions (clean Chinese without [TAG.GetName])
    "CZE_assist_austria": "保护奥地利",
    "CZE_balkan_union": "扩张联盟",
    "CZE_return_to_democracy": "重返民主",
    "GER_poland": "保护波兰的无产者",
    "GER_build_the_eastern_bulwark": "建立东部堡垒",
    "GER_danzig_for_guarantees_ww": "但泽换取保障",
    "GER_danzig_or_war": "但泽或战争",
    "GER_incorporate_the_polish_rump_state": "吞并残余的波兰",
    "GER_spheres_of_influence": "势力范围",
    "SOV_demand_eastern_poland": "索取波兰东部",
    "SOV_romanov_reconstruction": "罗曼诺夫王朝复辟",
    "BEL_paul_henri_spaak": "保罗-亨利·斯巴克",
    "CHI_a_party_unified": "全党精诚",
    "CHI_outlaw_opposition_parties": "取缔反对党派",
    "CHI_tsr_restoration_of_the_chinese_empire": "中华帝国复辟",
    "CHL_abide_by_the_francoist_model": "遵守佛朗哥模式",
    "CHL_enforce_the_chilean_identity": "铸就新智利认同",
    "CHL_military_excercises": "军事演习",
    "CHL_promote_pan_hispanic_rhetoric": "宣传泛西班牙裔言论",
    "CHL_the_hispanic_alliance": "西班牙裔联盟",
    "CHL_the_path_to_conquest": "通过征服实现统一",
    "INS_gustav_adolf_ilgen": "古斯塔夫·阿道夫·伊尔根",
    "JAP_giro_senoo": "妹尾义郎",
    "JAP_the_eternal_kingdom": "永恒的帝国",
    "JAP_pure_buddhist_land_tag": "净土佛国政权",
    "PHI_election_overturned": "选举翻盘",
    "PHI_hispanidad_filipina": "西班牙化的菲律宾",
    "PHI_reino_de_filipinas": "菲律宾王国",
    "PHI_revolutionary_regrets": "革命的遗恨",
    "PHI_royal_exiles": "流亡的王室",
    "PHI_war_of_independence": "独立战争",
    "RAJ_elephants_for_the_modern_age": "现代化战象",
    "RAJ_mughal_empire": "莫卧儿帝国",
    "RAJ_sharpen_the_tulwar": "磨砺塔瓦弯刀",
    "RAJ_the_silk_road": "扩大丝绸之路",
    "RAJ_unite_the_subcontinent": "统一次大陆",
    "ROM_purge_the_prison_faction": "清洗监狱派系",
    "form_dacia_category": "重建达契亚决议组",
    "POL_has_capitulated_flag": "波兰已投降状态",
    "ROM_countries_defeated_low_casualties": "低伤亡击败国家计数",
    "SIA_anandas_age": "阿南塔国王年龄",
    # Script condition helpers in guides
    "is_subject": "非附庸国",
    "has_government": "执政意识形态",
    "has_guaranteed": "已保障独立",
    "has_war": "处于战争状态",
    "has_stability": "稳定度",
    "has_war_support": "战争支持度",
    "surrender_progress": "投降进度",
    "has_country_flag": "国家事件标记",
    "any_army_leader": "任一陆军将领",
    # Readable source file names (when referenced in prose)
    "combat_support_subdoctrines.txt": "炮兵与支援子学说数据",
    "special_forces_subdoctrines.txt": "特种部队子学说数据",
    "land_grand_doctrines.txt": "陆军母学说数据",
    "tank_destroyer_brigade.txt": "自行反坦克炮营数据",
    "sp_artillery_brigade.txt": "自行火炮营数据",
    "hq_support.txt": "指挥部参谋数据",
    "land_projects.txt": "陆军特殊项目数据",
    "combat_l_english.yml": "战斗界面本地化文本",
    "china_nationalist_warlord_focus": "国民政府/军阀国策树",
    "china_nationalist_sea": "国民政府新版国策树",
    "china_warlord_sea": "中国军阀新版国策树",
    "czechoslovakia_mu": "捷克斯洛伐克新版国策树",
    "india_goe": "英属印度（GoE）国策树",
}

# Combo replacements (must run BEFORE single token replacements)
COMBOS = [
    (r"`rangers_1\s*/\s*rangers_2`", "**猎兵传统 / 游骑兵丛林训练**"),
    (r"`rangers_1/2`", "**猎兵传统 / 游骑兵丛林训练**"),
    (r"`marines_1/2`", "**海军突击队 / 远征单位**"),
    (r"`mountaineers_1/2`", "**寒冷天气专家 / 重视山地步兵**"),
    (r"`airframe_1/2/3/4`", "1936/1940/1944/现代机身"),
    (r"`airframe_1`", "1936 基础机身"),
    (r"`airframe_2`", "1940 改进机身"),
    (r"`airframe_3`", "1944 先进机身"),
    (r"`airframe_4`", "现代机身"),
    (r"`medium/heavy_tank_destroyer_support`", "中型/重型坦歼支援连"),
    (r"（`engineer`）", ""),
    (r"陆地巡洋舰（`land_cruiser`，", "陆地巡洋舰（"),
    # Remove redundant `（token）` when Chinese name is right before it
    (r"`fire_concentration`（集中火力）", "集中火力"),
    (r"集中火力（`fire_concentration`）", "集中火力"),
    (r"`fire_concentration`（炮 `2.2` 宽）", "**集中火力**（炮 `2.2` 宽）"),
    (r"`fire_concentration`（2\.2宽步炮流）", "集中火力（2.2 宽步炮流）"),
    (r"`grand_battleplan`", "决战计划"),
    (r"`superior_firepower`", "优势火力"),
    (r"`new_mobile_warfare`", "机动作战"),
    (r"`mass_assault`", "人海突击"),
    (r"`new_battlefield_support`", "战场支援"),
    (r"`new_operational_integrity`", "连续作战"),
    (r"`new_base_strike`", "基地打击"),
    (r"`new_fleet_in_being`", "存在舰队"),
    (r"`new_convoy_raiding`", "贸易封锁"),
]


def load_loc_fallback():
    loc = {}
    for p in LOC_DIR.rglob("*.yml"):
        for line in p.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
            m = re.match(r'^\s*([A-Za-z0-9_]+):\d*\s*"((?:[^"\\]|\\.)*)"', line)
            if m:
                val = re.sub(r"§[A-Za-z!]", "", m.group(2)).strip()
                if val and "[" not in val:
                    loc[m.group(1)] = val
    return loc


def clean_markdown(txt: str, mapping: dict) -> str:
    # 1. Explicit combos first
    for pat, rep in COMBOS:
        txt = re.sub(pat, rep, txt)

    # 2. Replace explicit filenames in MANUAL_ZH (longest first)
    for k in sorted((k for k in mapping if "." in k), key=len, reverse=True):
        txt = txt.replace(f"`{k}`", mapping[k])

    # 3. Clean parenthetical patterns: 中文（`id`） or 中文 (`id`) where `id` is in mapping
    #    e.g. 突击工兵连（`assault_engineer`） -> 突击工兵连
    #    e.g. 决战计划 (决战计划) -> 决战计划
    id_keys = sorted((k for k in mapping if "." not in k), key=len, reverse=True)
    id_set = set(id_keys)

    def strip_redundant_paren(m):
        prefix = m.group(1)
        tok = m.group(2)
        if tok in id_set:
            zh = mapping[tok]
            # If prefix already contains at least 2 chars of zh or equals zh, drop the parenthetical ID
            if zh in prefix or any(zh[i : i + 2] in prefix for i in range(max(1, len(zh) - 1))):
                return prefix
            # Otherwise if prefix is an English/short alias or general noun, replace token inside parens with zh
            return f"{prefix}（{zh}）"
        return m.group(0)

    txt = re.sub(r"([^\s，。、；：（(]{1,20})\s*[（(]`([A-Za-z0-9_]+)`[）)]", strip_redundant_paren, txt)

    # 4. Also clean `token`（中文） where Chinese explanation follows immediately
    def strip_leading_id(m):
        tok = m.group(1)
        inner = m.group(2)
        if tok in id_set:
            zh = mapping[tok]
            if zh in inner:
                return inner
            return f"**{zh}**（{inner}）"
        return m.group(0)

    txt = re.sub(r"`([A-Za-z0-9_]+)`\s*[（(]([^）)\n]{2,36})[）)]", strip_leading_id, txt)

    # 5. Clean backticked expressions like `combat_width = -0.8` or `breakthrough = -0.75` or `hq_logistics`
    def replace_backtick_content(m):
        inner = m.group(1)
        # Skip pure file paths like common/defines/00_defines.lua or 00_defines.lua
        if "/" in inner or inner.endswith(".lua") or inner.endswith(".txt") or inner.endswith(".yml"):
            return m.group(0)
        # Exact token match -> return plain Chinese (or bold if it's a doctrine/module? Plain clean text!)
        if inner in id_set:
            return mapping[inner]
        # Replace known tokens inside small code snippets like `combat_width = -0.8` -> `战斗宽度 = -0.8`
        new_inner = inner
        for k in id_keys:
            if k in new_inner:
                new_inner = re.sub(rf"\b{re.escape(k)}\b", mapping[k], new_inner)
        if new_inner != inner:
            return f"`{new_inner}`"
        return m.group(0)

    txt = re.sub(r"`([^`\n]+)`", replace_backtick_content, txt)

    # 6. Clean any bare (unbackticked) exact matches of id_keys (skipping URLs and file paths)
    lines = txt.splitlines()
    out_lines = []
    in_code = False
    for line in lines:
        if line.strip().startswith("```"):
            in_code = not in_code
            out_lines.append(line)
            continue
        if in_code:
            out_lines.append(line)
            continue
        # Protect URLs
        urls = []
        def stash_url(mm):
            urls.append(mm.group(0))
            return f"\x00U{len(urls)-1}\x00"
        l = re.sub(r"https?://\S+", stash_url, line)
        # Protect file paths with slashes or extensions
        paths = []
        def stash_path(mm):
            paths.append(mm.group(0))
            return f"\x00P{len(paths)-1}\x00"
        l = re.sub(r"\b[A-Za-z0-9_./-]+\.(?:txt|lua|yml|md|json|html)\b", stash_path, l)
        l = re.sub(r"\b(?:common|localisation|history)/[A-Za-z0-9_./*-]+\b", stash_path, l)

        for k in id_keys:
            if k in l:
                l = re.sub(rf"\b{re.escape(k)}\b", mapping[k], l)

        for idx, p in enumerate(paths):
            l = l.replace(f"\x00P{idx}\x00", p)
        for idx, u in enumerate(urls):
            l = l.replace(f"\x00U{idx}\x00", u)

        # Deduplicate accidental `（名称）（名称）` or `名称 (名称)` or `名称（名称）`
        l = re.sub(r"([\u4e00-\u9fffA-Za-z0-9·-]{2,16})\s*[（(]\1[）)]", r"\1", l)
        l = re.sub(r"\*\*([^*]+)\*\*\s*[（(]\1[）)]", r"**\1**", l)
        out_lines.append(l)

    return "\n".join(out_lines) + "\n"


def main():
    loc = load_loc_fallback()
    mapping = dict(MANUAL_ZH)
    # Fill any additional official loc keys that weren't in MANUAL_ZH
    for p in sorted(CONTENT.glob("*.md")):
        txt = p.read_text(encoding="utf-8")
        for m in re.finditer(r"\b(?:[a-z][a-z0-9]*(?:_[a-z0-9]+)+|[A-Z]{2,3}_[A-Za-z0-9_]+)\b", txt):
            t = m.group(0)
            if t not in mapping and t in loc:
                mapping[t] = loc[t]

    for p in sorted(CONTENT.glob("*.md")):
        orig = p.read_text(encoding="utf-8")
        cleaned = clean_markdown(orig, mapping)
        p.write_text(cleaned, encoding="utf-8")
        # Check remaining lowercase snake_case outside file paths/urls
        no_paths = re.sub(r"https?://\S+", "", cleaned)
        no_paths = re.sub(r"\b[A-Za-z0-9_./-]+\.(?:txt|lua|yml|md|json|html)\b", "", no_paths)
        no_paths = re.sub(r"\b(?:common|localisation|history)/[A-Za-z0-9_./*-]+\b", "", no_paths)
        rem = sorted(set(re.findall(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b", no_paths)))
        print(f"Localized {p.name}: remaining lowercase snake_case = {rem}")


if __name__ == "__main__":
    main()
