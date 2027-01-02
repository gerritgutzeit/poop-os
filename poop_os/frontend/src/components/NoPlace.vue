<script setup lang="ts">
import { t } from "../i18n"
</script>

<template>
  <span class="no-place">
    <svg
      aria-hidden="true"
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      stroke-width="1.8"
      stroke-linecap="round"
      stroke-linejoin="round"
    >
      <path d="M3 3l18 18M8 4a8 8 0 0 1 11 10M5 6a8 8 0 0 0-1 4c0 5 8 12 8 12s2-2 4-5M10 10a2 2 0 0 0 2 2" />
    </svg>
    <slot>{{ t("Ort unbekannt") }}</slot>
  </span>
</template>

<style scoped>
.no-place {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: #c4cfce;
  font:
    500 13px/1.35 "Inter Tight Variable",
    sans-serif;
  letter-spacing: 0;
  text-transform: none;
}
svg {
  flex-shrink: 0;
  color: #9cadaa;
}
</style>
