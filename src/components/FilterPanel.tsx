import { useState } from 'react'
import { Check, ChevronDown, RotateCcw, SlidersHorizontal } from 'lucide-react'
import type { Facet, Filters } from '../types'
import { availableOptions, FACET_LABELS } from '../taxonomy'

interface FilterPanelProps {
  filters: Filters
  onToggle: (facet: Facet, value: string) => void
  onReset: () => void
  resultCount: number
}

const FACETS: Facet[] = ['systems', 'components', 'objects', 'strategies', 'performance']

function FilterGroup({ facet, options, selected, onToggle }: {
  facet: Facet
  options: string[]
  selected: string[]
  onToggle: (value: string) => void
}) {
  const [expanded, setExpanded] = useState(false)
  const [open, setOpen] = useState(true)
  const visible = expanded ? options : Array.from(new Set([...options.slice(0, facet === 'objects' ? 7 : 9), ...selected]))

  return (
    <section className="filter-group">
      <button type="button" className="filter-group-title" onClick={() => setOpen(!open)} aria-expanded={open}>
        <span>{FACET_LABELS[facet]}{selected.length > 0 && <b>{selected.length}</b>}</span>
        <ChevronDown size={15} className={open ? 'rotate-180 transition-transform' : 'transition-transform'} />
      </button>
      {open && (
        <div className="mt-2.5">
          <div className="flex flex-wrap gap-1.5">
            {visible.map((option) => {
              const active = selected.includes(option)
              return (
                <button
                  type="button"
                  key={option}
                  role="checkbox"
                  aria-checked={active}
                  onClick={() => onToggle(option)}
                  className={`filter-chip ${active ? 'filter-chip-active' : ''}`}
                >
                  {active && <Check size={12} strokeWidth={2.5} />}
                  {option}
                </button>
              )
            })}
          </div>
          {options.length > (facet === 'objects' ? 7 : 9) && (
            <button type="button" className="show-more-button" onClick={() => setExpanded(!expanded)}>
              {expanded ? '收起选项' : `展开全部 ${options.length} 项`}
              <ChevronDown size={13} className={expanded ? 'rotate-180' : ''} />
            </button>
          )}
        </div>
      )}
    </section>
  )
}

export default function FilterPanel({ filters, onToggle, onReset, resultCount }: FilterPanelProps) {
  const activeCount = Object.values(filters).reduce((sum, values) => sum + values.length, 0)
  return (
    <div className="filter-panel">
      <div className="flex items-center justify-between gap-3 px-1 pb-1">
        <div className="flex items-center gap-2 font-semibold text-[15px]">
          <SlidersHorizontal size={17} className="text-teal-700" />
          分类筛选
        </div>
        {activeCount > 0 && (
          <button type="button" onClick={onReset} className="reset-button">
            <RotateCcw size={13} />清空 {activeCount} 项
          </button>
        )}
      </div>
      <div className="filter-result-note">当前组合命中 <strong>{resultCount}</strong> 篇文献</div>
      {FACETS.map((facet) => (
        <FilterGroup
          key={facet}
          facet={facet}
          options={availableOptions(facet, filters.components)}
          selected={filters[facet]}
          onToggle={(value) => onToggle(facet, value)}
        />
      ))}
      <div className="filter-footnote">
        同一维度内按“或”筛选，不同维度间按“且”筛选。一篇文献可拥有多个主题标签。
      </div>
    </div>
  )
}
