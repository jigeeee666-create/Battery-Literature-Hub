import { useMemo, useState } from 'react'
import { BookOpen, CalendarDays, Check, ExternalLink, FileText, PencilLine, Quote, Save, X } from 'lucide-react'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from './ui/dialog'
import type { Facet, Paper, ReviewStatus } from '../types'
import { availableOptions, BATTERY_SYSTEMS, COMPONENTS, FACET_LABELS, PERFORMANCE } from '../taxonomy'

interface PaperDialogProps {
  paper: Paper | null
  open: boolean
  onOpenChange: (open: boolean) => void
  onSave: (paper: Paper) => void
}

const FACETS: Facet[] = ['systems', 'components', 'objects', 'strategies', 'performance']

function EditTags({ facet, draft, onChange }: { facet: Facet; draft: Paper; onChange: (facet: Facet, value: string) => void }) {
  const base = facet === 'systems' ? BATTERY_SYSTEMS : facet === 'components' ? COMPONENTS : facet === 'performance' ? PERFORMANCE : availableOptions(facet, draft.components)
  const options = Array.from(new Set([...base, ...draft[facet]]))
  return (
    <div className="edit-tag-section">
      <div className="edit-label">{FACET_LABELS[facet]}</div>
      <div className="flex flex-wrap gap-1.5">
        {options.map((option) => {
          const active = draft[facet].includes(option)
          return <button key={option} type="button" role="checkbox" aria-checked={active} className={`filter-chip ${active ? 'filter-chip-active' : ''}`} onClick={() => onChange(facet, option)}>{active && <Check size={12} />}{option}</button>
        })}
      </div>
    </div>
  )
}

export default function PaperDialog({ paper, open, onOpenChange, onSave }: PaperDialogProps) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState<Paper | null>(paper)
  const [error, setError] = useState('')

  const allTags = useMemo(() => paper ? [
    ...paper.systems.map((value) => ({ value, tone: 'system' })),
    ...paper.components.map((value) => ({ value, tone: 'component' })),
    ...paper.objects.map((value) => ({ value, tone: 'object' })),
    ...paper.strategies.map((value) => ({ value, tone: 'default' })),
    ...paper.performance.map((value) => ({ value, tone: 'performance' })),
  ] : [], [paper])

  if (!paper || !draft) return null

  const toggleTag = (facet: Facet, value: string) => {
    setDraft((current) => current ? { ...current, [facet]: current[facet].includes(value) ? current[facet].filter((item) => item !== value) : [...current[facet], value] } : current)
  }

  const save = () => {
    if (!draft.summary.trim()) {
      setError('中文简读不能为空；如果暂时没有摘要，请说明当前仅有题录。')
      return
    }
    if (!draft.systems.length || !draft.components.length) {
      setError('请至少保留一个电池体系和一个研究部件。')
      return
    }
    onSave({ ...draft, summary: draft.summary.trim(), titleZh: draft.titleZh.trim(), classic: draft.classic || draft.reviewStatus === '已收录' && draft.cites >= 500 })
    setEditing(false)
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="paper-dialog" onOpenAutoFocus={(event) => { if (editing) event.preventDefault() }}>
        <DialogHeader>
          <div className="dialog-kicker">{paper.journal} · {paper.date.slice(0, 4)}</div>
          <DialogTitle className="dialog-title">{editing ? '编辑文献题录与分类' : paper.title}</DialogTitle>
          <DialogDescription className="sr-only">查看或编辑文献题录、多主题分类和中文简读</DialogDescription>
        </DialogHeader>

        {editing ? (
          <div className="edit-form">
            <label className="form-field"><span>中文题名</span><input value={draft.titleZh} onChange={(event) => setDraft({ ...draft, titleZh: event.target.value })} placeholder="输入中文题名" /></label>
            <label className="form-field"><span>中文简读</span><textarea value={draft.summary} onChange={(event) => setDraft({ ...draft, summary: event.target.value })} rows={5} /></label>
            <label className="form-field"><span>简读说明</span><input value={draft.summaryBasis} onChange={(event) => setDraft({ ...draft, summaryBasis: event.target.value })} /></label>
            <label className="form-field"><span>审核状态</span><select value={draft.reviewStatus} onChange={(event) => setDraft({ ...draft, reviewStatus: event.target.value as ReviewStatus })}><option>待审核</option><option>已收录</option></select></label>
            {FACETS.map((facet) => <EditTags key={facet} facet={facet} draft={draft} onChange={toggleTag} />)}
            <label className="form-field"><span>分类依据</span><textarea value={draft.classificationReason} onChange={(event) => setDraft({ ...draft, classificationReason: event.target.value })} rows={2} /></label>
            {error && <div role="alert" className="form-error">{error}</div>}
            <div className="dialog-edit-actions">
              <button type="button" className="secondary-button" onClick={() => { setDraft(paper); setEditing(false); setError('') }}><X size={15} />取消</button>
              <button type="button" className="primary-button" onClick={save}><Save size={15} />保存修改</button>
            </div>
          </div>
        ) : (
          <div className="paper-detail">
            <div className="flex flex-wrap items-center gap-2">
              <span className={`status-badge ${paper.reviewStatus === '待审核' ? 'status-pending' : 'status-ready'}`}>{paper.reviewStatus}</span>
              <span className="text-sm text-slate-500">{paper.titleZh}</span>
            </div>
            <p className="detail-authors">{paper.authors.join(', ') || '作者信息待补充'}</p>
            <div className="paper-meta">
              <span><CalendarDays size={14} />{paper.date}</span><span><Quote size={14} />引用 {paper.cites.toLocaleString()}</span><span><BookOpen size={14} />{paper.source}</span>
            </div>
            <div className="detail-doi">DOI：{paper.doi}</div>
            <div className="flex flex-wrap gap-1.5">
              {allTags.map(({ value, tone }, index) => <span key={`${value}-${index}`} className={`paper-tag paper-tag-${tone}`}>{value}</span>)}
            </div>
            <div className="summary-block detail-summary">
              <div className="summary-heading"><PencilLine size={14} />中文简读</div>
              <p>{paper.summary}</p>
              <div className="summary-basis">{paper.summaryBasis}</div>
            </div>
            <div className="detail-reason"><strong>分类依据</strong><p>{paper.classificationReason}</p></div>
            <div className="dialog-edit-actions">
              <div className="flex flex-wrap gap-2">
                <a className="secondary-button" href={`https://doi.org/${paper.doi}`} target="_blank" rel="noreferrer">原文<ExternalLink size={14} /></a>
                {paper.pdf && <a className="secondary-button" href={paper.pdf} target="_blank" rel="noreferrer"><FileText size={14} />PDF</a>}
              </div>
              <button type="button" className="primary-button" onClick={() => setEditing(true)}><PencilLine size={15} />编辑与审校</button>
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}
