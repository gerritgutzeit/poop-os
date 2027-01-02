<script setup lang="ts">
import { t, locale } from "../i18n"
import { computed, ref, onMounted } from "vue"
import { api, type User } from "../api"
import type { SetupInfo } from "../types"
import SetupCard from "./SetupCard.vue"
import GuestRights from "./GuestRights.vue"
import Friends from "./Friends.vue"
import GuestApi from "./GuestApi.vue"
import QuickLog from "./QuickLog.vue"
const quickLog = ref<InstanceType<typeof QuickLog>>()
const props = defineProps<{ user: User; dog: string }>()
const emit = defineEmits<{ reload: [id: string]; logout: []; refreshFriends: []; manage: [] }>()
type Grant = {
  friend: number
  paused: string | null
  share_main: number
  dog_limit: number
  used: number
  id: string
  dog: string
  label: string
  editor: boolean
  access: string
  expires: number
}
const ordinary = computed(() => grants.value.filter((g) => !g.friend && g.dog === props.dog))
const guestBase = window.location.origin
function refreshFriends() {
  emit("refreshFriends")
  run(load)
  quickLog.value?.refresh()
}
const profile = computed(() => props.user.dogs.find((d) => d.id === props.dog))
const owned = computed(() => props.user.dog_count)
const rights = ref({ access: "stats", editor: false, dog_limit: 0 })
const editing = ref<Grant>()
function changeRights(g: Grant) {
  editing.value = { ...g, editor: !!g.editor }
}
function saveRights() {
  const g = editing.value
  if (!g) return
  run(async () => {
    await api("grants/" + g.id, "PATCH", { access: g.access, editor: g.editor, dog_limit: g.dog_limit })
    editing.value = undefined
    issued.value = undefined
    await load()
    quickLog.value?.refresh()
  })
}
const days = ref(90),
  label = ref(""),
  newName = ref(""),
  rename = ref(props.user.dogs.find((d) => d.id === props.dog)?.name),
  msg = ref("")
const grants = ref<Grant[]>([]),
  issued = ref<{ access?: string; editor?: boolean; reader: string; writer: string; url: string }>(),
  setup = ref<SetupInfo>(),
  busy = ref(false)
