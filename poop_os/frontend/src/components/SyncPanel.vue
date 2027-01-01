<script setup lang="ts">
import { t, locale, language } from "../i18n"
import { computed, ref, nextTick, onMounted, defineAsyncComponent } from "vue"
import SyncServer, { type ServerInfo } from "./SyncServer.vue"
import { api, type Profile } from "../api"
const MapView = defineAsyncComponent(() => import("./MapView.vue"))
const props = defineProps<{ dog: string; dogs: Profile[] }>()
type Policy = { stats: boolean; last: boolean; map: string; continuous: boolean }
type Item = {
  id: string
  peer: string
  dog: string
  name: string
  policy: Policy
  sent_at: number
  queued: boolean
  revoked: boolean
}
type Received = Item & {
  name: string
  sensors: boolean
  sent: number
  last: string | null
  counts: Record<string, number>
  points: [number, number][]
}
type State = {
  server: ServerInfo
  key: string
  configured: boolean
  status: string
  last_ok: number
  peers: { id: string; label: string }[]
  outgoing: Item[]
  incoming: Received[]
}
const state = ref<State>(),
  selected = ref(""),
  key = ref(""),
  name = ref(""),
  msg = ref(""),
  busy = ref(false)
const canManage = computed(() => ["admin", "host"].includes(state.value?.server.mode ?? ""))
const inputName = ref<HTMLInputElement>()
const serverPanel = ref<InstanceType<typeof SyncServer>>()
const recipients = computed(
  () =>
    state.value?.peers.filter(
      (p) => !canManage.value || state.value?.server.members.some((m) => m.key === p.id),
    ) ?? [],
)
const stats = ref(true),
  last = ref(false),
  map = ref("off"),
  continuous = ref(false)
