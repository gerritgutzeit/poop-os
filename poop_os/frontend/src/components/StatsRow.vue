<script setup lang="ts">
defineProps<{
  today: number
  week: number
  total: number
}>()
</script>

<template>
  <section class="grid grid-cols-3 gap-3">
    <article class="rounded-2xl border border-stone-200 bg-white px-4 py-4 dark:border-stone-800 dark:bg-stone-900">
      <p class="text-xs uppercase tracking-wide text-stone-500">Heute</p>
      <p class="mt-1 text-2xl font-semibold">{{ today }}</p>
    </article>
    <article class="rounded-2xl border border-stone-200 bg-white px-4 py-4 dark:border-stone-800 dark:bg-stone-900">
      <p class="text-xs uppercase tracking-wide text-stone-500">7 Tage</p>
      <p class="mt-1 text-2xl font-semibold">{{ week }}</p>
    </article>
    <article class="rounded-2xl border border-stone-200 bg-white px-4 py-4 dark:border-stone-800 dark:bg-stone-900">
      <p class="text-xs uppercase tracking-wide text-stone-500">Gesamt</p>
      <p class="mt-1 text-2xl font-semibold">{{ total }}</p>
    </article>
  </section>
</template>
