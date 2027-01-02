<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from "vue"
import { api, type Profile } from "../api"
import { t } from "../i18n"
import { formatAbsolute } from "../geo/time"

interface Dog extends Profile {
  since: number | null
  entries: number
  latest: string | null
  devices: number
  guests: number
  guest: string | null
  shares: number
  dependents: number
}
type Action = "create" | "rename" | "pause" | "resume" | "delete"
defineProps<{ selected: string; zone: string; now: Date }>()
const emit = defineEmits<{ changed: [profiles: Profile[]]; open: [id: string] }>()
const dogs = ref<Dog[]>([])
const filter = ref<"all" | "active" | "paused">("all")
const active = computed(() => dogs.value.filter((d) => d.since === null))
const visible = computed(() =>
  dogs.value.filter((d) => filter.value === "all" || (d.since === null) === (filter.value === "active")),
)
const dialog = ref<HTMLDialogElement>()
const target = ref<Dog>()
const action = ref<Action>("create")
const name = ref("")
const busy = ref(false)
const loaded = ref(false)
const error = ref("")
const feedback = ref("")
const titles = computed(() => ({
  create: t("Neuer Hund"),
  rename: t("Umbenennen"),
  pause: t("Deaktivieren"),
  resume: t("Reaktivieren"),
  delete: t("Endgültig löschen"),
}))
async function load() {
  error.value = ""
  try {
    dogs.value = await api<Dog[]>("dogs")
    loaded.value = true
    emit(
      "changed",
      active.value.map(({ id, name }) => ({ id, name })),
    )
  } catch (e) {
    error.value = String(e)
  }
}
function edit(kind: Action, dog?: Dog) {
  if (busy.value) return
  action.value = kind
  target.value = dog
  name.value = kind === "rename" && dog ? dog.name : ""
  error.value = ""
  feedback.value = ""
  nextTick(() => dialog.value?.showModal())
}
const valid = computed(() => {
  if (action.value === "delete")
    return name.value === target.value?.name && !target.value.shares && !target.value.dependents
  if (action.value === "create" || action.value === "rename")
    return !!name.value.trim() && name.value.trim() !== target.value?.name
  return true
})
async function submit() {
  if (!valid.value || busy.value) return
  busy.value = true
  error.value = ""
  const item = target.value
  try {
    const path = "dogs/" + item?.id
    if (!item) await api("dogs", "POST", { name: name.value.trim() })
    else if (action.value === "rename") await api(path, "PATCH", { name: name.value.trim() })
    else if (action.value === "delete") await api(path, "DELETE", { name: name.value })
    else await api(path + "/status", "PATCH", { active: action.value === "resume" })
    dialog.value?.close()
    feedback.value = action.value === "delete" ? t("Profil gelöscht.") : t("Änderungen gespeichert.")
    if (filter.value !== "all" && action.value !== "rename" && action.value !== "delete")
      filter.value = action.value === "pause" ? "paused" : "active"
    await load()
  } catch (e) {
    error.value = String(e)
  } finally {
    busy.value = false
  }
}
onMounted(load)
</script>
<template>
  <section class="directory">
    <div class="pageTitle">
      <div>
        <small>{{ t("01 // Profilverwaltung") }}</small>
        <h1>{{ t("Hunde") }}<i>/</i></h1>
      </div>
      <button class="primary" :disabled="busy" @click="edit('create')">{{ t("+ Profil anlegen") }}</button>
    </div>
    <div class="tools">
      <div class="segments" role="group" :aria-label="t('Profilstatus')">
        <button :aria-pressed="filter === 'all'" @click="filter = 'all'">
          {{ t("Alle") }} · {{ dogs.length }}
        </button>
        <button :aria-pressed="filter === 'active'" @click="filter = 'active'">
          {{ t("Aktiv") }} · {{ active.length }}
        </button>
        <button :aria-pressed="filter === 'paused'" @click="filter = 'paused'">
          {{ t("Inaktiv") }} · {{ dogs.length - active.length }}
        </button>
      </div>
      <small v-if="feedback" role="status">{{ feedback }}</small>
    </div>
    <p v-if="error && !dialog?.open" class="warn" role="alert">
      {{ error }} <button class="link" @click="load">{{ t("Erneut versuchen") }}</button>
    </p>
    <p v-else-if="!loaded" class="muted">{{ t("Daten werden geladen …") }}</p>
    <p v-else-if="!visible.length" class="muted">{{ t("Keine Profile für diese Auswahl.") }}</p>
    <article v-for="d in visible" :key="d.id" :class="{ paused: d.since !== null }" :aria-label="d.name">
      <div class="summary">
        <div>
          <small class="badge">{{ d.since ? t("Inaktiv") : t("Aktiv") }}</small>
          <small v-if="d.id === selected"> // {{ t("Ausgewählt") }}</small>
          <h2>{{ d.name }}</h2>
          <small>{{
            d.id === "main"
              ? t("Hauptprofil")
              : d.guest
                ? t("Gast · {name}", { name: d.guest })
                : t("Haushalt")
          }}</small>
        </div>
        <dl>
          <div>
            <dt>{{ t("Einträge") }}</dt>
            <dd>{{ d.entries }}</dd>
          </div>
          <div>
            <dt>{{ t("Geräte") }}</dt>
            <dd>{{ d.devices }}</dd>
          </div>
          <div>
            <dt>{{ t("Gastzugänge") }}</dt>
            <dd>{{ d.guests }}</dd>
          </div>
          <div>
            <dt>{{ t("Letzter Eintrag") }}</dt>
            <dd>{{ d.latest ? formatAbsolute(d.latest, now, zone) : "—" }}</dd>
          </div>
        </dl>
      </div>
      <div class="commands">
        <button v-if="!d.since" class="link" @click="emit('open', d.id)">{{ t("Öffnen ↗") }}</button>
        <button class="link" @click="edit('rename', d)">{{ t("Umbenennen") }}</button>
        <a class="link" :href="'./api/v2/dogs/' + d.id + '/export.json'" download>{{ t("Export ↓ JSON") }}</a>
        <small v-if="d.id === 'main'" class="end">{{ t("Vor Deaktivierung und Löschung geschützt") }}</small>
        <button v-else-if="!d.since" class="link end" @click="edit('pause', d)">
          {{ t("Deaktivieren") }}
        </button>
        <template v-else>
          <button class="link end resume" @click="edit('resume', d)">{{ t("Reaktivieren") }}</button>
          <button class="link danger" @click="edit('delete', d)">{{ t("Löschen") }}</button>
        </template>
      </div>
    </article>
    <dialog
      ref="dialog"
      aria-labelledby="dog-title"
      @cancel="busy && $event.preventDefault()"
      @close="!busy && (error = '')"
    >
      <article>
        <small>{{ t("01 // Profilverwaltung") }}</small>
        <h2 id="dog-title">
          {{ titles[action] }}<span v-if="target"> · {{ target.name }}</span>
        </h2>
        <form @submit.prevent="submit">
          <label v-if="action === 'create' || action === 'rename'"
            >{{ t("Name des Hundes") }}<input autofocus v-model="name" maxlength="48" required
          /></label>
          <p v-if="action === 'pause'">
            {{
              t(
                "Das Journal bleibt erhalten. Der Hund verschwindet aus der Auswahl. Gastzugriff auf dieses Profil, Kurzbefehle und neue Sync-Übertragungen pausieren. Die Sensoren werden als nicht verfügbar angezeigt.",
              )
            }}
          </p>
          <p v-if="action === 'resume'">
            {{
              t(
                "Gültige Zugänge, Geräte und laufende Freigaben werden wieder aktiv. Vorgemerkte Einträge können nachträglich eintreffen.",
              )
            }}
          </p>
          <template v-if="action === 'delete' && target">
            <p v-if="target.shares" class="warn">
              {{ t("Zuerst ausgehende Freigaben unter Sync widerrufen und den Widerruf übertragen.") }}
            </p>
            <p v-if="target.dependents" class="warn">
              {{ t("Andere Hunde hängen an diesem Gastzugang. Das Profil bleibt geschützt.") }}
            </p>
            <template v-if="!target.shares && !target.dependents">
              <small
                >{{ t("Einträge") }} · {{ target.entries }} &nbsp; // &nbsp; {{ t("Geräte") }} ·
                {{ target.devices }} &nbsp; // &nbsp; {{ t("Gastzugänge") }} · {{ target.guests }}</small
              >
              <p class="danger">
                {{
                  t(
                    "Das Profil und sein Journal werden endgültig gelöscht. Die zugehörigen Schlüssel, Gerätekopplungen und Sensoren werden entfernt.",
                  )
                }}
              </p>
              <p>{{ t("Bereits geteilte Kopien und Backups bleiben bestehen.") }}</p>
              <label
                >{{ t("Zum Bestätigen den Namen „{name}“ eingeben.", { name: target.name })
                }}<input autofocus autocomplete="off" v-model="name" maxlength="48" required
              /></label>
            </template>
          </template>
          <p v-if="error" role="alert" class="warn">{{ error }}</p>
          <div class="commands">
            <button type="button" class="action" :disabled="busy" @click="dialog?.close()">
              {{ t("Abbrechen") }}
            </button>
            <button class="primary" :class="{ destructive: action === 'delete' }" :disabled="busy || !valid">
              {{ action === "create" || action === "rename" ? t("Speichern") : titles[action] }}
            </button>
          </div>
        </form>
      </article>
    </dialog>
  </section>
