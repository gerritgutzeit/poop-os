<script setup lang="ts">
import { t } from "../i18n"
const rights = defineModel<{ access: string; editor: boolean; dog_limit: number }>({ required: true })
defineProps<{ dogName: string }>()
</script>
<template>
  <label
    >{{ t("Sichtbarkeit für") }} {{ dogName }}
    <select v-model="rights.access" @change="rights.editor = false">
      <option value="stats">{{ t("Nur Summen ohne Orte") }}</option>
      <option value="all">{{ t("Alle Einträge mit Zeit und Ort") }}</option>
      <option value="own">{{ t("Nur Beiträge des Gastes") }}</option>
    </select>
  </label>
  <label v-if="rights.access !== 'stats'"
    ><input v-model="rights.editor" type="checkbox" /> {{ t("Bei") }} {{ dogName }}
    {{ t("eintragen und eigene Beiträge ändern oder löschen") }}</label
  >
  <p v-if="!rights.editor">{{ dogName }} {{ t("bleibt für diesen Gast schreibgeschützt.") }}</p>
  <label
    >{{ t("Eigene Hunde des Gastes") }}
    <select v-model.number="rights.dog_limit">
      <option :value="0">{{ t("Keine neuen Hunde erlauben") }}</option>
      <option v-for="n in 10" :key="n" :value="n">
        {{ t("Bis zu") }} {{ n }} {{ n === 1 ? t("Hund") : t("Hunde") }}
      </option>
    </select>
  </label>
  <p>
    {{
      t(
        "Der Gast verwaltet seine eigenen Profile, Einträge und Geräte. Ein niedrigeres Limit lässt bestehende Profile unverändert.",
      )
    }}
  </p>
</template>
