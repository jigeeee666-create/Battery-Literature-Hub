"""可解释的电池文献初筛规则；只使用题名与摘要，不冒充全文审校。"""
from __future__ import annotations

import re
from typing import Iterable

FACETS = ("systems", "components", "objects", "strategies", "performance")
LI_ION_MATERIAL_TITLE = (
    r"li[- ]rich|lithium[- ]rich|nickel[- ]rich|ni[- ]rich|lifepo\s*4|limnpo4|\blmfp\b|"
    r"li2mno3|licoo2|\blini|\bnc[ma]\b"
)


def has(text: str, pattern: str) -> bool:
    return re.search(pattern, text, flags=re.IGNORECASE) is not None


def _tags() -> dict[str, set[str]]:
    return {facet: set() for facet in FACETS}


def classify_metadata(
    title: str,
    abstract: str = "",
    hint_systems: Iterable[str] = (),
    hint_components: Iterable[str] = (),
) -> dict[str, list[str]]:
    title_text = re.sub(r"[‐‑‒–—−]", "-", title.lower())
    text = re.sub(r"[‐‑‒–—−]", "-", f"{title} {abstract}".lower())
    tags = _tags()
    systems, components = tags["systems"], tags["components"]
    objects, strategies = tags["objects"], tags["strategies"]
    performance = tags["performance"]
    components.update(hint_components)

    li_ion = has(title_text, r"lithium[- ]ion|\bli[- ]ion\b|\blibs?\b")
    li_material = has(title_text, LI_ION_MATERIAL_TITLE)
    li_metal = has(title_text, r"lithium[- ]metal|\bli[- ]metal\b|anode[- ]free|lithium[- ]sulfur|lithium[- ]sulphur|\bli[- ]s\b")
    na_ion = has(title_text, r"sodium[- ]ion|\bna[- ]ion\b|\bsibs?\b")
    na_metal = has(title_text, r"sodium[- ]metal|\bna[- ]metal\b")
    generic_li = has(title_text, r"\blithium\b")
    generic_na = has(title_text, r"\bsodium\b")
    if li_ion or li_material or (generic_li and not li_metal):
        systems.add("锂离子电池")
    if li_metal:
        systems.add("锂金属电池")
    if na_ion or (generic_na and not na_metal):
        systems.add("钠离子电池")
    if na_metal:
        systems.add("钠金属电池")
    if not systems:
        systems.update(hint_systems)

    if has(title_text, r"cathode|positive electrode|正极"):
        components.add("正极")
    if has(title_text, r"anode|negative electrode|负极|current collector"):
        components.add("负极")
    if has(title_text, r"electrolyte|solvent|diluent|电解液"):
        components.add("电解液")
    if has(title_text, r"separator|隔膜"):
        components.add("隔膜")
    if has(title_text, r"\bsei\b|\bcei\b|interphase|interface|界面"):
        components.add("界面")
    if has(title_text, r"full[- ](?:cell|battery)|pouch cell|全电池"):
        components.add("全电池")

    object_rules = [
        (r"li[- ]rich|lithium[- ]rich|li2mno3", "富锂锰基层状氧化物"),
        (r"ni[- ]rich|nickel[- ]rich|high[- ]nickel", "高镍层状氧化物"),
        (r"licoo2|\blco\b", "钴酸锂"),
        (r"lini0?\.5mn1?\.5o4|spinel", "尖晶石氧化物"),
        (r"lifepo\s*4|\blfp\b", "磷酸铁锂"),
        (r"limnpo4|lmfp", "磷酸锰铁锂"),
        (r"prussian (?:blue|white)", "普鲁士蓝／白"),
        (r"sulfur cathode|sulphur cathode|li[- ]s\b", "硫正极"),
        (r"organic cathode", "有机正极"),
        (r"conversion[- ]type cathode", "转化型正极"),
        (r"hard carbon", "硬碳"),
        (r"soft carbon", "软碳"),
        (r"graphite", "石墨"),
        (r"silicon[- ](?:anode|based)|\bsi[- ]anode", "硅基"),
        (r"anode[- ]free", "无负极体系"),
        (r"current collector", "集流体"),
        (r"localized high[- ]concentration|\blhce", "局部高浓电解液"),
        (r"high[- ]concentration electrolyte|\bhce\b", "高浓电解液"),
        (r"ionic liquid", "离子液体"),
        (r"gel polymer electrolyte", "凝胶聚合物电解质"),
        (r"solid polymer electrolyte", "固态聚合物电解质"),
        (r"oxide solid[- ]state electrolyte", "氧化物固态电解质"),
        (r"sulfide solid[- ]state electrolyte", "硫化物固态电解质"),
        (r"halide solid[- ]state electrolyte", "卤化物固态电解质"),
        (r"ceramic[- ]coated|alumina[- ]coated", "陶瓷涂覆隔膜"),
        (r"polymer[- ]coated separator", "聚合物涂覆隔膜"),
        (r"polyolefin|polypropylene|polyethylene", "PE／PP 聚烯烃隔膜"),
        (r"nonwoven|non[- ]woven", "无纺布隔膜"),
        (r"glass fiber separator|glass fibre separator", "玻璃纤维隔膜"),
    ]
    for pattern, label in object_rules:
        if has(text, pattern):
            objects.add(label)
    if li_metal:
        objects.add("锂金属")
    if na_metal:
        objects.add("钠金属")
    if has(text, r"layered oxide|ncm|nca|nmc"):
        objects.add("其他层状氧化物")
    if has(text, r"polyanionic cathode"):
        objects.add("其他聚阴离子正极")
    if has(text, r"alloy(?:ing)?[- ](?:type|based) anode"):
        objects.add("合金型负极")
    if has(text, r"conversion[- ](?:type|based) anode"):
        objects.add("转化型负极")
    if has(text, r"lithium titanate|\blto\b"):
        objects.add("钛基负极")
    if has(text, r"cathode.*electrolyte|positive.*electrolyte|\bcei\b"):
        objects.add("正极－电解液界面")
    if has(text, r"anode.*electrolyte|negative.*electrolyte|\bsei\b"):
        objects.add("负极－电解液界面")
    if li_metal and "界面" in components:
        objects.add("锂金属界面")
    if na_metal and "界面" in components:
        objects.add("钠金属界面")
    if has(text, r"solid[- ]state electrolyte") and "正极" in components:
        objects.add("正极－固态电解质界面")
    if has(text, r"solid[- ]state electrolyte") and "负极" in components:
        objects.add("负极－固态电解质界面")
    if has(text, r"full[- ](?:cell|battery)") and na_ion and "硬碳" in objects:
        objects.add("硬碳钠离子全电池")
    if has(text, r"full[- ](?:cell|battery)") and na_metal:
        objects.add("钠金属全电池")
    if has(text, r"full[- ](?:cell|battery)") and li_metal:
        objects.add("锂金属全电池")
    if has(text, r"full[- ](?:cell|battery)") and "石墨" in objects:
        objects.add("石墨全电池")
    if has(text, r"full[- ](?:cell|battery)") and "硅基" in objects:
        objects.add("硅基全电池")
    if has(text, r"anode[- ]free"):
        objects.add("无负极全电池")
    if has(text, r"pouch cell|large[- ]format|ampere[- ]hour|\bah\b"):
        objects.add("软包／大尺寸验证")

    strategy_rules = [
        (r"surface[- ](?:coating|coated)|coating layer|包覆", "表面包覆"),
        (r"doping|substitution|掺杂", "元素掺杂"),
        (r"defect|vacanc", "缺陷调控"),
        (r"facet engineering|crystal facet", "晶面调控"),
        (r"structural stabili|structure stabili", "结构稳定性"),
        (r"cathode (?:modification|functionalization)", "正极修饰"),
        (r"binder", "粘结剂设计"),
        (r"\bcei\b|cathode electrolyte interphase", "CEI 调控"),
        (r"single[- ]crystal", "单晶化"),
        (r"concentration gradient", "浓度梯度设计"),
        (r"artificial.*(?:sei|solid electrolyte interphase)", "人工 SEI"),
        (r"lithiophilic", "亲锂位点"),
        (r"sodiophilic", "亲钠位点"),
        (r"three[- ]dimensional|\b3d\b", "三维骨架"),
        (r"three[- ]dimensional.*current collector|3d.*current collector", "三维集流体"),
        (r"alloying|alloy[- ]based", "合金化调控"),
        (r"plating|stripping|deposition|dissolution", "沉积／剥离行为"),
        (r"dendrite", "枝晶抑制"),
        (r"prelithiation|pre[- ]lithiation", "预锂化"),
        (r"presodiation|pre[- ]sodiation", "预钠化"),
        (r"solvent (?:design|engineering|screening)", "溶剂设计"),
        (r"lithium salt|lithium[- ]salt", "锂盐设计"),
        (r"sodium salt|sodium[- ]salt", "钠盐设计"),
        (r"additive", "添加剂"),
        (r"localized high[- ]concentration|\blhce", "局部高浓电解液"),
        (r"high[- ]concentration electrolyte|\bhce\b", "高浓电解液"),
        (r"diluent", "稀释剂"),
        (r"solvation", "溶剂化结构"),
        (r"flame[- ]retardan|nonflammable|non[- ]flammable", "阻燃"),
        (r"solid[- ]solid (?:contact|interface)|interface contact", "固态界面接触"),
        (r"ceramic[- ]coated|alumina[- ]coated", "陶瓷涂覆"),
        (r"polymer[- ]coated separator", "聚合物涂覆"),
        (r"surface graft", "表面接枝"),
        (r"ion selectiv", "离子选择性"),
        (r"thermal shutdown|heat[- ]resistant shutdown", "耐热关闭"),
        (r"dendrite.*(?:barrier|blocking)|(?:barrier|blocking).*dendrite", "枝晶阻挡"),
        (r"surface modif", "表面改性"),
    ]
    for pattern, label in strategy_rules:
        if has(text, pattern):
            strategies.add(label)

    performance_rules = [
        (r"high[- ]voltage|high cut[- ]?off|high[- ]cutoff", "高压"),
        (r"fast[- ]charg|rapid[- ]charg", "快充"),
        (r"low[- ]temperature|subzero|sub[- ]zero", "低温"),
        (r"high[- ]temperature|thermal stability", "高温"),
        (r"wide[- ]temperature|varied[- ]temperature", "宽温域"),
        (r"high[- ]loading|high mass loading", "高负载"),
        (r"lean electrolyte", "贫电解液"),
        (r"high[- ]energy|energy density", "高能量密度"),
        (r"long[- ]cycl|long[- ]term cycling|cycle life", "长循环"),
        (r"coulombic efficiency", "高库仑效率"),
        (r"safety|thermal runaway", "安全性"),
        (r"air[- ]stab", "空气稳定性"),
    ]
    for pattern, label in performance_rules:
        if has(text, pattern):
            performance.add(label)

    return {facet: sorted(values) for facet, values in tags.items()}


