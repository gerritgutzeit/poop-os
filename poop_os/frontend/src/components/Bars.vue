<script setup lang="ts">
import { computed, ref } from "vue"
const props = defineProps<{ values: number[]; labels: string[]; unit?: string }>()
const max = computed(() => Math.max(...props.values, 1))
const selected = ref<number | null>(null)
</script>
<template>
  <div class="bars" @mouseleave="selected = null" @focusout="selected = null">
    <div
      v-for="(n, i) in values"
      :key="i"
      class="bar"
      tabindex="0"
      role="img"
      :aria-label="labels[i] + (unit || '') + ' · ' + n"
      @focus="selected = i"
      @pointerenter="selected = i"
      @pointerdown="selected = i"
    >
      <span
        :style="{ height: Math.max((n / max) * 100, 1) + '%' }"
        :class="{ peak: n === max, lit: selected === i, empty: !n }"
      ></span>
      <small v-if="values.length <= 10 || i % 4 === 0">{{ labels[i] }}</small>
      <b v-if="selected === i">{{ labels[i] }}{{ unit }} · {{ n }}</b>
    </div>
  </div>
</template>
