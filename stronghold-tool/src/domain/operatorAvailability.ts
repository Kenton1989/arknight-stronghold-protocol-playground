import { NEVER_DISABLED_PACTS, TIERS, banableAdditionalPacts, corePacts, type Operator, type Pact } from '../data/catalog'

export type GroupMode = 'tier' | 'pact'
export interface OperatorGroup { key: string; label: string; recruitable: Operator[]; disabled: Operator[] }
const tierOrder = new Map(TIERS.map((tier, index) => [tier, index]))

export function isOperatorDisabled(operator: Operator, disabledPacts: ReadonlySet<string>): boolean {
  if (operator.corePacts.length > 0) return operator.corePacts.every((pact) => disabledPacts.has(pact))
  return operator.additionalPacts.length > 0 && operator.additionalPacts.every((pact) => !NEVER_DISABLED_PACTS.has(pact) && disabledPacts.has(pact))
}

function splitByAvailability(members: Operator[], disabledPacts: ReadonlySet<string>): Pick<OperatorGroup, 'recruitable' | 'disabled'> {
  return {
    recruitable: members.filter((operator) => !isOperatorDisabled(operator, disabledPacts)),
    disabled: members.filter((operator) => isOperatorDisabled(operator, disabledPacts)),
  }
}

function sortOperators(members: Operator[]): Operator[] {
  return [...members].sort((left, right) => (tierOrder.get(left.tier) ?? 0) - (tierOrder.get(right.tier) ?? 0) || left.sourceIndex - right.sourceIndex)
}

export function groupByTier(operators: Operator[], disabledPacts: ReadonlySet<string>): OperatorGroup[] {
  return TIERS.map((tier) => {
    const members = operators.filter((operator) => operator.tier === tier)
    return { key: `tier-${tier}`, label: `${tier}阶`, ...splitByAvailability(members, disabledPacts) }
  })
}

function makePactGroup(pact: Pact, type: 'core' | 'additional', operators: Operator[], disabledPacts: ReadonlySet<string>): OperatorGroup & { sourceIndex: number } {
  const members = sortOperators(operators.filter((operator) => (type === 'core' ? operator.corePacts : operator.additionalPacts).includes(pact.name)))
  return { key: `${type}-${pact.name}`, label: pact.name, sourceIndex: pact.sourceIndex, ...splitByAvailability(members, disabledPacts) }
}

function sortPactGroups<T extends OperatorGroup & { sourceIndex: number }>(groups: T[]): T[] {
  return groups.sort((left, right) => right.disabled.length - left.disabled.length || left.sourceIndex - right.sourceIndex)
}

export function groupByPact(operators: Operator[], disabledPacts: ReadonlySet<string>): OperatorGroup[] {
  const additionalGroups = sortPactGroups(banableAdditionalPacts.map((pact) => makePactGroup(pact, 'additional', operators, disabledPacts)))
  const coreGroups = sortPactGroups(corePacts.map((pact) => makePactGroup(pact, 'core', operators, disabledPacts)))
  const ungrouped = sortOperators(operators.filter((operator) => operator.corePacts.length === 0 && operator.additionalPacts.every((pact) => NEVER_DISABLED_PACTS.has(pact))))
  return [...additionalGroups, ...coreGroups, { key: 'other-recruitable', label: '其他可招募', ...splitByAvailability(ungrouped, disabledPacts) }]
}
