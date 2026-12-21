import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
raw = json.loads((ROOT / "src/data/openalex-papers.json").read_text(encoding="utf-8"))

# 中文题名、简读和标签由题录及摘要人工整理，用作原型的分类测试集。
C = {
"10.1016/j.xcrp.2020.100119": dict(zh="锂金属负极人工固态电解质界面膜的设计原则", systems=["锂金属电池"], components=["负极","界面"], objects=["锂金属","负极－电解液界面"], strategies=["人工 SEI","表面改性","枝晶抑制"], performance=["高库仑效率","长循环","高能量密度"], summary="围绕人工 SEI 的离子传导、机械稳定性、均匀性和界面接触，梳理抑制枝晶与死锂、提升锂金属循环效率的设计原则。", reason="题名与摘要均明确以锂金属负极人工 SEI 设计为主题。"),
"10.1021/acs.chemmater.7b01496": dict(zh="利用复合人工固态电解质界面膜稳定锂金属负极", systems=["锂金属电池"], components=["负极","界面"], objects=["锂金属","负极－电解液界面"], strategies=["人工 SEI","表面改性","沉积／剥离行为","枝晶抑制"], performance=["长循环"], summary="构建兼具机械强度与柔韧性的复合人工 SEI，减少锂与电解液的持续副反应，并改善反复沉积／剥离过程中的界面稳定性。", reason="研究对象为锂金属表面的复合人工 SEI。"),
"10.1002/adma.201504526": dict(zh="用于稳定锂金属负极的人工固态电解质界面膜", systems=["锂金属电池"], components=["负极","界面"], objects=["锂金属","负极－电解液界面"], strategies=["人工 SEI","表面改性","沉积／剥离行为","枝晶抑制"], performance=["长循环"], summary="在锂表面构筑可传导锂离子且具有较高杨氏模量的 Li₃PO₄ 人工 SEI，以减少电解液副反应并抑制循环中的锂枝晶生长。", reason="摘要明确给出 Li₃PO₄ 人工 SEI 及其作用。"),
"10.1038/s41560-018-0237-6": dict(zh="面向实用锂金属电池的 Langmuir–Blodgett 人工固态电解质界面膜", systems=["锂金属电池"], components=["负极","界面"], objects=["锂金属","负极－电解液界面"], strategies=["人工 SEI","表面改性"], performance=[], summary="题录显示研究采用 Langmuir–Blodgett 方法构筑人工 SEI，服务于实用锂金属电池的界面稳定；具体结构和性能仍需结合摘要或全文复核。", reason="仅依据题名分类，具体性能标签暂不自动添加。", pending=True),
"10.1016/j.jpowsour.2024.235599": dict(zh="通过面容量平衡延长层状氧化物／硬碳钠离子电池寿命", systems=["钠离子电池"], components=["正极","负极","全电池"], objects=["其他层状氧化物","硬碳","硬碳钠离子全电池"], strategies=[], performance=["长循环"], summary="以 NaNi₁/₃Fe₁/₃Mn₁/₃O₂｜硬碳全电池为对象改变 N/P 比，结合三电极测量分析循环衰减和失效机制，提出通过正负极面容量平衡延长寿命的设计方法。", reason="摘要明确为层状氧化物／硬碳钠离子全电池的 N/P 比优化。"),
"10.1149/1945-7111/adef82": dict(zh="过渡金属氧化物／硬碳钠离子电池中的电解液降解产物", systems=["钠离子电池"], components=["负极","电解液","界面","全电池"], objects=["硬碳","其他层状氧化物","常规液态电解液","负极－电解液界面"], strategies=[], performance=[], summary="针对过渡金属氧化物／硬碳钠离子全电池，提取并分析循环后的电解液，关联电解液降解、负极 SEI 持续重构与容量损失。", reason="摘要明确涉及硬碳全电池、电解液降解与负极 SEI。"),
"10.1088/2516-1083/aba5f5": dict(zh="用于钠离子电池及其他体系的硬碳材料", systems=["钠离子电池"], components=["负极"], objects=["硬碳"], strategies=[], performance=[], summary="综述硬碳用于钠离子负极的储钠机制、结构设计与性能提升路径，并讨论低成本、高性能硬碳负极面临的关键问题。", reason="综述主题为钠离子电池硬碳负极。"),
"10.1016/j.powera.2025.100199": dict(zh="低倍率循环诱导商用 NFM／硬碳钠离子电池过度嵌钠与脱钠", systems=["钠离子电池"], components=["正极","负极","全电池"], objects=["其他层状氧化物","硬碳","硬碳钠离子全电池"], strategies=[], performance=[], summary="研究商用 NFM｜硬碳电池在低倍率循环中的异常容量增长，指出正极额外相变及电极过度嵌钠／脱钠现象，即使电池仍处在厂商规定的电压范围内也会发生。", reason="摘要明确为商用钠离子全电池及低倍率循环行为。"),
"10.1149/1945-7111/abd60e": dict(zh="综述：锂电池中的局部高浓电解液", systems=["锂离子电池","锂金属电池"], components=["电解液","界面"], objects=["局部高浓电解液","负极－电解液界面"], strategies=["局部高浓电解液","稀释剂","溶剂化结构"], performance=["长循环"], summary="梳理局部高浓电解液通过稀释剂保留高浓盐局部溶剂化结构的设计思路，重点讨论其在石墨、锂金属等负极及高要求界面中的应用。", reason="题名和摘要均明确为锂电池 LHCE 与界面综述。"),
"10.1021/acsenergylett.3c00004": dict(zh="基于给体数的局部高浓电解液设计", systems=["锂离子电池","锂金属电池"], components=["电解液"], objects=["局部高浓电解液","高浓电解液"], strategies=["溶剂设计","局部高浓电解液","高浓电解液","稀释剂","溶剂化结构"], performance=[], summary="以溶剂给体数为设计变量筛选稀释剂，在降低盐含量和体系黏度的同时维持高浓电解液的局部溶剂化结构，为 LHCE 配方设计提供可量化依据。", reason="摘要明确讨论给体数、稀释剂和 LHCE 局部结构。"),
"10.1016/j.ensm.2025.104378": dict(zh="面向可充电电池的局部高浓电解液", systems=["锂离子电池","锂金属电池"], components=["电解液"], objects=["局部高浓电解液"], strategies=["局部高浓电解液","稀释剂","溶剂化结构"], performance=[], summary="题录显示为局部高浓电解液综述，暂按锂电池电解液方向归档；涉及的具体电池体系、配方和性能结论需要进一步核对摘要。", reason="无摘要，当前仅保留高把握的电解液分类并进入待审核。", pending=True),
"10.1021/acsenergylett.3c01662": dict(zh="锂基电池（局部）高浓电解液中的离子传输", systems=["锂离子电池","锂金属电池"], components=["电解液"], objects=["局部高浓电解液","高浓电解液"], strategies=["局部高浓电解液","高浓电解液","溶剂化结构"], performance=["高能量密度"], summary="结合电泳核磁与电化学方法测量 HCE／LHCE 的完整传输参数，分析独特溶剂化结构与锂离子迁移、界面性质之间的关系。", reason="摘要明确研究 HCE／LHCE 的溶剂化结构与离子传输。"),
"10.1016/j.jpowsour.2012.10.082": dict(zh="含锂离子 SiO₂ 颗粒制备的高性能陶瓷涂覆隔膜", systems=["锂离子电池"], components=["隔膜"], objects=["陶瓷涂覆隔膜","PE／PP 聚烯烃隔膜"], strategies=["陶瓷涂覆"], performance=[], summary="题录表明研究以含锂离子的 SiO₂ 颗粒构建陶瓷涂覆隔膜；具体离子传输、热稳定性和电化学提升幅度需结合摘要或全文复核。", reason="依据题名归入陶瓷涂覆隔膜，性能标签待复核。", pending=True),
"10.1016/j.jpowsour.2015.06.106": dict(zh="陶瓷／共聚酰亚胺涂覆聚丙烯隔膜的协同热稳定化", systems=["锂离子电池"], components=["隔膜"], objects=["陶瓷涂覆隔膜","聚合物涂覆隔膜","PE／PP 聚烯烃隔膜"], strategies=["陶瓷涂覆","聚合物涂覆"], performance=["高温","安全性"], summary="通过陶瓷与共聚酰亚胺涂层协同改善聚丙烯隔膜的热稳定性，属于面向锂离子电池安全的复合涂覆隔膜设计。", reason="题名明确给出聚丙烯基体、双涂层与热稳定目标。", pending=True),
"10.1021/acsomega.0c05037": dict(zh="用于提升锂离子电池安全性的无粘结剂薄层陶瓷涂覆隔膜", systems=["锂离子电池"], components=["隔膜"], objects=["陶瓷涂覆隔膜"], strategies=["陶瓷涂覆"], performance=["高温","安全性"], summary="在隔膜表面构筑无粘结剂 Al₂O₃ 薄层，针对聚烯烃隔膜热稳定性不足带来的安全风险进行改善，兼顾薄型化与耐热安全。", reason="摘要明确为无粘结剂 Al₂O₃ 薄层及隔膜热安全。"),
"10.53619/kobs.2021.12.1.2.106": dict(zh="不同陶瓷种类对锂离子电池陶瓷涂覆隔膜物理与电化学性能的影响", systems=["锂离子电池"], components=["隔膜"], objects=["陶瓷涂覆隔膜","PE／PP 聚烯烃隔膜"], strategies=["陶瓷涂覆"], performance=["安全性"], summary="比较 Al₂O₃、Mg(OH)₂ 和 AlOOH 涂层。三类隔膜在离子传导、耐热和电化学特性上总体相近，但含羟基的 Mg(OH)₂ 与 AlOOH 在阻燃性方面优于 Al₂O₃。", reason="原摘要比较三种陶瓷涂层并报告阻燃差异。"),
"10.1016/j.jpowsour.2016.04.118": dict(zh="高压 LiNi₀.₅Mn₁.₅O₄ 正极的表面改性碳纳米管涂层", systems=["锂离子电池"], components=["正极","界面"], objects=["尖晶石氧化物","正极－电解液界面"], strategies=["表面包覆","正极修饰","CEI 调控"], performance=["高压"], summary="以表面改性碳纳米管包覆尖晶石 LiNi₀.₅Mn₁.₅O₄ 正极，面向高电压下的界面与导电网络优化；具体性能数据待摘要复核。", reason="题名明确给出高压尖晶石正极与表面包覆策略。", pending=True),
"10.1016/j.electacta.2016.02.156": dict(zh="锆取代与聚吡咯表面包覆协同改性 LiNi₀.₅Co₀.₂Mn₀.₃O₂ 正极", systems=["锂离子电池"], components=["正极","界面"], objects=["其他层状氧化物","正极－电解液界面"], strategies=["元素掺杂","表面包覆","正极修饰"], performance=["高压"], summary="将 Zr 体相取代与聚吡咯表面包覆结合，对 NCM523 层状正极进行协同改性，以改善高电压条件下的电化学表现。", reason="题名明确包含层状正极、Zr 取代、表面包覆和高压工况。", pending=True),
"10.1016/j.est.2026.121805": dict(zh="热诱导碳导电层包覆高镍正极以提升高截止电压锂离子电池性能", systems=["锂离子电池"], components=["正极","界面"], objects=["高镍层状氧化物","正极－电解液界面"], strategies=["表面包覆","正极修饰","CEI 调控"], performance=["高压"], summary="通过热诱导方式在高镍正极表面形成碳导电层，面向高截止电压下的导电与界面稳定需求；具体循环指标仍需摘要或全文核验。", reason="题名明确给出高镍正极、碳层包覆和高截止电压。", pending=True),
"10.1002/adma.201605807": dict(zh="正极表面包覆技术在高能锂离子及其他电池体系中的应用前景", systems=["锂离子电池","钠离子电池"], components=["正极","界面"], objects=["正极－电解液界面"], strategies=["表面包覆","正极修饰","结构稳定性"], performance=["高能量密度","宽温域"], summary="综述表面包覆抑制正极颗粒表面相变和开裂的作用，覆盖锂、钠、钾及多价离子电池，并讨论其在高能量和变温应用中的设计价值。", reason="摘要明确涉及锂／钠体系、表面包覆、高能量和变温应用。"),
"10.1016/j.ensm.2017.10.012": dict(zh="用于无枝晶锂金属负极的三维馅饼状集流体", systems=["锂金属电池"], components=["负极"], objects=["锂金属","集流体"], strategies=["三维骨架","三维集流体","沉积／剥离行为","枝晶抑制"], performance=[], summary="利用三维馅饼状集流体调节锂的沉积空间与局部电流分布，目标是缓解枝晶形成并提高锂金属负极的沉积稳定性。", reason="题名明确为三维集流体与无枝晶锂金属负极。", pending=True),
"10.1021/acsami.1c03997": dict(zh="基于高性能三维负极集流体的 3D 打印锂金属全电池", systems=["锂金属电池"], components=["负极","全电池"], objects=["锂金属","集流体","锂金属全电池"], strategies=["三维骨架","三维集流体","沉积／剥离行为","枝晶抑制"], performance=[], summary="以 3D 打印构建铜网负极集流体，结合原位观察和模拟阐明锂离子沉积行为；大孔结构有助于电解液传输并为沉积提供空间，进一步用于锂金属全电池。", reason="摘要明确包含三维铜网、沉积机理和全电池。"),
"10.1016/j.jpowsour.2025.236200": dict(zh="通过超低铂用量修饰三维集流体构建稳定锂金属负极", systems=["锂金属电池"], components=["负极","界面"], objects=["锂金属","集流体","负极－电解液界面"], strategies=["三维集流体","表面改性","亲锂位点","沉积／剥离行为"], performance=[], summary="题录显示以超低量 Pt 修饰三维集流体，利用表面位点与三维结构稳定锂金属负极；亲锂机制和沉积指标需进一步复核。", reason="依据题名分类，性能标签待摘要核验。", pending=True),
"10.1016/j.mtener.2023.101341": dict(zh="用于无负极锂金属电池的超三维亲锂铜基集流体", systems=["锂金属电池"], components=["负极","界面","全电池"], objects=["锂金属","集流体","无负极体系","无负极全电池"], strategies=["三维骨架","三维集流体","亲锂位点","沉积／剥离行为"], performance=["高能量密度"], summary="以超三维亲锂铜基集流体调控无负极锂金属电池中的锂沉积，集流体结构与亲锂表面共同服务于有限锂源下的界面稳定。", reason="题名明确为无负极锂金属体系、三维结构与亲锂铜集流体。", pending=True),
}

papers = []
for work in raw:
    doi = work["doi"]
    if doi not in C:
        continue
    item = C[doi]
    papers.append({
        "id": work["id"].rsplit("/", 1)[-1],
        "doi": doi,
        "title": work["title"],
        "titleZh": item["zh"],
        "authors": work["authors"],
        "journal": work["journal"],
        "date": work["date"],
        "cites": work["cites"],
        "url": work["url"],
        "pdf": work["pdf"],
        "source": "OpenAlex",
        "sourceId": work["id"],
        "type": work["type"],
        "systems": item["systems"],
        "components": item["components"],
        "objects": item["objects"],
        "strategies": item["strategies"],
        "performance": item["performance"],
        "summary": item["summary"],
        "summaryBasis": "题录简读 · 待摘要复核" if item.get("pending") else "归纳自原摘要 · 非完整译文",
        "reviewStatus": "待审核" if item.get("pending") else "已收录",
        "classificationReason": item["reason"],
        "classic": work["cites"] >= 500 or int(work["date"][:4]) <= 2021,
    })

papers.sort(key=lambda row: row["date"], reverse=True)
out = ROOT / "public/data/papers.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(papers, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Wrote {len(papers)} curated papers to {out}")
