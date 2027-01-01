<script setup lang="ts">
import { ref, watch } from "vue"
import { t } from "../i18n"
const props = defineProps<{ value: string; label: string; share?: boolean }>()
const state = ref("")
const canShare = typeof navigator.share === "function"
watch(
  () => props.value,
  () => (state.value = ""),
)
async function copy() {
  try {
    await navigator.clipboard.writeText(props.value)
    state.value = t("Kopiert")
  } catch {
    state.value = t("Zum Kopieren den Text gedrückt halten.")
  }
}
async function send() {
  try {
    await navigator.share({ text: props.value })
  } catch (e) {
    if ((e as Error).name !== "AbortError") state.value = t("Bitte manuell kopieren.")
  }
}
</script>
<template>
  <div class="copy-value">
    <div class="line">
      <strong>{{ label }}</strong>
      <div>
        <button type="button" class="link" @click="copy">{{ t("Kopieren") }}</button>
        <button v-if="share && canShare" type="button" class="link" @click="send">{{ t("Teilen") }}</button>
      </div>
    </div>
    <code>{{ value }}</code><span role="status">{{ state }}</span>
  </div>
</template>
<style scoped>
.copy-value {
  min-width: 0;
  margin: 14px 0;
}
.line {
  gap: 4px 12px;
  flex-wrap: wrap;
  font-size: 14px;
}
code {
  white-space: pre-wrap;
  line-height: 1.55;
}
span {
  color: var(--mint);
  font-size: 13px;
}
</style>
