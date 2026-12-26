import { describe, expect, it } from 'vitest'
import type { Operator } from '../data/catalog'
import { groupByPact, isOperatorDisabled } from './operatorAvailability'

function operator(corePacts: string[], additionalPacts: string[]): Operator {
  return { name: '测试干员', corePacts, additionalPacts, tier: 'Ⅰ', priority: 0, sourceIndex: 0 }
}

describe('isOperatorDisabled', () => {
  it('disables a single-core operator when its core pact is disabled', () => {
    expect(isOperatorDisabled(operator(['炎'], ['奥术']), new Set(['炎']))).toBe(true)
  })
  it('keeps a multi-core operator recruitable until every core pact is disabled', () => {
    const viviana = operator(['莱塔尼亚', '卡西米尔'], ['奥术'])
    expect(isOperatorDisabled(viviana, new Set(['莱塔尼亚']))).toBe(false)
    expect(isOperatorDisabled(viviana, new Set(['莱塔尼亚', '卡西米尔']))).toBe(true)
  })
  it('ignores additional pacts when an operator has core pacts', () => {
    expect(isOperatorDisabled(operator(['炎'], ['奥术']), new Set(['奥术']))).toBe(false)
  })
  it('requires every additional pact to be disabled for an operator without core pacts', () => {
    const caster = operator([], ['奥术', '灵巧'])
    expect(isOperatorDisabled(caster, new Set(['奥术']))).toBe(false)
    expect(isOperatorDisabled(caster, new Set(['奥术', '灵巧']))).toBe(true)
  })
  it('never disables an operator through a never-disabled additional pact', () => {
    expect(isOperatorDisabled(operator([], ['投资人']), new Set())).toBe(false)
    expect(isOperatorDisabled(operator([], ['奥术', '投资人']), new Set(['奥术']))).toBe(false)
  })
})

describe('groupByPact', () => {
  it('places operators that only have never-disabled pacts in the final other group', () => {
    const groups = groupByPact([operator([], ['协防干员'])], new Set())
    expect(groups.at(-1)?.label).toBe('其他可招募')
    expect(groups.at(-1)?.recruitable).toHaveLength(1)
  })
})
