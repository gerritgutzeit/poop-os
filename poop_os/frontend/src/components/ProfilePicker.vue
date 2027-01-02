<script setup lang="ts">
import { onMounted, onUnmounted, ref, nextTick } from "vue"
import { t } from "../i18n"
import type { Profile } from "../api"

const props = defineProps<{ dogs: Profile[]; selected: string; manager: boolean }>()
const emit = defineEmits<{ select: [id: string]; manage: [] }>()
const root = ref<HTMLDetailsElement>()
const trigger = ref<HTMLElement>()
function dismiss(focus = false) {
  if (!root.value?.open) return
  root.value.open = false
  if (focus) trigger.value?.focus({ preventScroll: true })
}
function outside(e: Event) {
  if (!root.value?.contains(e.target as Node)) dismiss()
}
function manage() {
  dismiss(true)
  emit("manage")
}
function choose(id: string) {
  dismiss(true)
  if (id !== props.selected) emit("select", id)
}
async function keys(e: KeyboardEvent) {
  const box = root.value
  if (!box) return
  if (e.key === "Escape" && box.open) {
    e.preventDefault()
    dismiss(true)
    return
  }
  if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(e.key)) return
  e.preventDefault()
  box.open = true
  await nextTick()
  const options = [...box.querySelectorAll("button")]
  const index = options.indexOf(document.activeElement as HTMLButtonElement)
  const n =
    e.key === "Home"
      ? 0
      : e.key === "End"
        ? options.length - 1
        : e.key === "ArrowDown"
          ? index + 1
          : index < 1
            ? options.length - 1
            : index - 1
  options[n % options.length]?.focus()
}
onMounted(() => {
  document.addEventListener("pointerdown", outside, true)
  document.addEventListener("focusin", outside)
})
onUnmounted(() => {
  document.removeEventListener("pointerdown", outside, true)
  document.removeEventListener("focusin", outside)
})
</script>
<template>
  <details ref="root" class="dog-picker" @keydown="keys">
    <summary ref="trigger" :aria-label="t('Hundeprofil') + ' · ' + dogs.find((d) => d.id === selected)?.name">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
        <ellipse cx="4.3" cy="10" rx="2.05" ry="2.9" transform="rotate(-24 4.3 10)" />
        <ellipse cx="9.25" cy="5.8" rx="2.15" ry="3.1" transform="rotate(-9 9.25 5.8)" />
        <ellipse cx="14.75" cy="5.8" rx="2.15" ry="3.1" transform="rotate(9 14.75 5.8)" />
        <ellipse cx="19.7" cy="10" rx="2.05" ry="2.9" transform="rotate(24 19.7 10)" />
        <path
          d="M12 10.1c-2.6 0-3.4 2.2-5.3 4.3-1.6 1.7-2.4 3.7-1 5.4 1.7 2 4.4.3 6.3.3s4.6 1.7 6.3-.3c1.4-1.7.6-3.7-1-5.4-1.9-2.1-2.7-4.3-5.3-4.3Z"
        />
      </svg>
      <strong>{{ dogs.find((d) => d.id === selected)?.name }}</strong>
      <svg class="chevron" width="13" height="13" viewBox="0 0 16 16" aria-hidden="true">
        <path
          d="m3.5 6 4.5 4.5L12.5 6"
          fill="none"
          stroke="currentColor"
          stroke-width="1.7"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </svg>
    </summary>
    <div class="chooser">
      <small>{{ t("Hundeprofil") }} · {{ dogs.length }}</small>
      <button
        v-for="d in dogs"
        :key="d.id"
        type="button"
        :aria-current="d.id === selected ? 'true' : undefined"
        @click="choose(d.id)"
      >
        <span
          >{{ d.name
          }}{{ dogs.some((x) => x.id !== d.id && x.name === d.name) ? " · " + d.id.slice(0, 6) : "" }}</span
        >
        <svg
          v-if="d.id === selected"
          width="17"
          height="17"
          viewBox="0 0 20 20"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path d="m4 10 4 4 8-9" />
        </svg>
      </button>
      <div v-if="manager">
        <button type="button" class="manage" @click="manage">{{ t("Hunde verwalten") }}</button>
      </div>
    </div>
  </details>
</template>
<style scoped>
.dog-picker {
  position: relative;
  z-index: 60;
}
summary {
  display: flex;
  align-items: center;
  gap: 8px;
  list-style: none;
  padding: 0 10px;
  min-height: 44px;
  border-radius: 12px;
  cursor: pointer;
}
summary::-webkit-details-marker {
  display: none;
}
strong {
  font-size: 17px;
  font-weight: 630;
  line-height: 1.35;
  max-width: clamp(94px, 10vw, 160px);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
summary svg:first-child {
  color: var(--mint);
}
.chevron {
  color: var(--muted);
}
[open] .chevron {
  transform: rotate(180deg);
  color: var(--mint);
}
summary:active,
[open] summary {
  background: #20262a;
}
.chooser {
  position: absolute;
  right: 0;
  top: calc(100% + 7px);
  background: #191d21;
  border: 1px solid #3b4146;
  border-radius: 16px;
  box-shadow: 0 12px 38px #0008;
  padding: 6px;
  width: min(268px, calc(92vw - 64px));
  max-height: 65dvh;
  overflow-y: auto;
  text-align: left;
}
.chooser small {
  display: block;
  padding: 9px 12px 6px;
}
.chooser button {
  padding: 9px 12px;
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  min-height: 46px;
  border-radius: 10px;
  font-size: 16px;
  text-align: left;
  font-weight: 550;
  overflow-wrap: anywhere;
}
.chooser svg {
  flex-shrink: 0;
}
.chooser button[aria-current] {
  background: #18352a;
  color: #74f6ac;
}
.chooser > div {
  border-top: 1px solid var(--line);
  margin-top: 5px;
  padding-top: 5px;
}
.chooser .manage {
  color: var(--muted);
  font-size: 14px;
}
summary:focus-visible {
  outline: none;
  background: #273137;
}
summary:focus-visible strong {
  text-decoration: underline 2px var(--mint);
  text-underline-offset: 4px;
  padding-block: 4px;
}
.chooser button:focus-visible {
  outline: 2px solid var(--mint);
  outline-offset: -2px;
}
@media (hover: hover) and (pointer: fine) {
  summary:hover,
  .chooser button:not([aria-current]):hover {
    background: #282f34;
    color: var(--text);
  }
}
@media (max-width: 720px) {
  summary {
    gap: 6px;
    padding: 0 5px;
  }
  strong {
    font-size: 16px;
    max-width: min(26vw, calc(92vw - 250px));
  }
}
@media (max-width: 355px) {
  strong {
    max-width: calc(92vw - 227px);
  }
  summary svg:first-child {
    width: 16px;
  }
}
</style>
