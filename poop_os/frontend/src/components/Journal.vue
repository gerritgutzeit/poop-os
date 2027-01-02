<script setup lang="ts">
import { computed, ref, watch, onUnmounted } from "vue"
import NoPlace from "./NoPlace.vue"
import { t } from "../i18n"
import { formatAbsolute, dayKey } from "../geo/time"
import type { EventItem } from "../types"

const props = defineProps<{
  rows: EventItem[]
  unplaced: number
  dog: string
  name: string
  manager: boolean
  writable: Set<string>
  zone: string
  now: Date
}>()
defineEmits<{ edit: [id: string]; remove: [id: string] }>()
const onlyUnplaced = defineModel<boolean>("onlyUnplaced", { required: true })
const query = defineModel<string>({ required: true })
const ascending = ref(false),
  page = ref(1),
  opened = ref(""),
  chosen = ref<string[]>([])
// Keep the expanded row aligned with the columns present at this width.
function showColumn(query: string) {
  const media = window.matchMedia(query)
  const visible = ref(media.matches)
  const update = () => {
    visible.value = media.matches
  }
  media.addEventListener("change", update)
  onUnmounted(() => media.removeEventListener("change", update))
  return visible
}
const showSource = showColumn("(min-width: 661px)")
const showAccuracy = showColumn("(min-width: 851px)")
const columns = computed(
  () => 2 + Number(props.manager) + Number(showSource.value) + Number(showAccuracy.value),
)
const size = 10
const label = (e: EventItem) => formatAbsolute(e.occurred_at, props.now, props.zone)
const origin = (e: EventItem) => (e.source === "manual" ? t("Manuell") : "iPhone")
const filtered = computed(() => {
  const term = query.value.trim().toLowerCase()
  const result = term
    ? props.rows.filter((e) =>
        [
          label(e),
          dayKey(new Date(e.occurred_at), props.zone),
          dayKey(new Date(e.occurred_at), props.zone).split("-").reverse().join("."),
          e.id,
          origin(e),
          e.latitude === null ? t("Ort unbekannt") : "",
        ].some((s) => s.toLowerCase().includes(term)),
      )
    : props.rows
  return ascending.value ? [...result].reverse() : result
})
const total = computed(() => Math.max(1, Math.ceil(filtered.value.length / size)))
const visible = computed(() => filtered.value.slice((page.value - 1) * size, page.value * size))
const selected = computed(() => visible.value.filter((e) => chosen.value.includes(e.id)))
const all = computed(() => !!visible.value.length && selected.value.length === visible.value.length)
function sortTime() {
  ascending.value = !ascending
  page.value = 1
}
function reset() {
  chosen.value = []
  opened.value = ""
}
watch([query, onlyUnplaced], () => {
  page.value = 1
  reset()
})
watch(page, reset)
watch(() => visible.value.map((e) => e.id).join(","), reset)
watch(total, (n) => (page.value = Math.min(n, page.value)))
function download() {
  if (!props.manager || !selected.value.length) return
  const url = URL.createObjectURL(
    new Blob([JSON.stringify({ dog: props.dog, events: selected.value }, null, 2)], {
      type: "application/json",
    }),
  )
  const a = document.createElement("a")
  a.href = url
  a.download = "poop-os-" + props.dog + "-selection.json"
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
</script>
<template>
  <section class="records" :aria-label="t('Journal')">
    <div class="recordTools">
      <input
        type="search"
        v-model="query"
        :placeholder="t('Datum, Uhrzeit, Quelle oder ID')"
        :aria-label="t('Journal durchsuchen')"
      />
      <button
        v-if="unplaced || onlyUnplaced"
        class="location-filter"
        :aria-pressed="onlyUnplaced"
        @click="onlyUnplaced = !onlyUnplaced"
      >
        <NoPlace>{{ t("{n} ohne Ort", { n: unplaced }) }}</NoPlace>
        <span v-if="onlyUnplaced" aria-hidden="true">×</span>
      </button>
      <span role="status">{{ filtered.length }} {{ t("Treffer") }} · {{ zone }}</span>
      <button class="link" v-if="query" @click="query = ''">{{ t("Suche löschen") }}</button>
    </div>
    <div class="batch" v-if="manager && selected.length">
      <span
        >{{ selected.length }} {{ t("auf dieser Seite ausgewählt") }}
        <template v-if="selected.some((e) => e.latitude !== null)">
          · {{ t("Export mit genauen Standorten") }}</template
        ></span
      >
      <button class="action" @click="download">{{ t("Auswahl als JSON ↓") }}</button>
      <button class="link" @click="reset">{{ t("Auswahl aufheben") }}</button>
    </div>
    <p class="muted" v-if="!filtered.length">{{ t("Keine Einträge für diese Auswahl.") }}</p>
    <table v-else>
      <caption class="sr-only">
        {{
          t("Journal")
        }}
        ·
        {{
          name
        }}
      </caption>
      <thead>
        <tr>
          <th v-if="manager" scope="col" class="check">
            <label
              ><input
                type="checkbox"
                :aria-label="t('Diese Seite auswählen')"
                :checked="all"
                :indeterminate="!!selected.length && !all"
                @change="chosen = all ? [] : visible.map((e) => e.id)"
            /></label>
          </th>
          <th scope="col" :aria-sort="ascending ? 'ascending' : 'descending'">
            <button @click="sortTime">
              {{ t("Zeitpunkt") }} <i>{{ ascending ? "↑" : "↓" }}</i>
            </button>
          </th>
          <th scope="col" v-if="showSource" class="origin">{{ t("Quelle") }}</th>
          <th scope="col" v-if="showAccuracy" class="accuracy">{{ t("GPS-Genauigkeit") }}</th>
          <th scope="col" class="operations">{{ t("Aktionen") }}</th>
        </tr>
      </thead>
      <tbody v-for="e in visible" :key="e.id" :class="{ marked: chosen.includes(e.id) }">
        <tr>
          <td v-if="manager" class="check">
            <label
              ><input
                type="checkbox"
                v-model="chosen"
                :value="e.id"
                :aria-label="t('Auswählen') + ' · ' + label(e)"
            /></label>
          </td>
          <th scope="row">
            <button
              class="stamp"
              :aria-expanded="opened === e.id"
              @click="opened = opened === e.id ? '' : e.id"
            >
              <span aria-hidden="true">{{ opened === e.id ? "−" : "+" }}</span><span
                >{{ label(e) }}<small>{{ origin(e) }}</small
                ><NoPlace v-if="e.latitude === null" class="unknown"
              /></span>
            </button>
          </th>
          <td v-if="showSource" class="origin">{{ origin(e) }}</td>
          <td v-if="showAccuracy" class="accuracy">
            {{ e.accuracy_m == null ? "—" : "± " + Math.round(e.accuracy_m) + " m" }}
          </td>
          <td class="operations">
            <template v-if="writable.has(e.id)">
              <button :aria-label="t('Bearbeiten') + ' · ' + label(e)" @click="$emit('edit', e.id)">
                {{ t("Bearbeiten") }}
              </button>
              <button
                class="discard"
                :aria-label="t('Löschen') + ' · ' + label(e)"
                @click="$emit('remove', e.id)"
              >
                <svg
                  viewBox="0 0 24 24"
                  width="17"
                  height="17"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.7"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  aria-hidden="true"
                >
                  <path d="M3 6h18M9 6V3h6v3m-10 0 1 15h12l1-15M10 10v7m4-7v7" />
                </svg>
              </button>
            </template>
            <small v-else>{{ t("Nur lesen") }}</small>
          </td>
        </tr>
        <tr v-if="opened === e.id">
          <td class="expanded" :colspan="columns">
            <dl>
              <div>
                <dt>{{ t("Standort") }}</dt>
                <dd v-if="e.latitude !== null && e.longitude !== null">
                  {{ e.latitude.toFixed(5) }}, {{ e.longitude.toFixed(5) }}
                </dd>
                <dd v-else>{{ t("Ort unbekannt") }}</dd>
              </div>
              <div>
                <dt>{{ t("GPS-Genauigkeit") }}</dt>
                <dd>{{ e.accuracy_m == null ? "—" : e.accuracy_m + " m" }}</dd>
              </div>
              <div>
                <dt>{{ t("Zuletzt geändert") }}</dt>
                <dd>{{ formatAbsolute(e.updated_at, now, zone) }}</dd>
              </div>
              <div>
                <dt>ID</dt>
                <dd>{{ e.id }}</dd>
              </div>
            </dl>
          </td>
        </tr>
      </tbody>
    </table>
    <div class="pager" v-if="total > 1">
      <span role="status">{{ t("Seite") }} {{ page }} / {{ total }}</span>
      <button :disabled="page === 1" @click="page = 1" :aria-label="t('Erste Seite')">«</button>
      <button :disabled="page === 1" @click="page--">{{ t("Zurück") }}</button>
      <button :disabled="page === total" @click="page++">{{ t("Weiter") }}</button>
      <button :disabled="page === total" @click="page = total" :aria-label="t('Letzte Seite')">»</button>
    </div>
  </section>
</template>
<style scoped>
.records {
  border: 1px solid var(--line);
  border-radius: 12px;
  background: #14181c;
  overflow: hidden;
  margin-bottom: 36px;
}
.recordTools,
.batch,
.pager {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
  padding: 16px 22px;
}
.recordTools input[type="search"] {
  width: min(330px, 100%);
  background: var(--bg);
}
.recordTools > span,
.pager span,
dt,
thead {
  font: 12px/1.5 var(--mono);
  color: var(--muted);
}
.recordTools > span {
  margin-left: auto;
}
.batch {
  background: #193329;
}
.batch span {
  margin-right: auto;
}
.muted {
  padding: 18px;
}
table {
  width: 100%;
  text-align: left;
  table-layout: fixed;
  font-size: 15px;
}
tr,
.pager {
  border-top: 1px solid var(--line);
}
thead,
.expanded {
  background: var(--tile);
}
th {
  font-weight: 500;
}
thead th {
  text-transform: uppercase;
}
thead button {
  text-transform: inherit;
}
td,
th {
  padding: 4px 10px;
}
tr > :first-child:not(.check) {
  padding-left: 22px;
}
.check {
  width: 62px;
  padding: 0;
}
.check label,
button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 44px;
  min-width: 44px;
}
.check label {
  width: 100%;
  cursor: pointer;
}
.check input {
  margin: 0;
}
.stamp {
  text-align: left;
  justify-content: flex-start;
  gap: 12px;
  font-weight: 620;
  min-height: 52px;
}
.stamp > span:first-child {
  color: var(--mint);
  font: 20px var(--mono);
}
.stamp small {
  display: block;
}
.stamp .unknown {
  display: flex;
  font-size: 12px;
  margin-top: 3px;
}
.location-filter {
  gap: 8px;
  padding: 0 12px;
  border-radius: 8px;
  border: 1px solid var(--line);
}
.location-filter[aria-pressed="true"] {
  background: #193329;
  border-color: var(--mint);
  color: var(--mint);
}
.origin,
.accuracy {
  width: 18%;
  color: #bec6ca;
}
.operations {
  text-align: right;
  width: 200px;
  padding-right: 20px;
}
.operations button {
  vertical-align: middle;
  font-weight: 550;
  font-size: 14px;
}
.discard {
  color: #ffa6a1;
  margin-left: 10px;
}
.marked {
  background: #142c24;
}
dl {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  padding: 14px 0;
}
dd {
  overflow-wrap: anywhere;
}
.pager span {
  margin-right: auto;
}
.pager button {
  border: 1px solid var(--line);
  border-radius: 7px;
  padding: 5px 12px;
}
@media (hover: hover) and (pointer: fine) {
  button:enabled:hover {
    color: var(--mint);
  }
  .discard:hover {
    background: #512623;
    border-radius: 6px;
    color: #ffd2cc !important;
  }
}
@media (max-width: 850px) {
  dl {
    grid-template-columns: 1fr 1fr;
  }
}
@media (max-width: 660px) {
  .check {
    width: 40px;
  }
  .stamp {
    gap: 5px;
    font-size: 14px;
    line-height: 1.35;
  }
  .operations {
    width: 116px;
    padding-right: 2px;
  }
  .operations button {
    font-size: 13px;
  }
  .discard {
    margin: 0;
  }
  td,
  th {
    padding: 6px 0;
  }
  .recordTools,
  .pager,
  .batch {
    padding: 12px;
    gap: 6px;
  }
  .recordTools input[type="search"] {
    width: 100%;
    font-size: 16px;
  }
  .recordTools > span {
    margin: 0 auto 0 0;
  }
  .pager button {
    padding: 4px 7px;
    min-width: 34px;
  }
  .pager span {
    font-size: 11px;
  }
  thead {
    font-size: 10px;
  }
  thead .operations {
    padding-right: 10px;
  }
}
</style>
