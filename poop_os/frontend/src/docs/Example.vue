<script setup lang="ts">
import { computed, ref, watch } from "vue"
import { language } from "../i18n"
const props = defineProps<{ value: string; title: string; status?: number }>()
const tokens = computed(() =>
  props.value
    .split(/("(?:[^"\\]|\\.)*"|'[^']*'|\b(?:true|false|null|\d+(?:\.\d+)?)\b)/g)
    .map((text, index, items) => ({
      text,
      kind:
        index % 2 === 0
          ? "plain"
          : items[index + 1]?.startsWith(":")
            ? "field"
            : /^["']/.test(text)
              ? "value"
              : "number",
    })),
)
const state = ref("")
watch(
  () => props.value,
  () => (state.value = ""),
)
async function copy() {
  try {
    await navigator.clipboard.writeText(props.value)
    state.value = "✓"
  } catch {
    state.value = language.value === "de" ? "Bitte markieren" : "Select text"
  }
}
</script>
<template>
  <div class="doc-example">
    <div class="doc-line">
      <slot
        ><span>{{ title }}</span></slot
      >
      <span v-if="status" :class="status >= 400 ? 'DELETE' : 'GET'">● {{ status }}</span>
      <button
        :title="language === 'de' ? 'Kopieren' : 'Copy'"
        :aria-label="title + (language === 'de' ? ' kopieren' : ' copy')"
        @click="copy"
      >
        <span aria-live="polite">{{ state }}</span>
        <svg
          v-if="!state"
          width="17"
          height="17"
          viewBox="0 0 20 20"
          fill="none"
          stroke="currentColor"
          stroke-width="1.5"
          aria-hidden="true"
        >
          <rect x="7" y="7" width="11" height="11" rx="2" />
          <path d="M13 5V4Q13 2 11 2H4Q2 2 2 4V11Q2 13 4 13H5" />
        </svg>
      </button>
    </div>
    <pre
      tabindex="0"
      :aria-label="title"
    ><span v-for="(token,i) in tokens" :key="i" :class="token.kind">{{token.text}}</span></pre>
  </div>
</template>
