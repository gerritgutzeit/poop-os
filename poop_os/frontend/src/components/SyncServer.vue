<script setup lang="ts">
import { computed, ref, nextTick } from "vue"
import { api } from "../api"
import { locale, t } from "../i18n"

export type ServerInfo = {
  error?: string
  mode: "admin" | "off" | "client" | "host" | "invalid"
  enabled: boolean
  url: string
  members: { key: string; created: number; last_used: number | null }[]
}
type Credential = { key: string; url: string; token: string }
const props = defineProps<{ server: ServerInfo; peers: { id: string; label: string }[]; household: string }>()
const emit = defineEmits<{ reload: []; add: [] }>()
const waiting = ref(false),
  error = ref(""),
  reveal = ref<Credential>(),
  copied = ref("")
const tab = ref<"host" | "client">("host")
const open = ref(props.server.mode !== "client")
const pending = computed(() => props.peers.filter((p) => !props.server.members.some((m) => m.key === p.id)))
const card = ref<HTMLElement>()
const manual = ref<"invitation" | "token">()
const textBox = ref<HTMLTextAreaElement>()
const admin = computed(() => props.server.mode === "admin")
async function focusPeer(key: string) {
  open.value = true
  await nextTick()
  const item = card.value?.querySelector<HTMLElement>('[data-peer="' + key + '"] button')
  item?.focus()
  item?.scrollIntoView({ block: "center" })
}
defineExpose({ focusPeer })
function invitation(item: Credential) {
  return [
    t("Einladung zu Poop Sync"),
    t("In der App-Konfiguration eintragen und neu starten."),
    "relay_url: " + item.url,
    "relay_token: " + item.token,
    "",
    t("Unter Sync → Haushalte meinen öffentlichen Schlüssel prüfen und hinzufügen."),
    props.household,
  ].join("\n")
}
function label(key: string) {
  return props.peers.find((p) => p.id === key)?.label || key.slice(0, 12) + "…"
}
function stamp(n: number) {
  return new Date(n * 1000).toLocaleString(locale.value, { dateStyle: "short", timeStyle: "short" })
}
async function request(action: () => Promise<void>) {
  if (waiting.value) return
  waiting.value = true
  error.value = ""
  copied.value = ""
  manual.value = undefined
  try {
    await action()
    emit("reload")
  } catch (e) {
    error.value = String(e)
  } finally {
    waiting.value = false
  }
}
function disclosure() {
  open.value = !open.value
  reveal.value = undefined
}
function toggle() {
  const enabled = !props.server.enabled
  if (
    !confirm(
      enabled
        ? t("Serverzugang für eingeladene Haushalte aktivieren?")
        : t("Sync für alle Haushalte pausieren? Schlüssel und Postfächer bleiben erhalten."),
    )
  )
    return
  request(async () => {
    await api("sync/server", "PUT", { enabled })
    reveal.value = undefined
  })
}
function access(key: string, rotate = false) {
  if (
    rotate &&
    !confirm(t("Den bisherigen Token von {name} sofort sperren und ersetzen?", { name: label(key) }))
  )
    return
  request(async () => {
    reveal.value = await api<Credential>("sync/server/households/" + key + "?rotate=" + rotate, "POST")
    await nextTick()
    card.value?.querySelector<HTMLElement>(".secret")?.focus()
  })
}
function revoke(key: string) {
  if (
    !confirm(
      t(
        "Zugang für {name} sperren? Das löscht die Postfächer dieses Haushalts und beendet deine Freigaben an ihn. Bereits empfangene Kopien bleiben bestehen.",
        { name: label(key) },
      ),
    )
  )
    return
  request(async () => {
    await api("sync/server/households/" + key, "DELETE")
    if (reveal.value?.key === key) reveal.value = undefined
  })
}
async function copy(value: string, type: "invitation" | "token") {
  const credential = reveal.value
  manual.value = undefined
  try {
    await navigator.clipboard.writeText(value)
    copied.value = t("Kopiert")
  } catch {
    if (!credential || credential !== reveal.value) return
    manual.value = type
    copied.value = t("Text markieren und manuell kopieren.")
    await nextTick()
    textBox.value?.focus()
    textBox.value?.select()
  }
}
</script>
<template>
  <article class="server" ref="card">
    <button class="line heading" :aria-expanded="open" :disabled="waiting" @click="disclosure">
      <span
        ><small>Poop Sync <i>//</i> {{ t("Serverfreigabe") }}</small>
        <strong>{{
          admin
            ? t("Einladungen & Zugänge")
            : server.mode === "client"
              ? t("Externer Server")
              : server.mode === "host"
                ? t("Eigener Server")
                : t("Server einrichten")
        }}</strong>
      </span>
      <span class="state"
        ><small :class="{ active: server.enabled }">{{
          admin
            ? server.enabled
              ? t("Verwaltung")
              : t("Prüfen")
            : server.mode === "host"
              ? server.enabled
                ? t("Aktiv")
                : t("Pausiert")
              : server.mode === "client"
                ? t("Extern")
                : t("Einrichtung")
        }}</small>
        <i aria-hidden="true">{{ open ? "−" : "+" }}</i></span
      >
    </button>
    <div v-if="open" class="body">
      <p class="warn" role="alert" v-if="error">{{ error }}</p>
      <template v-if="server.mode === 'off' || server.mode === 'invalid'">
        <p v-if="server.mode === 'invalid'" class="warn">
          {{
            t(
              "Konfiguration unvollständig oder widersprüchlich. Wähle genau eine Betriebsart und prüfe die HTTPS-Adresse.",
            )
          }}
        </p>
        <div class="segments" role="group" :aria-label="t('Betriebsart')">
          <button :aria-pressed="tab === 'host'" @click="tab = 'host'">{{ t("Hier hosten") }}</button>
          <button :aria-pressed="tab === 'client'" @click="tab = 'client'">{{ t("Server nutzen") }}</button>
        </div>
        <ol v-if="tab === 'host'">
          <li>
            {{
              t(
                "In der App-Konfiguration relay_host_url auf eine eigene HTTPS-Adresse ohne Pfad setzen. relay_url und relay_token leer lassen.",
              )
            }}
          </li>
          <li>
            {{
              t(
                "Nur den HTTPS-Proxy auf Port 8787 dieser App leiten. Bei Bedarf den Host-Port im Bereich Netzwerk zuweisen. Die Gastseite auf 8766 bleibt getrennt.",
              )
            }}
          </li>
          <li>
            {{
              t("App neu starten, hier die Serverfreigabe aktivieren und einen geprüften Haushalt einladen.")
            }}
          </li>
        </ol>
        <ol v-else>
          <li>
            {{
              t(
                "Dem Betreiber deinen öffentlichen Schlüssel aus dem Abschnitt Haushalte geben. Das Relay kann auch als Docker-Container unter Linux laufen.",
              )
            }}
          </li>
          <li>
            {{
              t(
                "Die HTTPS-Adresse in relay_url und deinen persönlichen Token in relay_token speichern. relay_host_url leer lassen und die App neu starten.",
              )
            }}
          </li>
          <li>
            {{
              t(
                "Beide Haushalte fügen sich mit geprüften Schlüsseln hinzu. Danach pro Hund die gewünschten Daten freigeben.",
              )
            }}
          </li>
        </ol>
      </template>
      <template v-else-if="server.mode === 'client'">
        <code>{{ server.url }}</code>
        <p>
          {{ t("Diese Instanz nutzt einen externen Server. Zugang und Token verwaltet dessen Betreiber.") }}
        </p>
      </template>
      <template v-else>
        <div class="line controls">
          <code>{{ server.url }}</code>
          <button
            v-if="!admin"
            :class="server.enabled ? 'action' : 'primary'"
            :disabled="waiting"
            @click="toggle"
          >
            {{ server.enabled ? t("Pausieren") : t("Server aktivieren") }}
          </button>
        </div>
        <p class="warn" role="alert" v-if="server.error">{{ t(server.error) }}</p>
        <template v-else-if="admin">
          <p>{{ t("Du verwaltest den externen Server. Eine Einladung gibt noch keine Hundedaten frei.") }}</p>
          <button
            v-if="!reveal"
            class="action add-household"
            :disabled="waiting || server.members.length >= 31"
            @click="emit('add')"
          >
            {{ t("Haushalt hinzufügen") }} ↓
          </button>
        </template>
        <p v-else>
          {{
            t(
              "Nur für eingeladene Haushalte über Port 8787. Dein eigener Haushalt nutzt das lokale Postfach. Der Serverzugang allein teilt keine Hundedaten.",
            )
          }}
        </p>
        <div v-if="reveal" class="secret" tabindex="-1">
          <small>{{ t("Einladung für") }} <i>//</i> {{ label(reveal.key) }}</small>
          <p>
            {{
              t(
                "Den Token jetzt vertraulich übergeben. Er wird nur hier angezeigt und bleibt bis zur Sperre gültig.",
              )
            }}
          </p>
          <label
            >relay_url<code>{{ reveal.url }}</code></label
          >
          <label
            >relay_token<code>{{ reveal.token }}</code></label
          >
          <label
            >{{ t("Dein öffentlicher Schlüssel") }}<code>{{ household }}</code></label
          >
          <div class="controls">
            <button class="primary" @click="copy(invitation(reveal), 'invitation')">
              {{ t("Einladung kopieren") }}
            </button>
            <button class="action" @click="copy(reveal.token, 'token')">{{ t("Token kopieren") }}</button>
            <button class="link" @click="reveal = undefined">{{ t("Ausblenden") }}</button><span
              role="status"
              >{{ copied }}</span
            >
          </div>
          <textarea
            v-if="manual"
            ref="textBox"
            readonly
            rows="6"
            :aria-label="t('Einladung für')"
            :value="manual === 'invitation' ? invitation(reveal) : reveal.token"
          ></textarea>
        </div>
        <div v-if="server.enabled && pending.length">
          <small>{{ t("Ohne Serverzugang") }}</small>
          <div class="metric" :data-peer="p.id" v-for="p in pending" :key="p.id">
            <span
              >{{ p.label }}<small>{{ p.id.slice(0, 12) }}…</small></span
            >
            <button class="action invite" :disabled="waiting || !!reveal" @click="access(p.id)">
              {{ t("Einladen") }} ↗
            </button>
          </div>
        </div>
        <p v-if="!peers.length && !server.error">
          {{ t("Füge zuerst unter Haushalte den geprüften öffentlichen Schlüssel deines Freundes hinzu.") }}
        </p>
        <small v-if="!server.error"
          >{{ admin ? t("Weitere Haushalte") : t("Serverzugänge") }} <i>//</i> {{ server.members.length }} /
          {{ admin ? 31 : 32 }}</small
        >
        <div class="metric member" v-for="m in server.members" :key="m.key">
          <div>
            {{ label(m.key) }}<small>{{ m.key.slice(0, 12) }}…</small>
            <p>
              {{ t("Erstellt") }} {{ stamp(m.created) }} · {{ t("Letzter Zugriff") }}
              {{ m.last_used ? stamp(m.last_used) : t("· noch nie") }}
            </p>
          </div>
          <div class="controls">
            <button
              v-if="server.enabled"
              class="link rotate"
              :disabled="waiting || !!reveal"
              @click="access(m.key, true)"
            >
              {{ t("Token erneuern") }}
            </button>
            <button class="link revoke" :disabled="waiting" @click="revoke(m.key)">
              {{ t("Zugang sperren") }}
            </button>
          </div>
        </div>
        <p v-if="server.members.length">
          {{
            t(
              "Für einen regulären Widerruf zuerst die Datenfreigabe beenden und beide Seiten synchronisieren. Eine sofortige Sperre löscht auch noch ausstehende Nachrichten.",
            )
          }}
        </p>
      </template>
    </div>
  </article>
