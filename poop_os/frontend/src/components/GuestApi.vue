<script setup lang="ts">
import { computed } from "vue"
import { t } from "../i18n"
const props = defineProps<{ base: string; dog: string; name: string; access: string }>()
const link = computed(
  () =>
    props.base +
    "/api-docs#" +
    (props.access === "stats" ? "data" : "events") +
    "?dog=" +
    encodeURIComponent(props.dog),
)
</script>
<template>
  <div class="guest-api">
    <small>{{ t("Gast-API") }} <i>//</i> {{ name }}</small>
    <p>
      {{ t("Endpunkte, Beispiele und Fehlercodes für dieses Profil. Der Link enthält keinen Schlüssel.") }}
    </p>
    <a :href="link" class="action" target="_blank" rel="noopener noreferrer">{{
      t("API-Dokumentation öffnen ↗")
    }}</a>
  </div>
</template>
<style scoped>
.guest-api {
  margin: 20px 0;
  padding-top: 20px;
  border-top: 1px solid var(--line);
  overflow-wrap: anywhere;
}
.guest-api p {
  margin: 10px 0 14px;
}
</style>
