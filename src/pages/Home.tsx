import { useEffect, useMemo, useState } from 'react'
import { ArrowDownUp, ArrowRight, BookOpenCheck, Bookmark, CalendarDays, Check, ChevronDown, Database, Download, Filter, FlaskConical, Layers3, LoaderCircle, Plus, Search, X } from 'lucide-react'
import FilterPanel from '../components/FilterPanel'
import PaperCard from '../components/PaperCard'
import PaperDialog from '../components/PaperDialog'
import AddPaperDialog from '../components/AddPaperDialog'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '../components/ui/dialog'
import { EMPTY_FILTERS } from '../types'
import type { Facet, Filters, Paper } from '../types'
import { availableOptions, FACET_LABELS, HOT_TAGS, PERFORMANCE } from '../taxonomy'
import { exportPapersCsv, importCrossrefPaper } from '../lib/papers'
import '../App.css'

type View = 'latest' | 'curated' | 'classic' | 'review' | 'favorites'
type Sort = 'date' | 'cites' | 'relevance'
type UpdateStatus = { lastRun: string; added: number; total: number }

const VIEWS: { id: View; label: string }[] = [
  { id: 'latest', label: '最新文献' },
  { id: 'curated', label: '文献整理' },
  { id: 'classic', label: '经典文献' },
  { id: 'review', label: '待审核' },
  { id: 'favorites', label: '我的收藏' },
]

function readFavorites(): string[] {
  try { return JSON.parse(localStorage.getItem('battery-atlas-favorites-v1') || '[]') } catch { return [] }
}

function formatDateGroup(date: string) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return '日期待补充'
  const parsed = new Date(`${date}T00:00:00Z`)
  const weekday = new Intl.DateTimeFormat('zh-CN', { weekday: 'short', timeZone: 'UTC' }).format(parsed)
  return `${date.slice(0, 4)} 年 ${Number(date.slice(5, 7))} 月 ${Number(date.slice(8, 10))} 日 · ${weekday}`
}