</template>
<style scoped>
.server {
  margin: 18px 0;
  overflow-wrap: anywhere;
}
.heading {
  width: 100%;
  text-align: left;
}
.heading strong {
  display: block;
  font-size: clamp(23px, 3vw, 32px);
  font-weight: 655;
  line-height: 1.15;
  margin-top: 8px;
}
.state,
.controls {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
}
.state {
  justify-content: flex-end;
  text-align: right;
}
.state i {
  font: 400 28px var(--mono);
}
.active,
.secret small {
  color: var(--mint);
}
.body {
  border-top: 1px solid var(--line);
  margin-top: 20px;
  padding-top: 12px;
}
.body > small,
.body div > small {
  display: block;
  margin: 16px 0 8px;
}
.body .metric small {
  display: block;
  margin: 3px 0;
}
.segments {
  width: fit-content;
  margin: 6px 0 16px;
}
ol {
  font-size: 15px;
  line-height: 1.55;
  max-width: 84ch;
  list-style: decimal;
  padding-left: 22px;
  color: #c5ccce;
}
li {
  margin: 8px 0;
  padding-left: 6px;
}
li::marker {
  font-family: var(--mono);
  color: var(--mint);
}
.add-household {
  margin-top: 16px;
}
.secret {
  scroll-margin: 20px;
  margin-top: 16px;
}
.metric > span,
.member > div {
  min-width: 0;
}
.invite {
  flex-shrink: 0;
}
.secret {
  border: 1px solid var(--line);
  padding: 0 18px 18px;
  border-radius: 10px;
  margin-bottom: 22px;
}
.secret textarea {
  width: 100%;
  margin-top: 12px;
  background: #0e1013;
  color: inherit;
  font: 14px var(--mono);
  padding: 10px;
  overflow-wrap: anywhere;
}
.secret label {
  font: 13px var(--mono);
}
.controls code {
  min-width: 0;
  flex: 1 1 235px;
}
.body .controls + p {
  margin-top: 12px;
}
.member {
  flex-wrap: wrap;
}
@media (max-width: 550px) {
  .state {
    gap: 6px;
  }
  .controls {
    gap: 10px;
  }
  .segments {
    width: 100%;
  }
  .member {
    gap: 3px;
  }
}
</style>
