<script setup lang="ts">
import { computed } from "vue"
import { formatAbsolute, formatRelative } from "../geo/time"
import type { EventItem } from "../types"

const props = defineProps<{
  event: EventItem | null
  now: Date
  timeZone: string
}>()

const relative = computed(() => (props.event ? formatRelative(props.event.occurred_at, props.now) : ""))
const absolute = computed(() =>
  props.event ? formatAbsolute(props.event.occurred_at, props.now, props.timeZone) : "",
)
</script>

<template>
  <section class="rounded-3xl border border-stone-200 bg-white px-6 py-7 shadow-sm dark:border-stone-800 dark:bg-stone-900 md:px-8">
    <p class="text-sm font-medium text-stone-500 dark:text-stone-400">Letztes Geschäft</p>
    <p v-if="event" class="mt-3 text-4xl font-semibold tracking-tight text-stone-900 dark:text-stone-50 md:text-6xl">
      {{ relative }}
    </p>
    <p v-else class="mt-3 text-4xl font-semibold tracking-tight text-stone-400 md:text-5xl">Noch kein Geschäft</p>
    <p v-if="event" class="mt-3 text-lg text-stone-600 dark:text-stone-300">{{ absolute }}</p>
  </section>
</template>