export default function Home() {
  const [papers, setPapers] = useState<Paper[]>([])
  const [hydrated, setHydrated] = useState(false)
  const [loadError, setLoadError] = useState('')
  const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS)
  const [query, setQuery] = useState('')
  const [journalFilter, setJournalFilter] = useState('')
  const [sort, setSort] = useState<Sort>('date')
  const [descending, setDescending] = useState(true)
  const [view, setView] = useState<View>('latest')
  const [favorites, setFavorites] = useState<string[]>(readFavorites)
  const [selectedDoi, setSelectedDoi] = useState<string | null>(null)
  const [addOpen, setAddOpen] = useState(false)
  const [filterOpen, setFilterOpen] = useState(false)
  const [pagination, setPagination] = useState({ key: '', count: 8 })
  const [notice, setNotice] = useState('')
  const [updateStatus, setUpdateStatus] = useState<UpdateStatus | null>(null)
  const listKey = JSON.stringify([filters, query, journalFilter, sort, descending, view])
  const visibleCount = pagination.key === listKey ? pagination.count : 8

  useEffect(() => {
    let active = true
    fetch('./data/papers.json')
      .then((response) => { if (!response.ok) throw new Error(`文献数据读取失败（${response.status}）`); return response.json() })
      .then((base: Paper[]) => {
        if (!active) return
        try {
          const saved = JSON.parse(localStorage.getItem('battery-atlas-library-v1') || '[]') as Paper[]
          const merged = new Map(base.map((paper) => [paper.doi, paper]))
          saved.forEach((paper) => merged.set(paper.doi, paper))
          setPapers([...merged.values()])
        } catch { setPapers(base) }
        setHydrated(true)
      })
      .catch((error) => { if (active) { setLoadError(error.message); setHydrated(true) } })
    return () => { active = false }
  }, [])

  useEffect(() => {
    fetch('./data/update-status.json')
      .then((response) => response.ok ? response.json() : null)
      .then((status: UpdateStatus | null) => setUpdateStatus(status))
      .catch(() => { /* 状态文件不可用时继续使用文献数据 */ })
  }, [])

  useEffect(() => {
    if (hydrated && papers.length) {
      try { localStorage.setItem('battery-atlas-library-v1', JSON.stringify(papers)) } catch { /* 浏览器存储不可用时仍可在当前会话使用 */ }
    }
  }, [papers, hydrated])

  useEffect(() => {
    try { localStorage.setItem('battery-atlas-favorites-v1', JSON.stringify(favorites)) } catch { /* 当前会话继续使用 */ }
  }, [favorites])

  useEffect(() => {
    if (!notice) return
    const timer = window.setTimeout(() => setNotice(''), 3200)
    return () => window.clearTimeout(timer)
  }, [notice])

  const toggleFilter = (facet: Facet, value: string) => {
    setView('latest')
    setFilters((current) => {
      const selected = current[facet].includes(value)
      const next: Filters = { ...current, [facet]: selected ? current[facet].filter((item) => item !== value) : [...current[facet], value] }
      if (facet === 'components') {
        const allowedObjects = availableOptions('objects', next.components)
        const allowedStrategies = availableOptions('strategies', next.components)
        next.objects = next.objects.filter((item) => allowedObjects.includes(item))
        next.strategies = next.strategies.filter((item) => allowedStrategies.includes(item))
      }
      return next
    })
  }

  const filtered = useMemo(() => {
    const normalized = query.trim().toLowerCase()
    const rows = papers.filter((paper) => {
      if (view === 'curated' && paper.reviewStatus !== '已收录') return false
      if (view === 'classic' && !paper.classic) return false
      if (view === 'review' && paper.reviewStatus !== '待审核') return false
      if (view === 'favorites' && !favorites.includes(paper.doi)) return false
      if (journalFilter && paper.journal !== journalFilter) return false
      if (normalized) {
        const haystack = [paper.title, paper.titleZh, paper.authors.join(' '), paper.journal, paper.doi, paper.summary, ...paper.systems, ...paper.components, ...paper.objects, ...paper.strategies, ...paper.performance].join(' ').toLowerCase()
        if (!haystack.includes(normalized)) return false
      }
      return (Object.keys(filters) as Facet[]).every((facet) => !filters[facet].length || filters[facet].some((value) => paper[facet].includes(value)))
    })
    return rows.sort((a, b) => {
      let result = 0
      if (sort === 'date') result = a.date.localeCompare(b.date)
      if (sort === 'cites') result = a.cites - b.cites
      if (sort === 'relevance') {
        const score = (paper: Paper) => paper.components.length * 2 + paper.objects.length + paper.strategies.length + paper.performance.length + (paper.reviewStatus === '已收录' ? 2 : 0)
        result = score(a) - score(b)
      }
      return (descending ? -result : result) || a.date.localeCompare(b.date) * -1
    })
  }, [papers, filters, query, journalFilter, sort, descending, view, favorites])

  const visiblePapers = filtered.slice(0, visibleCount)
  const dateGroups: { date: string; papers: Paper[] }[] = []
  if (sort === 'date') {
    visiblePapers.forEach((paper) => {
      const date = paper.date || 'unknown'
      const group = dateGroups.find((item) => item.date === date)
      if (group) group.papers.push(paper)
      else dateGroups.push({ date, papers: [paper] })
    })
  }

  const selectedPaper = papers.find((paper) => paper.doi === selectedDoi) || null
  const activeFilterCount = Object.values(filters).reduce((sum, values) => sum + values.length, 0)
  const pendingCount = papers.filter((paper) => paper.reviewStatus === '待审核').length
  const journalCounts = useMemo(() => {
    const counts = new Map<string, number>()
    papers.forEach((paper) => counts.set(paper.journal, (counts.get(paper.journal) || 0) + 1))
    return [...counts.entries()].filter(([journal]) => journal).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
  }, [papers])

  const resetAll = () => { setFilters(EMPTY_FILTERS); setQuery(''); setJournalFilter(''); setView('latest') }
  const applyHotTag = (tag: string) => {
    if (tag === 'SEI' || tag === 'CEI') { setQuery(tag); setView('latest'); return }
    if (PERFORMANCE.includes(tag)) toggleFilter('performance', tag)
    else toggleFilter('strategies', tag)
  }
  const savePaper = (updated: Paper) => {
    setPapers((current) => current.map((paper) => paper.doi === updated.doi ? updated : paper))
    setSelectedDoi(null)
    setNotice('修改已保存到当前浏览器')
  }
  const addPaper = async (doi: string) => {
    const normalized = doi.trim().replace(/^https?:\/\/(?:dx\.)?doi\.org\//i, '').replace(/^doi:\s*/i, '').toLowerCase()
    if (papers.some((paper) => paper.doi === normalized)) throw new Error('这篇文献已在数据库中，可以直接搜索并编辑。')
    const paper = await importCrossrefPaper(doi)
    setPapers((current) => [paper, ...current])
    setView('review')
    setFilters(EMPTY_FILTERS)
    setQuery('')
    setJournalFilter('')
    setNotice('题录已添加，并完成规则初筛；请继续人工审校')
  }
  const renderPaper = (paper: Paper) => (
    <PaperCard key={paper.doi} paper={paper} favorite={favorites.includes(paper.doi)} onFavorite={() => setFavorites((current) => current.includes(paper.doi) ? current.filter((doi) => doi !== paper.doi) : [...current, paper.doi])} onOpen={() => setSelectedDoi(paper.doi)} onTag={toggleFilter} />
  )

  return (
    <div className="app-shell">
      <header className="site-header">
        <div className="header-inner">
          <button type="button" className="brand" onClick={resetAll} aria-label="返回全部文献">
            <span className="brand-mark"><FlaskConical size={20} /></span>
            <span><strong>BATT</strong><small>电池文献图谱</small></span>
          </button>
          <div className="header-caption">LITERATURE ATLAS <span>/</span> LI · NA</div>
          <div className="header-actions">
            <button type="button" className="header-favorite" onClick={() => { setView('favorites'); setFilters(EMPTY_FILTERS); setQuery(''); setJournalFilter('') }}><Bookmark size={16} /><span>收藏</span><b>{favorites.length}</b></button>
            <button type="button" className="primary-button" onClick={() => setAddOpen(true)}><Plus size={16} /><span>添加 DOI</span></button>
          </div>
        </div>
      </header>

      <main>
        <section className="hero-section">
          <div className="hero-inner">
            <div className="hero-copy">
              <div className="hero-eyebrow"><span></span>MULTI-TOPIC BATTERY RESEARCH</div>
              <h1>一个文献库，<br /><em>连接每个研究方向。</em></h1>
              <p>按电池体系、研究部件、具体对象、改性策略和性能工况交叉筛选。每篇论文只保存一次，同时归属于多个主题。</p>
              <div className="hero-data-note"><Database size={15} />{papers.length} 篇真实题录 · OpenAlex · Europe PMC · Crossref{updateStatus?.lastRun ? ` · 最近检索 ${updateStatus.lastRun.slice(0, 10)}` : ''}</div>
            </div>
            <div className="hero-visual" aria-hidden="true">
              <div className="element-tile element-li"><span>3</span><strong>Li</strong><small>6.94</small></div>
              <div className="visual-link"></div>
              <div className="element-tile element-na"><span>11</span><strong>Na</strong><small>22.99</small></div>
              <div className="visual-caption">4 SYSTEMS · 6 COMPONENTS<br />ONE CONNECTED LIBRARY</div>
            </div>
          </div>
        </section>

        <section className="stats-strip" aria-label="文献库统计">
          <div><strong>{papers.length}</strong><span>收录文献</span></div>
          <div><strong>4</strong><span>电池体系</span></div>
          <div><strong>6</strong><span>研究部件</span></div>
          <div><strong>{pendingCount}</strong><span>待人工审核</span></div>
          <div><strong>{papers.filter((paper) => paper.titleZh && paper.summary && !paper.summaryBasis.includes('待中文审校') && !paper.summaryBasis.includes('缺摘要')).length}</strong><span>中文简读</span></div>
        </section>

        <div className="workspace">
          <aside className="desktop-filters">
            <FilterPanel filters={filters} onToggle={toggleFilter} onReset={() => setFilters(EMPTY_FILTERS)} resultCount={filtered.length} />
          </aside>

          <section className="library-content">
            <div className="search-panel">
              <div className="search-row">
                <label className="search-box"><Search size={19} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="搜索题名、作者、DOI、材料或标签" aria-label="搜索文献" />{query && <button type="button" onClick={() => setQuery('')} aria-label="清空搜索"><X size={16} /></button>}</label>
                <button type="button" className="mobile-filter-button" onClick={() => setFilterOpen(true)}><Filter size={17} />筛选{activeFilterCount > 0 && <b>{activeFilterCount}</b>}</button>
                <button type="button" className="secondary-button export-button" disabled={!filtered.length} onClick={() => { exportPapersCsv(filtered); setNotice(`已导出当前 ${filtered.length} 篇文献`) }}><Download size={16} />导出 CSV</button>
              </div>
              <div className="hot-tags"><span>热门标签</span>{HOT_TAGS.map((tag) => <button type="button" key={tag} onClick={() => applyHotTag(tag)}>{tag}</button>)}</div>
            </div>

            <nav className="library-tabs" aria-label="文献视图">
              {VIEWS.map((item) => <button type="button" key={item.id} className={view === item.id ? 'active' : ''} onClick={() => setView(item.id)}>{item.label}{item.id === 'review' && pendingCount > 0 && <b>{pendingCount}</b>}{item.id === 'favorites' && favorites.length > 0 && <b>{favorites.length}</b>}</button>)}
            </nav>

            {activeFilterCount > 0 && (
              <div className="active-filters">
                <span>已选条件</span>
                {(Object.keys(filters) as Facet[]).flatMap((facet) => filters[facet].map((value) => <button type="button" key={`${facet}-${value}`} onClick={() => toggleFilter(facet, value)} title={`${FACET_LABELS[facet]}：${value}`}>{value}<X size={12} /></button>))}
                <button type="button" className="clear-all" onClick={() => setFilters(EMPTY_FILTERS)}>全部清除</button>
              </div>
            )}

            <div className="list-toolbar">
              <div><strong>{VIEWS.find((item) => item.id === view)?.label}</strong><span>{filtered.length} 条结果</span></div>
              <div className="sort-controls">
                <label><span className="sr-only">排序方式</span><select value={sort} onChange={(event) => setSort(event.target.value as Sort)}><option value="date">发表日期</option><option value="relevance">分类完整度</option><option value="cites">引用次数</option></select><ChevronDown size={14} /></label>
                <button type="button" onClick={() => setDescending(!descending)} aria-label={descending ? '切换为升序' : '切换为降序'}><ArrowDownUp size={14} />{descending ? '降序' : '升序'}</button>
              </div>
            </div>

            {!hydrated ? <div className="loading-state"><LoaderCircle className="animate-spin" size={24} />正在读取文献库…</div> : loadError ? <div className="empty-state"><Database size={30} /><h2>数据暂时无法读取</h2><p>{loadError}</p></div> : (
              <>
                {sort === 'date' ? (
                  <div className="date-groups">
                    {dateGroups.map((group) => (
                      <section className="date-group" key={group.date} aria-label={`${formatDateGroup(group.date)}发表的文献`}>
                        <header className="date-group-heading">
                          <time dateTime={group.date === 'unknown' ? undefined : group.date}><CalendarDays size={16} />{formatDateGroup(group.date)}</time>
                          <span>{group.papers.length} 篇</span>
                        </header>
                        <div className="paper-list">{group.papers.map(renderPaper)}</div>
                      </section>
                    ))}
                  </div>
                ) : (
                  <div className="paper-list">{visiblePapers.map(renderPaper)}</div>
                )}
                {!filtered.length && <div className="empty-state"><BookOpenCheck size={32} /><h2>{view === 'favorites' ? '还没有收藏文献' : '没有找到匹配文献'}</h2><p>{view === 'favorites' ? '点击文献卡片右上角的书签，即可加入收藏。' : '试试减少筛选条件，或换一个关键词。'}</p><button type="button" className="secondary-button" onClick={resetAll}>查看全部文献<ArrowRight size={14} /></button></div>}
                {visibleCount < filtered.length && <button type="button" className="load-more" onClick={() => setPagination({ key: listKey, count: visibleCount + 8 })}><Layers3 size={16} />加载更多<span>{Math.min(8, filtered.length - visibleCount)} 篇</span></button>}
              </>
            )}

            {!!journalCounts.length && (
              <section className="journal-section">
                <div className="journal-section-title"><h2>文献期刊</h2><span>选择一个期刊，精确筛选文献</span></div>
                <label className="journal-select">
                  <span className="sr-only">按期刊筛选</span>
                  <select value={journalFilter} onChange={(event) => { setJournalFilter(event.target.value); setView('latest') }}>
                    <option value="">全部期刊（{papers.length} 篇）</option>
                    {journalCounts.map(([journal, count]) => <option key={journal} value={journal}>{journal}（{count} 篇）</option>)}
                  </select>
                  <ChevronDown size={16} />
                </label>
              </section>
            )}
          </section>
        </div>
      </main>

      <footer className="site-footer"><div><strong>BATT · 电池文献图谱</strong><span>每日自动检索</span></div><p>每日流程检索 OpenAlex、Europe PMC 和 Crossref，按 DOI 合并并写回网站；新文献先进入待审核。浏览器中的收藏和编辑仍仅保存在当前设备，不会自动同步到仓库。</p></footer>

      {notice && <div className="toast-notice" role="status"><Check size={16} />{notice}</div>}
      <PaperDialog key={selectedDoi || 'closed'} paper={selectedPaper} open={!!selectedDoi} onOpenChange={(open) => { if (!open) setSelectedDoi(null) }} onSave={savePaper} />
      <AddPaperDialog open={addOpen} onOpenChange={setAddOpen} onImport={addPaper} />
      <Dialog open={filterOpen} onOpenChange={setFilterOpen}>
        <DialogContent className="filter-dialog">
          <DialogHeader><DialogTitle>分类筛选</DialogTitle><DialogDescription className="sr-only">按多个维度组合筛选文献</DialogDescription></DialogHeader>
          <FilterPanel filters={filters} onToggle={toggleFilter} onReset={() => setFilters(EMPTY_FILTERS)} resultCount={filtered.length} />
          <button type="button" className="primary-button mt-4 w-full justify-center" onClick={() => setFilterOpen(false)}>查看 {filtered.length} 篇文献<ArrowRight size={15} /></button>
        </DialogContent>
      </Dialog>
    </div>
  )
}