def has_battery_context(title: str, abstract: str = "") -> bool:
    """检索结果还需在题录中直接出现电化学语境，不能只依赖查询主题提示。"""
    return has(
        f"{title} {abstract}",
        r"batter|electrode|cathode|anode|electrolyte|separator|interphase|current collector|dendrite|electrochemical|charging",
    )


def has_target_scope(title: str) -> bool:
    """只纳入用户指定的锂／钠体系，并排除题名已明确的其他电池体系。"""
    text = re.sub(r"[‐‑‒–—−]", "-", title.lower())
    explicit_target = has(text, r"lithium|sodium|\bli[- ]ion\b|\bna[- ]ion\b|\bli[- ]metal\b|\bna[- ]metal\b|\bli[- ]s\b|anode[- ]free")
    material_target = has(text, rf"hard carbon|prussian (?:blue|white)|{LI_ION_MATERIAL_TITLE}")
    if not explicit_target and not material_target:
        return False
    if has(text, r"zinc|magnesium|calcium|potassium|alumini?um") and not explicit_target:
        return False
    if has(text, r"lithium[- ](?:oxygen|air)|\bli[- ]o2\b") and not has(text, r"lithium[- ]ion|lithium[- ]metal|\bli[- ]ion\b"):
        return False
    if has(text, r"electrodeposition|electrocataly|oxygen evolution|hydrogen evolution|ammonia synthesis|co2 reduction|carbon dioxide reduction|water splitting") and not has(text, r"batter|cathode|anode|\belectrodes?\b"):
        return False
    return has(text, r"batter|\belectrodes?\b|cathode|anode|separator|current collector|electrochemical cell|electrolyte")