async function run(fn: () => Promise<unknown>) {
  if (busy.value) return
  msg.value = ""
  busy.value = true
  try {
    await fn()
  } catch (e) {
    msg.value = String(e)
  } finally {
    busy.value = false
  }
}
function update(add: boolean) {
  run(async () => {
    const d = await api<{ id: string }>(add ? "dogs" : "dogs/" + props.dog, add ? "POST" : "PATCH", {
      name: add ? newName.value : rename.value,
    })
    emit("reload", add ? d.id : props.dog)
  })
}
function load() {
  return api<Grant[]>("grants").then((v) => (grants.value = v))
}
function create() {
  run(async () => {
    issued.value = await api("dogs/" + props.dog + "/grants", "POST", {
      name: label.value,
      ...rights.value,
      days: days.value,
    })
    label.value = ""
    await load()
    quickLog.value?.refresh()
  })
}
function target(id: string) {
  const g = grants.value.find((g) => g.id === id)
  return [g?.label, g?.paused || profile.value?.name].filter(Boolean).join(" · ") + "\n\n"
}
function rotate(id: string) {
  if (
    confirm(
      target(id) + t("Alle Geräte dieses Gastes sperren und seine Zugangsschlüssel für 90 Tage erneuern?"),
    )
  )
    run(async () => {
      const g = grants.value.find((g) => g.id === id)
      const next = await api<{ reader: string; writer: string; url: string }>(
        "grants/" + id + "/renew",
        "POST",
      )
      issued.value = { ...next, access: g?.access, editor: !!g?.editor }
      await load()
      quickLog.value?.refresh()
    })
}
function revoke(id: string) {
  if (confirm(target(id) + t("Gastzugang und alle zugehörigen Geräte jetzt sperren?")))
    run(async () => {
      await api("grants/" + id, "DELETE")
      issued.value = undefined
      await load()
      quickLog.value?.refresh()
    })
}
function reveal() {
  run(async () => {
    const r = await fetch("./api/v1/setup", { cache: "no-store" })
    if (!r.ok) throw Error(t("Kein Zugriff"))
    setup.value = await r.json()
  })
}
onMounted(() => {
  if (props.user.manager) run(load)
})
</script>
<template>
  <p v-if="msg" role="alert" class="warn">{{ msg }}</p>
  <Friends
    v-if="user.manager && user.public_url"
    :user="user"
    :grants="grants.filter((g) => !g.paused)"
    @refresh="refreshFriends"
  />
  <QuickLog
    v-if="user.editor && (user.manager || user.guest)"
    ref="quickLog"
    :dog="dog"
    :profile="user.dogs.find((d) => d.id === dog)?.name ?? dog"
  />
  <section v-if="user.manager" class="grid2 settings">
    <article>
      <div class="line">
        <small>{{ t("01 // Hundeprofile") }}</small><button class="link" @click="emit('manage')">
          {{ t("Hunde verwalten ↗") }}
        </button>
      </div>
      <h2>{{ t("Meine Hunde") }}</h2>
      <form @submit.prevent="update(false)">
        <label>{{ t("Aktives Profil") }}<input v-model="rename" maxlength="48" required /></label
        ><button class="action">{{ t("Umbenennen") }}</button>
      </form>
      <form @submit.prevent="update(true)">
        <label
          >{{ t("Neuer Hund") }}<input v-model="newName" required maxlength="48" placeholder="Name" /></label
        ><button class="primary">{{ t("+ Profil anlegen") }}</button>
      </form>
      <p>
        {{
          t(
            "Neue Profile führen eigene Statistiken und erhalten eigene MQTT-Sensoren. Das erste Profil behält die bisherigen IDs.",
          )
        }}
      </p>
      <button v-if="!setup" class="link" @click="reveal">
        {{ t("Bisheriger lokaler Shortcut · erstes Profil ↗") }}
      </button>
      <SetupCard v-else :setup="setup" />
    </article>
    <article>
      <small>{{ t("02 // Gastzugang") }}</small>
      <h2>{{ t("Freigeben") }}</h2>
      <template v-if="user.public_url">
        <p>
          {{
            t(
              "Diese Freigabe gilt für das ausgewählte Profil. Für einen neuen Hund verwende oben „Freund einladen“.",
            )
          }}
        </p>
        <form @submit.prevent="create" v-if="!issued">
          <label
            >{{ t("Für wen?")
            }}<input v-model="label" :placeholder="t('Name des Gastes')" required maxlength="48"
          /></label>
          <GuestRights v-model="rights" :dog-name="profile?.name || dog" />
          <label
            >{{ t("Gültig in Tagen") }}<input type="number" v-model.number="days" min="1" max="365" required
          /></label>
          <button :disabled="busy" class="primary">{{ t("Zugang erstellen") }}</button>
        </form>
        <div v-else class="credentials">
          <p>
            {{ t("Jetzt separat und vertraulich weitergeben. Die Schlüssel werden nur einmal angezeigt.") }}
          </p>
          <label
            >{{ t("Gastseite") }}<code>{{ user.public_url }}/</code></label
          >
          <label
            >{{ t("Gastschlüssel für Seite und API") }}<code>{{ issued.reader }}</code></label
          >
          <label
            >{{ t("Daten per GET") }}<code>{{ issued.url }}/data</code></label
          >
          <template v-if="issued.writer"
            ><label
              >{{ t("Manuelle API per POST") }}<code>{{ issued.url }}/events</code></label
            ><label
              >{{ t("Separater Schreibschlüssel") }}<code>{{ issued.writer }}</code></label
            ></template
          >
          <p>
            {{ t("API-Header") }} <code>Authorization: Bearer &lt;{{ t("Schlüssel") }}&gt;</code>
          </p>
          <button class="action" @click="issued = undefined">{{ t("Schlüssel ausblenden") }}</button>
        </div>
        <GuestApi
          :base="user.public_url"
          :dog="dog"
          :name="profile?.name || dog"
          :access="issued?.access ?? rights.access"
        />
      </template>
      <p v-else>
        {{
          t(
            "Setze in der App-Konfiguration public_url auf die HTTPS-Adresse deines Nginx Proxy Managers und leite den Proxy ausschließlich auf den Gast-Port 8766.",
          )
        }}
      </p>
    </article>
    <article class="access-list">
      <small>{{ t("03 // Erteilte Zugänge") }} · {{ profile?.name }}</small>
      <details v-if="grants.some((g) => g.paused)">
        <summary>{{ t("Zugänge inaktiver Profile") }}</summary>
        <p>{{ t("Eigene Hunde des Gastes bleiben erreichbar. Ein Widerruf sperrt den gesamten Zugang.") }}</p>
        <div v-for="g in grants.filter((g) => g.paused)" :key="g.id" class="metric">
          <span>{{ g.paused }} · {{ g.label }}</span>
          <button class="action revoke" :disabled="busy" @click="revoke(g.id)">{{ t("Widerrufen") }}</button>
        </div>
      </details>
      <p v-if="!ordinary.length">{{ t("Für diesen Hund gibt es keine Zugänge.") }}</p>
      <template v-for="g in ordinary" :key="g.id">
        <form v-if="editing && editing.id === g.id" @submit.prevent="saveRights">
          <strong>{{ g.label }} {{ t("· Rechte anpassen") }}</strong>
          <GuestRights v-model="editing" :dog-name="profile?.name || dog" />
          <p v-if="g.editor && !editing.editor">
            {{ t("Speichern sperrt den bisherigen Schreibschlüssel und die Gastgeräte für") }}
            {{ profile?.name }}{{ t(". Eigene Hunde bleiben verfügbar.") }}
          </p>
          <div class="grant-actions">
            <button :disabled="busy" class="primary">{{ t("Rechte speichern") }}</button>
            <button type="button" class="link" :disabled="busy" @click="editing = undefined">
              {{ t("Abbrechen") }}
            </button>
          </div>
        </form>
        <div v-else class="grant">
          <div class="grant-head">
            <h3>{{ g.label }}</h3>
            <span :class="{ expired: g.expires * 1000 <= Date.now() }">{{
              g.expires * 1000 <= Date.now()
                ? t("Abgelaufen")
                : g.editor
                  ? t("Lesen und eintragen")
                  : t("Nur lesen")
            }}</span>
          </div>
          <dl>
            <div>
              <dt>{{ t("Sichtbarkeit") }}</dt>
              <dd>
                {{
                  g.access === "all"
                    ? t("Alle Einträge mit Zeit und Ort")
                    : g.access === "own"
                      ? t("Nur Beiträge des Gastes")
                      : t("Nur Summen ohne Orte")
                }}
              </dd>
            </div>
            <div>
              <dt>{{ t("Gültig bis") }}</dt>
              <dd>
                {{
                  new Date(g.expires * 1000).toLocaleDateString(locale, {
                    timeZone: user.timezone,
                    dateStyle: "medium",
                  })
                }}
              </dd>
            </div>
            <div>
              <dt>{{ t("Eigene Hunde") }}</dt>
              <dd>{{ g.used }} / {{ g.dog_limit }}</dd>
            </div>
          </dl>
          <div class="grant-actions" role="group" :aria-label="g.label">
            <button class="action" :disabled="busy || !!editing" @click="changeRights(g)">
              {{ t("Rechte") }}
            </button>
            <button class="action" :disabled="busy || !!editing" @click="rotate(g.id)">
              {{ t("Erneuern") }}
            </button>
            <button class="action revoke" :disabled="busy || !!editing" @click="revoke(g.id)">
              {{ t("Widerrufen") }}
            </button>
          </div>
        </div>
      </template>
    </article>
    <article>
      <small>{{ t("04 // Daten") }}</small>
      <h2>Export</h2>
      <p>{{ t("Lokale Daten dieses Profils mit genauen Koordinaten") }}</p>
      <div class="grant-actions">
        <a :href="'./api/v2/dogs/' + dog + '/export.json'" download class="action">JSON ↓</a>
        <a :href="'./api/v2/dogs/' + dog + '/export.csv'" download class="action">CSV ↓</a>
      </div>
    </article>
  </section>
  <section v-else-if="user.guest" class="settings grid2">
    <article>
      <small
        >{{ profile?.managed ? t("Eigener Hund") : t("Freigabe") }} //
        {{ user.editor ? t("Bearbeiten") : t("Nur lesen") }}</small
      >
      <h2>{{ profile?.name }}</h2>
      <p v-if="profile?.managed">
        {{
          t(
            "Du verwaltest dieses Profil und alle seine Einträge. Der Betreiber kann sie ebenfalls verwalten.",
          )
        }}
      </p>
      <p v-else>
        {{ t("Du siehst") }}
        {{
          user.access === "own"
            ? t("deine eigenen Beiträge")
            : user.access === "stats"
              ? t("die freigegebenen Summen")
              : t("alle Einträge mit Uhrzeit und Ort")
        }}.
        {{
          user.editor
            ? t("Du kannst eigene Beiträge erstellen, ändern und löschen.")
            : t("Das Profil ist schreibgeschützt.")
        }}
      </p>
      <form v-if="profile?.managed" @submit.prevent="update(false)">
        <label>{{ t("Name des Hundes") }}<input v-model="rename" maxlength="48" required /></label>
        <button class="action" :disabled="busy">{{ t("Umbenennen") }}</button>
      </form>
      <GuestApi :base="guestBase" :dog="dog" :name="profile?.name || dog" :access="user.access" />
      <button class="action" @click="emit('logout')">{{ t("Abmelden") }}</button>
    </article>
    <article v-if="user.dog_limit || (owned && user.dogs.length > 1 && !user.friend)">
      <small>{{ t("Eigene Hunde //") }} {{ owned }}</small>
      <h2>{{ t("Meine Hunde") }}</h2>
      <p>
        {{
          t(
            "Wechsle oben zwischen deinen Hunden und dem freigegebenen Profil. Der Betreiber kann deine Daten einsehen und verwalten.",
          )
        }}
      </p>
      <form v-if="owned < user.dog_limit" @submit.prevent="update(true)">
        <label
          >{{ t("Neuer Hund") }}<input v-model="newName" required maxlength="48" placeholder="Name"
        /></label>
        <button :disabled="busy" class="primary">{{ t("+ Profil anlegen") }}</button>
      </form>
      <p v-else>{{ t("Für weitere Hunde muss der Betreiber das Limit erhöhen.") }}</p>
    </article>
  </section>
  <article v-else>
    <small>{{ t("Lesemodus") }}</small>
    <p>
      {{
        t(
          "Zur Verwaltung die eigene Home-Assistant-Benutzer-ID als manager_user_id in der App-Konfiguration hinterlegen.",
        )
      }}
    </p>
    <code>{{ user.user_id || t("Benutzer-ID fehlt") }}</code>
  </article>
