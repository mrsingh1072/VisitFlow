import { useSearchParams } from 'react-router-dom'
export function useListState() {
  const [params, setParams] = useSearchParams()
  const read = (name: string, fallback = '') => params.get(name) || fallback
  const pageValue = Number(read('page', '1')), sizeValue = Number(read('page_size', '20'))
  const page = Number.isInteger(pageValue) && pageValue >= 1 && pageValue <= 100000 ? pageValue : 1
  const size = [20, 50, 100].includes(sizeValue) ? sizeValue : 20
  const update = (changes: Record<string, string | number>, resetPage = true) => {
    const next = new URLSearchParams(params)
    Object.entries(changes).forEach(([key, value]) => { if (value === '') next.delete(key); else next.set(key, String(value)) })
    if (resetPage && changes.page === undefined) next.delete('page')
    setParams(next, { replace: true })
  }
  return { read, update, page, size, params }
}