</template>
<style scoped>
.directory {
  margin-bottom: 52px;
}
.directory .tools {
  padding: 0 0 22px;
  flex-wrap: wrap;
}
.directory > article {
  margin-bottom: 14px;
  padding-bottom: 10px;
}
.summary {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 2fr);
  align-items: center;
  gap: 22px;
}
.summary h2 {
  margin: 4px 0;
}
.summary small {
  overflow-wrap: anywhere;
}
.badge {
  color: var(--mint);
}
.badge:before {
  content: "";
  display: inline-block;
  background: currentColor;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  margin-right: 7px;
}
.paused .badge {
  color: var(--muted);
}
.paused .badge:before {
  background: none;
  border: 1px solid currentColor;
}
dl {
  display: grid;
  grid-template-columns: 0.9fr 0.9fr 1.2fr 2.4fr;
  gap: 14px;
}
dt {
  font: 11px var(--mono);
  text-transform: uppercase;
  color: var(--muted);
}
dd {
  font-weight: 620;
  font-size: clamp(18px, 2vw, 26px);
  margin-top: 5px;
}
dl div:last-child dd {
  font-size: clamp(16px, 1.52vw, 20px);
  text-wrap: balance;
}
.commands {
  display: flex;
  align-items: center;
  gap: 0 20px;
  flex-wrap: wrap;
  border-top: 1px solid var(--line);
  margin-top: 20px;
  padding-top: 6px;
}
.commands .end {
  margin-left: auto;
}
.commands .link:not(:first-child, .danger, .resume) {
  color: var(--muted);
}
@media (hover:hover) and (pointer:fine){.commands .link:hover {
  color: var(--text);
}}
.commands .danger,
.danger {
  color: #ff9793;
}
.destructive {
  background: #ff9793;
}
dialog article {
  max-height: 90dvh;
  overflow-y: auto;
  width: min(510px, 90vw);
  margin: auto;
}
dialog form {
  margin-bottom: 0;
}
dialog .commands {
  justify-content: flex-end;
  gap: 10px;
  border: none;
  margin: 0;
}
dialog .warn {
  position: static;
}
button:disabled {
  opacity: 0.5;
  cursor: default;
}
@media (max-width: 850px) {
  .summary {
    grid-template-columns: 1fr;
  }
  dl {
    grid-template-columns: 1fr 1.15fr;
  }
  .commands {
    gap: 0 16px;
  }
  .directory > article > .commands {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .commands .link {
    justify-content: flex-start;
  }
  .commands .end {
    margin-left: 0;
  }
  .commands small {
    grid-column: span 2;
  }
  .commands small {
    width: 100%;
    margin: 8px 0;
  }
}
</style>
