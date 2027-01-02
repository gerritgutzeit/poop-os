<script setup lang="ts">
import { computed, nextTick, ref } from "vue"
import { api, ApiError, type User } from "../api"
import { language, setLanguage, t } from "../i18n"
const props = defineProps<{ user: User }>()
const emit = defineEmits<{ complete: [page: string]; retry: [] }>()
const step = ref(1),
  name = ref(""),
  busy = ref(false),
  error = ref("")
const heading = ref<HTMLElement>(),
  input = ref<HTMLInputElement>()
const steps = ["Willkommen", "Dein erster Hund", "Verbindungen"]
const choices = computed(() => [
  { key: "Übersicht", title: t("Zur Übersicht"), hint: t("Ohne externe Freigabe mit dem Journal beginnen.") },
  {
    key: "System",
    title: t("iPhone koppeln"),
    hint: t(
      props.user.public_url
        ? "HTTPS-Gastadresse eingerichtet"
        : "Öffnet Quick Log unter System. Dafür brauchst du eine HTTPS-Gastadresse.",
    ),
  },
  {
    key: "Sync",
    title: t("Haushalt verbinden"),
    hint: t(
      props.user.relay_ready
        ? "Relay konfiguriert"
        : "Öffnet Sync für die verschlüsselte Freigabe über ein Relay.",
    ),
  },
])
async function move(to: number) {
  step.value = to
  error.value = ""
  await nextTick()
  if (to === 2) input.value?.focus()
  else heading.value?.focus()
}
async function finish(page: string) {
  if (busy.value || !props.user.manager || !name.value.trim()) return
  busy.value = true
  try {
    await api("onboarding", "POST", { name: name.value.trim(), language: language.value })
    emit("complete", page)
  } catch (e) {
    if (e instanceof ApiError && e.status === 409) emit("retry")
    else error.value = e instanceof Error ? e.message : t("Anfrage fehlgeschlagen")
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <main class="welcome">
    <div class="illustration" aria-hidden="true">
      <svg viewBox="-180 -180 360 360">
        <defs>
          <radialGradient id="glow">
            <stop stop-color="#00e676" stop-opacity=".2" />
            <stop offset="1" stop-color="#00e676" stop-opacity="0" />
          </radialGradient>
          <linearGradient id="beam" x1="0" x2="1" y1="0" y2="0">
            <stop offset=".18" stop-color="#00e676" stop-opacity="0" />
            <stop offset="1" stop-color="#00e676" stop-opacity=".35" />
          </linearGradient>
        </defs>
        <circle r="175" fill="url(#glow)" />
        <g fill="none" stroke="#384542" stroke-width=".8">
          <circle v-for="r in [48, 82, 116, 150]" :key="r" :r="r" />
          <path d="M-170 0H170 M0 -170V170 M-106 -106L106 106M-106 106L106 -106" />
          <path
            v-for="n in 120"
            :key="n"
            :transform="'rotate(' + n * 3 + ')'"
            :d="n % 10 ? 'M0 -155v3' : 'M0 -161v9'"
          />
        </g>
        <g class="beam" :style="{ transform: 'rotate(' + (step - 1) * 60 + 'deg)' }">
          <path d="M0 0 L-39 -145 A150 150 0 0 1 106 -106Z" fill="url(#beam)" />
          <path d="M0 0L106 -106" stroke="#00e676" />
          <circle cx="82" cy="-82" r="4" fill="#00e676" />
        </g>
        <circle r="47" fill="#151d1c" />
        <g fill="#f2f1e9">
          <ellipse v-for="x in [-9, 9]" :key="x" :cx="x" cy="-17" rx="6.8" ry="10" />
          <ellipse
            v-for="x in [-23, 23]"
            :key="x"
            :cx="x"
            cy="-4"
            rx="6.4"
            ry="9"
            :transform="'rotate(' + x + ' ' + x + ' -4)'"
          />
          <path d="M0 -4C-9 -4 -21 11 -21 18C-21 29 -9 23 0 23S21 29 21 18C21 11 9 -4 0 -4Z" />
        </g>
      </svg>
      <small>POOP<i>/</i>OS &nbsp; · &nbsp; {{ t("Einrichtung") }}</small>
    </div>
    <div class="content">
      <div class="line">
        <small
          >{{ t("Einrichtung") }} &nbsp; <i>0{{ step }}</i> / 03</small
        >
        <div class="progress"><span v-for="n in 3" :key="n" :class="{ reached: step >= n }"></span></div>
      </div>
      <h1 tabindex="-1" ref="heading">{{ t(steps[step - 1]) }}<i>/</i></h1>
      <template v-if="step === 1">
        <div class="segments" role="group" :aria-label="t('Sprache')">
          <button lang="en" :aria-pressed="language === 'en'" @click="setLanguage('en')">English</button>
          <button lang="de" :aria-pressed="language === 'de'" @click="setLanguage('de')">Deutsch</button>
        </div>
        <p>{{ t("Diese Sprache wird die Voreinstellung. Du kannst sie später pro Browser wechseln.") }}</p>
        <div class="info">
          <small>{{ t("Verwaltung") }} <i>//</i> Home Assistant</small>
          <template v-if="user.manager">
            <p>{{ t("Dein Konto verwaltet diese App.") }}</p>
            <p>
              {{
                t(
                  "Im Home-Assistant-Panel sieht nur dieses Konto das Journal. Gastzugänge und Sync richtest du bei Bedarf separat ein.",
                )
              }}
            </p>
          </template>
          <p v-else-if="user.has_manager">
            {{ t("Die Einrichtung ist dem Verwaltungskonto vorbehalten. Melde dich mit diesem Konto an.") }}
          </p>
          <template v-else>
            <p>
              {{
                t(
                  "Kopiere deine Benutzer-ID in der App-Konfiguration in das Feld manager_user_id. Speichere und starte die App neu. Öffne anschließend das Panel erneut.",
                )
              }}
            </p>
            <small>{{ t("Deine Benutzer-ID") }}</small><code>{{
              user.user_id || t("Benutzer-ID fehlt")
            }}</code>
          </template>
        </div>
        <button class="primary" v-if="user.manager" @click="move(2)">{{ t("Weiter") }} →</button>
        <button class="action" v-else @click="emit('retry')">{{ t("Jetzt prüfen") }}</button>
      </template>
      <form v-else-if="step === 2" @submit.prevent="name.trim() && move(3)">
        <label
          >{{ t("Name des Hundes")
          }}<input
            ref="input"
            v-model="name"
            required
            maxlength="48"
            autocomplete="off"
            :placeholder="t('Name eingeben')"
        /></label>
        <p>{{ t("Der Name erscheint in der App und in Home Assistant. Du kannst ihn später ändern.") }}</p>
        <div class="info">
          <small>{{ t("Zeitzone") }} <i>//</i> {{ user.timezone }}</small>
          <p>{{ t("Kalendertage richten sich nach der Zeitzone in der App-Konfiguration.") }}</p>
        </div>
        <div class="line">
          <button type="button" class="link" @click="move(1)">← {{ t("Zurück") }}</button>
          <button class="primary" :disabled="!name.trim()">{{ t("Weiter") }} →</button>
        </div>
      </form>
      <template v-else>
        <small>{{ t("Profil erstellen") }} <i>//</i> {{ name.trim() }}</small>
        <p>
          {{
            t(
              "Mit deiner Auswahl speicherst du das Profil. Quick Log und Sync sind freiwillig und lassen sich später einrichten.",
            )
          }}
        </p>
        <button
          v-for="item in choices"
          :key="item.key"
          class="choice line"
          :disabled="busy"
          @click="finish(item.key)"
        >
          <span
            ><strong>{{ item.title }}</strong
            ><span>{{ item.hint }}</span></span
          ><i>↗</i>
        </button>
        <p v-if="error" class="warn" role="alert">{{ error }}</p>
        <button class="link" :disabled="busy" @click="move(2)">← {{ t("Zurück") }}</button>
      </template>
    </div>
  </main>
</template>
<style scoped>
.welcome {
  display: grid;
  grid-template-columns: 42% minmax(0, 1fr);
  align-items: center;
  gap: 8%;
  max-width: 1070px;
  margin: 0 auto;
  padding: clamp(36px, 7vh, 100px) 0;
  min-height: calc(100svh - 220px);
}
.illustration {
  text-align: center;
}
.illustration svg {
  width: 100%;
  margin-bottom: 20px;
}
.beam {
  transition: transform 420ms var(--ease-out);
}
.content {
  min-width: 0;
  overflow-wrap: anywhere;
}
.progress {
  display: flex;
  gap: 5px;
}
.progress span {
  width: 36px;
  height: 3px;
  background: var(--line);
}
.progress .reached {
  background: var(--mint);
}
h1 {
  font-size: clamp(38px, 4.7vw, 68px);
  margin: 26px 0;
  outline: none;
}
p,
.choice span span {
  display: block;
  color: #b9c1c3;
  font-size: 15px;
  line-height: 1.55;
  margin-top: 12px;
}
.info {
  padding: 18px 0 0;
  margin: 22px 0;
  border-top: 1px solid var(--line);
}
.info p {
  margin-top: 7px;
}
.info p + p {
  font-size: 14px;
}
form {
  gap: 4px;
  margin-bottom: 0;
}
form input {
  padding: 15px;
  font-size: 18px;
}
.choice {
  padding: 15px 0;
  text-align: left;
  width: 100%;
  border-top: 1px solid var(--line);
}
.choice:first-of-type {
  margin-top: 22px;
}
.choice strong {
  font-size: 19px;
  font-weight: 600;
}
.choice span span {
  margin: 2px 0 0;
  font-size: 14px;
}
.choice i {
  font-size: 22px;
}
@media (hover:hover) and (pointer:fine){.choice:hover strong {
  color: var(--mint);
}}
button:disabled {
  opacity: 0.55;
}
@media (max-width: 780px) {
  .welcome {
    display: block;
    position: relative;
    padding: 38px 0;
    max-width: 510px;
  }
  .illustration {
    display: none;
  }
  h1 {
    font-size: clamp(32px, 9vw, 50px);
  }
}
@media (prefers-reduced-motion: reduce) {
  .beam {
    transition: none;
  }
}
</style>
