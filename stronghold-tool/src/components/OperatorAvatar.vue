<script setup lang="ts">
import { computed } from 'vue'
import { operatorAvatarStyle } from '../data/operatorAtlas'

const props = withDefaults(defineProps<{
  name: string
  size?: number
}>(), {
  size: 58,
})

const style = computed(() => operatorAvatarStyle(props.name, props.size))
</script>

<template>
  <span class="operator-avatar" role="img" :aria-label="name" :style="style" />
</template>
