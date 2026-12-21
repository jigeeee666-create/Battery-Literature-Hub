import { useEffect, useState } from 'react'
import { ArrowRight, LoaderCircle, Plus } from 'lucide-react'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from './ui/dialog'

interface AddPaperDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onImport: (doi: string) => Promise<void>
}

export default function AddPaperDialog({ open, onOpenChange, onImport }: AddPaperDialogProps) {
  const [doi, setDoi] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (open) setError('')
  }, [open])

  const submit = async (event: React.FormEvent) => {
    event.preventDefault()
    if (!doi.trim()) {
      setError('请先输入 DOI。')
      return
    }
    setLoading(true)
    setError('')
    try {
      await onImport(doi)
      setDoi('')
      onOpenChange(false)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : '导入失败，请稍后重试')
    } finally {
      setLoading(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="add-dialog">
        <DialogHeader>
          <div className="dialog-kicker">CROSSREF METADATA</div>
          <DialogTitle className="dialog-title">通过 DOI 添加文献</DialogTitle>
          <DialogDescription className="dialog-description">读取真实题录后进行规则初筛。新增文献会进入“待审核”，你可以继续修改分类和中文简读。</DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} className="mt-5">
          <label className="form-field"><span>DOI</span><input autoFocus value={doi} onChange={(event) => setDoi(event.target.value)} placeholder="10.xxxx/xxxxx" aria-describedby="doi-help" /></label>
          <div id="doi-help" className="doi-help">也可以粘贴完整的 https://doi.org/ 链接。</div>
          <button type="button" className="example-doi" onClick={() => setDoi('10.1002/adma.201800561')}>填入示例 DOI<ArrowRight size={13} /></button>
          {error && <div role="alert" className="form-error">{error}</div>}
          <button type="submit" className="primary-button mt-5 w-full justify-center" disabled={loading}>
            {loading ? <LoaderCircle size={16} className="animate-spin" /> : <Plus size={16} />}
            {loading ? '正在读取题录…' : '读取并添加文献'}
          </button>
        </form>
      </DialogContent>
    </Dialog>
  )
}
