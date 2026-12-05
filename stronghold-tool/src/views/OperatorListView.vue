<script setup lang="ts">
import { computed, ref } from 'vue'
import { banableAdditionalPacts, corePacts, operators, type Operator } from '../data/catalog'
import { groupByPact, groupByTier, isOperatorDisabled, type GroupMode } from '../domain/operatorAvailability'

const operatorImageModules = import.meta.glob<string>('../assets/images/source/operators/*.png', { eager: true, import: 'default', query: '?url' })
const pactImageModules = import.meta.glob<string>('../assets/images/source/pacts/*.png', { eager: true, import: 'default', query: '?url' })

function indexImages(modules: Record<string, string>): Map<string, string> {
  return new Map(Object.entries(modules).map(([path, url]) => [path.split('/').at(-1)?.replace(/\.png$/, '') ?? path, url]))
}

const operatorImages = indexImages(operatorImageModules)
const pactImages = indexImages(pactImageModules)
const disabledPacts = ref(new Set<string>())
const groupMode = ref<GroupMode>('tier')
const disabledOperators = computed(() => operators.filter((operator) => isOperatorDisabled(operator, disabledPacts.value)))
const recruitableCount = computed(() => operators.length - disabledOperators.value.length)
const groups = computed(() => groupMode.value === 'tier' ? groupByTier(operators, disabledPacts.value) : groupByPact(operators, disabledPacts.value))

function togglePact(pact: string): void {
  const next = new Set(disabledPacts.value)
  if (next.has(pact)) next.delete(pact)
  else next.add(pact)
  disabledPacts.value = next
}

function reset(): void {
  disabledPacts.value = new Set()
  groupMode.value = 'tier'
}

function operatorImage(operator: Operator): string {
  return operatorImages.get(operator.name) ?? ''
}
</script>

<template>
  <main class="page-shell">
    <header class="page-header">
      <div>
        <p class="eyebrow">STRONGHOLD PROTOCOL · RECRUITMENT INDEX</p>
        <h1>卫戍协议 · 干员速查</h1>
      </div>
      <button class="reset-button" type="button" :disabled="disabledPacts.size === 0 && groupMode === 'tier'" @click="reset">重置</button>
    </header>

    <section class="control-panel" aria-labelledby="pact-heading">
      <div class="section-heading">
        <span class="section-number">01</span>
        <div><h2 id="pact-heading">禁用盟约</h2><p>点击盟约图标切换禁用状态</p></div>
        <span class="selection-count">已禁用 {{ disabledPacts.size }}</span>
      </div>

      <div v-for="(pactList, sectionIndex) in [corePacts, banableAdditionalPacts]" :key="sectionIndex" class="pact-section" :class="{ additional: sectionIndex === 1 }">
        <h3>{{ sectionIndex === 0 ? '核心盟约' : '附加盟约' }}</h3>
        <div class="pact-grid">
          <button v-for="pact in pactList" :key="pact.name" class="pact-button" :class="{ disabled: disabledPacts.has(pact.name) }" type="button" :aria-pressed="disabledPacts.has(pact.name)" @click="togglePact(pact.name)">
            <span class="pact-icon"><img :src="pactImages.get(pact.name)" :alt="pact.name" /></span>
            <span>{{ pact.name }}</span>
          </button>
        </div>
      </div>
    </section>

    <section class="results-panel" aria-labelledby="results-heading">
      <div class="section-heading result-heading">
        <span class="section-number">02</span>
        <div><h2 id="results-heading">招募结果</h2><p>干员头像按阶级由低到高排列</p></div>
        <div class="mode-switch" aria-label="分组方式">
          <button type="button" :class="{ active: groupMode === 'tier' }" @click="groupMode = 'tier'">阶级</button>
          <button type="button" :class="{ active: groupMode === 'pact' }" @click="groupMode = 'pact'">盟约</button>
        </div>
      </div>

      <div class="table-scroll">
        <table>
          <thead><tr><th>组别</th><th><span class="status-dot recruitable"></span>可招募 <b>{{ recruitableCount }}</b></th><th><span class="status-dot banned"></span>禁用 <b>{{ disabledOperators.length }}</b></th></tr></thead>
          <tbody>
            <tr v-for="group in groups" :key="group.key">
              <th scope="row"><img v-if="groupMode === 'pact' && pactImages.get(group.label)" :src="pactImages.get(group.label)" alt="" /><span>{{ group.label }}</span></th>
              <td><div class="operator-grid"><img v-for="operator in group.recruitable" :key="operator.name" class="operator-avatar" :src="operatorImage(operator)" :alt="operator.name" /></div></td>
              <td><div class="operator-grid disabled-operators"><img v-for="operator in group.disabled" :key="operator.name" class="operator-avatar" :src="operatorImage(operator)" :alt="operator.name" /></div></td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </main>
</template>
