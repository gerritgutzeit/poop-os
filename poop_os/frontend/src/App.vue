<script setup lang="ts">
import { mapsEnabled } from "./maps"
import { t, language, locale, useDefault, setLanguage, type Language } from "./i18n"
import { computed, ref, onMounted, onUnmounted, watch, defineAsyncComponent, nextTick } from "vue"
import { api, ApiError, login, type Profile, type User } from "./api"
import { analysis, duration, pad, week as deWeek } from "./geo/analytics"
import { shiftDay, dayKey, zonedParts, formatAbsolute, formatRelative } from "./geo/time"
import { clusterEvents, locatedPoints, type Selection } from "./geo/cluster"
import type { Stats, EventItem } from "./types"
import NoPlace from "./components/NoPlace.vue"
import Radar from "./components/Radar.vue"
import ProfilePicker from "./components/ProfilePicker.vue"
import Journal from "./components/Journal.vue"
import Bars from "./components/Bars.vue"
import EventSheet from "./components/EventSheet.vue"
import Onboarding from "./components/Onboarding.vue"
import Settings from "./components/Settings.vue"
import SyncPanel from "./components/SyncPanel.vue"
import mark from "./mark.svg"
const DogManager = defineAsyncComponent(() => import("./components/DogManager.vue"))
const AddSheet = defineAsyncComponent(() => import("./components/AddSheet.vue"))
const revision = import.meta.env.VITE_SOURCE_REVISION || "main"
const sourceURL = "https://github.com/gerritgutzeit/poop-os/tree/" + revision
const MapView = defineAsyncComponent(() => import("./components/MapView.vue"))
const user = ref<User>(),
  dog = ref(""),
  page = ref("Übersicht"),
  token = ref(""),
  locked = ref(false)
const stats = ref<Stats>(),
  events = ref<EventItem[]>([]),
  now = ref(new Date()),
  saving = ref(false),
  error = ref("")
const dialog = ref<HTMLDialogElement>(),
  selected = ref<Selection>(),
  adding = ref(false)
const search = ref("")
const onlyUnplaced = ref(false)
const range = ref("Alle"),
  from = ref(""),
  until = ref(""),
  weekday = ref(-1),
  hour = ref(-1),
  source = ref(""),
  radius = ref(
    Math.max(
      1,
      Math.min(
        200,
        Number(localStorage.getItem("poop-os.radius") ?? localStorage.getItem("hanni-poop-map.radius")) || 25,
      ),
    ),
  ),
  action = ref<"view" | "edit" | "remove">("view"),
  notice = ref("")
const week = computed(() =>
  language.value === "de" ? deWeek : ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
)
const zone = computed(() => stats.value?.timezone || "Europe/Berlin")
const name = computed(() => user.value?.dogs.find((d) => d.id === dog.value)?.name || "")
const full = computed(() => user.value?.access !== "stats")
const nav = computed(() => [
  "Übersicht",
  ...(full.value ? ["Statistik", "Karte", "Journal"] : []),
  ...(user.value?.manager ? ["Hunde", "Sync"] : []),
  "System",
])
const today = computed(() => dayKey(now.value, zone.value))
const clock = computed(() => zonedParts(now.value, zone.value))
const rows = computed(() =>
  events.value.filter((e) => {
    const t = new Date(e.occurred_at),
      date = dayKey(t, zone.value)
    if (range.value === "Zeitraum") {
      if ((from.value && date < from.value) || (until.value && date > until.value)) return false
    } else if (range.value !== "Alle" && date < shiftDay(today.value, 1 - parseInt(range.value))) return false
    return (
      (weekday.value < 0 || (new Date(date).getUTCDay() + 6) % 7 === weekday.value) &&
      (hour.value < 0 || Math.floor(+zonedParts(t, zone.value).hour / 3) === hour.value) &&
      (!source.value || source.value === e.source)
    )
  }),
)
// Entries without a place count everywhere except on the map, in the radar and in places.
const points = computed(() => locatedPoints(rows.value))
const unplaced = computed(() => rows.value.length - points.value.length)
const groups = computed(() =>
  clusterEvents(points.value, Math.max(1, Math.min(200, radius.value || 1))).sort(
    (a, b) => b.count - a.count,
  ),
)
const writable = computed(
  () => new Set(events.value.filter((e) => e.editable && user.value?.editor).map((e) => e.id)),
)
const a = computed(() => analysis(rows.value, zone.value))
const labels = Array.from({ length: 24 }, (_, i) => pad(i))
const calendar = computed(() => {
  const dates = a.value.dates
  if (!dates.length) return []
  const start = dates[0],
    end = dates.at(-1)!
  const days = []
  for (let d = start; d <= end && days.length < 366; d = shiftDay(d, 1)) days.push(d)
  return days
})
function clear() {
  onlyUnplaced.value = false
  search.value = ""
  range.value = "Alle"
  from.value = ""
  until.value = ""
  weekday.value = -1
  hour.value = -1
  source.value = ""
  notice.value = ""
}
function go(to: string) {
  if (to === "Übersicht") clear()
  if (to !== "Journal") {
    search.value = ""
    onlyUnplaced.value = false
  }
  page.value = to
  window.scrollTo(0, 0)
}
function showUnplaced() {
  search.value = ""
  onlyUnplaced.value = true
  go("Journal")
}
function filterSlot(i: number, j: number) {
  weekday.value = i
  hour.value = j
  go("Journal")
}
function showCount(label: string) {
  clear()
  if (label === "Heute") return day(today.value)
  range.value = label === "Gesamt" ? "Alle" : label
  go("Journal")
}
function day(d: string) {
  range.value = "Zeitraum"
  from.value = until.value = d
  go("Journal")
}
let seq = 0,
  timer = 0
