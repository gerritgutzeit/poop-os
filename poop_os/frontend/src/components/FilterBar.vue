<script setup lang="ts">
import type { TimeRange } from "../geo/filter"

const range = defineModel<TimeRange>({ required: true })
const radius = defineModel<number>("radius", { required: true })

const customStart = defineModel<string>("customStart", { required: true })
const customEnd = defineModel<string>("customEnd", { required: true })

function choose(next: TimeRange) {
  range.value = next
}

function applyCustom() {
  if (!customStart.value || !customEnd.value) return
  range.value = { kind: "custom", start: customStart.value, end: customEnd.value }
}
</script>

<template>
  <div class="flex max-w-full flex-col gap-2">
    <div class="flex flex-wrap gap-2">
      <button type="button" class="chip" :class="{ 'chip-active': range.kind === 'all' }" @click="choose({ kind: 'all' })">Alle</button>
      <button type="button" class="chip" :class="{ 'chip-active': range.kind === 'days' && range.days === 30 }" @click="choose({ kind: 'days', days: 30 })">30 Tage</button>
      <button type="button" class="chip" :class="{ 'chip-active': range.kind === 'days' && range.days === 7 }" @click="choose({ kind: 'days', days: 7 })">7 Tage</button>
    </div>
    <div class="flex flex-wrap items-center gap-2">
      <input v-model="customStart" type="date" class="field" aria-label="Von" />
      <input v-model="customEnd" type="date" class="field" aria-label="Bis" />
      <button type="button" class="chip" @click="applyCustom">Zeitraum</button>
      <label class="chip">
        Radius
        <input v-model.number="radius" class="ml-2 w-14 bg-transparent text-right outline-none" type="number" min="1" max="200" step="1" />
        m
      </label>
    </div>
  </div>
</template>

<style scoped>
.chip {
  @apply rounded-full border border-stone-200 bg-white/95 px-3 py-1.5 text-sm text-stone-700 shadow-sm backdrop-blur dark:border-stone-700 dark:bg-stone-900/95 dark:text-stone-200;
}
.chip-active {
  @apply border-stone-900 bg-stone-900 text-white dark:border-stone-100 dark:bg-stone-100 dark:text-stone-900;
}
.field {
  @apply rounded-full border border-stone-200 bg-white/95 px-3 py-1.5 text-sm dark:border-stone-700 dark:bg-stone-900/95;
}
</style>
