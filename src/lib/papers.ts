import type { Paper } from '../types'

function has(text: string, pattern: RegExp) {
  return pattern.test(text)
}

function cleanMarkup(value = '') {
  const doc = new DOMParser().parseFromString(value, 'text/html')
  return (doc.body.textContent || '').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim()
}

export function classifyMetadata(title: string, abstract: string) {
  const text = `${title} ${abstract}`.toLowerCase()
  const systems = new Set<string>()
  const components = new Set<string>()
  const objects = new Set<string>()
  const strategies = new Set<string>()
  const performance = new Set<string>()

  const sodium = has(text, /sodium[- ](?:ion|metal)|\bsibs?\b|\bna[- ]ion/)
  const sodiumMetal = has(text, /sodium[- ]metal|\bna[- ]metal/)
  const lithium = has(text, /lithium|\bli[- ]ion|\blib\b/)
  const lithiumMetal = has(text, /lithium[- ]metal|\bli[- ]metal|anode[- ]free/)
  if (sodium) systems.add(sodiumMetal ? '钠金属电池' : '钠离子电池')
  if (sodiumMetal) systems.add('钠金属电池')
  if (lithium) systems.add(lithiumMetal ? '锂金属电池' : '锂离子电池')
  if (lithiumMetal) systems.add('锂金属电池')

  if (has(text, /cathode|positive electrode|正极/)) components.add('正极')
  if (has(text, /anode|negative electrode|负极|current collector/)) components.add('负极')
  if (has(text, /electrolyte|solvent|diluent|电解液/)) components.add('电解液')
  if (has(text, /separator|隔膜/)) components.add('隔膜')
  if (has(text, /\bsei\b|\bcei\b|interphase|interface|界面/)) components.add('界面')
  if (has(text, /full[- ](?:cell|battery)|pouch cell|全电池/)) components.add('全电池')

  if (has(text, /li[- ]rich|lithium[- ]rich|li2mno3/)) objects.add('富锂锰基层状氧化物')
  if (has(text, /ni[- ]rich|nickel[- ]rich|high[- ]nickel/)) objects.add('高镍层状氧化物')
  if (has(text, /lini0?\.5mn1?\.5o4|spinel/)) objects.add('尖晶石氧化物')
  if (has(text, /lifepo4|\blfp\b/)) objects.add('磷酸铁锂')
  if (has(text, /hard carbon/)) objects.add('硬碳')
  if (has(text, /graphite/)) objects.add('石墨')
  if (has(text, /silicon[- ](?:anode|based)|\bsi[- ]anode/)) objects.add('硅基')
  if (lithiumMetal) objects.add('锂金属')
  if (sodiumMetal) objects.add('钠金属')
  if (has(text, /anode[- ]free/)) objects.add('无负极体系')
  if (has(text, /current collector/)) objects.add('集流体')
  if (has(text, /localized high[- ]concentration|\blhce/)) objects.add('局部高浓电解液')
  if (has(text, /high[- ]concentration electrolyte|\bhce\b/)) objects.add('高浓电解液')
  if (has(text, /ceramic[- ]coated|alumina[- ]coated/)) objects.add('陶瓷涂覆隔膜')
  if (has(text, /polyolefin|polypropylene|polyethylene/)) objects.add('PE／PP 聚烯烃隔膜')
  if (has(text, /full[- ](?:cell|battery)/) && sodium) objects.add('硬碳钠离子全电池')
  if (has(text, /full[- ](?:cell|battery)/) && lithiumMetal) objects.add('锂金属全电池')
  if (has(text, /anode[- ]free/)) objects.add('无负极全电池')
  if (has(text, /cathode.*electrolyte|positive.*electrolyte|\bcei\b/)) objects.add('正极－电解液界面')
  if (has(text, /anode.*electrolyte|negative.*electrolyte|\bsei\b/)) objects.add('负极－电解液界面')

  if (has(text, /surface[- ](?:coating|coated)|coating layer|包覆/)) strategies.add('表面包覆')
  if (has(text, /doping|substitution|掺杂/)) strategies.add('元素掺杂')
  if (has(text, /defect|vacanc/)) strategies.add('缺陷调控')
  if (has(text, /artificial.*(?:sei|solid electrolyte interphase)/)) strategies.add('人工 SEI')
  if (has(text, /\bcei\b|cathode electrolyte interphase/)) strategies.add('CEI 调控')
  if (has(text, /lithiophilic/)) strategies.add('亲锂位点')
  if (has(text, /sodiophilic/)) strategies.add('亲钠位点')
  if (has(text, /three[- ]dimensional|\b3d\b/)) strategies.add('三维骨架')
  if (has(text, /three[- ]dimensional.*current collector|3d.*current collector/)) strategies.add('三维集流体')
  if (has(text, /plating|stripping|deposition|dissolution/)) strategies.add('沉积／剥离行为')
  if (has(text, /dendrite/)) strategies.add('枝晶抑制')
  if (has(text, /localized high[- ]concentration|\blhce/)) strategies.add('局部高浓电解液')
  if (has(text, /diluent/)) strategies.add('稀释剂')
  if (has(text, /solvation/)) strategies.add('溶剂化结构')
  if (has(text, /ceramic[- ]coated|alumina[- ]coated/)) strategies.add('陶瓷涂覆')
  if (has(text, /surface modif/)) strategies.add('表面改性')

  if (has(text, /high[- ]voltage|high cut[- ]?off|high[- ]cutoff/)) performance.add('高压')
  if (has(text, /fast[- ]charg|rapid[- ]charg/)) performance.add('快充')
  if (has(text, /low[- ]temperature|subzero|sub[- ]zero/)) performance.add('低温')
  if (has(text, /high[- ]temperature|thermal stability/)) performance.add('高温')
  if (has(text, /wide[- ]temperature|varied[- ]temperature/)) performance.add('宽温域')
  if (has(text, /high[- ]loading|high mass loading/)) performance.add('高负载')
  if (has(text, /lean electrolyte/)) performance.add('贫电解液')
  if (has(text, /high[- ]energy|energy density/)) performance.add('高能量密度')
  if (has(text, /long[- ]cycl|long[- ]term cycling|cycle life/)) performance.add('长循环')
  if (has(text, /coulombic efficiency/)) performance.add('高库仑效率')
  if (has(text, /safety|thermal runaway/)) performance.add('安全性')
  if (has(text, /air[- ]stab/)) performance.add('空气稳定性')

  return {
    systems: [...systems], components: [...components], objects: [...objects],
    strategies: [...strategies], performance: [...performance],
  }
}

