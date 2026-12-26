import operatorsCsv from './operators.csv?raw'
import pactsCsv from './pacts.csv?raw'

export const NEVER_DISABLED_PACTS = new Set(['投资人', '协防干员', '调和', '独行', '绝技'])
export const TIERS = ['Ⅰ', 'Ⅱ', 'Ⅲ', 'Ⅳ', 'Ⅴ', 'Ⅵ'] as const
export type Tier = (typeof TIERS)[number]

export interface Operator {
  name: string
  corePacts: string[]
  additionalPacts: string[]
  tier: Tier
  priority: number
  sourceIndex: number
}

export interface Pact {
  name: string
  type: '核心盟约' | '附加盟约'
  sourceIndex: number
}

function parseCsv(source: string): string[][] {
  const rows: string[][] = []
  let row: string[] = []
  let field = ''
  let quoted = false

  for (let index = 0; index < source.length; index += 1) {
    const character = source[index]
    if (quoted) {
      if (character === '"' && source[index + 1] === '"') {
        field += '"'
        index += 1
      } else if (character === '"') quoted = false
      else field += character
      continue
    }
    if (character === '"') quoted = true
    else if (character === ',') {
      row.push(field)
      field = ''
    } else if (character === '\n') {
      row.push(field.replace(/\r$/, ''))
      rows.push(row)
      row = []
      field = ''
    } else field += character
  }
  if (field || row.length) {
    row.push(field.replace(/\r$/, ''))
    rows.push(row)
  }
  return rows
}

const splitPacts = (value: string): string[] => value ? value.split('、').filter(Boolean) : []

const [operatorHeaders, ...operatorRows] = parseCsv(operatorsCsv)
const priorityColumn = operatorHeaders.indexOf('优先级')

export const operators: Operator[] = operatorRows.filter((row) => row.length >= 4).map((row, sourceIndex) => ({
  name: row[0],
  corePacts: splitPacts(row[1]),
  additionalPacts: splitPacts(row[2]),
  tier: row[3] as Tier,
  priority: Number(row[priorityColumn]) || 0,
  sourceIndex,
}))

export const pacts: Pact[] = parseCsv(pactsCsv).slice(1).filter((row) => row.length >= 2).map((row, sourceIndex) => ({
  name: row[0],
  type: row[1] as Pact['type'],
  sourceIndex,
}))

export const corePacts = pacts.filter((pact) => pact.type === '核心盟约')
export const banableAdditionalPacts = pacts.filter((pact) => pact.type === '附加盟约' && !NEVER_DISABLED_PACTS.has(pact.name))
