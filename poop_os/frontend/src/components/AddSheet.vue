<script setup lang="ts">
import { mapsEnabled } from "../maps"
import MapPermission from "./MapPermission.vue"
import { t, mapLocale } from "../i18n"
import maplibregl from "maplibre-gl"
import { watch, onUnmounted, ref } from "vue"
import { nowWall, wallTimeToUtc } from "../geo/time"

const props = defineProps<{ timeZone: string; dark: boolean }>()
const emit = defineEmits<{
  close: []
  save: [
    payload: {
      id: string
      latitude: number | null
      longitude: number | null
      accuracy_m: number | null
      occurred_at: string
    },
  ]
}>()

const draftId = ref(
  crypto.randomUUID?.() ??
    Array.from(
      crypto.getRandomValues(new Uint8Array(16)),
      (b, i) =>
        ([4, 6, 8, 10].includes(i) ? "-" : "") +
        (i === 6 ? (b & 15) | 64 : i === 8 ? (b & 63) | 128 : b).toString(16).padStart(2, "0"),
    ).join(""),
)
const when = ref(nowWall(props.timeZone))
const position = ref<{ latitude: number; longitude: number; accuracy: number | null } | null>(null)
const geoMessage = ref("")
const saving = ref(false)
const root = ref<HTMLElement | null>(null)
let map: maplibregl.Map | null = null

function setMarker() {
  if (!map || !position.value) return
  const data = {
    type: "Feature" as const,
    geometry: {
      type: "Point" as const,
      coordinates: [position.value.longitude, position.value.latitude],
    },
    properties: {},
  }
  const source = map.getSource("pick") as maplibregl.GeoJSONSource | undefined
  if (source) source.setData(data)
}

function locate() {
  geoMessage.value = ""
  if (!navigator.geolocation) {
    geoMessage.value = t("Standort nicht verfügbar. Bitte einen Punkt auf der Karte setzen.")
    return
  }
  navigator.geolocation.getCurrentPosition(
    (result) => {
      position.value = {
        latitude: result.coords.latitude,
        longitude: result.coords.longitude,
        accuracy: Number.isFinite(result.coords.accuracy) ? result.coords.accuracy : null,
      }
      map?.easeTo({ center: [result.coords.longitude, result.coords.latitude], zoom: 16 })
      setMarker()
    },
    () => {
      geoMessage.value = t("Standort nicht verfügbar. Bitte einen Punkt auf der Karte setzen.")
    },
    { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 },
  )
}

async function save() {
  if (saving.value) return
  saving.value = true
  try {
    emit("save", {
      id: draftId.value,
      latitude: position.value?.latitude ?? null,
      longitude: position.value?.longitude ?? null,
      accuracy_m: position.value?.accuracy ?? null,
      occurred_at: wallTimeToUtc(when.value, props.timeZone).toISOString(),
    })
  } finally {
    saving.value = false
  }
}

watch(root, () => {
  if (!root.value) return
  map = new maplibregl.Map({
    container: root.value,
    locale: mapLocale(),
    style: props.dark
      ? "https://tiles.openfreemap.org/styles/dark"
      : "https://tiles.openfreemap.org/styles/liberty",
    center: [13.4, 52.5],
    zoom: 10,
    attributionControl: { compact: true },
  })
  map.on("load", () => {
    if (!map) return
    map.addSource("pick", {
      type: "geojson",
      data: { type: "FeatureCollection", features: [] },
    })
    map.addLayer({
      id: "pick",
      type: "circle",
      source: "pick",
      paint: {
        "circle-radius": 8,
        "circle-color": "#00e676",
        "circle-stroke-width": 2,
        "circle-stroke-color": "#fafaf9",
      },
    })
    setMarker()
  })
  map.on("click", (event) => {
    position.value = { latitude: event.lngLat.lat, longitude: event.lngLat.lng, accuracy: null }
    setMarker()
  })
})
onUnmounted(() => map?.remove())
</script>

<template>
  <div
    class="fixed inset-0 z-30 flex items-end justify-center bg-stone-950/40 p-0 sm:items-center sm:p-6"
    @click.self="emit('close')"
  >
    <section
      class="flex max-h-[92vh] w-full max-w-xl flex-col overflow-hidden rounded-t-3xl bg-white shadow-xl dark:bg-stone-900 sm:rounded-3xl"
    >
      <header class="flex items-center justify-between px-5 py-4">
        <h2 class="text-lg font-semibold">{{ t("Geschäft eintragen") }}</h2>
        <button type="button" class="text-sm text-stone-500" @click="emit('close')">
          {{ t("Schließen") }}
        </button>
      </header>
      <div class="relative h-64 shrink-0">
        <MapPermission v-if="!mapsEnabled" />
        <div v-else ref="root" class="map-canvas"></div>
      </div>
      <div class="space-y-4 overflow-auto px-5 py-4">
        <button
          type="button"
          class="rounded-full border border-stone-300 px-4 py-2 text-sm dark:border-stone-700"
          @click="locate"
        >
          {{ t("Aktuellen Standort verwenden") }}
        </button>
        <p v-if="geoMessage" class="text-sm text-amber-700 dark:text-amber-300">{{ geoMessage }}</p>
        <p v-else-if="position" class="text-sm text-stone-500">
          {{ position.latitude.toFixed(5) }}, {{ position.longitude.toFixed(5) }}
        </p>
        <p v-else class="text-sm text-stone-500">{{ t("Punkt auf der Karte setzen oder ohne Ort speichern.") }}</p>
        <label class="block text-sm">
          {{ t("Zeitpunkt") }}
          <input
            v-model="when"
            type="datetime-local"
            class="mt-1 w-full rounded-xl border border-stone-300 bg-transparent px-3 py-2 dark:border-stone-700"
          />
        </label>
        <button
          type="button"
          class="w-full rounded-full bg-stone-900 px-4 py-3 text-sm font-medium text-white disabled:opacity-40 dark:bg-stone-100 dark:text-stone-900"
          :disabled="saving"
          @click="save"
        >
          {{ position ? t("Speichern") : t("Ohne Ort speichern") }}
        </button>
      </div>
    </section>
  </div>
</template>