export async function importCrossrefPaper(doiInput: string): Promise<Paper> {
  const doi = doiInput.trim().replace(/^https?:\/\/(?:dx\.)?doi\.org\//i, '').replace(/^doi:\s*/i, '').toLowerCase()
  if (!/^10\.\d{4,9}\/\S+$/i.test(doi)) throw new Error('请输入有效 DOI，例如 10.1038/s41560-018-0237-6')
  const response = await fetch(`https://api.crossref.org/works/${encodeURIComponent(doi)}`, {
    headers: { Accept: 'application/json' },
  })
  if (!response.ok) throw new Error(response.status === 404 ? 'Crossref 未找到这个 DOI，请检查后重试' : `题录读取失败（${response.status}），请稍后重试`)
  const { message: work } = await response.json()
  const title = cleanMarkup(work.title?.[0] || '')
  const abstract = cleanMarkup(work.abstract || '')
  const dateParts = work.published?.['date-parts']?.[0] || work.issued?.['date-parts']?.[0] || []
  const date = dateParts.length ? [dateParts[0], String(dateParts[1] || 1).padStart(2, '0'), String(dateParts[2] || 1).padStart(2, '0')].join('-') : ''
  const tags = classifyMetadata(title, abstract)
  const pdfLink = (work.link || []).find((link: { 'content-type'?: string }) => link['content-type'] === 'application/pdf')
  return {
    id: `crossref-${doi}`,
    doi,
    title,
    titleZh: '',
    authors: (work.author || []).map((author: { given?: string; family?: string; name?: string }) => author.name || `${author.given || ''} ${author.family || ''}`.trim()).filter(Boolean),
    journal: work['container-title']?.[0] || '',
    date,
    cites: work['is-referenced-by-count'] || 0,
    url: work.URL || `https://doi.org/${doi}`,
    pdf: pdfLink?.URL || '',
    source: 'Crossref',
    sourceId: work.URL,
    type: work.type,
    ...tags,
    summary: abstract ? '已通过 Crossref 导入题录并完成规则初筛。请阅读原摘要后编辑这里的中文简读，并核对自动标签。' : '已导入题录，但 Crossref 未提供摘要。请补充摘要或阅读原文后填写中文简读。',
    summaryBasis: '自动题录初筛 · 待人工审校',
    reviewStatus: '待审核',
    classificationReason: '根据题名和 Crossref 摘要中的关键词进行规则初筛，尚未完成全文语义复核。',
    classic: false,
  }
}

export function exportPapersCsv(papers: Paper[]) {
  const headers = ['DOI', '英文题名', '中文题名', '作者', '期刊', '日期', '电池体系', '研究部件', '具体对象', '改性策略', '性能工况', '中文简读', '审核状态', '原文链接']
  const escape = (value: unknown) => `"${String(Array.isArray(value) ? value.join('；') : value ?? '').replace(/"/g, '""')}"`
  const rows = papers.map((paper) => [paper.doi, paper.title, paper.titleZh, paper.authors, paper.journal, paper.date, paper.systems, paper.components, paper.objects, paper.strategies, paper.performance, paper.summary, paper.reviewStatus, paper.url])
  const csv = '\uFEFF' + [headers, ...rows].map((row) => row.map(escape).join(',')).join('\r\n')
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `battery-literature-${new Date().toISOString().slice(0, 10)}.csv`
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  URL.revokeObjectURL(url)
}

export function shortAuthors(authors: string[]) {
  if (!authors.length) return '作者信息待补充'
  if (authors.length <= 3) return authors.join(', ')
  return `${authors.slice(0, 3).join(', ')} 等 ${authors.length} 人`
}