COMPONENT_TITLE_PATTERNS = {
    "正极": rf"cathode|positive electrode|prussian (?:blue|white)|{LI_ION_MATERIAL_TITLE}",
    "负极": r"anode|negative electrode|current collector|graphite|hard carbon|silicon[- ](?:anode|based)",
    "电解液": r"electrolyte|solvent|diluent",
    "隔膜": r"separator|membrane",
    "界面": r"interface|interphase|\bsei\b|\bcei\b",
    "全电池": r"full[- ](?:cell|battery)|pouch cell",
}


def topic_title_match(title: str, topic: dict) -> bool:
    """题名本身必须匹配至少一个检索主题，避免数据库模糊搜索造成误收录。"""
    text = re.sub(r"[‐‑‒–—−]", "-", title.lower())
    components = topic.get("components", [])
    if components and not any(has(text, COMPONENT_TITLE_PATTERNS[item]) for item in components):
        return False
    systems = set(topic.get("systems", []))
    if "锂金属电池" in systems and not has(text, r"lithium[- ]metal|\bli[- ]metal\b|anode[- ]free"):
        return False
    if "锂离子电池" in systems and not has(text, rf"lithium|\bli[- ]ion\b|{LI_ION_MATERIAL_TITLE}"):
        return False
    if "钠金属电池" in systems and not has(text, r"sodium[- ]metal|\bna[- ]metal\b"):
        return False
    if "钠离子电池" in systems and not has(text, r"sodium|\bna[- ]ion\b|hard carbon|prussian (?:blue|white)"):
        return False
    return True


def relevance_score(tags: dict[str, list[str]]) -> int:
    return (
        len(tags["systems"]) * 2
        + len(tags["components"]) * 2
        + len(tags["objects"]) * 2
        + len(tags["strategies"])
        + len(tags["performance"])
    )
