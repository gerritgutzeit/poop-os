<script setup lang="ts">
import { t, locale, language } from "../i18n"
import { computed, onMounted, onUnmounted, ref } from "vue"
import { api, ApiError } from "../api"

type Device = {
  id: string
  name: string
  guest: string | null
  status: "pending" | "active" | "expired" | "revoked"
  created_at: number
  paired_at: number | null
  expires_at: number
  last_used: number | null
  revoked_at: number | null
}
type List = { items: Device[]; enabled: boolean; now: number }
type Setup = { id: string; code: string; expires_at: number; now: number }
const props = defineProps<{ dog: string; profile: string }>()
const path = "dogs/" + props.dog + "/devices"
const status = { pending: "Offen", active: "Verbunden", expired: "Abgelaufen", revoked: "Gesperrt" }
const list = ref<List>(),
  setup = ref<Setup>(),
  name = ref("")
const busy = ref(false),
  error = ref(""),
  notice = ref(""),
  copyHint = ref("")
const now = ref(0)
let offset = 0,
  timer: number,
  lastCheck = 0
const countdown = computed(() => {
  const left = Math.max(0, (setup.value?.expires_at ?? 0) - now.value)
  return Math.floor(left / 60) + ":" + String(left % 60).padStart(2, "0")
})
function timestamp(seconds: number) {
  return new Date(seconds * 1000).toLocaleString(locale.value, { dateStyle: "short", timeStyle: "short" })
}
function syncClock(server: number) {
  offset = server - Math.floor(Date.now() / 1000)
  now.value = server
}
async function load() {
  const result = await api<List>(path)
  list.value = result
  syncClock(result.now)
  const current = result.items.find((d) => d.id === setup.value?.id)
  if (setup.value && current?.status !== "pending") {
    notice.value =
      current?.status === "active"
        ? t("{name} ist verbunden. Der nächste Start speichert einen Eintrag.", { name: current.name })
        : t("Code nicht mehr gültig.")
    setup.value = undefined
  }
  lastCheck = Date.now()
}
async function run(action: () => Promise<void>) {
  if (busy.value) return
  busy.value = true
  error.value = ""
  try {
    await action()
  } catch (e) {
    if (e instanceof ApiError && [401, 403].includes(e.status)) {
      setup.value = undefined
      list.value = undefined
    }
    error.value = e instanceof Error ? e.message : t("Geräte konnten nicht geladen werden.")
    lastCheck = Date.now()
  } finally {
    busy.value = false
  }
}
function create() {
  if (!name.value.trim()) return
  run(async () => {
    const data = await api<Setup>(path, "POST", { name: name.value.trim() })
    name.value = copyHint.value = notice.value = ""
    syncClock(data.now)
    setup.value = data
    await load()
  })
}
async function copyCode() {
  if (!setup.value) return
  try {
    await navigator.clipboard.writeText(setup.value.code)
    copyHint.value = t("Kopiert")
  } catch {
    copyHint.value = t("Code gedrückt halten und manuell kopieren.")
  }
}
function revoke(device: Device) {
  if (
    !confirm(
      t("„{device}“ für {dog} sperren? Bereits gespeicherte Einträge bleiben erhalten.", {
        device: device.name,
        dog: props.profile,
      }),
    )
  )
    return
  run(async () => {
    await api(path + "/" + device.id, "DELETE")
    if (setup.value?.id === device.id) setup.value = undefined
    notice.value = t("{name} wurde gesperrt.", { name: device.name })
    await load()
  })
}
function tick() {
  now.value = Math.floor(Date.now() / 1000) + offset
  if (setup.value && now.value >= setup.value.expires_at) {
    setup.value = undefined
    notice.value = t("Code abgelaufen. Erstelle bei Bedarf einen neuen.")
    lastCheck = 0
  }
  if (!document.hidden && Date.now() - lastCheck >= (setup.value ? 4000 : 20000)) run(load)
}
function refresh() {
  lastCheck = 0
  tick()
}
defineExpose({ refresh })
onMounted(() => {
  refresh()
  timer = window.setInterval(tick, 1000)
  document.addEventListener("visibilitychange", refresh)
})
onUnmounted(() => {
  clearInterval(timer)
  document.removeEventListener("visibilitychange", refresh)
})
</script>
<template>
  <article class="quick settings">
    <div>
      <small>iPhone <i>//</i> {{ profile }}</small>
      <h2>Quick Log</h2>
      <p v-if="list && !list.enabled">
        {{
          t(
            "Für die Kopplung muss der Betreiber die HTTPS-Adresse als public_url konfigurieren und den Gast-Port 8766 über den Proxy freigeben.",
          )
        }}
      </p>
      <template v-if="list?.enabled">
        <p>
          {{ t("Ein Tipp speichert Uhrzeit und Standort für") }} <strong>{{ profile }}</strong>{{
            t(". Der erste Start verbindet nur das Gerät.")
          }}
        </p>
        <form v-if="!setup" @submit.prevent="create">
          <label
            >{{ t("Gerätename")
            }}<input
              v-model="name"
              :placeholder="t('Mein iPhone')"
              maxlength="48"
              autocomplete="off"
              required
          /></label>
          <button class="primary" :disabled="busy || !name.trim()">{{ t("Code erstellen") }}</button>
        </form>
        <div v-else class="pairing">
          <div class="line">
            <small>{{ t("Einrichtungscode") }}</small><b>{{ countdown }}</b>
          </div>
          <code>{{ setup.code }}</code>
          <div class="buttons">
            <button class="primary" @click="copyCode">{{ t("Code kopieren") }}</button>
            <span role="status">{{ copyHint }}</span>
          </div>
          <p>{{ t("Nur einmal und nur hier sichtbar. Vertraulich behandeln.") }}</p>
        </div>
        <a
          class="action"
          :href="language === 'en' ? './quick-log-en.shortcut' : './quick-log.shortcut'"
          download
          >{{ t("Kurzbefehl laden ↓") }}</a
        >
        <details :open="!!setup">
          <summary>{{ t("So richtest du dein iPhone ein") }}</summary>
          <ol>
            <li>{{ t("Gerät benennen und Code kopieren. Er gilt höchstens zehn Minuten.") }}</li>
            <li>{{ t("Kurzbefehl laden, öffnen und beim Import den ganzen Code einsetzen.") }}</li>
            <li>
              {{
                t("Einmal online starten und Zugriffe erlauben. Danach für jeden Eintrag einmal antippen.")
              }}
            </li>
          </ol>
          <p>
            {{
              t(
                "Der Schlüssel und ausstehende Standorte liegen als Text im Kurzbefehle-Ordner. iCloud kann sie zwischen Geräten synchronisieren. Für getrennten Widerruf je Installation einen eigenen Code verwenden.",
              )
            }}
          </p>
          <p>
            {{
              t(
                "Bei Netzfehlern sendet der nächste Eintrag offene Daten erneut. Jeder Start erfasst einen neuen Standort.",
              )
            }}
          </p>
        </details>
      </template>
      <p v-if="notice" role="status">{{ notice }}</p>
      <p v-if="error" class="warn" role="alert">{{ error }}</p>
    </div>
    <div class="devices">
      <div class="line">
        <small>{{ t("Geräte") }} <i>//</i> {{ list?.items.length ?? "–" }}</small>
        <button class="link" :disabled="busy" @click="refresh">{{ t("Aktualisieren") }}</button>
      </div>
      <p v-if="!list && !error">{{ t("Geräte werden geladen …") }}</p>
      <p v-if="list && !list.items.length" class="empty">
        {{ t("Noch kein Gerät für") }} {{ profile
        }}{{ t(". Jeder Zugang darf nur neue Einträge für diesen Hund speichern.") }}
      </p>
      <div v-for="d in list?.items" :key="d.id" class="metric">
        <div>
          <strong>{{ d.name }}</strong>
          <small :class="{ active: d.status === 'active' }">{{ t(status[d.status]) }}</small>
          <p>
            {{ d.guest ? t("Gast · ") + d.guest + " · " : "" }}{{ t("Erstellt") }}
            {{ timestamp(d.created_at) }}
          </p>
          <p v-if="d.status === 'pending'">{{ t("Code bis") }} {{ timestamp(d.expires_at) }}</p>
          <p v-if="d.paired_at">{{ t("Verbunden") }} {{ timestamp(d.paired_at) }}</p>
          <p v-if="d.paired_at">
            {{ t("Zuletzt genutzt") }} {{ d.last_used ? timestamp(d.last_used) : t("· noch nie") }}
          </p>
          <p v-if="d.revoked_at">{{ t("Gesperrt") }} {{ timestamp(d.revoked_at) }}</p>
        </div>
        <button
          v-if="['active', 'pending'].includes(d.status)"
          class="link"
          :disabled="busy"
          @click="revoke(d)"
        >
          {{ t("Widerrufen") }}
        </button>
      </div>
    </div>
  </article>
