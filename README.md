# 钢铁雄心 4（HOI4 v1.20.2.0）机制典、三军配置与全成就图谱

线上访问：**https://herdmoon.github.io/hoi4-compendium/**

基于本地 **Hearts of Iron IV v1.20.2.0 (Operation Postern)** 源码（`00_defines.lua`、`common/doctrines/`、`common/units/`、`common/ai_equipment/`、`00_static_modifiers.txt`）与 Steam 实测成就进度构建的静态中文速查典与交互计算工具集。

## 包含板块

- **全景总览（`index.html`）**：症状一秒直达表、核心系统因果总图与全站 `Ctrl+K` 秒搜。
- **Ch 01 · 三军配置与编制核验（`ch01-meta.html`）**：陆军编制、装甲设计、空军设计、海军设计、抄作业决策表与 1940 战斗机对阵各时期 AI 交换比。
- **Ch 02 · 陆战伤害、破防、防空炮与泡泡算法（`ch02-land-combat.html`）**：100 攻组织度伤害、乘加算桶表、多师打 1 师共享防御池、师级/省份防空定量公式与战斗泡泡机制。
- **Ch 03 · 补给站、指挥部与特殊项目突破点（`ch03-supply.html`）**：首都补给库/水塔/单格起步与递增衰减算例、Army/Naval HQ 全军光环与突击工兵解锁。
- **Ch 04 · 空战机制、空优效率与和平谈判点数（`ch04-air-peace.html`）**：探测/3v1/空战击落公式、任务效率两层拆解、和会 `1.35×` 总分池与前 5 轮/第 6 轮起冲突退款。
- **★ 新版学说总览与条件浏览器（`doctrines.html`）**：母学说/轨道/里程碑/精通度机制 + 本地直采全部 **14 轨道 / 90 子学说**交互检索。
- **★ 四合一实战公式计算器（`lab.html`）**：陆战破防、师级防空、地块补给流、空战 3v1 交换比实时计算。
- **★ 全成就 35 档路线图（`achievements.html`）**：Steam `229/298` 基准剩余 69 项成就的 35 档随机化排程（已含 *To The Bitter End*，全可玩）与本地进度勾选。
- **前十档深度攻略（`runs-01-10.html`）**：#1 伊朗至 #10 国民政府防废档指南与德苏预设路线核验。

## 本地重建

```bash
python scripts/extract_doctrines.py
python scripts/build_site.py
python scripts/verify_site.py
```
