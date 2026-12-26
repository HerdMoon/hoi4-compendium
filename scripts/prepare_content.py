import pathlib
import re
import shutil

VAULT = pathlib.Path(r"C:\Users\seepath\Documents\Main-Vault\Game\HOI4")
SCRATCH = pathlib.Path(r"C:\Users\seepath\.gemini\antigravity\brain\89584f43-b37b-428c-8777-2fa573b54e9f\scratch")
PROJ = pathlib.Path(r"C:\Users\seepath\.gemini\antigravity\scratch\hoi4-compendium")
CONTENT = PROJ / "content"
DATA = PROJ / "data"
CONTENT.mkdir(parents=True, exist_ok=True)
DATA.mkdir(parents=True, exist_ok=True)


def sanitize_local_links(md: str) -> str:
    # Convert [label](file:///...) into `label` so published web pages have zero dead local links
    md = re.sub(r"\[([^\]]+)\]\(file:///[^)]+\)", r"`\1`", md)
    # Strip obsidian YAML frontmatter if present
    md = re.sub(r"\A---\r?\n.*?\r?\n---\r?\n+", "", md, flags=re.S)
    return md.strip() + "\n"


def load_qa_blocks():
    raw = (SCRATCH / "qa_full_dump.md").read_text(encoding="utf-8")
    parts = re.split(r"(?m)^## \[L(\d+)\] (USER|ASSISTANT)\r?\n", raw)
    blocks = {}
    for i in range(1, len(parts), 3):
        line_no = int(parts[i])
        role = parts[i + 1]
        body = parts[i + 2].strip()
        if body.endswith("---"):
            body = body[:-3].strip()
        blocks[(line_no, role)] = body
    return blocks


def main():
    # Copy JSON datasets into project data/
    shutil.copy2(SCRATCH / "campaign_plan.json", DATA / "campaign_plan.json")
    shutil.copy2(SCRATCH / "remaining_achievements.json", DATA / "remaining_achievements.json")

    qa = load_qa_blocks()

    # 1. Meta Configuration + 1940 Fighter vs AI trade ratios
    meta_md = sanitize_local_links((VAULT / "现版本三军配置与编制建议（v1.20.2.0）.md").read_text(encoding="utf-8"))
    fighter_qa = sanitize_local_links(qa[(247, "ASSISTANT")])
    meta_full = (
        meta_md
        + "\n---\n\n## 六、 1940 改进机身战斗机 vs 各时期 AI 战斗机理论交换比\n\n"
        + fighter_qa
    )
    (CONTENT / "01_meta_config.md").write_text(meta_full, encoding="utf-8")

    # 2. Land Combat Math + Multi-Div Defense Pool + AA Quantitative + Battle Bubble Math
    land_md = sanitize_local_links((VAULT / "陆战攻击力与组织度伤害公式速查（v1.20.2.0）.md").read_text(encoding="utf-8"))
    aa_qa = sanitize_local_links(qa[(276, "ASSISTANT")])
    bubble_qa = sanitize_local_links(qa[(304, "ASSISTANT")])
    # Extract Q3 (multiple divs attacking 1 div) from L330
    l330 = sanitize_local_links(qa[(330, "ASSISTANT")])
    m_q3 = re.search(r"(### 三、多个师打 1 个师时.*?)(?=\n---\n\n### 四、)", l330, flags=re.S)
    multi_div_sec = m_q3.group(1).replace("### 三、", "## 四、") if m_q3 else ""
    land_full = (
        land_md
        + "\n---\n\n"
        + multi_div_sec
        + "\n\n---\n\n## 五、 防空炮（师级防空与省份防空塔）的定量作用\n\n"
        + aa_qa
        + "\n---\n\n## 六、 战斗泡泡（Battle Bubble）数字与颜色的底层算法\n\n"
        + bubble_qa
    )
    (CONTENT / "02_land_combat.md").write_text(land_full, encoding="utf-8")

    # 3. Supply Mechanics + Army/Naval HQ + Special Project Breakthrough Points & Assault Engineer
    supply_md = sanitize_local_links((VAULT / "地块补给与补给站运作机制详解（v1.20.2.0）.md").read_text(encoding="utf-8"))
    hq_qa = sanitize_local_links(qa[(253, "ASSISTANT")])
    bp_qa = sanitize_local_links(qa[(237, "ASSISTANT")])
    l233 = sanitize_local_links(qa[(233, "ASSISTANT")])
    m_ae = re.search(r"(### 三、快速回答：突击工兵连.*)", l233, flags=re.S)
    ae_sec = m_ae.group(1).replace("### 三、快速回答：", "### 附：") if m_ae else ""
    supply_full = (
        supply_md
        + "\n---\n\n## 七、 集团军指挥部（Army HQ）与海军司令部（Naval HQ）机制详解\n\n"
        + hq_qa
        + "\n---\n\n## 八、 特殊项目突破点（Breakthrough Points）积累机制与突击工兵解锁\n\n"
        + bp_qa
        + "\n---\n\n"
        + ae_sec
    )
    (CONTENT / "03_supply_hq_projects.md").write_text(supply_full, encoding="utf-8")

    # 4. Air Combat, Mission Efficiency & Peace Conference Score
    m_q12 = re.search(r"(### 一、空战的核心机制是什么？.*?)(?=\n---\n\n### 三、)", l330, flags=re.S)
    m_q4 = re.search(r"(### 四、和平谈判的点数.*)", l330, flags=re.S)
    air_part = m_q12.group(1).replace("### 一、", "## 一、").replace("### 二、", "## 二、") if m_q12 else ""
    peace_part = m_q4.group(1).replace("### 四、", "## 三、") if m_q4 else ""
    air_peace_full = (
        "# 空战机制、空优任务效率与和平谈判点数算法（v1.20.2.0）\n\n"
        + air_part
        + "\n\n---\n\n"
        + peace_part
        + "\n"
    )
    (CONTENT / "04_air_peace.md").write_text(air_peace_full, encoding="utf-8")

    # 5. Achievements Roadmap & Top 10 Runs Guide
    ach_md = sanitize_local_links((VAULT / "全成就40档开档路线图（v1.20.2.0）.md").read_text(encoding="utf-8"))
    runs_md = sanitize_local_links((VAULT / "全成就前十档深度攻略与防废档指南.md").read_text(encoding="utf-8"))
    (CONTENT / "05_achievements_roadmap.md").write_text(ach_md, encoding="utf-8")
    (CONTENT / "06_runs_01_to_10.md").write_text(runs_md, encoding="utf-8")

    for p in sorted(CONTENT.glob("*.md")):
        print(f"Prepared {p.name}: {p.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
