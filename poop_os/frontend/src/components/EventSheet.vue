<script setup lang="ts">
import { t } from "../i18n"
import { computed, ref, watch, onMounted } from "vue"
import type { Selection } from "../geo/cluster"
import { formatAbsolute, formatRelative, wallTimeToUtc, zonedParts } from "../geo/time"

const props = defineProps<{
  cluster: Selection
  dogName: string
  mode: "view" | "edit" | "remove"
  busy: boolean
  editable: Set<string>
  now: Date
  timeZone: string
}>()
const emit = defineEmits<{
  close: []
  save: [
    payload: {
      id: string
      changes: { latitude?: number; longitude?: number; accuracy_m?: null; occurred_at?: string }
    },
  ]
  remove: [id: string]
}>()

const editing = ref<string | null>(null)
const confirming = ref<string | null>(null)
// An empty number input yields "".
const latitude = ref<number | "">("")
const longitude = ref<number | "">("")
const placed = ref(false)
// A known place cannot be cleared. Without one, both coordinates or none.
const needsPlace = computed(() => placed.value || latitude.value !== "" || longitude.value !== "")
const when = ref("")
const limit = ref(8)
const visible = computed(() => props.cluster.events.slice(0, limit.value))
const originalTime = ref("")
onMounted(() => {
  const id = props.cluster.events[0]?.id
  if (!id || !props.editable.has(id)) return
  if (props.mode === "edit") beginEdit(id)
  if (props.mode === "remove") confirming.value = id
})
const hidden = computed(() => Math.max(0, props.cluster.events.length - visible.value.length))

watch(
  () => props.cluster.id,
  () => {
    editing.value = null
    confirming.value = null
  },
)

function beginEdit(id: string) {
  const event = props.cluster.events.find((item) => item.id === id)
  if (!event) return
  editing.value = id
  confirming.value = null
  placed.value = event.latitude !== null
  latitude.value = event.latitude ?? ""
  longitude.value = event.longitude ?? ""
  const parts = zonedParts(new Date(event.occurredAt), props.timeZone)
  when.value = `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}`
  originalTime.value = when.value
}
const original = computed(() => props.cluster.events.find((item) => item.id === editing.value))
const moved = computed(
  () =>
    latitude.value !== "" &&
    longitude.value !== "" &&
    (latitude.value !== original.value?.latitude || longitude.value !== original.value?.longitude),
)
const changed = computed(() => moved.value || when.value !== originalTime.value)
function save() {
  if (!editing.value || !changed.value || props.busy) return
  emit("save", {
    id: editing.value,
    changes: {
      ...(moved.value && latitude.value !== "" && longitude.value !== ""
        ? { latitude: latitude.value, longitude: longitude.value, accuracy_m: null }
        : {}),
      ...(when.value !== originalTime.value
        ? { occurred_at: wallTimeToUtc(when.value, props.timeZone).toISOString() }
        : {}),
    },
  })
}
</script>

