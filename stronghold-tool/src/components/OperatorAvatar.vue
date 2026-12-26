<script setup lang="ts">
import { computed } from 'vue'
import type { Tier } from '../data/catalog'
import { operatorAvatarStyle } from '../data/operatorAtlas'

const props = withDefaults(defineProps<{
  name: string
  tier: Tier
  priority: number
  showTier?: boolean
  size?: number
}>(), {
  size: 58,
})

const style = computed(() => operatorAvatarStyle(props.name, props.size))

const tierColors: Record<Tier, string> = {
  'Ⅰ': '#c5c5c5',
  'Ⅱ': '#ffffff',
  'Ⅲ': '#46efbc',
  'Ⅳ': '#33c9da',
  'Ⅴ': '#f6c60f',
  'Ⅵ': '#e88c1a',
}
</script>

<template>
  <span
    class="operator-avatar"
    :class="{ 'priority-border': priority >= 1, 'priority-background': priority >= 2 }"
    role="img"
    :aria-label="`${name}，${tier}阶`"
  >
    <span class="operator-portrait" :style="style" aria-hidden="true" />
    <span v-if="showTier" class="operator-tier" :style="{ color: tierColors[tier] }" aria-hidden="true">
      {{ tier.normalize('NFKC') }}
    </span>
  </span>
</template>
