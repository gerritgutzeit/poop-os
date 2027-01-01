<script setup lang="ts">
import { t } from "../i18n"
import { ref } from "vue"
import type { SetupInfo } from "../types"

defineProps<{ setup: SetupInfo | null }>()
const open = ref(false)
const revealed = ref(false)

function shortcutUrl(setup: SetupInfo): string {
  const port = setup.host_port ?? setup.external_port
  return `http://<${t("Tailscale-Adresse")}>:${port}${setup.post_path}`
}

async function copy(value: string) {
  await navigator.clipboard.writeText(value)
}
</script>

<template>
  <section class="rounded-2xl border border-stone-200 bg-white dark:border-stone-800 dark:bg-stone-900">
    <button
      type="button"
      class="flex w-full items-center justify-between px-4 py-3 text-left text-sm font-medium"
      @click="open = !open"
    >
      <span>{{ t("Einrichtung für den Kurzbefehl") }}</span>
      <span class="text-stone-400">{{ open ? t("Schließen") : t("Öffnen") }}</span>
    </button>
    <div
      v-if="open && setup"
      class="space-y-3 border-t border-stone-200 px-4 py-4 text-sm dark:border-stone-800"
    >
      <p v-if="setup.host_port_enabled">
        {{ t("Host-Port") }} {{ setup.host_port }} {{ t("ist aktiv. Im Kurzbefehl diese URL eintragen:") }}
      </p>
      <p v-else>
        {{
          t(
            "Der Host-Port ist aus. In der App-Konfiguration bei 8765/tcp zum Beispiel 8765 eintragen. Danach gilt diese URL:",
          )
        }}
      </p>
      <p class="break-all rounded-xl bg-stone-100 px-3 py-2 font-mono text-xs dark:bg-stone-950">
        {{ shortcutUrl(setup) }}
      </p>
      <div class="flex flex-wrap gap-2">
        <button
          type="button"
          class="rounded-full border border-stone-300 px-3 py-1 dark:border-stone-700"
          @click="revealed = !revealed"
        >
          {{ revealed ? t("Schlüssel verbergen") : t("Schlüssel zeigen") }}
        </button>
        <button
          v-if="revealed"
          type="button"
          class="rounded-full border border-stone-300 px-3 py-1 dark:border-stone-700"
          @click="copy(setup.api_token)"
        >
          {{ t("Schlüssel kopieren") }}
        </button>
      </div>
      <p
        v-if="revealed"
        class="break-all rounded-xl bg-stone-100 px-3 py-2 font-mono text-xs dark:bg-stone-950"
      >
        {{ setup.api_token }}
      </p>
    </div>
  </section>
</template>