<template>
  <div
    class="fixed inset-0 z-30 flex items-end justify-center bg-stone-950/40 sm:items-center sm:p-6"
    @click.self="emit('close')"
  >
    <section
      class="max-h-[88vh] w-full max-w-lg overflow-auto rounded-t-3xl bg-white p-5 shadow-xl dark:bg-stone-900 sm:rounded-3xl"
    >
      <header class="flex items-start justify-between gap-4">
        <div>
          <p class="text-sm text-stone-500">{{ dogName + " · " + timeZone }}</p>
          <h2 class="mt-1 text-2xl font-semibold">
            {{
              cluster.count === 1
                ? editing
                  ? t("Bearbeiten")
                  : confirming
                    ? t("Eintrag löschen")
                    : t("Eintrag")
                : cluster.count + " " + t("dokumentierte Geschäfte")
            }}
          </h2>
          <p v-if="cluster.count > 1" class="mt-2 text-stone-600 dark:text-stone-300">
            {{ t("Zuletzt:") }} {{ formatAbsolute(cluster.lastOccurredAt, now, timeZone) }}
          </p>
        </div>
        <button type="button" class="text-sm text-stone-500" @click="emit('close')">
          {{ t("Schließen") }}
        </button>
      </header>
      <ul class="mt-5 space-y-3">
        <li
          v-for="event in visible"
          :key="event.id"
          class="rounded-2xl border border-stone-200 p-3 dark:border-stone-800"
        >
          <p class="font-medium">{{ formatAbsolute(event.occurredAt, now, timeZone) }}</p>
          <p class="text-sm text-stone-500">
            {{ formatRelative(event.occurredAt, now)
            }}<template v-if="event.latitude === null"> · {{ t("Ort unbekannt") }}</template>
          </p>
          <div v-if="editable.has(event.id) && !editing && !confirming" class="mt-3 flex flex-wrap gap-2">
            <button
              type="button"
              class="rounded-full border border-stone-300 px-3 py-1 text-sm dark:border-stone-700"
              @click="beginEdit(event.id)"
            >
              {{ t("Korrigieren") }}
            </button>
            <button
              type="button"
              class="rounded-full border border-red-300 px-3 py-1 text-sm text-red-700 dark:border-red-900 dark:text-red-300"
              @click="confirming = event.id"
            >
              {{ t("Löschen") }}
            </button>
          </div>
          <div
            v-if="confirming === event.id"
            class="mt-3 rounded-xl bg-red-50 p-3 text-sm dark:bg-red-950/40"
          >
            <p>{{ t("Dieser Eintrag wird endgültig gelöscht.") }}</p>
            <div class="mt-2 flex gap-2">
              <button
                type="button"
                class="rounded-full border border-stone-300 px-3 py-1 dark:border-stone-700"
                @click="mode === 'remove' ? emit('close') : (confirming = null)"
              >
                {{ t("Abbrechen") }}
              </button>
              <button
                type="button"
                class="rounded-full bg-red-700 px-3 py-1 text-white"
                :disabled="busy"
                @click="emit('remove', event.id)"
              >
                {{ t("Löschen") }}
              </button>
            </div>
          </div>
          <form v-if="editing === event.id" class="mt-3 space-y-2" @submit.prevent="save">
            <p v-if="!placed" class="text-sm text-stone-500">
              {{ t("Koordinaten eintragen oder leer lassen, wenn der Ort unbekannt ist.") }}
            </p>
            <label class="block text-sm">
              {{ t("Breitengrad") }}
              <input
                v-model.number="latitude"
                type="number"
                min="-90"
                max="90"
                step="any"
                :required="needsPlace"
                class="mt-1 w-full rounded-xl border border-stone-300 bg-transparent px-3 py-2 dark:border-stone-700"
              />
            </label>
            <label class="block text-sm">
              {{ t("Längengrad") }}
              <input
                v-model.number="longitude"
                type="number"
                min="-180"
                max="180"
                step="any"
                :required="needsPlace"
                class="mt-1 w-full rounded-xl border border-stone-300 bg-transparent px-3 py-2 dark:border-stone-700"
              />
            </label>
            <label class="block text-sm">
              {{ t("Zeitpunkt") }}
              <input
                v-model="when"
                type="datetime-local"
                required
                class="mt-1 w-full rounded-xl border border-stone-300 bg-transparent px-3 py-2 dark:border-stone-700"
              />
            </label>
            <div class="flex items-center gap-3">
              <button
                type="submit"
                :disabled="busy || !changed"
                class="rounded-full bg-stone-900 px-4 py-2 text-sm text-white dark:bg-stone-100 dark:text-stone-900"
              >
                {{ t("Speichern") }}
              </button>
              <button
                type="button"
                class="link"
                :disabled="busy"
                @click="mode === 'edit' ? emit('close') : (editing = null)"
              >
                {{ t("Abbrechen") }}
              </button>
            </div>
          </form>
        </li>
      </ul>
      <button v-if="hidden" class="link" @click="limit += 8">
        {{ t("Weitere laden ↓") }} ({{ hidden }})
      </button>
    </section>
  </div>
</template>