</template>
<style scoped>
.access-list {
  container-type: inline-size;
}
.grant {
  padding: 22px 0 0;
  margin-top: 18px;
  border-top: 1px solid var(--line);
  overflow-wrap: anywhere;
}
.grant-head,
.grant-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}
.grant-head {
  justify-content: space-between;
}
.grant-head h3 {
  font-size: 24px;
  letter-spacing: -0.02em;
  font-weight: 650;
  line-height: 1.2;
}
.grant-head span {
  border-radius: 6px;
  padding: 4px 9px;
  font-size: 13px;
  font-weight: 560;
  background: #18392d;
  color: #81edb7;
}
.grant-head .expired {
  background: #39332c;
  color: #ffce90;
}
.grant dl {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px 20px;
  margin: 18px 0 20px;
}
.grant dl div:first-child {
  grid-column: 1/-1;
}
.grant dt {
  font: 11px/1.5 var(--mono);
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--muted);
}
.grant dd {
  font-size: 16px;
  margin-top: 3px;
}
.grant-actions .action {
  padding: 10px 16px;
}
.grant-actions .revoke {
  color: #ffa5a1;
  border-color: #70403f;
  background: transparent;
  margin-left: auto;
}
@media (hover: hover) and (pointer: fine) {
  .grant-actions .revoke:hover {
    background: #3e2225;
    color: #ffcecb;
  }
}
@container (max-width:390px) {
  .grant-actions .action {
    flex: 1;
    padding: 10px 9px;
  }
  .grant-actions .revoke {
    flex-basis: 100%;
  }
}
</style>
