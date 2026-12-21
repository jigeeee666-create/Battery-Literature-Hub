import { Bookmark, BookOpen, CalendarDays, ExternalLink, FileText, PencilLine, Quote, ScanSearch } from 'lucide-react'
import type { Facet, Paper } from '../types'
import { shortAuthors } from '../lib/papers'

interface PaperCardProps {
  paper: Paper
  favorite: boolean
  onFavorite: () => void
  onOpen: () => void
  onTag: (facet: Facet, value: string) => void
}

function Tag({ children, tone = 'default', onClick }: { children: React.ReactNode; tone?: string; onClick?: () => void }) {
  return <button type="button" onClick={onClick} className={`paper-tag paper-tag-${tone}`}>{children}</button>
}

export default function PaperCard({ paper, favorite, onFavorite, onOpen, onTag }: PaperCardProps) {
  const strategyTags = paper.strategies.slice(0, 4)
  const performanceTags = paper.performance.slice(0, 3)
  const hiddenCount = Math.max(0, paper.strategies.length - strategyTags.length) + Math.max(0, paper.performance.length - performanceTags.length)
  return (
    <article className="paper-card" data-paper-doi={paper.doi}>
      <div className="paper-card-topline">
        <div className="flex min-w-0 flex-wrap items-center gap-x-3 gap-y-1">
          <span className="journal-name">{paper.journal || '期刊待补充'}</span>
          <span className={`status-badge ${paper.reviewStatus === '待审核' ? 'status-pending' : 'status-ready'}`}>{paper.reviewStatus}</span>
          {paper.type === 'review' && <span className="type-badge">综述</span>}
        </div>
        <button type="button" className={`favorite-button ${favorite ? 'favorite-active' : ''}`} onClick={onFavorite} aria-label={favorite ? '取消收藏' : '收藏文献'} title={favorite ? '取消收藏' : '收藏文献'}>
          <Bookmark size={18} fill={favorite ? 'currentColor' : 'none'} />
        </button>
      </div>

      <button type="button" className="paper-title-button" onClick={onOpen}>
        <h2>{paper.title}</h2>
      </button>
      <button type="button" className="paper-zh-title" onClick={onOpen}>{paper.titleZh || '中文题名待审校'}</button>
      <p className="paper-authors">{shortAuthors(paper.authors)}</p>

      <div className="paper-meta">
        <span><CalendarDays size={14} />{paper.date || '日期待补充'}</span>
        <span><Quote size={14} />引用 {paper.cites.toLocaleString()}</span>
        <span><BookOpen size={14} />{paper.source}</span>
      </div>

      <div className="mt-4 flex flex-wrap gap-1.5">
        {paper.systems.map((tag) => <Tag key={tag} tone="system" onClick={() => onTag('systems', tag)}>{tag}</Tag>)}
        {paper.components.map((tag) => <Tag key={tag} tone="component" onClick={() => onTag('components', tag)}>{tag}</Tag>)}
        {strategyTags.map((tag) => <Tag key={tag} onClick={() => onTag('strategies', tag)}>{tag}</Tag>)}
        {performanceTags.map((tag) => <Tag key={tag} tone="performance" onClick={() => onTag('performance', tag)}>{tag}</Tag>)}
        {hiddenCount > 0 && <button type="button" className="paper-tag" onClick={onOpen}>+{hiddenCount}</button>}
      </div>

      {paper.objects.length > 0 && (
        <div className="object-line"><span>研究对象</span>{paper.objects.slice(0, 4).join(' · ')}{paper.objects.length > 4 ? ` 等 ${paper.objects.length} 项` : ''}</div>
      )}

      <div className="summary-block">
        <div className="summary-heading"><PencilLine size={14} />中文简读</div>
        <p>{paper.summary}</p>
        <div className="summary-basis">{paper.summaryBasis}</div>
      </div>

      <button type="button" className="classification-reason" onClick={onOpen}>
        <ScanSearch size={14} /><span><strong>分类依据：</strong>{paper.classificationReason}</span>
      </button>

      <div className="paper-actions">
        <button type="button" className="text-action" onClick={onOpen}>题录与编辑</button>
        <a className="text-action" href={`https://doi.org/${paper.doi}`} target="_blank" rel="noreferrer">原文<ExternalLink size={13} /></a>
        {paper.pdf && <a className="text-action" href={paper.pdf} target="_blank" rel="noreferrer"><FileText size={13} />PDF</a>}
        <a className="text-action ml-auto" href={paper.source === 'OpenAlex' ? paper.sourceId : `https://api.crossref.org/works/${paper.doi}`} target="_blank" rel="noreferrer">题录来源<ExternalLink size={12} /></a>
      </div>
    </article>
  )
}