const labels: Record<string, string> = {
  count_today: "Heute",
  count_total: "Gesamt",
  count_7d: "7 Tage",
  count_30d: "30 Tage",
}
function label(id: string) {
  return state.value?.peers.find((x) => x.id === id)?.label
}
function time(stamp: number) {
  return stamp ? new Date(stamp * 1000).toLocaleString(locale.value) : t("Noch nicht übertragen")
}
function describe(p: Policy) {
  return [
    p.stats ? t("Summen") : "",
    p.last ? t("Letzter Zeitpunkt") : "",
    p.map === "off" ? "" : p.map === "exact" ? t("Genaue Orte") : t("Grobe Orte"),
    p.continuous ? t("Laufend") : t("Einmalig"),
  ]
    .filter(Boolean)
    .join(" · ")
}
async function run(path = "", method = "GET", body?: unknown) {
  if (busy.value) return
  busy.value = true
  msg.value = ""
  try {
    if (path && path !== "run") await api("sync/" + path, method, body)
    state.value =
      ["run", "shares", "peers"].includes(path) || method === "DELETE"
        ? await api<State>("sync/run", "POST")
        : await api<State>("sync")
    if (!recipients.value.some((p) => p.id === selected.value)) selected.value = recipients.value[0]?.id ?? ""
    if (path === "peers") {
      if (state.value.server.mode === "admin" && state.value.server.enabled) {
        const added = key.value
        await nextTick()
        serverPanel.value?.focusPeer(added)
      }
      key.value = ""
      name.value = ""
    }
  } catch (e) {
    msg.value = String(e)
  } finally {
    busy.value = false
  }
}
function share() {
  if (
    confirm(
      t("Freigabe für {name} erstellen? Bereits gelesene Daten können kopiert werden.", {
        name: label(selected.value) ?? "",
      }),
    )
  )
    run("shares", "POST", {
      dog: props.dog,
      peer: selected.value,
      stats: stats.value,
      last: last.value,
      map: map.value,
      continuous: continuous.value,
    })
}
function forget(id: string) {
  if (confirm(t("Haushalt und alle empfangenen Daten entfernen?"))) {
    selected.value = ""
    run("peers/" + id, "DELETE")
  }
}
function revoke(id: string) {
  if (confirm(t("Freigabe widerrufen? Online-Empfänger entfernen ihre Kopie beim nächsten Sync.")))
    run("shares/" + id, "DELETE")
}
onMounted(() => run())
</script>
<template>
  <p v-if="msg" role="alert" class="warn">{{ msg }}</p>
  <template v-if="state">
    <div class="line">
      <small>{{ t(state.status) }} · {{ time(state.last_ok) }}</small
      ><button :disabled="busy" class="action" @click="state.configured ? run('run', 'POST') : run()">
        {{ busy ? t("Aktualisiere …") : t("Aktualisieren ↗") }}
      </button>
    </div>
    <SyncServer
      ref="serverPanel"
      @add="inputName?.focus()"
      :server="state.server"
      :peers="state.peers"
      :household="state.key"
      @reload="run()"
    />
    <section class="grid2 settings">
      <article>
        <small>{{ t("01 // Ende-zu-Ende verschlüsselt") }}</small>
        <h2>{{ t("Haushalte") }}</h2>
        <p>
          {{
            t(
              "Dein öffentlicher Schlüssel für die Einladung. Vergleicht beide Schlüssel über einen zweiten Kanal.",
            )
          }}
        </p>
        <code>{{ state.key }}</code>
        <form @submit.prevent="run('peers', 'POST', { name, key })">
          <label
            >{{ t("Haushalt")
            }}<input ref="inputName" maxlength="48" v-model="name" required :placeholder="t('Anzeigename')"
          /></label>
          <label
            >{{ t("Geprüfter öffentlicher Schlüssel")
            }}<input required v-model.trim="key" pattern="[a-f0-9]{64}" :placeholder="t('64 Zeichen')"
          /></label>
          <button class="action" :disabled="busy">{{ t("Haushalt hinzufügen") }}</button>
        </form>
        <details v-for="p in state.peers" :key="p.id">
          <summary>{{ p.label }}</summary>
          <code>{{ p.id }}</code><button class="link" @click="forget(p.id)">
            {{ t("Haushalt entfernen") }}
          </button>
        </details>
      </article>
      <article>
        <small>{{ t("02 // Für diesen Hund") }}</small>
        <h2>{{ t("Daten teilen") }}</h2>
        <form @submit.prevent="share">
          <label
            >{{ t("Empfänger")
            }}<select v-model="selected" required>
              <option disabled value="">
                {{ canManage ? t("Erst einladen") : t("Haushalt hinzufügen") }}
              </option>
              <option v-for="p in recipients" :value="p.id" :key="p.id">{{ p.label }}</option>
            </select></label
          >
          <label
            ><input type="checkbox" v-model="stats" />
            {{ t("Summen für heute, 7 Tage, 30 Tage und gesamt") }}</label
          >
          <label><input type="checkbox" v-model="last" /> {{ t("Letzter Zeitpunkt") }}</label>
          <label
            >{{ t("Karte")
            }}<select v-model="map">
              <option value="off">{{ t("Keine Standorte") }}</option>
              <option value="coarse">{{ t("Grob · gerundet auf 0,01°") }}</option>
              <option value="exact">{{ t("Exakte Positionen") }}</option>
            </select></label
          >
          <p v-if="map !== 'off'">
            {{
              t("Alle bisherigen Positionen ohne Zeitstempel. Auch grobe Orte können Gewohnheiten verraten.")
            }}
          </p>
          <label><input type="checkbox" v-model="continuous" /> {{ t("Fortlaufend aktualisieren") }}</label>
          <button
            class="primary"
            :disabled="busy || !state.configured || !selected || (!stats && !last && map === 'off')"
          >
            {{ continuous ? t("Freigabe starten") : t("Einmal senden") }} ↗
          </button>
        </form>
      </article>
    </section>
    <h2>{{ t("Ausgehend") }}</h2>
    <p v-if="!state.outgoing.length">{{ t("Keine aktiven Freigaben") }}</p>
    <div v-for="item in state.outgoing" class="metric" :key="item.id">
      <div>
        {{ item.name }} <small v-if="!dogs.some((d) => d.id === item.dog)">{{ t("Inaktiv") }}</small> →
        {{ label(item.peer) }}
        <p>
          {{ describe(item.policy) }} · {{ item.queued ? t("Wartet auf Übertragung") : time(item.sent_at) }}
        </p>
      </div>
      <button v-if="!item.revoked" class="link" @click="revoke(item.id)">{{ t("Widerrufen") }}</button><small
        v-else
        >{{ t("Widerruf vorgemerkt") }}</small
      >
    </div>
    <h2>{{ t("Von Freunden") }}</h2>
    <p v-if="!state.incoming.length">{{ t("Noch keine geteilten Hunde") }}</p>
    <article v-for="item in state.incoming" :key="item.id">
      <small>{{ label(item.peer) }} {{ t("· Stand") }} {{ time(item.sent) }}</small>
      <h2>{{ item.name }}</h2>
      <p>{{ describe(item.policy) }}</p>
      <div v-for="(n, k) in item.counts" :key="k" class="metric">
        {{ t(labels[k]) }} <b>{{ n }}</b>
      </div>
      <p v-if="item.last">{{ t("Zuletzt") }} {{ new Date(item.last).toLocaleString(locale) }}</p>
      <div class="mapBox" v-if="item.points.length">
        <MapView
          :key="language"
          dark
          :radius="25"
          :points="
            item.points.map(([latitude, longitude], i) => ({
              id: String(i),
              latitude,
              longitude,
              occurredAt: '',
            }))
          "
        />
      </div>
      <label v-if="item.policy.stats || item.policy.last"
        ><input
          type="checkbox"
          :checked="item.sensors"
          :disabled="busy"
          @change="run('incoming/' + item.id + '/sensors?enabled=' + !item.sensors, 'PUT')"
        />
        {{ t("MQTT-Sensoren in Home Assistant anlegen") }}</label
      >
    </article>
  </template>
</template>