function logout() {
  mapsEnabled.value = false
  seq++
  login("")
  locked.value = true
  user.value = undefined
  stats.value = undefined
  events.value = []
  dog.value = ""
  close()
  clear()
  go("Übersicht")
}
async function init(id = "") {
  try {
    error.value = ""
    if (token.value) login(token.value.trim())
    token.value = ""
    const me = await api<User>("profiles")
    user.value = me
    locked.value = false
    if (me.onboarding) return
    if (!me.guest) useDefault(me.language)
    await choose(me.dogs.find((d) => d.id === id)?.id ?? me.dogs[0].id)
  } catch (e) {
    if (e instanceof ApiError && e.status === 401) {
      if (locked.value) error.value = e.message
      logout()
    } else error.value = String(e)
  }
}
function updateDogs(profiles: Profile[]) {
  if (!user.value?.manager) return
  user.value.dogs = profiles
  if (!profiles.some((d) => d.id === dog.value)) void choose("main")
}
function showDog(id: string) {
  go("Übersicht")
  void choose(id)
}
async function refreshManagerProfiles() {
  const account = user.value
  if (!account?.manager) return
  try {
    const me = await api<User>("profiles")
    if (user.value === account) account.dogs = me.dogs
  } catch (e) {
    error.value = String(e)
  }
}
async function complete(page: string) {
  await init()
  if (user.value && !user.value.onboarding) go(page)
}
async function choose(id: string) {
  dog.value = id
  if (user.value?.guest) {
    const active = user.value.dogs.find((d) => d.id === id)
    user.value.editor = !!active?.editor
    user.value.access = active?.access ?? "stats"
    if (!nav.value.includes(page.value)) go("Übersicht")
  }
  clear()
  events.value = []
  stats.value = undefined
  close()
  await refresh()
}
async function refresh() {
  if (!dog.value) return
  const n = ++seq
  try {
    const res = await api<{
      events: EventItem[]
      stats: Stats
      rights?: Pick<User, "editor" | "access" | "dog_limit">
    }>("dogs/" + dog.value + "/data?revision=" + encodeURIComponent(stats.value?.revision || ""))
    if (n !== seq) return
    if (res.events) events.value = res.events
    if (user.value?.guest && res.rights) {
      const me = user.value
      if ((me.editor && !res.rights.editor) || me.access !== res.rights.access) close()
      Object.assign(me, res.rights)
      const active = me.dogs.find((d) => d.id === dog.value)
      if (active) Object.assign(active, { editor: me.editor, access: me.access })
      if (!nav.value.includes(page.value)) go("Übersicht")
    }
    stats.value = res.stats
    now.value = new Date(res.stats.server_time)
    error.value = ""
  } catch (e) {
    if (n !== seq) return
    if (e instanceof ApiError && e.status === 404 && dog.value !== "main") {
      const previous = dog.value
      close()
      stats.value = undefined
      events.value = []
      dog.value = ""
      try {
        const me = await api<User>("profiles")
        if (n !== seq) return
        user.value = me
        const next = me.dogs.find((d) => d.id !== previous)
        if (next) return choose(next.id)
        if (me.guest) logout()
      } catch (failure) {
        if (n !== seq) return
        if (user.value?.guest) logout()
        error.value = String(failure)
        return
      }
    }
    if (e instanceof ApiError && [401, 403].includes(e.status) && user.value?.guest) logout()
    error.value = String(e)
  }
}
async function save(method: string, id = "", data?: object) {
  if (saving.value) return
  saving.value = true
  error.value = ""
  notice.value = ""
  try {
    await api("dogs/" + dog.value + "/events" + (id ? "/" + id : ""), method, data)
    close()
    await refresh()
    notice.value = method === "DELETE" ? t("Eintrag gelöscht.") : t("Eintrag gespeichert.")
  } catch (e) {
    error.value = String(e)
  } finally {
    saving.value = false
  }
}
function close() {
  if (dialog.value?.open) error.value = ""
  dialog.value?.close()
  adding.value = false
  selected.value = undefined
}
async function open(item?: Selection, mode: "view" | "edit" | "remove" = "view") {
  action.value = mode
  error.value = ""
  selected.value = item
  adding.value = !item
  await nextTick()
  dialog.value?.showModal()
}
function detail(id: string, mode: "view" | "edit" | "remove" = "view") {
  const e = rows.value.find((x) => x.id === id)
  if (!e) return
  const { latitude, longitude, occurred_at: occurredAt } = e
  open({ id, count: 1, lastOccurredAt: occurredAt, events: [{ id, latitude, longitude, occurredAt }] }, mode)
}
function focusGroup(id: string) {
  const g = groups.value.find((g) => g.id === id)
  if (g) open(g)
}
onMounted(() => {
  init()
  timer = window.setInterval(() => {
    if (!dialog.value?.open && !document.hidden) refresh()
  }, 20000)
})
onUnmounted(() => clearInterval(timer))
watch(radius, (n) => localStorage.setItem("poop-os.radius", String(n)))
watch(page, () => (notice.value = ""))
</script>
<template>
  <div class="shell">
    <header class="mast">
      <button class="brand" @click="go('Übersicht')" :aria-label="t('Poop OS Übersicht')">
        <img :src="mark" alt="" /><span>POOP<i>/</i>OS</span>
      </button>
      <nav v-if="user && !user.onboarding">
        <button
          v-for="tab in nav"
          :key="tab"
          :aria-current="page === tab ? 'page' : undefined"
          @click="go(tab)"
        >
          {{ t(tab) }}
        </button>
      </nav>
      <div class="profile-tools">
        <ProfilePicker
          v-if="user && !user.onboarding"
          :dogs="user.dogs"
          :manager="user.manager"
          :selected="dog"
          @select="choose"
          @manage="go('Hunde')"
        />
        <label class="locale-picker">
          <span aria-hidden="true">{{ language.toUpperCase() }}</span>
          <svg width="11" height="11" viewBox="0 0 16 16" aria-hidden="true">
            <path
              d="m3.5 6 4.5 4.5L12.5 6"
              fill="none"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
          <select
            class="language"
            :value="language"
            :aria-label="t('Sprache')"
            @change="setLanguage(($event.target as HTMLSelectElement).value as Language)"
          >
            <option value="de" lang="de">Deutsch</option>
            <option value="en" lang="en">English</option>
          </select>
        </label>
      </div>
    </header>
    <p v-if="notice" role="status" class="notice">
      {{ notice }} <button class="link" @click="notice = ''">{{ t("Schließen") }}</button>
    </p>
    <p v-if="error && !adding && !selected" role="alert" class="warn">
      {{ error }} <button @click="dog ? refresh() : init()">{{ t("Erneut versuchen") }}</button>
    </p>
    <form v-if="locked" class="login" @submit.prevent="init()">
      <small>{{ t("01 // Gastzugang") }}</small>
      <h1>{{ t("Willkommen") }}<i>/</i></h1>
      <p>
        {{ t("Gib deinen persönlichen Zugangsschlüssel ein. Der Zugang gilt bis zum Neuladen der Seite.") }}
      </p>
      <input
        :aria-label="t('Zugangsschlüssel')"
        type="password"
        autocomplete="off"
        required
        v-model="token"
        :placeholder="t('Zugangsschlüssel')"
      /><button class="primary">{{ t("Anmelden ↗") }}</button>
      <a class="link" href="./api-docs" target="_blank" rel="noopener noreferrer">{{
        t("API-Dokumentation öffnen ↗")
      }}</a>
    </form>
    <Onboarding v-else-if="user?.onboarding" :user="user" @complete="complete" @retry="init()" />
    <p v-else-if="!stats && !error" class="muted">{{ t("Daten werden geladen …") }}</p>
    <main v-else-if="user && stats">
      <template v-if="page === 'Übersicht'">
        <section class="hero">
          <div>
            <small class="status"
              ><i>01</i> // {{ user.guest ? t("Gastzugang") : "Poop Map" }} &nbsp; · &nbsp;
              {{ new Date(today).toLocaleDateString(locale, { timeZone: "UTC", dateStyle: "medium" }) }}
              &nbsp; {{ clock.hour }}:{{ clock.minute }}</small
            >
            <h1 :class="{ long: name.length > 7 }">{{ name }}<i>/</i></h1>
            <div v-if="full" class="last">
              <div>
                <small>{{ t("Letztes Geschäft") }}</small>
                <h2>
                  {{
                    stats.last_poop
                      ? formatRelative(stats.last_poop.occurred_at, now)
                      : t("Noch kein Eintrag")
                  }}
                </h2>
                <small v-if="stats.last_poop">{{
                  formatAbsolute(stats.last_poop.occurred_at, now, zone)
                }}</small>
              </div>
              <button v-if="user.editor" class="primary" @click="open()">{{ t("+ Eintrag") }}</button>
            </div>
          </div>
          <button v-if="full" class="scope" @click="go('Karte')" :aria-label="t('Karte öffnen')">
            <Radar :points="locatedPoints(events)" />
            <small>{{ t("Karte öffnen") }} ↗</small>
          </button>
        </section>
        <section class="strip">
          <component
            :is="full ? 'button' : 'div'"
            v-bind="full ? { type: 'button' } : {}"
            v-for="pair in [
              ['Heute', stats.count_today],
              ['7 Tage', stats.count_7d],
              ['30 Tage', stats.count_30d],
              ['Gesamt', stats.count_total],
            ]"
            :key="pair[0]"
            @click="full && showCount(String(pair[0]))"
          >
            <small>{{ t(String(pair[0])) }} {{ full ? "→" : "" }}</small
            ><strong>{{ pad(Number(pair[1])) }}</strong>
          </component>
        </section>
      </template>
      <template v-else-if="page !== 'Hunde'">
        <div class="pageTitle">
          <div>
            <small>{{ pad(nav.indexOf(page) + 1) }} // {{ name }}</small>
            <h1>{{ t(page) }}<i>/</i></h1>
          </div>
          <button v-if="user.editor && ['Journal', 'Karte'].includes(page)" class="primary" @click="open()">
            {{ t("+ Eintrag") }}
          </button>
        </div>
      </template>
      <template v-if="full && ['Übersicht', 'Karte', 'Journal', 'Statistik'].includes(page)">
        <div class="tools" v-if="page !== 'Übersicht'">
          <div class="segments">
            <button
              v-for="r in ['Alle', '7 Tage', '30 Tage', 'Zeitraum']"
              :key="r"
              :aria-pressed="range === r"
              @click="range = r"
            >
              {{ t(r) }}
            </button>
          </div>
          <template v-if="range === 'Zeitraum'"
            ><input :aria-label="t('Von')" v-model="from" type="date" :max="until || today" /><input
              :aria-label="t('Bis')"
              v-model="until"
              type="date"
              :min="from"
              :max="today"
          /></template>
          <select v-model="weekday" :aria-label="t('Wochentag')">
            <option :value="-1">{{ t("Alle Tage") }}</option>
            <option v-for="(w, i) in week" :key="w" :value="i">{{ w }}</option>
          </select>
          <select v-model="hour" :aria-label="t('Tageszeit')">
            <option :value="-1">{{ t("Alle Uhrzeiten") }}</option>
            <option v-for="i in 8" :key="i" :value="i - 1">
              {{ pad((i - 1) * 3) }}–{{ pad(i * 3) }} {{ t("Uhr") }}
            </option>
          </select>
          <select v-model="source" :aria-label="t('Quelle')">
            <option value="">{{ t("Alle Quellen") }}</option>
            <option value="manual">{{ t("Manuell") }}</option>
            <option value="ios_shortcut">iPhone</option>
          </select>
          <button
            v-if="range !== 'Alle' || weekday !== -1 || hour !== -1 || source || search || onlyUnplaced"
            class="link"
            @click="clear"
          >
            {{ t("Zurücksetzen") }}
          </button>
          <small v-if="page !== 'Journal'">{{ rows.length }} {{ t("Treffer") }}</small>
        </div>
        <Journal
          v-model="search"
          v-model:only-unplaced="onlyUnplaced"
          :unplaced="unplaced"
          v-if="page === 'Journal' && events.length"
          :key="JSON.stringify([dog, range, from, until, weekday, hour, source])"
          :dog="dog"
          :name="name"
          :rows="onlyUnplaced ? rows.filter((e) => e.latitude === null) : rows"
          :writable="writable"
          :zone="zone"
          :now="now"
          :manager="user.manager"
          @edit="detail($event, 'edit')"
          @remove="detail($event, 'remove')"
        />
        <template v-else-if="!events.length"
          ><p v-if="page !== 'Übersicht'" class="muted">{{ t("Noch kein Eintrag") }}</p></template
        >
        <p v-else-if="!rows.length" class="muted">{{ t("Keine Einträge für diese Auswahl.") }}</p>
        <template v-else>
          <section v-if="page === 'Übersicht'" class="journal">
            <div class="line">
              <small>{{ t("Letzte Einträge") }}</small>
              <button class="link" @click="go('Journal')">
                {{ user.editor ? t("Einträge verwalten") : t("Journal") }} →
              </button>
            </div>
            <button v-if="unplaced" class="location-rows" @click="showUnplaced">
              <NoPlace>{{ t("{n} ohne Ort", { n: unplaced }) }}</NoPlace>
              <span>{{ t("Im Journal anzeigen") }} →</span>
            </button>
            <button v-for="e in rows.slice(0, 5)" :key="e.id" class="log" @click="detail(e.id)">
              <strong
                >{{ formatAbsolute(e.occurred_at, now, zone) }}
                <NoPlace v-if="e.latitude === null" />
              </strong>
              <small>{{ e.source === "manual" ? t("Manuell") : "iPhone" }}</small>
              <span>{{ t("Details") }} →</span>
            </button>
            <div class="line">
              <small>{{ t("Statistik") }}</small><button class="link" @click="go('Statistik')">
                {{ t("Alle Statistiken ↗") }}
              </button>
            </div>
          </section>
          <section v-if="page === 'Übersicht' || page === 'Statistik'" class="grid2">
            <article>
              <div class="line">
                <small>{{ t("01 // Tagesrhythmus") }}</small><small>{{ t("Uhrzeit") }}</small>
              </div>
              <h2>{{ pad(a.peak) }}–{{ pad((a.peak + 3) % 24) }} {{ t("Uhr") }}</h2>
              <p>
                {{ a.peakCount }} {{ t("von") }} {{ rows.length }}
                {{ t("Einträgen im stärksten 3-Stunden-Fenster") }}
              </p>
              <Bars :values="a.hours" :labels="labels" :unit="language === 'de' ? ' Uhr' : ':00'" />
            </article>
            <article>
              <div class="line">
                <small>{{ t("02 // Wochentage") }}</small><small>{{ t("Anzahl") }}</small>
              </div>
              <h2>{{ a.days.size }} {{ t("Tage") }}</h2>
              <p>{{ t("mit Eintrag in einer Spanne von") }} {{ a.span }} {{ t("Tagen") }}</p>
              <Bars :values="a.weekdays" :labels="week" />
            </article>
            <template v-if="page === 'Statistik'">
              <article>
                <small>{{ t("03 // Abstände in der Auswahl") }}</small>
                <h2>{{ duration(a.quantiles[1]) }}</h2>
                <p>{{ t("Median aus") }} {{ a.gaps.length }} {{ t("Abständen") }}</p>
                <div
                  class="metric"
                  v-for="(label, i) in ['Unteres Viertel', 'Median', 'Oberes Viertel']"
                  :key="label"
                >
                  <span>{{ t(label) }}</span><b>{{ duration(a.quantiles[i]) }}</b>
                </div>
                <details v-if="a.close.length">
                  <summary>{{ a.close.length }} {{ t("Abstände bis 30 Minuten") }}</summary>
                  <button class="log" v-for="e in a.close" :key="e.id" @click="detail(e.id)">
                    {{ formatAbsolute(e.occurred_at, now, zone) }} ↗
                  </button>
                </details>
              </article>
              <article>
                <small>{{ t("04 // Tageszeit × Wochentag") }}</small>
                <h2>{{ t("Aktivität") }}</h2>
                <div class="heat">
                  <span></span><small v-for="i in 8" :key="i">{{ pad((i - 1) * 3) }}</small>
                  <template v-for="(row, i) in a.matrix" :key="i"
                    ><small>{{ week[i] }}</small
                    ><button
                      v-for="(n, j) in row"
                      :key="j"
                      :style="{
                        background: 'rgba(0,230,118,' + (n / Math.max(1, ...a.matrix.flat())) * 0.46 + ')',
                      }"
                      :aria-label="week[i] + ' ' + j * 3 + (language === 'de' ? ' Uhr, ' : ':00, ') + n"
                      @click="filterSlot(i, j)"
                    >
                      {{ n || "·" }}
                    </button></template
                  >
                </div>
                <p>{{ t("Je 3 Stunden · Zelle öffnet das Journal") }}</p>
              </article>
              <article>
                <small>{{ t("05 // Kalendertage") }}</small>
                <h2>{{ a.bestRun }} {{ t("in Folge") }}</h2>
                <p>
                  {{ a.span - a.days.size }} {{ t("Tage ohne Eintrag zwischen erstem und letztem Treffer") }}
                </p>
                <div class="calendar">
                  <button
                    v-for="date in calendar"
                    :key="date"
                    :title="date"
                    :aria-label="date + ' ' + (a.days.get(date) || 0)"
                    :style="{
                      background: 'rgba(0,230,118,' + Math.min(0.6, (a.days.get(date) || 0) * 0.13) + ')',
                    }"
                    @click="day(date)"
                  >
                    <small>{{ date.slice(8) }}.{{ date.slice(5, 7) }}</small
                    >{{ a.days.get(date) || "–" }}
                  </button>
                </div>
                <p v-if="a.span > 366">{{ t("Erste 366 Tage · Zeitraum eingrenzen") }}</p>
              </article>
              <article>
                <small>{{ t("06 // Lieblingsorte") }}</small>
                <h2>{{ groups.length ? groups.length + " " + t("Orte") : t("Keine Standorte") }}</h2>
                <label v-if="groups.length"
                  >{{ t("Gruppierung bis") }} {{ radius }} m
                  <input type="range" min="1" max="200" v-model.number="radius"
                /></label>
                <button class="log" v-for="(g, i) in groups.slice(0, 5)" :key="g.id" @click="open(g)">
                  <small>{{ pad(i + 1) }}</small>{{ g.count }} {{ t("Einträge ·") }}
                  {{ new Set(g.events.map((e) => dayKey(new Date(e.occurredAt), zone))).size }}
                  {{ t("Tage ↗") }}
                </button>
                <button v-if="unplaced" class="location-rows" @click="showUnplaced">
                  <NoPlace>{{ t("{n} ohne Ort", { n: unplaced }) }}</NoPlace>
                  <span>{{ t("Journal") }} →</span>
                </button>
                <p v-if="points.length && rows.every((e) => !e.accuracy_m)">
                  {{ t("GPS-Genauigkeit unbekannt. Die Gruppierung ist eine Näherung.") }}
                </p>
              </article>
              <article>
                <small>{{ t("07 // Monatsvergleich") }}</small>
                <div v-for="[m, n] in a.months" class="metric" :key="m">
                  <span>{{ m }}</span><meter min="0" :max="Math.max(...a.months.values())" :value="n" /><b>{{
                    n
                  }}</b>
                </div>
              </article>
              <article>
                <small>{{ t("08 // Erfassung") }}</small>
                <h2>
                  {{
                    (rows.length / a.days.size).toLocaleString(locale, {
                      minimumFractionDigits: 2,
                      maximumFractionDigits: 2,
                    })
                  }}
                </h2>
                <p>{{ t("Einträge pro dokumentiertem Tag") }}</p>
                <div class="metric">
                  iPhone<b>{{ rows.filter((e) => e.source === "ios_shortcut").length }}</b>
                </div>
                <div class="metric">
                  {{ t("Manuell") }}<b>{{ rows.filter((e) => e.source === "manual").length }}</b>
                </div>
              </article>
            </template>
          </section>
          <div v-if="page === 'Karte'">
            <article v-if="!points.length" class="map-empty">
              <NoPlace>{{ t("{n} ohne Ort", { n: unplaced }) }}</NoPlace>
              <h2>{{ t("Keine Standorte") }}</h2>
              <p>
                {{
                  t("Für diese Einträge wurde kein Ort gespeichert. Sie zählen weiterhin in der Statistik.")
                }}
              </p>
              <button class="action" @click="showUnplaced">{{ t("Im Journal anzeigen") }} →</button>
            </article>
            <template v-else>
              <div class="line">
                <label
                  >{{ t("Orte bündeln ·") }} {{ radius }} m
                  <input type="range" min="1" max="200" v-model.number="radius" /></label
                ><small
                  >{{ groups.length }} {{ t("Orte")
                  }}<template v-if="unplaced"> · {{ t("{n} ohne Ort", { n: unplaced }) }}</template></small
                >
              </div>
              <div class="mapBox">
                <MapView :key="language" :points="points" :radius="radius" dark @select="focusGroup" />
              </div>
            </template>
          </div>
        </template>
      </template>
      <DogManager
        v-if="page === 'Hunde' && user.manager"
        :selected="dog"
        :zone="zone"
        :now="now"
        @changed="updateDogs"
        @open="showDog"
      />
      <Settings
        @manage="go('Hunde')"
        :key="dog"
        v-if="page === 'System'"
        :user="user"
        :dog="dog"
        @logout="logout"
        @reload="init"
        @refresh-friends="refreshManagerProfiles"
      />
      <SyncPanel v-if="page === 'Sync' && user.manager" :dog="dog" :key="dog" :dogs="user.dogs" />
    </main>
    <footer>
      <small>POOP<i>/</i>OS &nbsp; // &nbsp; v0.14.0</small
      ><a class="source" :href="sourceURL" target="_blank" rel="noopener noreferrer"
        ><small>{{ t("Quellcode") }} ↗</small></a
      ><a class="source" href="./third-party.txt" target="_blank" rel="noopener noreferrer"
        ><small>{{ t("Lizenzen") }} ↗</small></a
      ><small><span style="text-transform: none">g.utze.it</span> &nbsp; · &nbsp; Hamburg, DE</small>
    </footer>
    <dialog ref="dialog" @cancel.prevent="!saving && close()" :aria-label="t('Eintrag') + ' · ' + name">
      <p class="warn" v-if="error" role="alert">{{ error }}</p>
      <AddSheet
        v-if="adding"
        :busy="saving"
        :dog-name="name"
        :time-zone="zone"
        dark
        @close="!saving && close()"
        @save="save('POST', '', { ...$event, source: 'manual' })"
      />
      <EventSheet
        v-if="selected"
        :dog-name="name"
        :mode="action"
        :busy="saving"
        :cluster="selected"
        :editable="writable"
        :now="now"
        :time-zone="zone"
        @close="!saving && close()"
        @save="save('PATCH', $event.id, $event.changes)"
        @remove="save('DELETE', $event)"
      />
    </dialog>
  </div>
</template>
