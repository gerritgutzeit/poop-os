<script setup lang="ts">
import { computed, ref, onMounted, onUnmounted, watchEffect } from "vue"
import { language, setLanguage } from "../i18n"
import { reference, sampleDog } from "./reference"
import mark from "../mark.svg"
import Example from "./Example.vue"
import "./docs.css"

const l = (de: string, en: string) => (language.value === "de" ? de : en)
const standalone = location.protocol === "file:"
const base = (location.protocol === "file:" ? "https://dogs.example.org" : location.origin) + "/api/v2"
const fromHash = () => location.hash.slice(1).split("?")[0] || "start"
const slug = ref(fromHash())
const valid = (s: string) => /^(main|[a-f0-9]{32})$/.test(s)
const incoming = new URLSearchParams(location.hash.split("?")[1]).get("dog") || ""
const input = ref(valid(incoming) ? incoming : "")
const dog = computed(() => (valid(input.value) ? input.value : sampleDog))
const topics = computed(() => reference(language.value, dog.value))
const topic = computed(() => topics.value.find((p) => p.id === slug.value) || topics.value[0])
const search = ref("")
const groups = computed(() =>
  [...new Set(topics.value.map((t) => t.group))]
    .map((group) => ({
      group,
      items: topics.value.filter(
        (t) =>
          t.group === group &&
          [t.title, t.path, t.method, t.group]
            .join(" ")
            .toLowerCase()
            .includes(search.value.trim().toLowerCase()),
      ),
    }))
    .filter((g) => g.items.length),
)
const tab = ref("cURL")
const menu = ref(false)
const count = ref(5)
const path = computed(
  () =>
    topic.value.path
      ?.replace("{dog}", dog.value)
      .replace("{id}", "EVENT_ID")
      .replace("{device}", "DEVICE_ID") || "",
)
const address = computed(
  () => base + path.value + (topic.value.id === "events" ? "?limit=" + count.value + "&offset=0" : ""),
)
const readCommand = 'read -rs -p "Token: " TOKEN && echo'
const request = computed(() => {
  const t = topic.value
  const raw = typeof t.payload === "string"
  const body = t.payload ? (raw ? String(t.payload) : JSON.stringify(t.payload)) : ""
  const kind = raw ? "text/plain" : "application/json"
  const method = t.method || "GET"
  if (tab.value === "cURL") {
    const parts = [
      "curl -fsS -X " + method + ' "' + address.value + '"',
      '  -H "Authorization: Bearer $TOKEN"',
    ]
    if (body) parts.push('  -H "Content-Type: ' + kind + '"', "  --data '" + body + "'")
    return readCommand + "\n\n" + parts.join(" " + String.fromCharCode(92) + "\n")
  }
  if (tab.value === "Python") {
    return [
      "from getpass import getpass",
      "from urllib.request import Request, urlopen",
      "",
      'token = getpass("Token: ")',
      "req = Request(",
      '    "' + address.value + '",',
      '    method="' + method + '",',
      ...(body ? ["    data='" + body + "'.encode(),"] : []),
      "    headers={",
      '        "Authorization": "Bearer " + token,',
      ...(body ? ['        "Content-Type": "' + kind + '",'] : []),
      "    },",
      ")",
      "with urlopen(req) as response:",
      "    print(response.status, response.read().decode())",
    ].join("\n")
  }
  return [
    "// Node.js 18+",
    'const res = await fetch("' + address.value + '", {',
    '  method: "' + method + '",',
    "  headers: {",
    '    Authorization: "Bearer " + process.env.TOKEN,',
    ...(body ? ['    "Content-Type": "' + kind + '",'] : []),
    "  },",
    ...(body ? ["  body: '" + body + "',"] : []),
    "})",
    "console.log(res.status, await res.text())",
  ].join("\n")
})
const reply = computed(() =>
  topic.value.status === 204
    ? l("Kein Antwortinhalt", "No response body")
    : typeof topic.value.response === "string"
      ? topic.value.response
      : JSON.stringify(topic.value.response, null, 2),
)
const searchbox = ref<HTMLInputElement>()
const next = computed(() => topics.value[topics.value.indexOf(topic.value) + 1])
function href(id: string) {
  return "#" + id + (valid(input.value) ? "?dog=" + input.value : "")
}
function change() {
  slug.value = fromHash()
  menu.value = false
  search.value = ""
  window.scrollTo(0, 0)
}
function keys(e: KeyboardEvent) {
  if (e.key === "Escape") {
    menu.value = false
    search.value = ""
    searchbox.value?.blur()
  }
  if (e.key === "/" && !(e.target instanceof HTMLInputElement)) {
    e.preventDefault()
    menu.value = true
    requestAnimationFrame(() => searchbox.value?.focus())
  }
}
onMounted(() => {
  window.addEventListener("hashchange", change)
  window.addEventListener("keydown", keys)
})
onUnmounted(() => {
  window.removeEventListener("hashchange", change)
  window.removeEventListener("keydown", keys)
})
watchEffect(() => {
  document.title = topic.value.title + " · POOP/OS API"
  document.documentElement.lang = language.value
})
</script>
<template>
  <div class="reference">
    <header class="doc-head">
      <div class="doc-inner">
        <a class="brand" :href="href('start')"><img :src="mark" alt="" /><span>POOP<i>/</i>OS</span></a>
        <span class="doc-title">API <span>v2</span></span>
        <div class="doc-switch">
          <button
            v-for="lang in ['de', 'en'] as const"
            :key="lang"
            :aria-pressed="language === lang"
            @click="setLanguage(lang)"
          >
            {{ lang.toUpperCase() }}
          </button>
        </div>
        <a v-if="!standalone" class="doc-home" href="./">{{ l("Gastseite", "Guest page") }} ↗</a>
      </div>
    </header>
    <div class="doc-content">
      <button class="doc-menu" :aria-expanded="menu" @click="menu = !menu">
        <span>☰ &nbsp;{{ topic.title }}</span
        ><span>{{ menu ? "−" : "+" }}</span>
      </button>
      <aside :class="{ expanded: menu }">
        <label class="doc-search"
          ><svg
            width="16"
            height="16"
            viewBox="0 0 20 20"
            fill="none"
            stroke="currentColor"
            stroke-width="1.7"
            aria-hidden="true"
          >
            <circle cx="8" cy="8" r="6" />
            <path d="M12.5 12.5L18 18" /></svg
          ><input
            ref="searchbox"
            v-model="search"
            type="search"
            :placeholder="l('Suchen …', 'Search …')"
            :aria-label="l('Doku durchsuchen', 'Search documentation')"
          /><kbd>/</kbd></label
        >
        <div v-for="g in groups" :key="g.group" class="doc-group">
          <small>{{ g.group }}</small>
          <a
            v-for="entry in g.items"
            :key="entry.id"
            :href="href(entry.id)"
            :aria-current="entry.id === topic.id ? 'page' : undefined"
            @click="menu = false"
            ><span>{{ entry.title }}</span
            ><b v-if="entry.method" :class="entry.method">{{ entry.method }}</b></a
          >
        </div>
        <p v-if="!groups.length">{{ l("Keine Ergebnisse", "No results") }}</p>
      </aside>
      <main>
        <div class="doc-crumb">{{ l("API-Referenz", "API Reference") }} <i>/</i> {{ topic.group }}</div>
        <div class="doc-pane">
          <div class="doc-copy">
            <h1>{{ topic.id === "start" ? l("Gast-API", "Guest API") : topic.title }}<i>.</i></h1>
            <p class="doc-lead">{{ topic.description }}</p>
            <div v-if="topic.path" class="doc-url">
              <b :class="topic.method || 'GET'">{{ topic.method || "GET" }}</b><span>{{
                topic.method ? "/api/v2" + topic.path : base + topic.path
              }}</span>
            </div>
            <template v-if="topic.id === 'start' || topic.path?.includes('{dog}')">
              <label class="doc-dog"
                >{{ l("Hunde-ID", "Dog ID") }}
                <input
                  v-model.trim="input"
                  placeholder="main / id"
                  autocomplete="off"
                  spellcheck="false"
                  maxlength="32"
                />
              </label>
              <p class="doc-hint" v-if="!valid(input)">
                {{
                  input
                    ? l(
                        "Ungültige ID. Erwartet wird main oder eine ID aus /profiles.",
                        "Invalid ID. Use main or an ID from /profiles.",
                      )
                    : l("Ohne ID zeigen wir ein Beispiel.", "Leave empty to use sample data.")
                }}
              </p>
            </template>
            <p v-if="topic.access" class="doc-access"><span>Authorization</span> {{ topic.access }}</p>
            <label v-if="topic.id === 'events'" class="doc-dog"
              >{{ l("Einträge je Seite", "Entries per page") }}
              <select v-model.number="count">
                <option v-for="n in [1, 5, 10, 25, 100]" :key="n" :value="n">{{ n }}</option>
              </select></label
            >
            <h2>
              {{
                topic.id === "start"
                  ? l("Erste Anfrage", "First request")
                  : topic.id === "errors"
                    ? "HTTP"
                    : topic.id === "auth"
                      ? l("Schlüsseltypen", "Key types")
                      : l("Felder & Parameter", "Fields & parameters")
              }}
            </h2>
            <dl>
              <div v-for="[field, kind, desc] in topic.fields" :key="field">
                <dt>
                  <strong>{{ field }}</strong><span>{{ kind }}</span>
                </dt>
                <dd>{{ desc }}</dd>
              </div>
            </dl>
            <p v-if="topic.note" class="doc-note">{{ topic.note }}</p>
          </div>
          <div class="doc-examples">
            <template v-if="topic.path">
              <Example :value="request" :title="l('Anfrage', 'Request')">
                <div class="doc-tabs">
                  <button
                    v-for="v in ['cURL', 'Python', 'Node.js']"
                    :key="v"
                    :aria-pressed="tab === v"
                    @click="tab = v"
                  >
                    {{ v }}
                  </button>
                </div>
              </Example>
              <p v-if="tab !== 'Python'" class="doc-hint">
                {{
                  tab === "cURL"
                    ? l(
                        "Bash · TOKEN nur lokal setzen. Den Schlüssel nie in die URL schreiben.",
                        "Bash · Set TOKEN locally. Never include a key in the URL.",
                      )
                    : l(
                        "TOKEN als Umgebungsvariable setzen und als .mjs ausführen.",
                        "Set TOKEN in your environment and run as .mjs.",
                      )
                }}
              </p>
            </template>
            <Example
              :value="reply"
              :title="l('Beispielantwort', 'Example response')"
              :status="topic.status || 200"
            />
            <p class="doc-hint">
              {{
                l(
                  "Gekürzte Beispieldaten. Es werden keine Anfragen gesendet.",
                  "Abbreviated sample data. No requests are sent.",
                )
              }}
            </p>
          </div>
        </div>
        <a class="doc-next" v-if="next" :href="href(next.id)"
          >{{ l("Weiter", "Next") }} <strong>{{ next.title }} →</strong></a
        >
      </main>
    </div>
  </div>
</template>