</template>
<style scoped>
.quick {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: clamp(24px, 5vw, 68px);
  margin-bottom: 18px;
  overflow-wrap: anywhere;
}
.quick > div {
  min-width: 0;
}
form,
.buttons {
  display: flex;
  align-items: end;
  flex-wrap: wrap;
  gap: 12px;
  margin: 20px 0 14px;
}
form label {
  flex: 1 1 165px;
}
.buttons {
  align-items: center;
  margin: 10px 0;
  font-size: 14px;
}
.active,
.pairing b,
.buttons span {
  color: var(--mint);
}
.pairing {
  margin: 20px 0 16px;
}
.pairing b {
  font: 500 16px var(--mono);
}
.devices > .line {
  margin: -12px 0 14px;
}
.metric small {
  display: block;
  margin-top: 3px;
}
.metric p,
.pairing p {
  font-size: 13px;
}
.empty {
  border-top: 1px solid var(--line);
  padding-top: 18px;
}
details {
  margin-top: 8px;
  font-size: 15px;
}
ol {
  list-style: decimal;
  padding-left: 22px;
  margin-bottom: 14px;
}
li {
  padding-left: 4px;
  margin-bottom: 6px;
}
li::marker {
  color: var(--mint);
  font-family: var(--mono);
}
button:disabled {
  opacity: 0.62;
  cursor: default;
}
@media (max-width: 780px) {
  .quick {
    grid-template-columns: minmax(0, 1fr);
  }
  .devices > .line {
    margin-top: 0;
  }
}
</style>
