/** 按空白切分统计词数，与后端 len(text.split()) 口径一致。 */
export function countWords(text: string): number {
  const trimmed = text.trim()
  if (!trimmed) return 0
  return trimmed.split(/\s+/).length
}

export const LEVELS = ['CET4', 'CET6', '考研', 'IELTS'] as const

export const LEVEL_LABELS: Record<string, string> = {
  CET4: 'CET-4',
  CET6: 'CET-6',
  考研: '考研',
  IELTS: '雅思',
}

export const ERROR_TYPE_LABELS: Record<string, string> = {
  grammar: '语法',
  spelling: '拼写',
  punctuation: '标点',
  word_choice: '用词',
  expression: '表达',
  structure: '句式结构',
  logic: '逻辑衔接',
}

export const ERROR_TYPE_COLORS: Record<string, string> = {
  grammar: '#b42318',
  spelling: '#b54708',
  punctuation: '#a15c07',
  word_choice: '#1b3a6b',
  expression: '#6941c6',
  structure: '#0e7090',
  logic: '#1f7a4d',
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

export function bandLabel(band: string | null | undefined): string {
  switch (band) {
    case 'A':
      return '优秀'
    case 'B':
      return '良好'
    case 'C':
      return '及格'
    case 'D':
      return '待提升'
    default:
      return ''
  }
}
