<script setup lang="ts">
import { computed, ref, onUnmounted } from "vue"
import { api, type User } from "../api"
import { t, language, locale } from "../i18n"
import CopyValue from "./CopyValue.vue"
import GuestApi from "./GuestApi.vue"
type Friend = { id: string; dog: string; label: string; expires: number; share_main: number; friend: number }
type Keys = { id: string; dog: string; reader?: string; api_reader: string; expires: number }
const props = defineProps<{ user: User; grants: Friend[] }>()
const emit = defineEmits<{ refresh: [] }>()
const main = computed(() => props.user.dogs.find((d) => d.id === "main")?.name)
const friends = computed(() => props.grants.filter((g) => g.friend))
const creating = ref(false),
  busy = ref(false),
  message = ref("")
const current = ref<Friend>()
const keys = ref<Keys>()
const name = ref(""),
  dogName = ref(""),
  days = ref(365),
  shareMain = ref(false)
const lang = ref(language.value)
const file = ref<File>(),
  download = ref(""),
  expires = ref(0)
const visibleName = computed(
  () => props.user.dogs.find((d) => d.id === current.value?.dog)?.name || dogName.value,
)
const canShare = computed(() => !!file.value && !!navigator.canShare?.({ files: [file.value] }))
function date(n: number) {
  return new Date(n * 1000).toLocaleString(locale.value, { dateStyle: "medium", timeStyle: "short" })
}
function clearFile() {
  if (download.value) URL.revokeObjectURL(download.value)
  file.value = undefined
  download.value = ""
}
onUnmounted(clearFile)
function close() {
  clearFile()
  keys.value = undefined
  current.value = undefined
  creating.value = false
  message.value = ""
  name.value = ""
  dogName.value = ""
  shareMain.value = false
}
async function run(action: () => Promise<void>) {
  if (busy.value) return
  message.value = ""
  busy.value = true
  try {
    await action()
  } catch (e) {
    message.value = String(e)
  } finally {
    busy.value = false
  }
}
function invite() {
  run(async () => {
    const result = await api<Keys>("friends", "POST", {
      name: name.value,
      dog_name: dogName.value,
      days: days.value,
      share_main: shareMain.value,
    })
    keys.value = result
    current.value = {
      id: result.id,
      dog: result.dog,
      label: name.value,
      expires: result.expires,
      share_main: Number(shareMain.value),
      friend: 1,
    }
    creating.value = false
    emit("refresh")
  })
}
function update(action: "renew" | "read-key" | "revoke" | "share") {
  const g = current.value
  if (!g) return
  const prompt =
    action === "renew"
      ? t("Alle Geräte dieses Gastes sperren und seine Zugangsschlüssel für 90 Tage erneuern?")
      : action === "read-key"
        ? t("Den bisherigen Leseschlüssel sofort ersetzen? Gastseite und Geräte bleiben verbunden.")
        : action === "revoke"
          ? t("Gastzugang und alle zugehörigen Geräte jetzt sperren?")
          : g.share_main
            ? t("Zusätzliche Lesefreigabe entfernen?")
            : t("Alle Einträge von {dog} mit genauer Zeit und Position zum Lesen freigeben?", {
                dog: main.value || "",
              })
  if (!confirm(prompt)) return
  run(async () => {
    const path = "grants/" + g.id
    if (action === "renew") {
      const next = await api<Keys>(path + "/renew", "POST")
      clearFile()
      keys.value = next
      g.expires = next.expires
    } else if (action === "read-key") {
      const next = await api<{ api_reader: string }>("friends/" + g.id + "/read-key", "POST")
      keys.value = {
        id: g.id,
        dog: g.dog,
        expires: g.expires,
        reader: keys.value?.reader,
        api_reader: next.api_reader,
      }
    } else if (action === "share") {
      await api("friends/" + g.id, "PATCH", { share_main: !g.share_main })
      g.share_main = Number(!g.share_main)
    } else {
      await api(path, "DELETE")
      close()
      message.value = t("Zugang gesperrt. Das Hundeprofil bleibt erhalten.")
    }
    emit("refresh")
  })
}
function sign() {
  const g = current.value
  if (!g) return
  run(async () => {
    const r = await fetch("./api/v2/friends/" + g.id + "/shortcut?language=" + lang.value, {
      method: "POST",
      cache: "no-store",
      redirect: "error",
    })
    if (!r.ok || !r.headers.get("X-Pair-Expires"))
      throw Error(t("Signieren fehlgeschlagen. Prüfe den Mac und versuche es erneut."))
    const blob = await r.blob()
    const safe = visibleName.value.replace(/[^\p{L}\p{N} _-]/gu, "").trim() || "Quick Log"
    file.value = new File([blob], safe + ".shortcut", { type: "application/octet-stream" })
    expires.value = Number(r.headers.get("X-Pair-Expires"))
    download.value = URL.createObjectURL(file.value)
    emit("refresh")
  })
}
async function send() {
  if (!file.value) return
  try {
    await navigator.share({ files: [file.value] })
  } catch (e) {
    if ((e as Error).name !== "AbortError") message.value = t("Bitte die Datei laden und privat versenden.")
  }
}
</script>
<template>
  <article class="friends settings">
    <div class="line">
      <small>{{ t("Freunde") }} <i>//</i> {{ friends.length }}</small>
      <button v-if="creating || current" class="link" :disabled="busy" @click="close">
        {{ t("Schließen") }}
      </button>
    </div>
    <template v-if="!current && !creating">
      <div class="line intro">
        <div>
          <h2>{{ t("Hund für einen Freund") }}</h2>
          <p>
            {{
              t(
                "Ein eigenes Profil mit Gastseite, iPhone-Kurzbefehl und API. Deine anderen Hunde bleiben privat.",
              )
            }}
          </p>
        </div>
        <button class="primary" @click="creating = true">{{ t("Freund einladen") }}</button>
      </div>
      <div class="metric" v-for="g in friends" :key="g.id">
        <div>
          <strong>{{ user.dogs.find((d) => d.id === g.dog)?.name }}</strong> · {{ g.label }}
          <p>{{ t("Zugang bis") }} {{ date(g.expires) }}</p>
        </div>
        <button class="action" @click="current = { ...g }">{{ t("Verwalten") }}</button>
      </div>
    </template>
    <form v-else-if="creating" @submit.prevent="invite">
      <h2>{{ t("Freund einladen") }}</h2>
      <div class="fields">
        <label
          >{{ t("Name des Gastes") }}<input v-model.trim="name" maxlength="48" required autocomplete="off"
        /></label>
        <label
          >{{ t("Name des Hundes") }}<input v-model.trim="dogName" maxlength="48" required autocomplete="off"
        /></label>
        <label
          >{{ t("Gültig in Tagen") }}<input type="number" v-model.number="days" min="1" max="365" required
        /></label>
      </div>
      <p>
        {{
          t(
            "Ihr könnt beide den Hund umbenennen und alle seine Einträge ändern oder löschen. Der separate API-Schlüssel darf nur lesen.",
          )
        }}
      </p>
      <label v-if="main"
        ><input type="checkbox" v-model="shareMain" />{{
          t("Zusätzlich alle Einträge von {dog} mit Zeit und genauem Ort zum Lesen freigeben", { dog: main })
        }}</label
      >
      <button class="primary" :disabled="busy || !name || !dogName">{{ t("Einladung erstellen") }}</button>
    </form>
    <template v-else-if="current">
      <h2>{{ visibleName }} <i>/</i> {{ current.label }}</h2>
      <p>{{ t("Zugang bis") }} {{ date(current.expires) }}</p>
      <div class="grid2">
        <div>
          <small>01 // {{ t("Gastseite") }}</small>
          <p v-if="keys">
            {{
              t(
                "Die Schlüssel sind nur jetzt sichtbar. Sende die Einladung privat und den Leseschlüssel separat.",
              )
            }}
          </p>
          <CopyValue
            v-if="keys?.reader"
            :label="t('Einladung')"
            :value="
              [
                t('Dein Hundeprofil für {dog}', { dog: visibleName }),
                user.public_url + '/',
                t('Gastschlüssel'),
                keys.reader,
                user.public_url + '/api-docs#events?dog=' + current.dog,
              ].join('\n')
            "
            share
          />
          <CopyValue v-if="keys" :label="t('API-Schlüssel · nur lesen')" :value="keys.api_reader" share />
          <GuestApi :base="user.public_url" :dog="current.dog" :name="visibleName" access="all" />
        </div>
        <div>
          <small>02 // iPhone</small>
          <template v-if="user.signer_ready && current.expires * 1000 > Date.now()">
            <p>
              {{
                t(
                  "Der Mac signiert den Kurzbefehl für dieses Profil. Privat verschicken und innerhalb von 24 Stunden einmal online starten. Der erste Start koppelt nur das Gerät.",
                )
              }}
            </p>
            <p v-if="!download">
              {{
                t(
                  "Apple erhält beim Signieren eine Kopie mit Gastadresse und Einmalcode. Die Datei enthält weder Gast- noch Leseschlüssel.",
                )
              }}
            </p>
            <div class="buttons" v-if="!download">
              <select v-model="lang" :disabled="busy" :aria-label="t('Sprache')">
                <option value="de">Deutsch</option>
                <option value="en">English</option>
              </select>
              <button class="primary" :disabled="busy" @click="sign">
                {{ busy ? t("Bitte warten …") : t("Kurzbefehl signieren") }}
              </button>
            </div>
            <template v-else>
              <p>{{ t("Einmalig koppeln bis") }} {{ date(expires) }}</p>
              <div class="buttons">
                <button v-if="canShare" class="primary" @click="send">{{ t("Datei teilen") }}</button>
                <a class="action" :href="download" :download="file?.name">{{ t("Kurzbefehl laden ↓") }}</a>
              </div>
            </template>
          </template>
          <p v-else-if="!user.signer_ready">
            {{
              t(
                "Kein Signier-Mac eingerichtet. Der Gast kann sich auf der Gastseite unter System → Quick Log selbst koppeln.",
              )
            }}
          </p>
          <p v-else>{{ t("Dieser Zugang ist abgelaufen.") }}</p>
          <p>
            {{
              t(
                "Bei Verlust sperrst du das Gerät unter Quick Log. Weitere Geräte hier signieren oder über die Gastseite koppeln.",
              )
            }}
          </p>
          <small>03 // {{ t("Zugriff") }}</small>
          <div class="controls">
            <template v-if="current.expires * 1000 > Date.now()">
              <button v-if="main" class="link" :disabled="busy" @click="update('share')">
                {{
                  current.share_main
                    ? t("Lesefreigabe für {dog} entfernen", { dog: main })
                    : t("{dog} zum Lesen freigeben", { dog: main })
                }}
              </button>
              <button class="link" :disabled="busy" @click="update('read-key')">
                {{ t("Leseschlüssel ersetzen") }}
              </button>
            </template>
            <button class="link" :disabled="busy" @click="update('renew')">
              {{ t("Gastzugang erneuern") }}
            </button>
            <button class="link warn" :disabled="busy" @click="update('revoke')">
              {{ t("Widerrufen") }}
            </button>
          </div>
        </div>
      </div>
    </template>
    <p role="alert" v-if="message">{{ message }}</p>
  </article>
</template>
<style scoped>
.friends {
  overflow-wrap: anywhere;
}
.intro,
.buttons,
.fields {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  align-items: center;
}
.intro > div {
  flex: 1 1 340px;
}
.fields label {
  flex: 1 1 180px;
}
.grid2 {
  margin-top: 24px;
  gap: 28px;
}
.grid2 > div {
  min-width: 0;
}
.controls {
  display: grid;
  justify-items: start;
  margin-top: 8px;
}
.controls .link {
  text-align: left;
}
p {
  margin: 12px 0;
}
</style>
