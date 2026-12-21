import type { Facet } from './types'

export const BATTERY_SYSTEMS = ['锂离子电池', '锂金属电池', '钠离子电池', '钠金属电池']
export const COMPONENTS = ['正极', '负极', '电解液', '隔膜', '界面', '全电池']

export const OBJECTS: Record<string, string[]> = {
  正极: ['富锂锰基层状氧化物', '高镍层状氧化物', '钴酸锂', '其他层状氧化物', '尖晶石氧化物', '磷酸铁锂', '磷酸锰铁锂', '其他聚阴离子正极', '普鲁士蓝／白', '硫正极', '有机正极', '转化型正极'],
  负极: ['锂金属', '钠金属', '石墨', '硅基', '硬碳', '软碳', '钛基负极', '合金型负极', '转化型负极', '无负极体系', '集流体'],
  电解液: ['常规液态电解液', '高浓电解液', '局部高浓电解液', '离子液体', '凝胶聚合物电解质', '固态聚合物电解质', '氧化物固态电解质', '硫化物固态电解质', '卤化物固态电解质', '复合固态电解质'],
  隔膜: ['PE／PP 聚烯烃隔膜', '陶瓷涂覆隔膜', '聚合物涂覆隔膜', '功能复合隔膜', '无纺布隔膜', '玻璃纤维隔膜'],
  界面: ['正极－电解液界面', '负极－电解液界面', '锂金属界面', '钠金属界面', '正极－固态电解质界面', '负极－固态电解质界面', '电极－集流体界面', '晶界／颗粒内部界面'],
  全电池: ['石墨全电池', '硅基全电池', '锂金属全电池', '无负极全电池', '硬碳钠离子全电池', '钠金属全电池', '软包／大尺寸验证'],
}

export const STRATEGIES: Record<string, string[]> = {
  正极: ['表面包覆', '元素掺杂', '缺陷调控', '晶面调控', '结构稳定性', '正极修饰', '粘结剂设计', 'CEI 调控', '单晶化', '浓度梯度设计'],
  负极: ['表面改性', '人工 SEI', '亲锂位点', '亲钠位点', '三维骨架', '三维集流体', '合金化调控', '沉积／剥离行为', '枝晶抑制', '预锂化', '预钠化'],
  电解液: ['溶剂设计', '锂盐设计', '钠盐设计', '添加剂', '局部高浓电解液', '高浓电解液', '稀释剂', '溶剂化结构', '阻燃', '固态界面接触'],
  隔膜: ['陶瓷涂覆', '聚合物涂覆', '表面接枝', '离子选择性', '耐热关闭', '枝晶阻挡'],
  界面: ['人工 SEI', 'CEI 调控', '表面改性', '固态界面接触'],
  全电池: ['预锂化', '预钠化', '三维集流体'],
}

export const PERFORMANCE = ['高压', '快充', '低温', '高温', '宽温域', '高负载', '贫电解液', '高能量密度', '长循环', '高库仑效率', '安全性', '空气稳定性']
export const HOT_TAGS = ['高压', '快充', '低温', '三维集流体', 'SEI', 'CEI', '表面包覆']

export const FACET_LABELS: Record<Facet, string> = {
  systems: '电池体系',
  components: '研究部件',
  objects: '具体对象',
  strategies: '研究方向／改性策略',
  performance: '性能与工况',
}

export function availableOptions(facet: Facet, selectedComponents: string[]): string[] {
  if (facet === 'systems') return BATTERY_SYSTEMS
  if (facet === 'components') return COMPONENTS
  if (facet === 'performance') return PERFORMANCE
  const groups = selectedComponents.length ? selectedComponents : COMPONENTS
  const source = facet === 'objects' ? OBJECTS : STRATEGIES
  return Array.from(new Set(groups.flatMap((group) => source[group] || [])))
}

export function facetValues(paper: {
  systems: string[]
  components: string[]
  objects: string[]
  strategies: string[]
  performance: string[]
}, facet: Facet): string[] {
  return paper[facet]
}
