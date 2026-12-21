export type ReviewStatus = '已收录' | '待审核'

export interface Paper {
  id: string
  doi: string
  title: string
  titleZh: string
  authors: string[]
  journal: string
  date: string
  cites: number
  url: string
  pdf: string
  source: string
  sourceId?: string
  type?: string
  systems: string[]
  components: string[]
  objects: string[]
  strategies: string[]
  performance: string[]
  summary: string
  summaryBasis: string
  reviewStatus: ReviewStatus
  classificationReason: string
  classic: boolean
}

export type Facet = 'systems' | 'components' | 'objects' | 'strategies' | 'performance'

export type Filters = Record<Facet, string[]>

export const EMPTY_FILTERS: Filters = {
  systems: [],
  components: [],
  objects: [],
  strategies: [],
  performance: [],
}
